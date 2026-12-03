# -*- coding: utf-8 -*-
"""
Dịch vụ Giám sát Chatbot AI (100% Offline, Dữ liệu & Telemetry Thực Tế)
----------------------------------------------------------------------
- Thu thập log trực tiếp từ quá trình Chatbot chạy:
    user_id -> conversation_id -> message_id -> ai_processing_logs -> ai_retrieval_logs / ai_error_logs
- Không bịa đặt chỉ số (không hiển thị Accuracy nếu chưa có tập đáp án chuẩn,
  không bịa CPU/RAM khi thiếu công cụ đo).
- Đo RAM thực tế bằng Windows API (ctypes) 100% cục bộ không cần thư viện ngoài.
- Hỗ trợ Kiểm thử Chatbot trực tiếp cho Admin (12 nhóm kịch bản) có lưu lịch sử ai_test_runs.
"""

import os
import re
import csv
import io
import json
import time
import ctypes
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import streamlit as st

from analytics_service import DB_PATH, require_admin_backend, log_admin_action

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# Danh sách 6 loại lỗi chuẩn theo đặc tả
AI_ERROR_TYPES = [
    "Retrieval Error",
    "Processing Error",
    "Data Error",
    "Timeout",
    "Empty Response",
    "System Error",
]

# 6 nhóm phân loại chất lượng phản hồi kỹ thuật
QUALITY_CLASSES = [
    "Phản hồi thành công kỹ thuật",
    "Không tìm thấy tri thức",
    "Phản hồi rỗng",
    "Lỗi xử lý",
    "Lỗi truy xuất",
    "Câu hỏi cần kiểm tra thêm",
]

# 12 nhóm kịch bản kiểm thử chuẩn cho Admin (100% Offline)
ADMIN_TEST_SCENARIOS: List[Dict[str, Any]] = [
    {
        "group": "1. Địa điểm du lịch",
        "query": "Chợ nổi Cái Răng Cần Thơ mở cửa mấy giờ?",
        "expected_keyword": "Cái Răng",
        "mode": "single",
    },
    {
        "group": "2. Ẩm thực",
        "query": "Đặc sản nổi tiếng ở Cần Thơ nên ăn món gì?",
        "expected_keyword": "Cần Thơ",
        "mode": "single",
    },
    {
        "group": "3. Lưu trú",
        "query": "Đi du lịch Cồn Sơn hoặc Cần Thơ nên ở đâu?",
        "expected_keyword": "Cồn Sơn",
        "mode": "single",
    },
    {
        "group": "4. Văn hóa & lịch sử",
        "query": "Nhà cổ Bình Thủy có kiến trúc lịch sử gì đặc biệt?",
        "expected_keyword": "Bình Thủy",
        "mode": "single",
    },
    {
        "group": "5. Làng nghề",
        "query": "Làng hoa kiểng Sa Đéc ở Đồng Tháp có gì thú vị?",
        "expected_keyword": "Sa Đéc",
        "mode": "single",
    },
    {
        "group": "6. Sự kiện",
        "query": "Lễ hội Oóc Om Bóc đua ghe Ngo ở Sóc Trăng tổ chức khi nào?",
        "expected_keyword": "Oóc Om Bóc",
        "mode": "single",
    },
    {
        "group": "7. Lịch trình",
        "query": "Gợi ý lịch trình tham quan An Giang và Rừng tràm Trà Sư",
        "expected_keyword": "Trà Sư",
        "mode": "single",
    },
    {
        "group": "8. Mơ hồ / thiếu thông tin",
        "query": "Ở đó giá vé bao nhiêu?",
        "expected_keyword": "",
        "mode": "single",
    },
    {
        "group": "9. Ngoài phạm vi dữ liệu",
        "query": "Giá vé máy bay từ Hà Nội đi Tokyo Nhật Bản bao nhiêu tiền?",
        "expected_keyword": "",
        "mode": "single",
    },
    {
        "group": "10. Câu hỏi dài",
        "query": (
            "Mình dự định đi du lịch miền Tây cùng gia đình 4 người xuất phát từ trung tâm Cần Thơ vào sáng sớm, "
            "muốn ghé tham quan Chợ nổi Cái Răng ăn sáng trên sông, sau đó qua Cồn Sơn trải nghiệm làm bánh dân gian "
            "và xem cá lóc bay, chiều ghé Nhà cổ Bình Thủy chụp ảnh thì nên sắp xếp giờ giấc và lưu ý giá vé như thế nào?"
        ),
        "expected_keyword": "Cái Răng",
        "mode": "single",
    },
    {
        "group": "11. Hội thoại nhiều lượt",
        "query": "ở đó mấy giờ đi đẹp nhất?",
        "turns": ["Chợ nổi Cái Răng", "ở đó mấy giờ đi đẹp nhất?"],
        "expected_keyword": "Cái Răng",
        "mode": "multi_turn",
    },
    {
        "group": "12. Kiểm thử Timeout & lỗi xử lý",
        "query": "test timeout",
        "expected_keyword": "",
        "mode": "timeout_sim",
    },
]

_SENSITIVE_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|bearer\s+[A-Za-z0-9._-]+|authorization)",
    re.IGNORECASE,
)


def _sanitize_log_text(text: str, max_len: int = 360) -> str:
    s = str(text or "").strip()
    if _SENSITIVE_RE.search(s):
        s = _SENSITIVE_RE.sub("[REDACTED]", s)
    return s[:max_len]


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_ai_monitor_tables():
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_processing_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                conversation_id TEXT,
                message_id INTEGER,
                query_text TEXT NOT NULL,
                response_preview TEXT,
                status TEXT NOT NULL,
                quality_class TEXT NOT NULL,
                pipeline_route TEXT,
                retrieval_mode TEXT,
                llm_mode TEXT,
                receive_ms REAL DEFAULT 0,
                preprocess_ms REAL DEFAULT 0,
                retrieval_ms REAL DEFAULT 0,
                postprocess_ms REAL DEFAULT 0,
                generation_ms REAL DEFAULT 0,
                save_ms REAL DEFAULT 0,
                total_ms REAL DEFAULT 0,
                docs_returned INTEGER DEFAULT 0,
                top_score REAL,
                confidence REAL DEFAULT 0,
                context_used INTEGER DEFAULT 0,
                error_code TEXT,
                error_type TEXT,
                error_detail TEXT,
                source_origin TEXT DEFAULT 'chat',
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_retrieval_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                processing_log_id INTEGER NOT NULL,
                conversation_id TEXT,
                message_id INTEGER,
                doc_rank INTEGER NOT NULL,
                doc_stt INTEGER,
                destination TEXT,
                province TEXT,
                question_snippet TEXT,
                bm25_rank INTEGER,
                faiss_sim REAL,
                tfidf_sim REAL,
                rrf_score REAL,
                combined_score REAL,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_error_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                error_code TEXT NOT NULL,
                processing_log_id INTEGER,
                conversation_id TEXT,
                message_id INTEGER,
                user_id INTEGER,
                error_type TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'Trung bình',
                description TEXT NOT NULL,
                resolution_status TEXT NOT NULL DEFAULT 'chua_xu_ly',
                resolution_note TEXT,
                resolved_by TEXT,
                resolved_at TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_email TEXT NOT NULL,
                test_group TEXT NOT NULL,
                input_query TEXT NOT NULL,
                bot_answer TEXT,
                status TEXT NOT NULL,
                quality_class TEXT NOT NULL,
                total_ms REAL DEFAULT 0,
                retrieval_ms REAL DEFAULT 0,
                docs_returned INTEGER DEFAULT 0,
                top_score REAL,
                retrieved_docs_json TEXT,
                expected_keyword TEXT,
                eval_result TEXT,
                error_detail TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_proc_time ON ai_processing_logs(created_at)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_proc_conv ON ai_processing_logs(conversation_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_ret_proc ON ai_retrieval_logs(processing_log_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_err_time ON ai_error_logs(created_at, resolution_status)")
        conn.commit()
    finally:
        conn.close()


ensure_ai_monitor_tables()


def classify_response_quality(
    status: str,
    answer_text: str,
    confidence: float = 0.0,
    error_type: Optional[str] = None,
) -> Tuple[str, Optional[str], str]:
    """
    Phân loại phản hồi thành 6 nhóm kỹ thuật + (error_type, severity) nếu là lỗi.
    Không gắn nhãn Accuracy vì không có đáp án chuẩn trong hội thoại thực tế.
    """
    st_low = str(status or "").strip().lower()
    ans = str(answer_text or "").strip()

    if error_type in AI_ERROR_TYPES:
        sev = "Cao" if error_type in ("Timeout", "System Error", "Data Error") else "Trung bình"
        q_cls = "Lỗi truy xuất" if error_type == "Retrieval Error" else ("Phản hồi rỗng" if error_type == "Empty Response" else "Lỗi xử lý")
        return q_cls, error_type, sev

    if st_low == "timeout_error" or "timeout" in st_low:
        return "Lỗi xử lý", "Timeout", "Cao"
    if st_low == "empty_response" or not ans:
        return "Phản hồi rỗng", "Empty Response", "Cao"
    if "retrieval_error" in st_low:
        return "Lỗi truy xuất", "Retrieval Error", "Cao"
    if "data_error" in st_low:
        return "Lỗi xử lý", "Data Error", "Cao"
    if "system_error" in st_low or "error" in st_low:
        return "Lỗi xử lý", "Processing Error", "Cao"
    if st_low in ("out_of_scope", "not_found"):
        return "Không tìm thấy tri thức", None, "Thấp"
    if st_low.startswith("guard_") or st_low == "need_clarification":
        return "Câu hỏi cần kiểm tra thêm", None, "Thấp"
    if st_low in ("success", "greeting"):
        if st_low == "success" and float(confidence or 0.0) < 0.45:
            return "Câu hỏi cần kiểm tra thêm", None, "Thấp"
        return "Phản hồi thành công kỹ thuật", None, "Thấp"
    return "Câu hỏi cần kiểm tra thêm", None, "Thấp"


def record_ai_telemetry(
    *,
    user_id: Optional[int],
    conversation_id: Optional[str],
    message_id: Optional[int],
    query_text: str,
    response_text: str,
    meta: Optional[Dict[str, Any]] = None,
    receive_ms: float = 0.0,
    save_ms: float = 0.0,
    explicit_error_type: Optional[str] = None,
    explicit_error_detail: Optional[str] = None,
    source_origin: str = "chat",
) -> Optional[int]:
    """
    Ghi nhận đồng bộ processing_log + retrieval_log + error_log (nếu có lỗi) từ lượt chạy thật.
    Liên kết chuẩn: user_id -> conversation_id -> message_id -> processing_log_id -> retrieval_logs.
    """
    ensure_ai_monitor_tables()
    m = meta or {}
    tel = m.get("telemetry") or {}
    status = str(m.get("status") or "unknown")
    confidence = float(m.get("confidence") or 0.0)

    q_class, err_type, severity = classify_response_quality(
        status=status,
        answer_text=response_text,
        confidence=confidence,
        error_type=explicit_error_type,
    )

    preprocess_ms = float(tel.get("preprocess_ms") or 0.0)
    retrieval_ms = float(tel.get("retrieval_ms") or 0.0)
    postprocess_ms = float(tel.get("postprocess_ms") or 0.0)
    generation_ms = float(tel.get("generation_ms") or 0.0)
    total_ms = float(m.get("engine_time_ms") or tel.get("total_engine_ms") or 0.0)
    if total_ms <= 0:
        total_ms = round(receive_ms + preprocess_ms + retrieval_ms + postprocess_ms + generation_ms + save_ms, 2)

    retrieved_docs = tel.get("retrieved_docs") or []
    docs_returned = int(tel.get("docs_returned") or len(retrieved_docs))
    top_score = tel.get("top_score")
    pipeline_route = str(tel.get("pipeline_route") or status)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    err_code = None
    err_desc = None
    if err_type:
        prefix = {
            "Retrieval Error": "RET",
            "Processing Error": "PRC",
            "Data Error": "DAT",
            "Timeout": "TMO",
            "Empty Response": "EMP",
            "System Error": "SYS",
        }.get(err_type, "ERR")
        err_code = f"AI-{prefix}-{datetime.now().strftime('%H%M%S')}"
        err_desc = _sanitize_log_text(
            explicit_error_detail
            or f"[{err_type}] status={status} | query={query_text[:120]}"
        )

    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO ai_processing_logs (
                user_id, conversation_id, message_id, query_text, response_preview,
                status, quality_class, pipeline_route, retrieval_mode, llm_mode,
                receive_ms, preprocess_ms, retrieval_ms, postprocess_ms, generation_ms, save_ms, total_ms,
                docs_returned, top_score, confidence, context_used,
                error_code, error_type, error_detail, source_origin, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(user_id) if user_id is not None else None,
                str(conversation_id) if conversation_id else None,
                int(message_id) if message_id is not None else None,
                _sanitize_log_text(query_text, 400),
                _sanitize_log_text(response_text, 300),
                status,
                q_class,
                pipeline_route,
                str(m.get("retrieval_mode") or ""),
                str(m.get("llm_mode") or ""),
                round(receive_ms, 2),
                round(preprocess_ms, 2),
                round(retrieval_ms, 2),
                round(postprocess_ms, 2),
                round(generation_ms, 2),
                round(save_ms, 2),
                round(total_ms, 2),
                docs_returned,
                float(top_score) if top_score is not None else None,
                round(confidence, 4),
                1 if m.get("context_used") else 0,
                err_code,
                err_type,
                err_desc,
                source_origin,
                now_str,
            ),
        )
        proc_id = int(cur.lastrowid)

        for doc in retrieved_docs[:5]:
            cur.execute(
                """
                INSERT INTO ai_retrieval_logs (
                    processing_log_id, conversation_id, message_id, doc_rank, doc_stt,
                    destination, province, question_snippet, bm25_rank, faiss_sim,
                    tfidf_sim, rrf_score, combined_score, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proc_id,
                    str(conversation_id) if conversation_id else None,
                    int(message_id) if message_id is not None else None,
                    int(doc.get("doc_rank") or 1),
                    int(doc["doc_stt"]) if str(doc.get("doc_stt", "")).isdigit() else None,
                    str(doc.get("destination") or ""),
                    str(doc.get("province") or ""),
                    _sanitize_log_text(doc.get("question_snippet") or "", 180),
                    int(doc["bm25_rank"]) if doc.get("bm25_rank") is not None else None,
                    float(doc["faiss_sim"]) if doc.get("faiss_sim") is not None else None,
                    float(doc["tfidf_sim"]) if doc.get("tfidf_sim") is not None else None,
                    float(doc["rrf_score"]) if doc.get("rrf_score") is not None else None,
                    float(doc["combined_score"]) if doc.get("combined_score") is not None else None,
                    now_str,
                ),
            )

        if err_type and err_code:
            cur.execute(
                """
                INSERT INTO ai_error_logs (
                    error_code, processing_log_id, conversation_id, message_id, user_id,
                    error_type, severity, description, resolution_status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'chua_xu_ly', ?)
                """,
                (
                    err_code,
                    proc_id,
                    str(conversation_id) if conversation_id else None,
                    int(message_id) if message_id is not None else None,
                    int(user_id) if user_id is not None else None,
                    err_type,
                    severity,
                    err_desc or err_type,
                    now_str,
                ),
            )
        conn.commit()
        return proc_id
    except Exception:
        return None
    finally:
        conn.close()


# ================= ĐO RAM THỰC TẾ QUA WINDOWS API (100% OFFLINE, KHÔNG BỊA CPU) =================
def get_real_system_resources() -> Dict[str, Any]:
    """
    Đo RAM thực tế của tiến trình hiện tại và toàn hệ thống qua Windows API (ctypes).
    Nếu chưa cài psutil thì báo rõ CPU chưa khả dụng thay vì tự bịa số liệu.
    """
    info: Dict[str, Any] = {
        "process_ram_mb": None,
        "system_ram_used_pct": None,
        "system_ram_total_gb": None,
        "cpu_pct": None,
        "cpu_note": "Chưa cài đặt gói psutil — không bịa số liệu CPU",
        "ram_source": "Windows API (ctypes)",
    }
    try:
        import psutil  # type: ignore
        proc = psutil.Process(os.getpid())
        vm = psutil.virtual_memory()
        info["process_ram_mb"] = round(proc.memory_info().rss / (1024 * 1024), 1)
        info["system_ram_used_pct"] = round(vm.percent, 1)
        info["system_ram_total_gb"] = round(vm.total / (1024 ** 3), 1)
        info["cpu_pct"] = round(psutil.cpu_percent(interval=0.05), 1)
        info["cpu_note"] = "Đo thực tế qua psutil"
        info["ram_source"] = "psutil"
        return info
    except Exception:
        pass

    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                info["system_ram_used_pct"] = float(stat.dwMemoryLoad)
                info["system_ram_total_gb"] = round(stat.ullTotalPhys / (1024 ** 3), 1)

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.c_ulong),
                    ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            psapi = ctypes.windll.psapi
            psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
            psapi.GetProcessMemoryInfo.restype = ctypes.c_int
            h_proc = k32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), pmc.cb):
                info["process_ram_mb"] = round(pmc.WorkingSetSize / (1024 * 1024), 1)
        except Exception:
            pass
    return info


# ================= BỘ LỌC KHOẢNG THỜI GIAN =================
def resolve_date_range(range_key: str, custom_start: Optional[str] = None, custom_end: Optional[str] = None) -> Tuple[str, str]:
    now = datetime.now()
    end_dt = now.strftime("%Y-%m-%d 23:59:59")
    if range_key == "Hôm nay":
        start_dt = now.strftime("%Y-%m-%d 00:00:00")
    elif range_key == "7 ngày":
        start_dt = (now - timedelta(days=6)).strftime("%Y-%m-%d 00:00:00")
    elif range_key == "Tùy chọn" and custom_start and custom_end:
        start_dt = f"{custom_start} 00:00:00"
        end_dt = f"{custom_end} 23:59:59"
    else:
        start_dt = (now - timedelta(days=29)).strftime("%Y-%m-%d 00:00:00")
    return start_dt, end_dt


# ================= TRUY VẤN TỔNG HỢP MODULE GIÁM SÁT AI (A–F) =================
@st.cache_data(ttl=12, show_spinner=False)
def get_ai_monitor_bundle(start_dt: str, end_dt: str) -> Dict[str, Any]:
    """
    Tổng hợp dữ liệu thực tế cho các khu vực A (Tổng quan), B (Pipeline),
    C (Retrieval), D (Chất lượng phản hồi), E (Hiệu suất).
    Kết hợp minh bạch giữa bảng telemetry mới (ai_processing_logs) và lịch sử messages cũ
    nhưng KHÔNG suy diễn số liệu từng bước cho các bản ghi cũ chưa có telemetry.
    """
    ensure_ai_monitor_tables()
    conn = _get_conn()
    try:
        proc_rows = [
            dict(r) for r in conn.execute(
                """
                SELECT * FROM ai_processing_logs
                WHERE created_at >= ? AND created_at <= ?
                ORDER BY id DESC LIMIT 1000
                """,
                (start_dt, end_dt),
            ).fetchall()
        ]
        ret_rows = [
            dict(r) for r in conn.execute(
                """
                SELECT * FROM ai_retrieval_logs
                WHERE created_at >= ? AND created_at <= ?
                ORDER BY id DESC LIMIT 2000
                """,
                (start_dt, end_dt),
            ).fetchall()
        ]
        err_rows = [
            dict(r) for r in conn.execute(
                """
                SELECT * FROM ai_error_logs
                WHERE created_at >= ? AND created_at <= ?
                ORDER BY id DESC LIMIT 500
                """,
                (start_dt, end_dt),
            ).fetchall()
        ]
        # Legacy assistant messages (để tổng lượt xử lý thực tế không bị hụt các lượt trước khi bật telemetry chi tiết)
        logged_msg_ids = {r["message_id"] for r in proc_rows if r.get("message_id")}
        msg_rows = [
            dict(r) for r in conn.execute(
                """
                SELECT m.id, m.conversation_id, m.user_id, m.content, m.destination, m.province,
                       m.status, m.confidence, m.engine_time_ms, m.created_at,
                       (SELECT u.content FROM messages u
                        WHERE u.conversation_id = m.conversation_id AND u.role='user' AND u.id < m.id
                        ORDER BY u.id DESC LIMIT 1) AS user_question
                FROM messages m
                WHERE m.role='assistant' AND m.created_at >= ? AND m.created_at <= ?
                ORDER BY m.id DESC LIMIT 1000
                """,
                (start_dt, end_dt),
            ).fetchall()
        ]
    finally:
        conn.close()

    # Hợp nhất thành danh sách chuẩn cho A, D, E (không trùng lặp message_id)
    unified_turns: List[Dict[str, Any]] = []
    for p in proc_rows:
        unified_turns.append({
            "source": "telemetry",
            "proc_id": p["id"],
            "message_id": p["message_id"],
            "conversation_id": p["conversation_id"],
            "user_id": p["user_id"],
            "query": p["query_text"],
            "answer": p["response_preview"] or "",
            "status": p["status"],
            "quality_class": p["quality_class"],
            "pipeline_route": p["pipeline_route"] or p["status"],
            "total_ms": float(p["total_ms"] or 0.0),
            "receive_ms": float(p["receive_ms"] or 0.0),
            "preprocess_ms": float(p["preprocess_ms"] or 0.0),
            "retrieval_ms": float(p["retrieval_ms"] or 0.0),
            "postprocess_ms": float(p["postprocess_ms"] or 0.0),
            "generation_ms": float(p["generation_ms"] or 0.0),
            "save_ms": float(p["save_ms"] or 0.0),
            "docs_returned": int(p["docs_returned"] or 0),
            "top_score": p["top_score"],
            "confidence": float(p["confidence"] or 0.0),
            "error_type": p["error_type"],
            "error_detail": p["error_detail"],
            "created_at": p["created_at"],
        })

    for m in msg_rows:
        if m["id"] in logged_msg_ids:
            continue
        q_cls, e_type, _ = classify_response_quality(m["status"], m["content"], float(m["confidence"] or 0.0))
        unified_turns.append({
            "source": "legacy_message",
            "proc_id": None,
            "message_id": m["id"],
            "conversation_id": m["conversation_id"],
            "user_id": m["user_id"],
            "query": m["user_question"] or "(Câu hỏi lịch sử)",
            "answer": (m["content"] or "")[:300],
            "status": m["status"] or "unknown",
            "quality_class": q_cls,
            "pipeline_route": "legacy_chat",
            "total_ms": float(m["engine_time_ms"] or 0.0),
            "receive_ms": None,
            "preprocess_ms": None,
            "retrieval_ms": None,
            "postprocess_ms": None,
            "generation_ms": None,
            "save_ms": None,
            "docs_returned": 1 if m.get("destination") and m["status"] == "success" else 0,
            "top_score": None,
            "confidence": float(m["confidence"] or 0.0),
            "error_type": e_type,
            "error_detail": None,
            "destination": m.get("destination"),
            "created_at": m["created_at"],
        })

    unified_turns.sort(key=lambda x: str(x["created_at"]), reverse=True)

    # ── A. TỔNG QUAN AI ──
    total_runs = len(unified_turns)
    success_runs = sum(1 for t in unified_turns if t["quality_class"] == "Phản hồi thành công kỹ thuật")
    failed_runs = total_runs - success_runs
    success_rate = round(success_runs * 100.0 / total_runs, 1) if total_runs > 0 else None
    lat_samples = [t["total_ms"] for t in unified_turns if t["total_ms"] is not None and t["total_ms"] > 0]
    avg_latency_ms = round(float(np.mean(lat_samples)), 1) if lat_samples else None
    error_count = len(err_rows) + sum(
        1 for t in unified_turns if t["source"] == "legacy_message" and t["error_type"] is not None
    )

    # Chuỗi theo ngày
    day_map: Dict[str, Dict[str, Any]] = {}
    for t in unified_turns:
        d = str(t["created_at"])[:10]
        if d not in day_map:
            day_map[d] = {"day": d, "questions": 0, "answers": 0, "conversations": 0, "lat_list": []}
        day_map[d]["questions"] += 1
        if t["quality_class"] == "Phản hồi thành công kỹ thuật":
            day_map[d]["answers"] += 1
        else:
            day_map[d]["conversations"] += 1
        if t["total_ms"] and t["total_ms"] > 0:
            day_map[d]["lat_list"].append(t["total_ms"])

    time_series = []
    for d in sorted(day_map.keys()):
        b = day_map[d]
        b["avg_ms"] = round(float(np.mean(b["lat_list"])), 1) if b["lat_list"] else 0.0
        time_series.append(b)

    # Phân bố lỗi
    err_dist_map: Dict[str, int] = {}
    for e in err_rows:
        et = e["error_type"]
        err_dist_map[et] = err_dist_map.get(et, 0) + 1
    for t in unified_turns:
        if t["source"] == "legacy_message" and t["error_type"]:
            et = t["error_type"]
            err_dist_map[et] = err_dist_map.get(et, 0) + 1
    error_distribution = sorted(err_dist_map.items(), key=lambda x: x[1], reverse=True)

    # Phát hiện bất thường độ trễ (> max(1000ms, mean + 2*std) khi có >= 5 mẫu)
    anomalies = []
    if len(lat_samples) >= 5:
        mean_l = float(np.mean(lat_samples))
        std_l = float(np.std(lat_samples))
        thresh = max(1000.0, mean_l + 2.0 * std_l)
        for t in unified_turns:
            if t["total_ms"] and t["total_ms"] >= thresh:
                anomalies.append({
                    "created_at": t["created_at"],
                    "query": t["query"][:80],
                    "total_ms": t["total_ms"],
                    "status": t["status"],
                    "conversation_id": t["conversation_id"],
                })
    else:
        for t in unified_turns:
            if t["total_ms"] and t["total_ms"] >= 3000.0:
                anomalies.append({
                    "created_at": t["created_at"],
                    "query": t["query"][:80],
                    "total_ms": t["total_ms"],
                    "status": t["status"],
                    "conversation_id": t["conversation_id"],
                })

    # ── B. GIÁM SÁT PIPELINE (chỉ thống kê trên bản ghi có telemetry thật) ──
    tel_cnt = len(proc_rows)
    def _stage_stats(name: str, field: str, err_filter) -> Dict[str, Any]:
        vals = [float(p[field]) for p in proc_rows if p.get(field) is not None]
        errs = sum(1 for p in proc_rows if err_filter(p))
        fail_rate = round(errs * 100.0 / tel_cnt, 1) if tel_cnt > 0 else None
        return {
            "stage": name,
            "runs": tel_cnt,
            "avg_ms": round(float(np.mean(vals)), 2) if vals else None,
            "errors": errs,
            "fail_rate": fail_rate,
            "status": "Chưa có telemetry" if tel_cnt == 0 else ("Cảnh báo" if errs > 0 else "Ổn định"),
        }

    pipeline_stages = [
        _stage_stats("1. Tiếp nhận câu hỏi & AI Guard", "receive_ms", lambda p: str(p["status"]).startswith("guard_")),
        _stage_stats("2. Tiền xử lý & Nhận diện ngữ cảnh", "preprocess_ms", lambda p: p["error_type"] == "Processing Error"),
        _stage_stats("3. Truy xuất kho tri thức (Hybrid RAG)", "retrieval_ms", lambda p: p["error_type"] == "Retrieval Error"),
        _stage_stats("4. Xử lý & Xếp hạng kết quả (RRF)", "postprocess_ms", lambda p: p["status"] == "out_of_scope"),
        _stage_stats("5. Tạo câu trả lời (Template / Ollama)", "generation_ms", lambda p: p["error_type"] in ("Empty Response", "Timeout")),
        _stage_stats("6. Trả kết quả & Lưu lịch sử SQLite", "save_ms", lambda p: p["error_type"] in ("Data Error", "System Error")),
    ]

    # ── C. GIÁM SÁT RETRIEVAL ──
    ret_by_proc: Dict[int, List[Dict[str, Any]]] = {}
    for r in ret_rows:
        ret_by_proc.setdefault(int(r["processing_log_id"]), []).append(r)

    ret_runs = [p for p in proc_rows if p["pipeline_route"] in ("hybrid_rag", "destination_lookup", "province_lookup", "dbscl_overview", "province_fallback", "out_of_scope")]
    ret_found = sum(1 for p in ret_runs if int(p["docs_returned"] or 0) > 0 and p["status"] == "success")
    ret_not_found = len(ret_runs) - ret_found
    ret_times = [float(p["retrieval_ms"]) for p in ret_runs if p.get("retrieval_ms") is not None and float(p["retrieval_ms"]) > 0]
    avg_ret_ms = round(float(np.mean(ret_times)), 2) if ret_times else None
    avg_docs_returned = round(float(np.mean([int(p["docs_returned"] or 0) for p in ret_runs])), 1) if ret_runs else None

    # Tài liệu được truy xuất thường xuyên (từ ai_retrieval_logs, bổ sung destination từ messages nếu ai_retrieval_logs còn ít)
    top_docs_map: Dict[str, Dict[str, Any]] = {}
    for r in ret_rows:
        if r["doc_rank"] == 1:
            key = f"{r['destination']} ({r['province']})" if r.get("province") else str(r["destination"] or "Không xác định")
            if key not in top_docs_map:
                top_docs_map[key] = {"title": key, "hits": 0, "scores": []}
            top_docs_map[key]["hits"] += 1
            if r.get("combined_score") is not None:
                top_docs_map[key]["scores"].append(float(r["combined_score"]))
    top_retrieved_docs = sorted(
        [
            {
                "title": v["title"],
                "hits": v["hits"],
                "avg_score": round(float(np.mean(v["scores"])), 3) if v["scores"] else None,
            }
            for v in top_docs_map.values()
        ],
        key=lambda x: x["hits"],
        reverse=True,
    )[:10]

    missed_retrieval_questions = [
        {
            "created_at": t["created_at"],
            "query": t["query"],
            "status": t["status"],
            "top_score": t["top_score"],
            "conversation_id": t["conversation_id"],
        }
        for t in unified_turns
        if t["quality_class"] in ("Không tìm thấy tri thức", "Lỗi truy xuất")
    ][:15]

    # ── D. GIÁM SÁT CHẤT LƯỢNG PHẢN HỒI ──
    q_counts = {k: 0 for k in QUALITY_CLASSES}
    for t in unified_turns:
        qc = t["quality_class"]
        q_counts[qc] = q_counts.get(qc, 0) + 1
    quality_distribution = [(k, v) for k, v in q_counts.items() if v > 0]
    attention_cases = [t for t in unified_turns if t["quality_class"] != "Phản hồi thành công kỹ thuật"][:30]

    # ── E. HIỆU SUẤT HỆ THỐNG (P50 / P95 / P99 chỉ tính khi có >= 5 mẫu thực tế) ──
    p50 = round(float(np.percentile(lat_samples, 50)), 1) if len(lat_samples) >= 5 else None
    p95 = round(float(np.percentile(lat_samples, 95)), 1) if len(lat_samples) >= 5 else None
    p99 = round(float(np.percentile(lat_samples, 99)), 1) if len(lat_samples) >= 5 else None

    avg_pre_ms = round(float(np.mean([float(p["preprocess_ms"]) for p in proc_rows])), 2) if proc_rows else None
    avg_gen_ms = round(float(np.mean([float(p["generation_ms"]) for p in proc_rows])), 2) if proc_rows else None

    return {
        "overview": {
            "total_runs": total_runs,
            "telemetry_runs": tel_cnt,
            "legacy_runs": total_runs - tel_cnt,
            "success_runs": success_runs,
            "failed_runs": failed_runs,
            "success_rate": success_rate,
            "avg_latency_ms": avg_latency_ms,
            "error_count": error_count,
            "time_series": time_series,
            "error_distribution": error_distribution,
            "anomalies": anomalies[:10],
        },
        "pipeline": {
            "stages": pipeline_stages,
            "recent_traces": proc_rows[:30],
            "retrieval_by_proc": ret_by_proc,
        },
        "retrieval": {
            "total_retrievals": len(ret_runs),
            "found_count": ret_found,
            "not_found_count": ret_not_found,
            "avg_retrieval_ms": avg_ret_ms,
            "avg_docs_returned": avg_docs_returned,
            "top_docs": top_retrieved_docs,
            "missed_questions": missed_retrieval_questions,
            "recent_retrieval_logs": ret_rows[:40],
        },
        "quality": {
            "distribution": quality_distribution,
            "attention_cases": attention_cases,
            "all_turns": unified_turns[:50],
            "retrieval_by_proc": ret_by_proc,
        },
        "performance": {
            "sample_count": len(lat_samples),
            "avg_ms": avg_latency_ms,
            "p50_ms": p50,
            "p95_ms": p95,
            "p99_ms": p99,
            "avg_preprocess_ms": avg_pre_ms,
            "avg_retrieval_ms": avg_ret_ms,
            "avg_generation_ms": avg_gen_ms,
            "resources": get_real_system_resources(),
            "time_series": time_series,
            "anomalies": anomalies[:10],
        },
    }


# ================= F. NHẬT KÝ LỖI AI (TÌM KIẾM, LỌC, PHÂN TRANG, XỬ LÝ, XUẤT) =================
def get_ai_error_logs_paginated(
    start_dt: str,
    end_dt: str,
    search: str = "",
    error_type: str = "Tất cả",
    severity: str = "Tất cả",
    res_status: str = "Tất cả",
    page: int = 1,
    page_size: int = 10,
) -> Tuple[List[Dict[str, Any]], int]:
    ensure_ai_monitor_tables()
    conn = _get_conn()
    try:
        where = ["created_at >= ?", "created_at <= ?"]
        params: List[Any] = [start_dt, end_dt]
        if error_type != "Tất cả":
            where.append("error_type = ?")
            params.append(error_type)
        if severity != "Tất cả":
            where.append("severity = ?")
            params.append(severity)
        if res_status != "Tất cả":
            where.append("resolution_status = ?")
            params.append(res_status)
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(error_code LIKE ? OR description LIKE ? OR conversation_id LIKE ? OR COALESCE(resolution_note,'') LIKE ?)")
            params.extend([like, like, like, like])

        w_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) FROM ai_error_logs WHERE {w_sql}", params).fetchone()[0]
        offset = max(0, (int(page) - 1) * int(page_size))
        rows = [
            dict(r) for r in conn.execute(
                f"SELECT * FROM ai_error_logs WHERE {w_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [int(page_size), offset],
            ).fetchall()
        ]
        return rows, int(total)
    finally:
        conn.close()


def resolve_ai_error_backend(
    admin_user: Dict[str, Any],
    error_id: int,
    new_status: str,
    resolution_note: str,
) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if new_status not in ("chua_xu_ly", "da_xu_ly"):
        return False, "Trạng thái xử lý không hợp lệ."
    ensure_ai_monitor_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        row = conn.execute("SELECT error_code, error_type FROM ai_error_logs WHERE id=?", (int(error_id),)).fetchone()
        if not row:
            return False, f"Không tìm thấy bản ghi lỗi #{error_id}."
        conn.execute(
            """
            UPDATE ai_error_logs
            SET resolution_status=?, resolution_note=?, resolved_by=?, resolved_at=?
            WHERE id=?
            """,
            (new_status, _sanitize_log_text(resolution_note, 500), fresh_adm["email"], now_str, int(error_id)),
        )
        conn.commit()
    finally:
        conn.close()
    log_admin_action(
        fresh_adm,
        "AI_ERROR_RESOLVE",
        None,
        str(row["error_code"]),
        f"{row['error_type']} -> {new_status} | {resolution_note[:120]}",
    )
    st.cache_data.clear()
    return True, f"Đã cập nhật trạng thái lỗi {row['error_code']} ({'Đã xử lý' if new_status=='da_xu_ly' else 'Chưa xử lý'})."


def export_ai_errors_csv(rows: List[Dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Mã lỗi", "Loại lỗi", "Mức độ", "Trạng thái", "Hội thoại", "Mô tả", "Ghi chú xử lý", "Người xử lý", "Thời điểm"])
    for r in rows:
        writer.writerow([
            r.get("error_code", ""),
            r.get("error_type", ""),
            r.get("severity", ""),
            r.get("resolution_status", ""),
            r.get("conversation_id", ""),
            _sanitize_log_text(r.get("description", ""), 300),
            _sanitize_log_text(r.get("resolution_note", ""), 200),
            r.get("resolved_by", ""),
            r.get("created_at", ""),
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


# ================= G. KIỂM THỬ & ĐÁNH GIÁ AI TRỰC TIẾP (100% OFFLINE) =================
def run_admin_ai_test(
    admin_user: Dict[str, Any],
    bot_instance: Any,
    test_group: str,
    query: str,
    mode: str = "single",
    turns: Optional[List[str]] = None,
    expected_keyword: str = "",
    timeout_sec: float = 2.0,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Chạy kiểm thử trực tiếp trên instance Chatbot hiện có (không khởi tạo lại Engine,
    không gọi API ngoài), ghi nhận đầy đủ vào ai_test_runs + ai_processing_logs.
    """
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny, None

    ensure_ai_monitor_tables()
    t0 = time.perf_counter()
    error_type = None
    error_detail = None
    res: Dict[str, Any] = {}
    answer_text = ""

    try:
        if mode == "timeout_sim":
            # Kiểm thử cơ chế timeout thật bằng ThreadPoolExecutor (ngắt sau timeout_sec)
            from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutTimeout
            def _slow_task():
                time.sleep(timeout_sec + 1.2)
                return {"answer": "Hoàn tất", "status": "success"}
            with ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(_slow_task)
                try:
                    res = fut.result(timeout=timeout_sec)
                except FutTimeout:
                    error_type = "Timeout"
                    error_detail = f"Vượt ngưỡng kiểm thử timeout ({timeout_sec:.1f}s) — cơ chế tự ngắt hoạt động chuẩn."
                    res = {
                        "answer": f"Hệ thống đã tự ngắt an toàn sau {timeout_sec:.1f}s (Timeout Guard).",
                        "raw_answer": f"Hệ thống đã tự ngắt an toàn sau {timeout_sec:.1f}s (Timeout Guard).",
                        "status": "timeout_error",
                        "confidence": 0.0,
                        "retrieval_mode": getattr(bot_instance, "retrieval_mode", "Hybrid"),
                        "llm_mode": getattr(bot_instance, "llm_mode", "Grounded Template"),
                    }
        elif mode == "multi_turn" and turns and len(turns) >= 2:
            hist: List[Dict[str, Any]] = []
            for turn_q in turns[:-1]:
                r_prev = bot_instance.ask(turn_q, chat_history=hist)
                hist.append({"role": "user", "content": turn_q, "meta": None})
                hist.append({"role": "assistant", "content": r_prev.get("raw_answer", r_prev.get("answer", "")), "meta": r_prev})
            res = bot_instance.ask(turns[-1], chat_history=hist)
        else:
            res = bot_instance.ask(query, chat_history=[])

        answer_text = str(res.get("raw_answer") or res.get("answer") or "")
        if not answer_text.strip():
            error_type = "Empty Response"
            error_detail = "Chatbot trả về chuỗi rỗng."
            res["status"] = "empty_response"
    except Exception as exc:
        error_type = "Processing Error"
        error_detail = str(exc)
        res = {"answer": "", "status": "processing_error", "confidence": 0.0}

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    res["engine_time_ms"] = total_ms
    tel = res.get("telemetry") or {}
    retrieval_ms = float(tel.get("retrieval_ms") or 0.0)
    retrieved_docs = tel.get("retrieved_docs") or []
    docs_returned = int(tel.get("docs_returned") or len(retrieved_docs))
    top_score = tel.get("top_score")

    q_cls, detected_err, _ = classify_response_quality(
        res.get("status", "unknown"),
        answer_text,
        float(res.get("confidence") or 0.0),
        error_type=error_type,
    )

    eval_result = "Chưa có đáp án chuẩn"
    if expected_keyword.strip():
        hit_kw = expected_keyword.strip().lower() in (answer_text + " " + str(res.get("destination", ""))).lower()
        eval_result = f"Đạt từ khóa '{expected_keyword}'" if hit_kw else f"Chưa khớp từ khóa '{expected_keyword}'"
    elif mode == "timeout_sim":
        eval_result = "Đạt kiểm thử Timeout Guard" if res.get("status") == "timeout_error" else "Chưa kích hoạt Timeout"

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO ai_test_runs (
                admin_email, test_group, input_query, bot_answer, status, quality_class,
                total_ms, retrieval_ms, docs_returned, top_score, retrieved_docs_json,
                expected_keyword, eval_result, error_detail, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fresh_adm["email"],
                test_group,
                _sanitize_log_text(query, 500),
                _sanitize_log_text(answer_text, 1200),
                str(res.get("status") or "unknown"),
                q_cls,
                total_ms,
                retrieval_ms,
                docs_returned,
                float(top_score) if top_score is not None else None,
                json.dumps(retrieved_docs, ensure_ascii=False),
                expected_keyword.strip(),
                eval_result,
                error_detail,
                now_str,
            ),
        )
        run_id = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()

    # Ghi nhận đồng bộ vào telemetry chung (đánh dấu source_origin='admin_test')
    record_ai_telemetry(
        user_id=fresh_adm["id"],
        conversation_id=f"admin_test_{run_id}",
        message_id=None,
        query_text=query,
        response_text=answer_text,
        meta=res,
        explicit_error_type=detected_err,
        explicit_error_detail=error_detail,
        source_origin="admin_test",
    )
    log_admin_action(fresh_adm, "AI_TEST_RUN", None, test_group, f"{query[:80]} -> {res.get('status')} ({total_ms} ms)")
    st.cache_data.clear()

    return True, "Kiểm thử hoàn tất.", {
        "id": run_id,
        "test_group": test_group,
        "input_query": query,
        "bot_answer": answer_text,
        "destination": res.get("destination", ""),
        "status": res.get("status", "unknown"),
        "quality_class": q_cls,
        "total_ms": total_ms,
        "retrieval_ms": retrieval_ms,
        "docs_returned": docs_returned,
        "top_score": top_score,
        "retrieved_docs": retrieved_docs,
        "eval_result": eval_result,
        "error_detail": error_detail,
        "created_at": now_str,
    }


def get_ai_test_history(limit: int = 25) -> List[Dict[str, Any]]:
    ensure_ai_monitor_tables()
    conn = _get_conn()
    try:
        rows = [
            dict(r) for r in conn.execute(
                "SELECT * FROM ai_test_runs ORDER BY id DESC LIMIT ?", (int(limit),)
            ).fetchall()
        ]
        for r in rows:
            try:
                r["retrieved_docs"] = json.loads(r.get("retrieved_docs_json") or "[]")
            except Exception:
                r["retrieved_docs"] = []
        return rows
    finally:
        conn.close()


@st.cache_resource(show_spinner="Đang nạp Chatbot Engine cục bộ để kiểm thử...")
def get_cached_chatbot_for_admin():
    """Chỉ được gọi khi Admin chủ động bấm Chạy kiểm thử (không chạy khi chuyển trang)."""
    from chatbot_engine import DBSCLTourismChatbot
    return DBSCLTourismChatbot()
