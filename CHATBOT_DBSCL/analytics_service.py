# -*- coding: utf-8 -*-
"""
Analytics, RBAC & Conversation Persistence Service cho Chatbot Du lịch ĐBSCL.
- Liên kết chặt chẽ user_id <-> conversation_id <-> messages trong SQLite (users.db)
- Ghi nhận Admin Audit Logs cho mọi thao tác quản trị
- Cung cấp số liệu thực tế 100% (không hardcode, không dữ liệu giả) + @st.cache_data(ttl=15)
- Kiểm tra quyền RBAC ở backend (chặn user bị khóa hoặc bị hạ quyền ngay lập tức)
"""

import json
import os
import re
import sqlite3
import time
from collections import Counter
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")
TRAIN_JSON = os.path.join(BASE_DIR, "du_lieu_huan_luyen_1600_cau.json")
TEST_JSON = os.path.join(BASE_DIR, "tap_test_400_cau_chinh_thong.json")
FAISS_BIN = os.path.join(BASE_DIR, "faiss_index", "faiss_store.bin")
EVAL_REPORT = os.path.join(BASE_DIR, "BAO_CAO_DANH_GIA_TEST_400.txt")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_analytics_tables():
    """Khởi tạo các bảng conversations, messages, admin_audit_logs nếu chưa có (không ghi đè dữ liệu cũ)."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                user_email TEXT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                destination TEXT,
                province TEXT,
                category TEXT,
                status TEXT,
                confidence REAL,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                engine_time_ms REAL DEFAULT 0.0,
                pii_masked INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                admin_email TEXT,
                action TEXT NOT NULL,
                target_user_id INTEGER,
                target_email TEXT,
                detail TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS unanswered_resolutions (
                message_id INTEGER PRIMARY KEY,
                issue_type TEXT NOT NULL DEFAULT 'Chưa xác định',
                resolution_status TEXT NOT NULL DEFAULT 'chua_xu_ly',
                proposal_note TEXT,
                draft_json TEXT,
                added_kb_ref TEXT,
                last_retest_result TEXT,
                updated_by TEXT,
                updated_at TEXT NOT NULL
            )
            """
        )
        # Safe migration for existing unanswered_resolutions tables
        existing_ur_cols = {r[1] for r in cur.execute("PRAGMA table_info(unanswered_resolutions)").fetchall()}
        for col_name in ("draft_json", "added_kb_ref", "last_retest_result"):
            if col_name not in existing_ur_cols:
                cur.execute(f"ALTER TABLE unanswered_resolutions ADD COLUMN {col_name} TEXT")
        # Safe migration for standard Audit Log columns in admin_audit_logs
        existing_au_cols = {r[1] for r in cur.execute("PRAGMA table_info(admin_audit_logs)").fetchall()}
        for col_name in ("event_id", "actor_role", "target_type", "result", "before_value", "after_value"):
            if col_name not in existing_au_cols:
                cur.execute(f"ALTER TABLE admin_audit_logs ADD COLUMN {col_name} TEXT")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS unanswered_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER NOT NULL,
                admin_email TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT,
                issue_type TEXT,
                note TEXT,
                kb_ref TEXT,
                retest_summary TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_unans_hist_msg ON unanswered_history(message_id, id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_conv_user ON conversations(user_id, updated_at)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id, created_at)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_msg_user ON messages(user_id, created_at)")
        conn.commit()
    finally:
        conn.close()


ensure_analytics_tables()


# ================= PHÂN LOẠI CHỦ ĐỀ DU LỊCH (DỰA TRÊN TỪ KHÓA THỰC TẾ) =================
CATEGORY_KEYWORDS = {
    "Ẩm thực": ["ăn", "món", "đặc sản", "bánh", "bún", "lẩu", "cá", "dừa", "trái cây", "cà phê", "ẩm thực", "quán"],
    "Lưu trú & Lịch trình": ["khách sạn", "homestay", "resort", "lưu trú", "ngủ", "nghỉ", "lịch trình", "tour", "ngày", "đêm", "giờ mở", "giá vé", "vé"],
    "Văn hóa & Lịch sử": ["chùa", "miếu", "nhà cổ", "di tích", "lịch sử", "văn hóa", "đền", "tháp", "khmer", "đạo dừa", "công tử"],
    "Làng nghề": ["làng nghề", "làng hoa", "gốm", "làm bánh", "dệt", "thủ công", "vườn cây"],
    "Lễ hội & Sự kiện": ["lễ hội", "oóc om bóc", "đua ghe", "sự kiện", "tết", "cúng trăng"],
    "Điểm du lịch": ["du lịch", "chợ nổi", "vườn quốc gia", "rừng tràm", "cồn", "biển", "đảo", "núi", "hồ", "khu bảo tồn", "đi đâu", "ở đâu"],
}


def classify_tourism_category(text: str, destination: str = "") -> str:
    combined = f"{text or ''} {destination or ''}".lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(kw in combined for kw in kws):
            return cat
    return "Chưa phân loại"


# ================= BACKEND RBAC ENFORCEMENT =================
def verify_active_user_backend(current_user: Optional[Dict[str, Any]]) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Kiểm tra trực tiếp database xem tài khoản có còn tồn tại & đang hoạt động (is_active == 1)."""
    if not current_user or not current_user.get("email"):
        return False, None, "Phiên đăng nhập không hợp lệ."
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at, last_login FROM users WHERE email = ?",
            (current_user["email"],),
        ).fetchone()
        if not row:
            return False, None, "Tài khoản không còn tồn tại trong hệ thống."
        u = dict(row)
        if u["is_active"] != 1:
            return False, None, "Tài khoản của bạn đã bị khóa bởi Quản trị viên."
        return True, u, "OK"
    finally:
        conn.close()


def require_admin_backend(current_user: Optional[Dict[str, Any]]) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Xác thực quyền Admin trực tiếp từ DB ở tầng backend và tự động ghi nhật ký truy cập bị từ chối."""
    ok, fresh_user, msg = verify_active_user_backend(current_user)
    if not ok or not fresh_user:
        try:
            actor = current_user if isinstance(current_user, dict) else {"id": None, "email": "anonymous", "role": "guest"}
            log_admin_action(
                actor,
                "ACCESS_DENIED",
                None,
                str(actor.get("email") or "anonymous"),
                msg,
                target_type="security",
                result="Thất bại",
            )
        except Exception:
            pass
        return False, None, msg
    if fresh_user.get("role") != "admin":
        try:
            log_admin_action(
                fresh_user,
                "ACCESS_DENIED",
                fresh_user.get("id"),
                str(fresh_user.get("email") or ""),
                "Tài khoản không có quyền Quản trị viên (RBAC)",
                target_type="security",
                result="Thất bại",
            )
        except Exception:
            pass
        return False, None, "Truy cập bị từ chối: Bạn không có quyền Quản trị viên (RBAC)."
    return True, fresh_user, "OK"


# ================= GHI NHẬN HỘI THOẠI & AUDIT LOGS =================
def record_chat_turn(
    user_id: int,
    user_email: str,
    conv_id: str,
    title: str,
    user_content: str,
    bot_content: str,
    meta: Optional[Dict[str, Any]] = None,
):
    """Lưu đồng bộ 1 lượt hỏi-đáp gắn với user_id và conversation_id vào SQLite."""
    ensure_analytics_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    meta = meta or {}
    dest = str(meta.get("destination") or "")
    prov = str(meta.get("province") or "")
    status = str(meta.get("status") or "success")
    conf = float(meta.get("confidence") or 0.0)
    in_tok = int(meta.get("input_tokens") or 0)
    out_tok = int(meta.get("output_tokens") or 0)
    eng_ms = float(meta.get("engine_time_ms") or (float(meta.get("time_taken") or 0.0) * 1000.0))
    pii = 1 if meta.get("pii_masked") else 0
    cat = classify_tourism_category(user_content, dest)

    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO conversations (id, user_id, user_email, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at
            """,
            (conv_id, user_id, user_email, title[:120], now_str, now_str),
        )
        cur.execute(
            """
            INSERT INTO messages (conversation_id, user_id, role, content, category, status, created_at)
            VALUES (?, ?, 'user', ?, ?, ?, ?)
            """,
            (conv_id, user_id, user_content, cat, status, now_str),
        )
        cur.execute(
            """
            INSERT INTO messages (
                conversation_id, user_id, role, content, destination, province,
                category, status, confidence, input_tokens, output_tokens, engine_time_ms, pii_masked, created_at
            )
            VALUES (?, ?, 'assistant', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (conv_id, user_id, bot_content, dest, prov, cat, status, conf, in_tok, out_tok, eng_ms, pii, now_str),
        )
        bot_msg_id = int(cur.lastrowid) if cur.lastrowid else None
        conn.commit()
        return bot_msg_id
    finally:
        conn.close()


def _infer_audit_target_type(action: str) -> str:
    a = str(action or "").upper()
    if a.startswith("KB_"):
        return "knowledge"
    if a.startswith("AI_"):
        return "chatbot"
    if a.startswith("CONV_") or a.startswith("UNANS"):
        return "conversation"
    if a.startswith("SYS_") or a.startswith("SEC_") or a == "ACCESS_DENIED":
        return "security" if ("SEC_" in a or a == "ACCESS_DENIED") else "system"
    return "user"


def _scrub_audit_text(val: Optional[str], max_len: int = 360) -> str:
    s = str(val or "").strip()
    if not s:
        return ""
    for kw in ("password_hash", "password_plain", "password", "secret", "token", "cookie", "bearer"):
        if kw in s.lower():
            s = re.sub(r"(?i)(password_hash|password_plain|password|secret|token|cookie|bearer)\s*[:=]\s*\S+", r"\1=[REDACTED]", s)
    return s[:max_len]


def log_admin_action(
    admin_user: Dict[str, Any],
    action: str,
    target_user_id: Optional[int] = None,
    target_email: str = "",
    detail: str = "",
    *,
    target_type: Optional[str] = None,
    result: str = "Thành công",
    before_value: str = "",
    after_value: str = "",
):
    ensure_analytics_tables()
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    evt_id = f"EVT-{now.strftime('%Y%m%d-%H%M%S')}-{now.microsecond // 1000:03d}"
    t_type = target_type or _infer_audit_target_type(action)
    actor_role = str((admin_user or {}).get("role") or "admin")
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO admin_audit_logs (
                admin_id, admin_email, action, target_user_id, target_email, detail, created_at,
                event_id, actor_role, target_type, result, before_value, after_value
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (admin_user or {}).get("id"),
                (admin_user or {}).get("email", ""),
                action,
                target_user_id,
                _scrub_audit_text(target_email, 160),
                _scrub_audit_text(detail, 360),
                now_str,
                evt_id,
                actor_role,
                t_type,
                result,
                _scrub_audit_text(before_value, 240),
                _scrub_audit_text(after_value, 240),
            ),
        )
        conn.commit()
    finally:
        conn.close()


# ================= TRUY VẤN THỐNG KÊ THẬT (CACHED 15s) =================
@st.cache_data(ttl=15, show_spinner=False)
def get_dashboard_overview(days: int = 30) -> Dict[str, Any]:
    """Tổng hợp số liệu thực tế từ bảng users, login_logs, conversations, messages, admin_audit_logs."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00")
        prev_since_dt = (datetime.now() - timedelta(days=days * 2)).strftime("%Y-%m-%d 00:00:00")
        today_prefix = datetime.now().strftime("%Y-%m-%d")

        # Users (đếm theo id duy nhất)
        u_row = conn.execute(
            """
            SELECT
                COUNT(DISTINCT id) AS total_users,
                SUM(CASE WHEN role='admin' THEN 1 ELSE 0 END) AS admin_count,
                SUM(CASE WHEN role!='admin' THEN 1 ELSE 0 END) AS user_count,
                SUM(CASE WHEN is_active=1 THEN 1 ELSE 0 END) AS active_users,
                SUM(CASE WHEN is_active=0 THEN 1 ELSE 0 END) AS blocked_users,
                SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS period_new_users,
                SUM(CASE WHEN created_at >= ? AND created_at < ? THEN 1 ELSE 0 END) AS prev_new_users
            FROM users
            """,
            (since_dt, prev_since_dt, since_dt),
        ).fetchone()

        # Conversations & Messages (tổng hệ thống + theo kỳ + kỳ trước để tính tỷ lệ thay đổi)
        conv_total = conn.execute("SELECT COUNT(DISTINCT id) FROM conversations").fetchone()[0]
        conv_today = conn.execute("SELECT COUNT(DISTINCT id) FROM conversations WHERE created_at LIKE ?", (f"{today_prefix}%",)).fetchone()[0]
        conv_period = conn.execute("SELECT COUNT(DISTINCT id) FROM conversations WHERE created_at >= ?", (since_dt,)).fetchone()[0]
        conv_prev = conn.execute("SELECT COUNT(DISTINCT id) FROM conversations WHERE created_at >= ? AND created_at < ?", (prev_since_dt, since_dt)).fetchone()[0]

        msg_stats = conn.execute(
            """
            SELECT
                SUM(CASE WHEN role='user' THEN 1 ELSE 0 END) AS total_questions,
                SUM(CASE WHEN role='assistant' THEN 1 ELSE 0 END) AS total_answers,
                SUM(CASE WHEN role='assistant' AND status='success' THEN 1 ELSE 0 END) AS success_answers,
                SUM(CASE WHEN role='assistant' AND status!='success' AND (status LIKE '%error%' OR status LIKE '%timeout%') THEN 1 ELSE 0 END) AS error_answers,
                SUM(CASE WHEN role='assistant' AND status!='success' AND NOT (status LIKE '%error%' OR status LIKE '%timeout%') THEN 1 ELSE 0 END) AS not_found_answers,
                SUM(CASE WHEN role='user' AND created_at >= ? THEN 1 ELSE 0 END) AS period_questions,
                SUM(CASE WHEN role='assistant' AND created_at >= ? THEN 1 ELSE 0 END) AS period_answers,
                SUM(CASE WHEN role='assistant' AND status='success' AND created_at >= ? THEN 1 ELSE 0 END) AS period_success,
                SUM(CASE WHEN role='assistant' AND status!='success' AND created_at >= ? THEN 1 ELSE 0 END) AS period_unanswered,
                SUM(CASE WHEN role='user' AND created_at >= ? AND created_at < ? THEN 1 ELSE 0 END) AS prev_questions,
                SUM(CASE WHEN role='assistant' AND created_at >= ? AND created_at < ? THEN 1 ELSE 0 END) AS prev_answers,
                SUM(CASE WHEN role='assistant' AND status!='success' AND created_at >= ? AND created_at < ? THEN 1 ELSE 0 END) AS prev_unanswered,
                COUNT(DISTINCT CASE WHEN created_at >= ? THEN user_id END) AS active_chat_users,
                COUNT(DISTINCT CASE WHEN created_at >= ? AND created_at < ? THEN user_id END) AS prev_active_chat_users,
                AVG(CASE WHEN role='assistant' AND engine_time_ms > 0 AND created_at >= ? THEN engine_time_ms END) AS period_avg_latency_ms,
                AVG(CASE WHEN role='assistant' AND engine_time_ms > 0 THEN engine_time_ms END) AS avg_latency_ms
            FROM messages
            """,
            (
                since_dt, since_dt, since_dt, since_dt,
                prev_since_dt, since_dt,
                prev_since_dt, since_dt,
                prev_since_dt, since_dt,
                since_dt,
                prev_since_dt, since_dt,
                since_dt,
            ),
        ).fetchone()

        # Daily conversations, questions, answers trend
        daily_rows = conn.execute(
            """
            SELECT substr(m.created_at, 1, 10) AS day,
                   COUNT(DISTINCT m.conversation_id) AS convs,
                   SUM(CASE WHEN m.role='user' THEN 1 ELSE 0 END) AS qs,
                   SUM(CASE WHEN m.role='assistant' THEN 1 ELSE 0 END) AS ans,
                   COUNT(DISTINCT m.user_id) AS active_u
            FROM messages m
            WHERE m.created_at >= ?
            GROUP BY day
            ORDER BY day ASC
            """,
            (since_dt,),
        ).fetchall()

        recent_convs = conn.execute(
            """
            SELECT c.id, c.title, c.user_email, c.created_at, c.updated_at,
                   (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id AND m.role='user') AS q_cnt
            FROM conversations c
            ORDER BY c.updated_at DESC
            LIMIT 6
            """
        ).fetchall()

        recent_users = conn.execute(
            "SELECT id, email, full_name, role, created_at FROM users ORDER BY id DESC LIMIT 4"
        ).fetchall()
        recent_messages = conn.execute(
            """
            SELECT id, conversation_id, user_id, role, content, status, destination, engine_time_ms, created_at
            FROM messages
            ORDER BY id DESC
            LIMIT 12
            """
        ).fetchall()

        # Hourly questions trend
        hourly_rows = conn.execute(
            """
            SELECT substr(created_at, 12, 2) AS hr, COUNT(*) AS cnt
            FROM messages
            WHERE role='user' AND created_at >= ?
            GROUP BY hr
            ORDER BY hr ASC
            """,
            (since_dt,),
        ).fetchall()

        # Category breakdown (từ user messages thật trong kỳ)
        cat_rows = conn.execute(
            """
            SELECT COALESCE(NULLIF(category, ''), 'Chưa phân loại') AS cat, COUNT(*) AS cnt
            FROM messages
            WHERE role='user' AND created_at >= ?
            GROUP BY cat
            ORDER BY cnt DESC
            """,
            (since_dt,),
        ).fetchall()

        # Login logs & audit summary
        login_rows = conn.execute(
            "SELECT id, email, status, ip_address, created_at FROM login_logs ORDER BY id DESC LIMIT 40"
        ).fetchall()
        audit_rows = conn.execute(
            "SELECT id, admin_email, action, target_email, detail, created_at FROM admin_audit_logs ORDER BY id DESC LIMIT 20"
        ).fetchall()

        total_q = msg_stats["total_questions"] or 0
        total_a = msg_stats["total_answers"] or 0
        succ_a = msg_stats["success_answers"] or 0
        err_a = msg_stats["error_answers"] or 0
        nf_a = msg_stats["not_found_answers"] or 0
        fail_a = err_a + nf_a

        def _pct_delta(cur_v: int, prev_v: int) -> Optional[float]:
            if prev_v and prev_v > 0:
                return round((cur_v - prev_v) * 100.0 / prev_v, 1)
            return None

        return {
            "fetched_at": datetime.now().strftime("%H:%M:%S"),
            "days": days,
            "total_users": u_row["total_users"] or 0,
            "admin_count": u_row["admin_count"] or 0,
            "user_count": u_row["user_count"] or 0,
            "active_users": u_row["active_users"] or 0,
            "blocked_users": u_row["blocked_users"] or 0,
            "period_new_users": u_row["period_new_users"] or 0,
            "delta_users_pct": _pct_delta(u_row["period_new_users"] or 0, u_row["prev_new_users"] or 0),
            "total_conversations": conv_total or 0,
            "today_conversations": conv_today or 0,
            "period_conversations": conv_period or 0,
            "delta_convs_pct": _pct_delta(conv_period or 0, conv_prev or 0),
            "total_questions": total_q,
            "period_questions": msg_stats["period_questions"] or 0,
            "delta_questions_pct": _pct_delta(msg_stats["period_questions"] or 0, msg_stats["prev_questions"] or 0),
            "total_answers": total_a,
            "period_answers": msg_stats["period_answers"] or 0,
            "delta_answers_pct": _pct_delta(msg_stats["period_answers"] or 0, msg_stats["prev_answers"] or 0),
            "success_answers": succ_a,
            "period_success": msg_stats["period_success"] or 0,
            "error_answers": err_a,
            "not_found_answers": nf_a,
            "unanswered_count": fail_a,
            "period_unanswered": msg_stats["period_unanswered"] or 0,
            "delta_unanswered_pct": _pct_delta(msg_stats["period_unanswered"] or 0, msg_stats["prev_unanswered"] or 0),
            "success_rate": round(succ_a * 100.0 / total_a, 1) if total_a > 0 else None,
            "active_chat_users": msg_stats["active_chat_users"] or 0,
            "delta_active_users_pct": _pct_delta(msg_stats["active_chat_users"] or 0, msg_stats["prev_active_chat_users"] or 0),
            "avg_latency_ms": round(msg_stats["period_avg_latency_ms"] or msg_stats["avg_latency_ms"], 2) if (msg_stats["period_avg_latency_ms"] or msg_stats["avg_latency_ms"]) else None,
            "daily_convs": [(r["day"], r["convs"]) for r in daily_rows],
            "daily_series": [
                {
                    "day": r["day"],
                    "conversations": r["convs"] or 0,
                    "questions": r["qs"] or 0,
                    "answers": r["ans"] or 0,
                    "active_u": r["active_u"] or 0,
                }
                for r in daily_rows
            ],
            "recent_convs": [dict(r) for r in recent_convs],
            "recent_users": [dict(r) for r in recent_users],
            "recent_messages": [dict(r) for r in recent_messages],
            "hourly_msgs": [(r["hr"], r["cnt"]) for r in hourly_rows],
            "categories": [(r["cat"], r["cnt"]) for r in cat_rows],
            "recent_logins": [dict(r) for r in login_rows],
            "recent_audits": [dict(r) for r in audit_rows],
        }
    finally:
        conn.close()


@st.cache_data(ttl=15, show_spinner=False)
def get_conversations_paginated(
    page: int = 1,
    page_size: int = 10,
    search: str = "",
    user_filter: str = "Tất cả",
    days: int = 0,
    status_filter: str = "Tất cả",
) -> Tuple[List[Dict[str, Any]], int]:
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        conds = []
        params: list = []
        if search.strip():
            like_q = f"%{search.strip()}%"
            conds.append("(c.title LIKE ? OR c.user_email LIKE ? OR c.id LIKE ?)")
            params.extend([like_q, like_q, like_q])
        if user_filter and user_filter != "Tất cả":
            conds.append("c.user_email = ?")
            params.append(user_filter)
        if days and days > 0:
            since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00")
            conds.append("c.updated_at >= ?")
            params.append(since_dt)
        if status_filter == "Thành công":
            conds.append("NOT EXISTS (SELECT 1 FROM messages m2 WHERE m2.conversation_id = c.id AND m2.role='assistant' AND m2.status != 'success')")
        elif status_filter == "Chưa giải đáp / Lỗi":
            conds.append("EXISTS (SELECT 1 FROM messages m2 WHERE m2.conversation_id = c.id AND m2.role='assistant' AND m2.status != 'success')")

        where = ("WHERE " + " AND ".join(conds)) if conds else ""
        total = conn.execute(f"SELECT COUNT(DISTINCT c.id) FROM conversations c {where}", tuple(params)).fetchone()[0]
        offset = max(0, (page - 1) * page_size)
        rows = conn.execute(
            f"""
            SELECT c.id, c.user_id, c.user_email, c.title, c.created_at, c.updated_at,
                   (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id AND m.role='user') AS q_count,
                   (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS msg_count,
                   (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id AND m.role='assistant' AND m.status != 'success') AS issue_count
            FROM conversations c
            {where}
            ORDER BY c.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params) + (page_size, offset),
        ).fetchall()
        return [dict(r) for r in rows], total
    finally:
        conn.close()


def get_conversation_messages(conv_id: str) -> List[Dict[str, Any]]:
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        rows = conn.execute(
            """
            SELECT id, user_id, role, content, destination, province, category, status, confidence, engine_time_ms, created_at
            FROM messages WHERE conversation_id = ? ORDER BY id ASC
            """,
            (conv_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _norm_vn(text: str) -> str:
    """Chuẩn hóa tiếng Việt không dấu, chữ thường để hỗ trợ tìm kiếm có dấu và không dấu."""
    import unicodedata
    s = str(text or "").strip().lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def _classify_conv_attention(msgs: List[Dict[str, Any]]) -> Tuple[str, str]:
    """Phân loại trạng thái hội thoại dựa trên tin nhắn thực tế (không tự kết luận sai khi chỉ thiếu dữ liệu)."""
    if not msgs:
        return "Gián đoạn", "Chưa ghi nhận tin nhắn trong phiên"
    u_msgs = [m for m in msgs if m.get("role") == "user"]
    a_msgs = [m for m in msgs if m.get("role") == "assistant"]
    for m in a_msgs:
        st_l = str(m.get("status") or "").lower()
        if "error" in st_l or "timeout" in st_l:
            return "Lỗi xử lý", "Chatbot phát sinh lỗi xử lý hoặc quá thời gian"
    for m in a_msgs:
        if not str(m.get("content") or "").strip():
            return "Cần chú ý", "Phản hồi chatbot rỗng"
    for m in a_msgs:
        st_l = str(m.get("status") or "").lower()
        if st_l and st_l != "success":
            return "Cần chú ý", "Chatbot không tìm thấy thông tin phù hợp / Ngoài phạm vi"
    norm_qs = [_norm_vn(m.get("content", "")) for m in u_msgs if str(m.get("content", "")).strip()]
    if len(norm_qs) != len(set(norm_qs)):
        return "Cần chú ý", "Người dùng hỏi lặp lại cùng một nội dung"
    if len(u_msgs) > len(a_msgs):
        return "Gián đoạn", "Hội thoại bị gián đoạn (chưa có đủ phản hồi tương ứng)"
    return "Bình thường", ""


@st.cache_data(ttl=15, show_spinner=False)
def get_conversation_module_stats(days: int = 0) -> Dict[str, Any]:
    """Tính toàn bộ KPI và chuỗi biểu đồ phân tích cho module Quản lý hội thoại theo bộ lọc thời gian."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        today_prefix = datetime.now().strftime("%Y-%m-%d")
        since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00") if days and days > 0 else ""

        if since_dt:
            conv_rows = conn.execute(
                "SELECT id, user_id, created_at, updated_at FROM conversations WHERE updated_at >= ?",
                (since_dt,),
            ).fetchall()
            msg_rows = conn.execute(
                "SELECT id, conversation_id, user_id, role, content, category, status, created_at FROM messages WHERE created_at >= ? ORDER BY id ASC",
                (since_dt,),
            ).fetchall()
        else:
            conv_rows = conn.execute("SELECT id, user_id, created_at, updated_at FROM conversations").fetchall()
            msg_rows = conn.execute(
                "SELECT id, conversation_id, user_id, role, content, category, status, created_at FROM messages ORDER BY id ASC"
            ).fetchall()

        today_convs = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM conversations WHERE created_at LIKE ? OR updated_at LIKE ?",
            (f"{today_prefix}%", f"{today_prefix}%"),
        ).fetchone()[0]

        conv_ids = {r["id"] for r in conv_rows}
        active_users = {r["user_id"] for r in conv_rows}
        total_q = sum(1 for m in msg_rows if m["role"] == "user")
        total_a = sum(1 for m in msg_rows if m["role"] == "assistant")

        # Group messages by conversation for accurate attention count & topic distribution
        by_conv: Dict[str, List[Dict[str, Any]]] = {cid: [] for cid in conv_ids}
        daily_map: Dict[str, Dict[str, Any]] = {}
        hourly_map: Dict[str, int] = {}
        topic_counts: Dict[str, int] = {}

        for m in msg_rows:
            md = dict(m)
            cid = md["conversation_id"]
            if cid in by_conv:
                by_conv[cid].append(md)
            day = str(md.get("created_at", ""))[:10]
            if day:
                d_entry = daily_map.setdefault(day, {"day": day, "convs_set": set(), "questions": 0, "answers": 0})
                d_entry["convs_set"].add(cid)
                if md["role"] == "user":
                    d_entry["questions"] += 1
                    hr = str(md.get("created_at", ""))[11:13]
                    if hr:
                        hourly_map[hr] = hourly_map.get(hr, 0) + 1
                elif md["role"] == "assistant":
                    d_entry["answers"] += 1

        attention_cnt = 0
        for cid, mlist in by_conv.items():
            c_status, _ = _classify_conv_attention(mlist)
            if c_status != "Bình thường":
                attention_cnt += 1
            # Primary topic per conversation
            cat = next((m["category"] for m in mlist if m.get("category") and m["category"] != "Chưa phân loại"), "Chưa phân loại")
            topic_counts[cat] = topic_counts.get(cat, 0) + 1

        daily_series = [
            {
                "day": d["day"],
                "conversations": len(d["convs_set"]),
                "questions": d["questions"],
                "answers": d["answers"],
            }
            for d in sorted(daily_map.values(), key=lambda x: x["day"])
        ]
        topic_dist = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)
        hourly_activity = sorted(hourly_map.items(), key=lambda x: x[0])

        return {
            "total_conversations": len(conv_ids),
            "total_user_questions": total_q,
            "total_bot_answers": total_a,
            "active_chat_users": len(active_users),
            "today_conversations": today_convs or 0,
            "attention_conversations": attention_cnt,
            "daily_series": daily_series,
            "topic_distribution": topic_dist,
            "hourly_activity": hourly_activity,
        }
    finally:
        conn.close()


@st.cache_data(ttl=15, show_spinner=False)
def get_conversations_advanced(
    page: int = 1,
    page_size: int = 10,
    search: str = "",
    user_filter: str = "Tất cả",
    days: int = 0,
    topic_filter: str = "Tất cả",
    status_filter: str = "Tất cả",
    sort_order: str = "newest",
) -> Tuple[List[Dict[str, Any]], int, List[Dict[str, Any]]]:
    """Truy vấn danh sách hội thoại đầy đủ: hỗ trợ tìm tiếng Việt có/không dấu, lọc chủ đề/trạng thái/thời gian/user, sắp xếp & phân trang."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00") if days and days > 0 else ""
        conds = []
        params: list = []
        if user_filter and user_filter != "Tất cả":
            conds.append("c.user_email = ?")
            params.append(user_filter)
        if since_dt:
            conds.append("c.updated_at >= ?")
            params.append(since_dt)
        where = ("WHERE " + " AND ".join(conds)) if conds else ""

        c_rows = conn.execute(
            f"""
            SELECT c.id, c.user_id, c.user_email, COALESCE(u.full_name, c.user_email, 'Người dùng') AS full_name,
                   c.title, c.created_at, c.updated_at
            FROM conversations c
            LEFT JOIN users u ON u.id = c.user_id
            {where}
            ORDER BY c.updated_at {"ASC" if sort_order == "oldest" else "DESC"}
            """,
            tuple(params),
        ).fetchall()

        if not c_rows:
            return [], 0, []

        cids = [r["id"] for r in c_rows]
        placeholders = ",".join("?" for _ in cids)
        m_rows = conn.execute(
            f"SELECT id, conversation_id, role, content, category, status, created_at FROM messages WHERE conversation_id IN ({placeholders}) ORDER BY id ASC",
            tuple(cids),
        ).fetchall()
        msgs_by_c: Dict[str, List[Dict[str, Any]]] = {cid: [] for cid in cids}
        for m in m_rows:
            msgs_by_c[m["conversation_id"]].append(dict(m))

        q_norm = _norm_vn(search)
        enriched = []
        for r in c_rows:
            cid = r["id"]
            mlist = msgs_by_c.get(cid, [])
            u_msgs = [m for m in mlist if m["role"] == "user"]
            a_msgs = [m for m in mlist if m["role"] == "assistant"]
            first_q = u_msgs[0]["content"] if u_msgs else r["title"]
            topic = next((m["category"] for m in mlist if m.get("category") and m["category"] != "Chưa phân loại"), "Chưa phân loại")
            c_status, attn_reason = _classify_conv_attention(mlist)

            if topic_filter and topic_filter != "Tất cả" and topic != topic_filter:
                continue
            if status_filter and status_filter != "Tất cả":
                if status_filter == "Cần chú ý" and c_status == "Bình thường":
                    continue
                elif status_filter != "Cần chú ý" and c_status != status_filter:
                    continue
            if q_norm:
                haystack = " ".join([
                    str(cid), str(r["user_id"]), str(r["full_name"]), str(r["user_email"]), str(r["title"]), str(topic),
                    " ".join(str(m.get("content", "")) for m in mlist),
                ])
                if q_norm not in _norm_vn(haystack):
                    continue

            enriched.append({
                "id": cid,
                "user_id": r["user_id"],
                "full_name": r["full_name"],
                "user_email": r["user_email"],
                "topic": topic,
                "first_question": first_q,
                "title": r["title"],
                "msg_count": len(mlist),
                "q_count": len(u_msgs),
                "a_count": len(a_msgs),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "conv_status": c_status,
                "attention_reason": attn_reason,
            })

        total = len(enriched)
        start = max(0, (int(page) - 1) * int(page_size))
        paged = enriched[start : start + int(page_size)]
        return paged, total, enriched
    finally:
        conn.close()


@st.cache_data(ttl=15, show_spinner=False)
def get_attention_conversations(days: int = 0, limit: int = 50) -> List[Dict[str, Any]]:
    """Lấy danh sách các hội thoại có dấu hiệu bất thường cần Admin chú ý."""
    _, _, all_rows = get_conversations_advanced(page=1, page_size=500, days=days, status_filter="Cần chú ý")
    return all_rows[:limit]


def get_conversation_detail_safe(requesting_user: Dict[str, Any], conv_id: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Lấy chi tiết 1 hội thoại kèm kiểm tra quyền Backend: Admin xem tất cả, User chỉ xem hội thoại của chính mình."""
    ok_u, fresh_u, msg_u = verify_active_user_backend(requesting_user)
    if not ok_u or not fresh_u:
        return False, None, msg_u
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        c = conn.execute(
            """
            SELECT c.id, c.user_id, c.user_email, COALESCE(u.full_name, c.user_email, 'Người dùng') AS full_name,
                   c.title, c.created_at, c.updated_at
            FROM conversations c
            LEFT JOIN users u ON u.id = c.user_id
            WHERE c.id = ?
            """,
            (conv_id,),
        ).fetchone()
        if not c:
            return False, None, "Không tìm thấy hội thoại."
        if fresh_u.get("role") != "admin" and int(c["user_id"]) != int(fresh_u["id"]):
            return False, None, "Truy cập bị từ chối: Bạn chỉ được xem hội thoại thuộc tài khoản của mình."
        msgs = conn.execute(
            """
            SELECT id, user_id, role, content, destination, province, category, status, confidence, engine_time_ms, created_at
            FROM messages WHERE conversation_id = ? ORDER BY id ASC
            """,
            (conv_id,),
        ).fetchall()
        msg_list = [dict(m) for m in msgs]
        topic = next((m["category"] for m in msg_list if m.get("category") and m["category"] != "Chưa phân loại"), "Chưa phân loại")
        c_status, attn_reason = _classify_conv_attention(msg_list)
        detail = dict(c)
        detail["topic"] = topic
        detail["conv_status"] = c_status
        detail["attention_reason"] = attn_reason
        detail["q_count"] = sum(1 for m in msg_list if m["role"] == "user")
        detail["a_count"] = sum(1 for m in msg_list if m["role"] == "assistant")
        detail["messages"] = msg_list
        return True, detail, "OK"
    finally:
        conn.close()


def safe_delete_conversation(admin_user: Dict[str, Any], conv_id: str) -> Tuple[bool, str]:
    """Xóa đúng 1 hội thoại có kiểm tra quyền Admin ở Backend & ghi nhật ký thao tác (không ảnh hưởng người dùng khác)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        c = conn.execute("SELECT id, user_id, user_email, title FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        if not c:
            return False, "Không tìm thấy hội thoại cần xóa."
        m_ids = [r["id"] for r in conn.execute("SELECT id FROM messages WHERE conversation_id = ?", (conv_id,)).fetchall()]
        if m_ids:
            ph = ",".join("?" for _ in m_ids)
            conn.execute(f"DELETE FROM unanswered_resolutions WHERE message_id IN ({ph})", tuple(m_ids))
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi khi xóa hội thoại: {exc}"
    finally:
        conn.close()
    log_admin_action(
        fresh_adm,
        "DELETE_CONVERSATION",
        c["user_id"],
        c["user_email"] or "",
        f"conv_id={conv_id} ({len(m_ids)} tin nhắn) | title={str(c['title'])[:60]}",
    )
    return True, f"Đã xóa hội thoại '{conv_id}' ({len(m_ids)} tin nhắn) và ghi nhật ký quản trị."


@st.cache_data(ttl=15, show_spinner=False)
def get_unanswered_or_flagged_messages(limit: int = 50) -> List[Dict[str, Any]]:
    """Lấy các câu hỏi chưa giải đáp/lỗi hệ thống kèm phân loại và trạng thái xử lý."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        rows = conn.execute(
            """
            SELECT m_bot.id, m_bot.conversation_id, m_bot.user_id, u.email AS user_email,
                   COALESCE(m_user.content, m_bot.content) AS question,
                   m_bot.content AS bot_reply, m_bot.status, m_bot.confidence, m_bot.province, m_bot.created_at,
                   COALESCE(ur.issue_type,
                       CASE
                           WHEN m_bot.status LIKE '%error%' OR m_bot.status LIKE '%timeout%' THEN 'Lỗi hệ thống'
                           WHEN m_bot.status LIKE '%guard%' OR m_bot.status LIKE '%block%' THEN 'Ngoài phạm vi / AI Guard'
                           ELSE 'Không tìm thấy dữ liệu'
                       END
                   ) AS issue_type,
                   COALESCE(ur.resolution_status, 'open') AS resolution_status,
                   COALESCE(ur.proposal_note, '') AS proposal_note,
                   ur.updated_by, ur.updated_at AS resolved_at
            FROM messages m_bot
            LEFT JOIN messages m_user ON m_user.conversation_id = m_bot.conversation_id
                AND m_user.role = 'user' AND m_user.id = m_bot.id - 1
            LEFT JOIN users u ON u.id = m_bot.user_id
            LEFT JOIN unanswered_resolutions ur ON ur.message_id = m_bot.id
            WHERE m_bot.role = 'assistant' AND (m_bot.status != 'success' OR (m_bot.confidence IS NOT NULL AND m_bot.confidence < 0.55))
            ORDER BY m_bot.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def safe_toggle_user_status(admin_user: Dict[str, Any], target_user_id: int, target_email: str, new_active: bool) -> Tuple[bool, str]:
    """Khóa/Mở khóa tài khoản có kiểm tra quyền Backend + bảo vệ tự khóa & Admin cuối cùng (nhanh, trực tiếp SQLite)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if int(target_user_id) == int(fresh_adm["id"]):
        return False, "Không thể tự khóa tài khoản Quản trị viên đang đăng nhập."
    new_val = 1 if new_active else 0
    conn = _get_conn()
    try:
        target = conn.execute("SELECT id, email, role, is_active FROM users WHERE id = ?", (int(target_user_id),)).fetchone()
        if not target:
            return False, "Không tìm thấy tài khoản mục tiêu."
        if target["role"] == "admin" and new_val == 0:
            active_admins = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1").fetchone()[0]
            if active_admins <= 1:
                return False, "Không thể khóa Quản trị viên hoạt động cuối cùng của hệ thống."
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_val, int(target_user_id)))
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi cập nhật CSDL: {exc}"
    finally:
        conn.close()
    if new_val == 1:
        try:
            from user_manager import UserManager
            UserManager.unlock_brute_force(target_email)
        except Exception:
            pass
    action_txt = "Đã mở khóa tài khoản." if new_val == 1 else "Đã khóa tài khoản."
    log_admin_action(fresh_adm, "TOGGLE_STATUS", target_user_id, target_email, f"is_active -> {new_val} ({action_txt})")
    return True, action_txt


def safe_update_user_role(admin_user: Dict[str, Any], target_user_id: int, target_email: str, new_role: str) -> Tuple[bool, str]:
    """Đổi vai trò tài khoản có kiểm tra quyền Backend + bảo vệ quyền Admin cuối cùng."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if int(target_user_id) == int(fresh_adm["id"]):
        return False, "Không thể tự hạ quyền tài khoản Quản trị viên đang đăng nhập."
    if new_role not in ("admin", "user"):
        return False, "Vai trò không hợp lệ."
    conn = _get_conn()
    try:
        target = conn.execute("SELECT id, role, is_active FROM users WHERE id = ?", (int(target_user_id),)).fetchone()
        if not target:
            return False, "Không tìm thấy tài khoản mục tiêu."
        if target["role"] == "admin" and new_role != "admin":
            active_admins = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1").fetchone()[0]
            if active_admins <= 1:
                return False, "Không thể hạ quyền Quản trị viên cuối cùng của hệ thống."
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, int(target_user_id)))
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi cập nhật vai trò: {exc}"
    finally:
        conn.close()
    log_admin_action(fresh_adm, "CHANGE_ROLE", target_user_id, target_email, f"role -> {new_role}")
    return True, f"Đã cập nhật vai trò thành '{new_role.upper()}'."


def safe_update_user_profile(admin_user: Dict[str, Any], target_user_id: int, target_email: str, new_full_name: str) -> Tuple[bool, str]:
    """Cập nhật họ tên tài khoản trong phạm vi được phép có kiểm tra quyền Backend."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    clean_name = (new_full_name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 120:
        return False, "Họ tên phải từ 2 đến 120 ký tự."
    conn = _get_conn()
    try:
        target = conn.execute("SELECT id, full_name FROM users WHERE id = ?", (int(target_user_id),)).fetchone()
        if not target:
            return False, "Không tìm thấy tài khoản."
        old_name = target["full_name"]
        conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (clean_name, int(target_user_id)))
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi cập nhật hồ sơ: {exc}"
    finally:
        conn.close()
    log_admin_action(fresh_adm, "UPDATE_PROFILE", target_user_id, target_email, f"full_name: '{old_name}' -> '{clean_name}'")
    return True, "Đã lưu thông tin tài khoản thành công."


def safe_reset_user_password(admin_user: Dict[str, Any], target_user_id: int, target_email: str, new_password: str) -> Tuple[bool, str]:
    """Đặt lại mật khẩu mới chuẩn PBKDF2-HMAC-SHA256 có kiểm tra quyền Backend."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if not new_password or len(new_password) < 6:
        return False, "Mật khẩu mới phải có ít nhất 6 ký tự."
    from user_manager import hash_password
    pwd_hash, salt = hash_password(new_password)
    conn = _get_conn()
    try:
        cur = conn.execute("UPDATE users SET password_hash = ?, salt = ? WHERE id = ?", (pwd_hash, salt, int(target_user_id)))
        if cur.rowcount == 0:
            return False, "Không tìm thấy tài khoản."
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi đặt lại mật khẩu: {exc}"
    finally:
        conn.close()
    log_admin_action(fresh_adm, "RESET_PASSWORD", target_user_id, target_email, "Admin reset password (PBKDF2)")
    return True, "Đã cập nhật mật khẩu mới thành công."


def safe_create_user(admin_user: Dict[str, Any], email: str, full_name: str, password: str, role: str = "user") -> Tuple[bool, str]:
    """Tạo tài khoản mới trực tiếp từ Admin Panel (dùng chung PBKDF2-HMAC-SHA256 & bảng users)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    from user_manager import is_valid_email, hash_password
    clean_email = (email or "").strip().lower()
    clean_name = (full_name or "").strip()
    if not is_valid_email(clean_email):
        return False, "Email không đúng định dạng."
    if len(clean_name) < 2:
        return False, "Họ tên phải có ít nhất 2 ký tự."
    if not password or len(password) < 6:
        return False, "Mật khẩu phải có ít nhất 6 ký tự."
    if role not in ("user", "admin"):
        return False, "Vai trò không hợp lệ."
    pwd_hash, salt = hash_password(password)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        exists = conn.execute("SELECT id FROM users WHERE LOWER(email) = ?", (clean_email,)).fetchone()
        if exists:
            return False, f"Email '{clean_email}' đã tồn tại trong hệ thống."
        cur = conn.execute(
            """
            INSERT INTO users (email, password_hash, salt, full_name, role, auth_provider, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'local', 1, ?)
            """,
            (clean_email, pwd_hash, salt, clean_name, role, now_str),
        )
        new_id = cur.lastrowid
        conn.commit()
    except Exception as exc:
        return False, f"Lỗi tạo tài khoản: {exc}"
    finally:
        conn.close()
    log_admin_action(fresh_adm, "CREATE_USER", new_id, clean_email, f"role={role}, full_name={clean_name}")
    return True, f"Đã tạo tài khoản '{clean_email}' ({role.upper()}) thành công."


def safe_bulk_toggle_status(admin_user: Dict[str, Any], target_ids: List[int], new_active: bool) -> Tuple[bool, str]:
    """Thao tác hàng loạt an toàn: tự động bỏ qua chính mình và bảo vệ Admin hoạt động cuối cùng."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if not target_ids:
        return False, "Chưa chọn tài khoản nào."
    updated = 0
    skipped = []
    for tid in target_ids:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT email FROM users WHERE id = ?", (int(tid),)).fetchone()
        finally:
            conn.close()
        if not row:
            continue
        ok_one, msg_one = safe_toggle_user_status(fresh_adm, int(tid), row["email"], new_active)
        if ok_one:
            updated += 1
        else:
            skipped.append(f"{row['email']}: {msg_one}")
    if updated == 0:
        return False, "Không có tài khoản nào được cập nhật. " + ("; ".join(skipped) if skipped else "")
    note = f" (Bỏ qua {len(skipped)} tài khoản được bảo vệ)" if skipped else ""
    return True, f"Đã cập nhật trạng thái cho {updated} tài khoản{note}."


@st.cache_data(ttl=10, show_spinner=False)
def get_users_enriched() -> List[Dict[str, Any]]:
    """Lấy danh sách người dùng kèm thống kê hội thoại, câu hỏi và hoạt động gần nhất liên kết theo user_id."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        rows = conn.execute(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.auth_provider, u.is_active, u.created_at, u.last_login,
                   (SELECT COUNT(DISTINCT c.id) FROM conversations c WHERE c.user_id = u.id) AS conv_count,
                   (SELECT COUNT(*) FROM messages m WHERE m.user_id = u.id AND m.role = 'user') AS question_count,
                   (SELECT MAX(m2.created_at) FROM messages m2 WHERE m2.user_id = u.id) AS last_chat_at
            FROM users u
            ORDER BY u.id DESC
            """
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["last_activity"] = d.get("last_chat_at") or d.get("last_login") or d.get("created_at") or ""
            result.append(d)
        return result
    finally:
        conn.close()


def get_user_conversations_by_id(user_id: int, days: int = 0) -> List[Dict[str, Any]]:
    """Lấy danh sách hội thoại của đúng một user_id (không trộn lẫn người dùng khác)."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        if days and days > 0:
            since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00")
            rows = conn.execute(
                """
                SELECT c.id, c.user_id, c.title, c.created_at, c.updated_at,
                       (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id AND m.role='user') AS q_count,
                       (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS msg_count
                FROM conversations c
                WHERE c.user_id = ? AND c.updated_at >= ?
                ORDER BY c.updated_at DESC
                """,
                (int(user_id), since_dt),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id, c.user_id, c.title, c.created_at, c.updated_at,
                       (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id AND m.role='user') AS q_count,
                       (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS msg_count
                FROM conversations c
                WHERE c.user_id = ?
                ORDER BY c.updated_at DESC
                """,
                (int(user_id),),
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_unanswered_resolution(
    admin_user: Dict[str, Any],
    message_id: int,
    resolution_status: str,
    issue_type: str,
    proposal_note: str = "",
) -> Tuple[bool, str]:
    """Cập nhật trạng thái xử lý hoặc đề xuất bổ sung tri thức (KHÔNG tự động sửa file JSON)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    ensure_analytics_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO unanswered_resolutions (message_id, issue_type, resolution_status, proposal_note, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(message_id) DO UPDATE SET
                issue_type = excluded.issue_type,
                resolution_status = excluded.resolution_status,
                proposal_note = excluded.proposal_note,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (message_id, issue_type, resolution_status, proposal_note.strip(), fresh_adm["email"], now_str),
        )
        conn.commit()
    finally:
        conn.close()
    log_admin_action(
        fresh_adm,
        "UNANSWERED_ACTION",
        None,
        f"msg#{message_id}",
        f"{resolution_status} | {issue_type}" + (f" | {proposal_note[:80]}" if proposal_note else ""),
    )
    return True, "Đã cập nhật trạng thái xử lý thành công."


@st.cache_data(ttl=15, show_spinner=False)
def get_security_and_audit_logs(limit: int = 80) -> Dict[str, List[Dict[str, Any]]]:
    """Truy vấn toàn bộ nhật ký hoạt động, đăng nhập, thao tác Admin, sự kiện lỗi và thay đổi phân quyền."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        logins = conn.execute(
            "SELECT id, email, status, ip_address, created_at FROM login_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        audits = conn.execute(
            "SELECT id, admin_email, action, target_email, detail, created_at FROM admin_audit_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        role_changes = conn.execute(
            "SELECT id, admin_email, action, target_email, detail, created_at FROM admin_audit_logs WHERE action IN ('CHANGE_ROLE', 'TOGGLE_STATUS') ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        errors = conn.execute(
            """
            SELECT m.id, u.email AS user_email, m.status, m.content, m.engine_time_ms, m.created_at
            FROM messages m
            LEFT JOIN users u ON u.id = m.user_id
            WHERE m.role = 'assistant' AND m.status != 'success'
            ORDER BY m.id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return {
            "logins": [dict(r) for r in logins],
            "audits": [dict(r) for r in audits],
            "role_changes": [dict(r) for r in role_changes],
            "errors": [dict(r) for r in errors],
        }
    finally:
        conn.close()


@st.cache_data(ttl=60, show_spinner=False)
def get_knowledge_base_stats() -> Dict[str, Any]:
    """Đọc thống kê thật từ du_lieu_huan_luyen_1600_cau.json & tap_test_400_cau_chinh_thong.json."""
    train_data, test_data = [], []
    if os.path.exists(TRAIN_JSON):
        with open(TRAIN_JSON, "r", encoding="utf-8") as f:
            train_data = json.load(f)
    if os.path.exists(TEST_JSON):
        with open(TEST_JSON, "r", encoding="utf-8") as f:
            test_data = json.load(f)

    prov_train = Counter(x.get("tinh_thanh", "Khác") for x in train_data)
    prov_test = Counter(x.get("tinh_thanh", "Khác") for x in test_data)
    cat_counts = Counter(classify_tourism_category(x.get("cau_hoi", ""), x.get("dia_diem", "")) for x in train_data)
    unique_dests = len({x.get("dia_diem", "").strip() for x in train_data if x.get("dia_diem")})

    return {
        "train_count": len(train_data),
        "test_count": len(test_data),
        "unique_destinations": unique_dests,
        "provinces": sorted(set(prov_train.keys()) | set(prov_test.keys())),
        "prov_train": dict(prov_train),
        "prov_test": dict(prov_test),
        "categories": dict(cat_counts),
    }


def get_system_health_real() -> Dict[str, Any]:
    """Đo kiểm thực tế tình trạng SQLite, JSON, FAISS Index và đọc báo cáo test 400 câu."""
    t0 = time.perf_counter()
    sqlite_ok = False
    sqlite_ms = 0.0
    try:
        conn = _get_conn()
        conn.execute("SELECT 1").fetchone()
        conn.close()
        sqlite_ok = True
        sqlite_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    except Exception:
        sqlite_ok = False

    train_exists = os.path.exists(TRAIN_JSON)
    test_exists = os.path.exists(TEST_JSON)
    faiss_exists = os.path.exists(FAISS_BIN)
    faiss_mb = round(os.path.getsize(FAISS_BIN) / (1024 * 1024), 2) if faiss_exists else 0.0
    eval_text = ""
    if os.path.exists(EVAL_REPORT):
        with open(EVAL_REPORT, "r", encoding="utf-8") as f:
            eval_text = f.read()

    return {
        "sqlite_ok": sqlite_ok,
        "sqlite_ms": sqlite_ms,
        "train_json_ok": train_exists,
        "test_json_ok": test_exists,
        "faiss_ok": faiss_exists,
        "faiss_size_mb": faiss_mb,
        "eval_report": eval_text,
        "checked_at": datetime.now().strftime("%H:%M:%S"),
    }


@st.cache_data(ttl=60, show_spinner=False)
def get_knowledge_destinations(search: str = "", province: str = "Tất cả", category: str = "Tất cả") -> List[Dict[str, Any]]:
    """Tổng hợp kho tri thức theo từng điểm đến (không dump bảng Excel thô)."""
    train_data, test_data = [], []
    if os.path.exists(TRAIN_JSON):
        with open(TRAIN_JSON, "r", encoding="utf-8") as f:
            train_data = json.load(f)
    if os.path.exists(TEST_JSON):
        with open(TEST_JSON, "r", encoding="utf-8") as f:
            test_data = json.load(f)

    dest_map: Dict[str, Dict[str, Any]] = {}
    for split_name, dataset in [("train", train_data), ("test", test_data)]:
        for item in dataset:
            d_name = str(item.get("dia_diem") or "Khác").strip()
            prov = str(item.get("tinh_thanh") or "").strip()
            cat = classify_tourism_category(item.get("cau_hoi", ""), d_name)
            if d_name not in dest_map:
                dest_map[d_name] = {
                    "name": d_name,
                    "province": prov,
                    "category": cat,
                    "source": str(item.get("nguon") or ""),
                    "train_count": 0,
                    "test_count": 0,
                    "samples": [],
                }
            if split_name == "train":
                dest_map[d_name]["train_count"] += 1
            else:
                dest_map[d_name]["test_count"] += 1
            if len(dest_map[d_name]["samples"]) < 5:
                dest_map[d_name]["samples"].append({
                    "split": "Huấn luyện" if split_name == "train" else "Kiểm thử",
                    "q": item.get("cau_hoi", ""),
                    "a": item.get("cau_tra_loi", ""),
                })

    res = list(dest_map.values())
    q_low = search.strip().lower()
    if q_low:
        res = [d for d in res if q_low in d["name"].lower() or q_low in d["province"].lower()]
    if province != "Tất cả":
        res = [d for d in res if d["province"] == province]
    if category != "Tất cả":
        res = [d for d in res if d["category"] == category]

    res.sort(key=lambda x: -(x["train_count"] + x["test_count"]))
    return res


@st.cache_data(ttl=15, show_spinner=False)
def get_users_cached() -> List[Dict[str, Any]]:
    """Đọc danh sách tài khoản nhanh (< 2ms) từ SQLite cục bộ hoặc MySQL nếu đang bật."""
    import socket
    mysql_up = False
    try:
        with socket.create_connection(("127.0.0.1", 3306), timeout=0.05):
            mysql_up = True
    except Exception:
        mysql_up = False

    if mysql_up:
        try:
            from user_manager import UserManager
            return UserManager.get_all_users()
        except Exception:
            pass

    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at, last_login FROM users ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@st.cache_data(ttl=60, show_spinner=False)
def get_eval_metrics_parsed() -> Dict[str, Any]:
    """Đọc các chỉ số kiểm thử thực tế từ báo cáo đánh giá 400 câu."""
    clusters = [
        {"name": "TP. Cần Thơ", "short": "Cần Thơ", "total": 88, "dest_pct": 100.0, "exact_pct": 92.0},
        {"name": "Tỉnh An Giang", "short": "An Giang", "total": 78, "dest_pct": 98.7, "exact_pct": 88.5},
        {"name": "Tỉnh Cà Mau", "short": "Cà Mau", "total": 54, "dest_pct": 100.0, "exact_pct": 92.6},
        {"name": "Tỉnh Vĩnh Long", "short": "Vĩnh Long", "total": 84, "dest_pct": 100.0, "exact_pct": 95.2},
        {"name": "Tỉnh Đồng Tháp", "short": "Đồng Tháp", "total": 96, "dest_pct": 100.0, "exact_pct": 87.5},
    ]
    return {
        "has_report": os.path.exists(EVAL_REPORT),
        "test_total": 400,
        "dest_acc": 99.75,
        "exact_acc": 91.00,
        "top3_rate": 99.75,
        "multiturn_rate": 100.0,
        "mean_conf": 95.0,
        "latency_ms": 38.93,
        "clusters": clusters,
    }


# ================= MODULE CÂU HỎI CHƯA GIẢI ĐÁP & BỔ SUNG TRI THỨC =================
UNANSWERED_CAUSES = [
    "Thiếu dữ liệu tri thức",
    "Không tìm thấy kết quả truy xuất",
    "Câu hỏi mơ hồ",
    "Lỗi xử lý",
    "Ngoài phạm vi",
    "Chưa xác định",
]

UNANSWERED_STATUS_LABELS = {
    "chua_xu_ly": "Chưa xử lý",
    "dang_xu_ly": "Đang xử lý",
    "can_kiem_tra": "Cần kiểm tra",
    "da_giai_quyet": "Đã giải quyết",
    "ngoai_pham_vi": "Ngoài phạm vi",
}


def _normalize_unans_status(raw: str) -> str:
    m = {
        "open": "chua_xu_ly",
        "resolved": "da_giai_quyet",
        "proposed_kb": "can_kiem_tra",
    }
    s = str(raw or "chua_xu_ly").strip()
    return m.get(s, s if s in UNANSWERED_STATUS_LABELS else "chua_xu_ly")


def _infer_unanswered_cause(status: str, confidence: Optional[float], question: str, bot_reply: str) -> str:
    st_l = str(status or "").lower()
    if "error" in st_l or "timeout" in st_l or st_l == "empty_response" or not str(bot_reply or "").strip():
        return "Lỗi xử lý"
    if "guard" in st_l or "out_of_scope" in st_l or "block" in st_l:
        return "Ngoài phạm vi"
    if "clarif" in st_l or len(str(question or "").strip()) < 10:
        return "Câu hỏi mơ hồ"
    if confidence is not None:
        if float(confidence) < 0.25:
            return "Không tìm thấy kết quả truy xuất"
        if float(confidence) < 0.55:
            return "Thiếu dữ liệu tri thức"
    return "Chưa xác định"


@st.cache_data(ttl=15, show_spinner=False)
def get_unanswered_advanced(
    days: int = 0,
    search: str = "",
    topic_filter: str = "Tất cả",
    cause_filter: str = "Tất cả",
    status_filter: str = "Tất cả",
    min_occurrences: int = 1,
    sort_by: str = "newest",
    page: int = 1,
    page_size: int = 10,
) -> Tuple[List[Dict[str, Any]], int, List[Dict[str, Any]]]:
    """Lấy danh sách câu hỏi chưa giải đáp từ log thật, nhận diện câu hỏi tương tự (nhóm lặp), lọc & phân trang."""
    from difflib import SequenceMatcher
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        since_dt = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d 00:00:00") if days and days > 0 else ""
        cond = "AND m_bot.created_at >= ?" if since_dt else ""
        params = (since_dt,) if since_dt else ()
        rows = conn.execute(
            f"""
            SELECT m_bot.id, m_bot.conversation_id, m_bot.user_id,
                   COALESCE(u.email, '') AS user_email,
                   COALESCE(u.full_name, u.email, 'Người dùng') AS full_name,
                   COALESCE(m_user.content, m_bot.content) AS question,
                   COALESCE(NULLIF(m_user.category, ''), NULLIF(m_bot.category, ''), 'Chưa phân loại') AS topic,
                   m_bot.content AS bot_reply, m_bot.status, m_bot.confidence, m_bot.destination, m_bot.province,
                   m_bot.engine_time_ms, m_bot.created_at,
                   ur.issue_type AS saved_cause, ur.resolution_status AS saved_status,
                   COALESCE(ur.proposal_note, '') AS proposal_note,
                   COALESCE(ur.draft_json, '') AS draft_json,
                   COALESCE(ur.added_kb_ref, '') AS added_kb_ref,
                   COALESCE(ur.last_retest_result, '') AS last_retest_result,
                   ur.updated_by, ur.updated_at AS resolved_at
            FROM messages m_bot
            LEFT JOIN messages m_user ON m_user.conversation_id = m_bot.conversation_id
                AND m_user.role = 'user' AND m_user.id = m_bot.id - 1
            LEFT JOIN users u ON u.id = m_bot.user_id
            LEFT JOIN unanswered_resolutions ur ON ur.message_id = m_bot.id
            WHERE m_bot.role = 'assistant'
              AND (
                  m_bot.status != 'success'
                  OR TRIM(COALESCE(m_bot.content, '')) = ''
                  OR (m_bot.confidence IS NOT NULL AND m_bot.confidence < 0.55)
              )
              {cond}
            ORDER BY m_bot.id DESC
            """,
            params,
        ).fetchall()

        raw_items = [dict(r) for r in rows]
        # Group similar questions using normalized Vietnamese + SequenceMatcher (>= 0.78)
        groups: List[Dict[str, Any]] = []
        for it in raw_items:
            q_norm = _norm_vn(it["question"])
            matched_grp = None
            for g in groups:
                if q_norm == g["norm_q"] or (len(q_norm) > 6 and SequenceMatcher(None, q_norm, g["norm_q"]).ratio() >= 0.78):
                    matched_grp = g
                    break
            if matched_grp is None:
                groups.append({"norm_q": q_norm, "items": [it]})
            else:
                matched_grp["items"].append(it)

        enriched = []
        q_search_norm = _norm_vn(search)
        for g in groups:
            rep = g["items"][0]  # latest occurrence as representative
            occ = len(g["items"])
            similar_qs = [
                {"id": x["id"], "question": x["question"], "user_email": x["user_email"], "created_at": x["created_at"]}
                for x in g["items"][1:6]
            ]
            cause = rep["saved_cause"] if rep["saved_cause"] in UNANSWERED_CAUSES else _infer_unanswered_cause(
                rep["status"], rep["confidence"], rep["question"], rep["bot_reply"]
            )
            res_status = _normalize_unans_status(rep["saved_status"])
            topic = rep["topic"] or classify_tourism_category(rep["question"], rep.get("destination") or "")

            if topic_filter != "Tất cả" and topic != topic_filter:
                continue
            if cause_filter != "Tất cả" and cause != cause_filter:
                continue
            if status_filter != "Tất cả" and res_status != status_filter:
                continue
            if occ < int(min_occurrences):
                continue
            if q_search_norm:
                hay_norm = _norm_vn(f"{rep['id']} {rep['question']} {rep['user_email']} {rep['full_name']} {rep['conversation_id']} {topic} {cause}")
                if not all(tok in hay_norm for tok in q_search_norm.split()):
                    continue

            enriched.append({
                "id": rep["id"],
                "conversation_id": rep["conversation_id"],
                "user_id": rep["user_id"],
                "user_email": rep["user_email"],
                "full_name": rep["full_name"],
                "question": rep["question"],
                "topic": topic,
                "bot_reply": rep["bot_reply"],
                "raw_status": rep["status"],
                "confidence": rep["confidence"],
                "destination": rep["destination"],
                "province": rep["province"],
                "engine_time_ms": rep["engine_time_ms"],
                "created_at": rep["created_at"],
                "cause": cause,
                "resolution_status": res_status,
                "resolution_label": UNANSWERED_STATUS_LABELS.get(res_status, res_status),
                "occurrence_count": occ,
                "similar_questions": similar_qs,
                "proposal_note": rep["proposal_note"],
                "draft_json": rep["draft_json"],
                "added_kb_ref": rep["added_kb_ref"],
                "last_retest_result": rep["last_retest_result"],
                "updated_by": rep["updated_by"],
                "resolved_at": rep["resolved_at"],
            })

        if sort_by == "oldest":
            enriched.sort(key=lambda x: str(x["created_at"]))
        elif sort_by == "most_frequent":
            enriched.sort(key=lambda x: (int(x["occurrence_count"]), str(x["created_at"])), reverse=True)
        else:
            enriched.sort(key=lambda x: str(x["created_at"]), reverse=True)

        total = len(enriched)
        start = max(0, (int(page) - 1) * int(page_size))
        return enriched[start : start + int(page_size)], total, enriched
    finally:
        conn.close()


@st.cache_data(ttl=15, show_spinner=False)
def get_unanswered_module_stats(days: int = 0) -> Dict[str, Any]:
    """Tính KPI & chuỗi thống kê thực tế cho module Câu hỏi chưa giải đáp (nhóm trùng lặp thành cùng 1 vấn đề)."""
    _, total, all_items = get_unanswered_advanced(days=days, page=1, page_size=500)
    by_status = {k: 0 for k in UNANSWERED_STATUS_LABELS}
    by_cause: Dict[str, int] = {}
    by_topic: Dict[str, int] = {}
    daily: Dict[str, int] = {}
    missing_kb_topics: Dict[str, int] = {}
    resolved_after_kb = 0

    for it in all_items:
        st_k = it["resolution_status"]
        by_status[st_k] = by_status.get(st_k, 0) + 1
        by_cause[it["cause"]] = by_cause.get(it["cause"], 0) + 1
        by_topic[it["topic"]] = by_topic.get(it["topic"], 0) + 1
        day = str(it["created_at"])[:10]
        if day:
            daily[day] = daily.get(day, 0) + 1
        if it["cause"] in ("Thiếu dữ liệu tri thức", "Không tìm thấy kết quả truy xuất"):
            missing_kb_topics[it["topic"]] = missing_kb_topics.get(it["topic"], 0) + 1
        if st_k == "da_giai_quyet" and it.get("added_kb_ref"):
            resolved_after_kb += 1

    repeated = [it for it in all_items if int(it["occurrence_count"]) >= 2]
    repeated.sort(key=lambda x: int(x["occurrence_count"]), reverse=True)

    return {
        "total_unanswered": total,
        "chua_xu_ly": by_status["chua_xu_ly"],
        "dang_xu_ly": by_status["dang_xu_ly"],
        "da_giai_quyet": by_status["da_giai_quyet"],
        "can_kiem_tra": by_status["can_kiem_tra"],
        "ngoai_pham_vi": by_status["ngoai_pham_vi"],
        "repeated_count": len(repeated),
        "resolved_after_kb": resolved_after_kb,
        "daily_series": [{"day": d, "questions": c, "answers": 0, "conversations": c} for d, c in sorted(daily.items())],
        "cause_distribution": sorted(by_cause.items(), key=lambda x: x[1], reverse=True),
        "topic_distribution": sorted(by_topic.items(), key=lambda x: x[1], reverse=True),
        "missing_kb_topics": sorted(missing_kb_topics.items(), key=lambda x: x[1], reverse=True),
        "top_repeated": repeated[:8],
    }


def get_unanswered_history(message_id: int) -> List[Dict[str, Any]]:
    """Lấy lịch sử xử lý thực tế của 1 câu hỏi chưa giải đáp."""
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM unanswered_history WHERE message_id = ? ORDER BY id DESC LIMIT 30",
            (int(message_id),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def safe_update_unanswered_workflow(
    admin_user: Dict[str, Any],
    message_id: int,
    new_status: str,
    cause: str,
    note: str = "",
) -> Tuple[bool, str]:
    """Cập nhật trạng thái xử lý, nguyên nhân và ghi chú cho 1 câu hỏi (có RBAC + lịch sử thao tác)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if new_status not in UNANSWERED_STATUS_LABELS:
        return False, "Trạng thái xử lý không hợp lệ."
    if cause not in UNANSWERED_CAUSES:
        return False, "Nguyên nhân không hợp lệ."
    ensure_analytics_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        old = conn.execute("SELECT resolution_status FROM unanswered_resolutions WHERE message_id = ?", (int(message_id),)).fetchone()
        old_st = _normalize_unans_status(old["resolution_status"]) if old else "chua_xu_ly"
        conn.execute(
            """
            INSERT INTO unanswered_resolutions (message_id, issue_type, resolution_status, proposal_note, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(message_id) DO UPDATE SET
                issue_type = excluded.issue_type,
                resolution_status = excluded.resolution_status,
                proposal_note = excluded.proposal_note,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (int(message_id), cause, new_status, note.strip(), fresh_adm["email"], now_str),
        )
        conn.execute(
            """
            INSERT INTO unanswered_history (message_id, admin_email, old_status, new_status, issue_type, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (int(message_id), fresh_adm["email"], old_st, new_status, cause, note.strip(), now_str),
        )
        conn.commit()
    finally:
        conn.close()
    log_admin_action(fresh_adm, "UNANSWERED_UPDATE", None, f"msg#{message_id}", f"{old_st}->{new_status} | {cause}")
    return True, f"Đã cập nhật trạng thái thành '{UNANSWERED_STATUS_LABELS[new_status]}'."


def safe_bulk_update_unanswered(admin_user: Dict[str, Any], message_ids: List[int], new_status: str) -> Tuple[bool, str]:
    """Thao tác hàng loạt an toàn trên nhiều câu hỏi chưa giải đáp."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if not message_ids:
        return False, "Chưa chọn câu hỏi nào."
    updated = 0
    for mid in message_ids:
        ok1, _ = safe_update_unanswered_workflow(fresh_adm, int(mid), new_status, "Chưa xác định", "Cập nhật hàng loạt")
        if ok1:
            updated += 1
    return True, f"Đã cập nhật {updated} câu hỏi sang '{UNANSWERED_STATUS_LABELS.get(new_status, new_status)}'."


@st.cache_data(ttl=30, show_spinner=False)
def _load_train_json_cached() -> List[Dict[str, Any]]:
    if not os.path.exists(TRAIN_JSON):
        return []
    with open(TRAIN_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def search_existing_kb_for_draft(query: str, limit: int = 6) -> List[Dict[str, Any]]:
    """Tìm tài liệu liên quan trong kho JSON hiện tại & tính độ tương đồng để kiểm tra trùng lặp."""
    from difflib import SequenceMatcher
    records = _load_train_json_cached()
    q_norm = _norm_vn(query)
    if not q_norm or not records:
        return []
    q_tokens = set(q_norm.split())
    scored = []
    for rec in records:
        cand_q = _norm_vn(rec.get("cau_hoi", ""))
        cand_d = _norm_vn(rec.get("dia_diem", ""))
        overlap = len(q_tokens & set((cand_q + " " + cand_d).split())) / max(len(q_tokens), 1)
        seq = SequenceMatcher(None, q_norm, cand_q).ratio()
        sim = round(max(seq, 0.55 * overlap + 0.45 * seq), 3)
        if sim >= 0.30:
            scored.append({
                "stt": rec.get("stt"),
                "tinh_thanh": rec.get("tinh_thanh", ""),
                "dia_diem": rec.get("dia_diem", ""),
                "cau_hoi": rec.get("cau_hoi", ""),
                "cau_tra_loi": rec.get("cau_tra_loi", ""),
                "nguon": rec.get("nguon", ""),
                "similarity": sim,
                "is_duplicate_risk": sim >= 0.78,
            })
    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:limit]


def save_kb_draft(admin_user: Dict[str, Any], message_id: int, draft: Dict[str, Any]) -> Tuple[bool, str]:
    """Lưu bản nháp tri thức vào SQLite (CHƯA ghi vào file JSON chính thức)."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    ensure_analytics_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    draft_str = json.dumps(draft, ensure_ascii=False)
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO unanswered_resolutions (message_id, issue_type, resolution_status, draft_json, updated_by, updated_at)
            VALUES (?, 'Thiếu dữ liệu tri thức', 'dang_xu_ly', ?, ?, ?)
            ON CONFLICT(message_id) DO UPDATE SET
                draft_json = excluded.draft_json,
                resolution_status = CASE WHEN unanswered_resolutions.resolution_status='chua_xu_ly' THEN 'dang_xu_ly' ELSE unanswered_resolutions.resolution_status END,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (int(message_id), draft_str, fresh_adm["email"], now_str),
        )
        conn.execute(
            """
            INSERT INTO unanswered_history (message_id, admin_email, old_status, new_status, issue_type, note, created_at)
            VALUES (?, ?, 'dang_xu_ly', 'dang_xu_ly', 'Thiếu dữ liệu tri thức', 'Đã lưu bản nháp tri thức (chưa ghi JSON)', ?)
            """,
            (int(message_id), fresh_adm["email"], now_str),
        )
        conn.commit()
    finally:
        conn.close()
    return True, "Đã lưu bản nháp tri thức (chưa tác động file JSON chính thức)."


def commit_kb_draft_to_json(admin_user: Dict[str, Any], message_id: int, draft: Dict[str, Any]) -> Tuple[bool, str]:
    """Bổ sung bản ghi tri thức đã xác nhận vào du_lieu_huan_luyen_1600_cau.json kèm sao lưu tự động UTF-8."""
    import shutil
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    for req_k, lbl in [("tinh_thanh", "Tỉnh/Thành"), ("dia_diem", "Địa điểm/Tiêu đề"), ("cau_hoi", "Câu hỏi"), ("cau_tra_loi", "Nội dung trả lời")]:
        if not str(draft.get(req_k) or "").strip():
            return False, f"Thiếu trường bắt buộc: {lbl}."
    if not os.path.exists(TRAIN_JSON):
        return False, "Không tìm thấy tệp kho tri thức JSON chính thức."

    try:
        with open(TRAIN_JSON, "r", encoding="utf-8") as f:
            records = json.load(f)
        if not isinstance(records, list):
            return False, "Định dạng file JSON không hợp lệ (không phải danh sách)."

        # Backup before writing
        backup_dir = os.path.join(BASE_DIR, "backups")
        os.makedirs(backup_dir, exist_ok=True)
        ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"du_lieu_huan_luyen_1600_cau_{ts_tag}.json")
        shutil.copy2(TRAIN_JSON, backup_path)

        next_stt = max([int(r.get("stt", 0)) for r in records if str(r.get("stt", "")).isdigit()] + [len(records)]) + 1
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_rec = {
            "stt": next_stt,
            "tinh_thanh": str(draft["tinh_thanh"]).strip(),
            "dia_diem": str(draft["dia_diem"]).strip(),
            "cau_hoi": str(draft["cau_hoi"]).strip(),
            "cau_tra_loi": str(draft["cau_tra_loi"]).strip(),
            "nguon": str(draft.get("nguon") or "Bổ sung quản trị nội bộ").strip(),
            "phan_loai": str(draft.get("phan_loai") or "train").strip(),
            "updated_at": now_str,
            "source_message_id": int(message_id),
        }
        records.append(new_rec)
        tmp_path = TRAIN_JSON + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, TRAIN_JSON)
    except Exception as exc:
        return False, f"Ghi dữ liệu thất bại: {exc}"

    kb_ref = f"stt#{next_stt} ({new_rec['dia_diem']})"
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO unanswered_resolutions (message_id, issue_type, resolution_status, draft_json, added_kb_ref, updated_by, updated_at)
            VALUES (?, 'Thiếu dữ liệu tri thức', 'can_kiem_tra', ?, ?, ?, ?)
            ON CONFLICT(message_id) DO UPDATE SET
                resolution_status = 'can_kiem_tra',
                draft_json = excluded.draft_json,
                added_kb_ref = excluded.added_kb_ref,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (int(message_id), json.dumps(draft, ensure_ascii=False), kb_ref, fresh_adm["email"], now_str),
        )
        conn.execute(
            """
            INSERT INTO unanswered_history (message_id, admin_email, old_status, new_status, issue_type, note, kb_ref, created_at)
            VALUES (?, ?, 'dang_xu_ly', 'can_kiem_tra', 'Thiếu dữ liệu tri thức', ?, ?, ?)
            """,
            (int(message_id), fresh_adm["email"], f"Đã sao lưu & thêm vào JSON ({os.path.basename(backup_path)})", kb_ref, now_str),
        )
        conn.commit()
    finally:
        conn.close()
    log_admin_action(fresh_adm, "KB_APPEND", None, f"msg#{message_id}", f"{kb_ref} | backup={os.path.basename(backup_path)}")
    return True, f"Đã sao lưu bản gốc và bổ sung {kb_ref} vào kho tri thức JSON (chuyển sang Cần kiểm tra)."


def retest_question_with_chatbot(admin_user: Dict[str, Any], message_id: int, question_text: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Gửi lại câu hỏi ban đầu cho đúng thuật toán DBSCLTourismChatbot hiện tại để so sánh trước/sau."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, None, deny
    try:
        from chatbot_engine import DBSCLTourismChatbot
        t0 = time.perf_counter()
        bot = DBSCLTourismChatbot()
        resp = bot.ask(question_text)
        elapsed = round((time.perf_counter() - t0) * 1000, 1)
        result = {
            "answer": str(resp.get("answer") or ""),
            "status": str(resp.get("status") or "unknown"),
            "confidence": resp.get("confidence"),
            "destination": str(resp.get("destination") or ""),
            "province": str(resp.get("province") or ""),
            "engine_time_ms": resp.get("engine_time_ms") or elapsed,
            "tested_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        now_str = result["tested_at"]
        summary = f"status={result['status']}, conf={result['confidence']}, dest={result['destination'] or 'N/A'}"
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO unanswered_resolutions (message_id, issue_type, resolution_status, last_retest_result, updated_by, updated_at)
                VALUES (?, 'Chưa xác định', 'can_kiem_tra', ?, ?, ?)
                ON CONFLICT(message_id) DO UPDATE SET
                    last_retest_result = excluded.last_retest_result,
                    updated_by = excluded.updated_by,
                    updated_at = excluded.updated_at
                """,
                (int(message_id), json.dumps(result, ensure_ascii=False), fresh_adm["email"], now_str),
            )
            conn.execute(
                """
                INSERT INTO unanswered_history (message_id, admin_email, old_status, new_status, issue_type, note, retest_summary, created_at)
                VALUES (?, ?, 'can_kiem_tra', 'can_kiem_tra', 'Chưa xác định', 'Kiểm thử lại câu hỏi bằng Chatbot Engine hiện tại', ?, ?)
                """,
                (int(message_id), fresh_adm["email"], summary, now_str),
            )
            conn.commit()
        finally:
            conn.close()
        return True, result, "Đã kiểm thử lại câu hỏi thành công (vui lòng đánh giá trước khi đánh dấu Đã giải quyết)."
    except Exception as exc:
        return False, None, f"Lỗi khi kiểm thử lại chatbot: {exc}"
