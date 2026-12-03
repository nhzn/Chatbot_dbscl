# -*- coding: utf-8 -*-
"""
Dịch vụ Nhật ký & Bảo mật (Security, Audit, Alerts & System Backup/Restore) – 100% Offline
------------------------------------------------------------------------------------------
- Tận dụng trực tiếp users, login_logs, admin_audit_logs trong users.db (không tạo hệ thống auth thứ hai).
- Ghi nhận cảnh báo bảo mật thực tế trong bảng security_alerts (không tạo cảnh báo giả).
- Sao lưu toàn hệ thống dạng ZIP có SHA-256 manifest + SQLite live backup + kiểm tra toàn vẹn + khôi phục an toàn.
- Kiểm tra quyền RBAC tại Backend cho mọi thao tác quản trị, ẩn tuyệt đối mật khẩu/hash/token/cookie.
"""

import os
import io
import csv
import json
import shutil
import hashlib
import zipfile
import sqlite3
import tempfile
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import streamlit as st

from analytics_service import (
    BASE_DIR,
    DB_PATH,
    TRAIN_JSON,
    require_admin_backend,
    log_admin_action,
    ensure_analytics_tables,
)

SYS_BACKUP_DIR = os.path.join(BASE_DIR, "system_backups")
CHAT_HISTORY_JSON = os.path.join(BASE_DIR, "chat_history.json")
FAISS_META_JSON = os.path.join(BASE_DIR, "faiss_index", "index_meta.json")

# 7 module quản trị chuẩn khớp kiến trúc Admin Panel
ADMIN_PERMISSION_MATRIX = [
    {"module": "1. Tổng quan Dashboard", "key": "overview", "admin": True, "user": False, "scope": "Xem KPI & phân tích hệ thống"},
    {"module": "2. Quản lý người dùng", "key": "users", "admin": True, "user": False, "scope": "CRUD tài khoản, khóa/mở, phân quyền"},
    {"module": "3. Quản lý hội thoại", "key": "conversations", "admin": True, "user": False, "scope": "Xem lịch sử hội thoại & quản trị dữ liệu"},
    {"module": "4. Câu hỏi chưa giải đáp", "key": "unanswered", "admin": True, "user": False, "scope": "Phân loại, đề xuất & bổ sung tri thức"},
    {"module": "5. Quản lý kho tri thức", "key": "knowledge", "admin": True, "user": False, "scope": "CRUD JSON, kiểm tra chất lượng & đồng bộ RAG"},
    {"module": "6. Giám sát Chatbot AI", "key": "rag", "admin": True, "user": False, "scope": "Telemetry pipeline, retrieval, lỗi AI & kiểm thử"},
    {"module": "7. Nhật ký & Bảo mật", "key": "logs", "admin": True, "user": False, "scope": "Audit log chỉ đọc, cảnh báo & sao lưu/khôi phục"},
]

RBAC_GUARD_RULES = [
    "Xác thực trực tiếp role='admin' và is_active=1 từ bảng users ở tầng Backend (require_admin_backend).",
    "Mọi yêu cầu trái quyền của User thường đều bị chặn tại Backend và ghi nhận sự kiện ACCESS_DENIED.",
    "User thường không thể tự nâng quyền hoặc gọi trực tiếp các hàm quản trị Backend.",
    "Chặn vô hiệu hóa hoặc hạ quyền Quản trị viên đang hoạt động cuối cùng trong hệ thống.",
    "Chặn Quản trị viên tự khóa hoặc tự hạ quyền chính mình để tránh mất kiểm soát hệ thống.",
    "Nhật ký kiểm toán (Audit Log) và nhật ký đăng nhập ở chế độ chỉ đọc (Immutable) — không có chức năng sửa/xóa.",
]


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_security_tables():
    ensure_analytics_tables()
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS security_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_code TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'Trung bình',
                account_email TEXT,
                source_event_ref TEXT UNIQUE,
                description TEXT NOT NULL,
                resolution_status TEXT NOT NULL DEFAULT 'chua_xu_ly',
                resolution_note TEXT,
                resolved_by TEXT,
                resolved_at TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sec_alert_time ON security_alerts(created_at, resolution_status)")
        conn.commit()
    finally:
        conn.close()


ensure_security_tables()


def record_logout_event(user_dict: Optional[Dict[str, Any]]):
    """Ghi nhận sự kiện đăng xuất thực tế vào bảng login_logs (không lưu token/cookie)."""
    if not user_dict or not user_dict.get("email"):
        return
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO login_logs (email, status, ip_address, user_agent, created_at) VALUES (?, ?, ?, ?, ?)",
            (str(user_dict["email"]), "Đăng xuất", "127.0.0.1", "Streamlit Local Session", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def _is_login_success(status: str) -> bool:
    s = str(status or "").lower()
    return "thành công" in s or "success" in s


def _is_login_failed(status: str) -> bool:
    s = str(status or "").lower()
    return any(k in s for k in ("thất bại", "sai", "khóa", "từ chối", "fail", "locked", "denied"))


def _classify_login_status(status: str) -> str:
    s = str(status or "").lower()
    if "đăng xuất" in s or "logout" in s:
        return "Đăng xuất"
    if "hết hạn" in s or "expired" in s:
        return "Phiên hết hạn"
    if "từ chối" in s or "denied" in s:
        return "Truy cập bị từ chối"
    if _is_login_failed(s):
        return "Thất bại"
    if _is_login_success(s):
        return "Thành công"
    return str(status or "Khác")


# ================= E. ĐỒNG BỘ CẢNH BÁO BẢO MẬT TỪ SỰ KIỆN THỰC TẾ =================
def sync_real_security_alerts() -> int:
    """
    Quét login_logs và admin_audit_logs thực tế để sinh cảnh báo bảo mật (idempotent qua source_event_ref).
    KHÔNG bao giờ sinh cảnh báo giả; luôn nêu rõ 'Cảnh báo cần kiểm tra'.
    """
    ensure_security_tables()
    created_cnt = 0
    conn = _get_conn()
    try:
        cur = conn.cursor()

        # 1. Đăng nhập thất bại liên tiếp (>= 3 lần trong 15 phút cùng 1 email)
        fail_rows = cur.execute(
            "SELECT id, email, status, created_at FROM login_logs ORDER BY id DESC LIMIT 300"
        ).fetchall()
        by_email: Dict[str, List[Tuple[int, datetime, str]]] = {}
        for r in fail_rows:
            if _is_login_failed(r["status"]):
                try:
                    dt = datetime.strptime(str(r["created_at"])[:19], "%Y-%m-%d %H:%M:%S")
                except Exception:
                    continue
                by_email.setdefault(str(r["email"]), []).append((int(r["id"]), dt, str(r["status"])))

        for email, items in by_email.items():
            items.sort(key=lambda x: x[1])
            for i in range(len(items)):
                window = [x for x in items[i:] if (x[1] - items[i][1]).total_seconds() <= 900]
                if len(window) >= 3:
                    ref = f"login_fail_burst:{email}:{window[-1][0]}"
                    code = f"SEC-LGN-{window[-1][0]}"
                    desc = (
                        f"Cảnh báo cần kiểm tra: Tài khoản {email} có {len(window)} lần đăng nhập thất bại "
                        f"trong vòng 15 phút (lần gần nhất: {window[-1][2]}). Không tự kết luận tấn công từ một dấu hiệu đơn lẻ."
                    )
                    res = cur.execute(
                        """
                        INSERT OR IGNORE INTO security_alerts
                        (alert_code, alert_type, severity, account_email, source_event_ref, description, resolution_status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, 'chua_xu_ly', ?)
                        """,
                        (code, "Đăng nhập thất bại liên tiếp", "Cao", email, ref, desc, window[-1][1].strftime("%Y-%m-%d %H:%M:%S")),
                    )
                    if res.rowcount:
                        created_cnt += 1
                    break

        # 2. Sự kiện từ admin_audit_logs: ACCESS_DENIED, ROLE/STATUS change, CRITICAL DATA OPS
        aud_rows = cur.execute(
            "SELECT id, event_id, admin_email, action, target_email, detail, created_at FROM admin_audit_logs ORDER BY id DESC LIMIT 300"
        ).fetchall()
        denied_by_email: Dict[str, List[Any]] = {}
        for a in aud_rows:
            act = str(a["action"] or "").upper()
            aid = int(a["id"])
            ts = str(a["created_at"])
            actor = str(a["admin_email"] or "unknown")
            tgt = str(a["target_email"] or "")
            det = str(a["detail"] or "")

            if act == "ACCESS_DENIED":
                denied_by_email.setdefault(actor, []).append(a)
                ref = f"audit_denied:{aid}"
                code = f"SEC-ACL-{aid}"
                desc = f"Cảnh báo cần kiểm tra: Truy cập trái quyền bị chặn đối với tài khoản {actor} ({det})."
                res = cur.execute(
                    """
                    INSERT OR IGNORE INTO security_alerts
                    (alert_code, alert_type, severity, account_email, source_event_ref, description, resolution_status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'chua_xu_ly', ?)
                    """,
                    (code, "Truy cập trái quyền", "Cao", actor, ref, desc, ts),
                )
                if res.rowcount:
                    created_cnt += 1

            elif any(k in act for k in ("ROLE", "LOCK", "TOGGLE_STATUS", "BULK_STATUS", "RESET_PASSWORD")):
                ref = f"audit_priv:{aid}"
                code = f"SEC-PRV-{aid}"
                desc = f"Cảnh báo cần kiểm tra: Thay đổi quyền/trạng thái tài khoản ({act}) bởi {actor} trên {tgt or 'hệ thống'} — {det}."
                res = cur.execute(
                    """
                    INSERT OR IGNORE INTO security_alerts
                    (alert_code, alert_type, severity, account_email, source_event_ref, description, resolution_status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'chua_xu_ly', ?)
                    """,
                    (code, "Thay đổi vai trò / quyền hạn", "Trung bình", tgt or actor, ref, desc, ts),
                )
                if res.rowcount:
                    created_cnt += 1

            elif act in ("KB_DELETE", "KB_RESTORE", "SYS_RESTORE", "CONV_DELETE"):
                ref = f"audit_crit:{aid}"
                code = f"SEC-DAT-{aid}"
                desc = f"Cảnh báo cần kiểm tra: Thao tác dữ liệu quan trọng ({act}) bởi {actor} trên {tgt} — {det}."
                res = cur.execute(
                    """
                    INSERT OR IGNORE INTO security_alerts
                    (alert_code, alert_type, severity, account_email, source_event_ref, description, resolution_status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'chua_xu_ly', ?)
                    """,
                    (code, "Thao tác dữ liệu quan trọng", "Trung bình", actor, ref, desc, ts),
                )
                if res.rowcount:
                    created_cnt += 1

        conn.commit()
        return created_cnt
    finally:
        conn.close()


# ================= A. TỔNG QUAN BẢO MẬT =================
@st.cache_data(ttl=12, show_spinner=False)
def get_security_overview_bundle(start_dt: str, end_dt: str) -> Dict[str, Any]:
    sync_real_security_alerts()
    conn = _get_conn()
    try:
        logins = [
            dict(r) for r in conn.execute(
                "SELECT id, email, status, ip_address, user_agent, created_at FROM login_logs WHERE created_at >= ? AND created_at <= ? ORDER BY id DESC LIMIT 500",
                (start_dt, end_dt),
            ).fetchall()
        ]
        audits = [
            dict(r) for r in conn.execute(
                "SELECT * FROM admin_audit_logs WHERE created_at >= ? AND created_at <= ? ORDER BY id DESC LIMIT 500",
                (start_dt, end_dt),
            ).fetchall()
        ]
        alerts = [
            dict(r) for r in conn.execute(
                "SELECT * FROM security_alerts WHERE created_at >= ? AND created_at <= ? ORDER BY id DESC LIMIT 300",
                (start_dt, end_dt),
            ).fetchall()
        ]
    finally:
        conn.close()

    login_succ = sum(1 for lg in logins if _classify_login_status(lg["status"]) == "Thành công")
    login_fail = sum(1 for lg in logins if _classify_login_status(lg["status"]) == "Thất bại")
    access_denied = sum(1 for a in audits if str(a.get("action") or "").upper() == "ACCESS_DENIED")
    admin_ops = sum(1 for a in audits if str(a.get("action") or "").upper() != "ACCESS_DENIED")
    unresolved_alerts = sum(1 for al in alerts if al.get("resolution_status") != "da_xu_ly")
    total_activities = len(logins) + len(audits)

    # Chuỗi hoạt động theo ngày
    day_map: Dict[str, Dict[str, Any]] = {}
    for lg in logins:
        d = str(lg["created_at"])[:10]
        day_map.setdefault(d, {"day": d, "questions": 0, "answers": 0, "conversations": 0})
        day_map[d]["questions"] += 1
        if _classify_login_status(lg["status"]) == "Thành công":
            day_map[d]["answers"] += 1
    for au in audits:
        d = str(au["created_at"])[:10]
        day_map.setdefault(d, {"day": d, "questions": 0, "answers": 0, "conversations": 0})
        day_map[d]["questions"] += 1
        day_map[d]["conversations"] += 1
    activity_series = [day_map[d] for d in sorted(day_map.keys())]

    event_distribution = [
        (lbl, cnt) for lbl, cnt in [
            ("Đăng nhập thành công", login_succ),
            ("Đăng nhập thất bại", login_fail),
            ("Thao tác quản trị", admin_ops),
            ("Truy cập bị từ chối", access_denied),
        ] if cnt > 0
    ]

    # Sự kiện bảo mật gần đây (hợp nhất audits + failed logins)
    recent_sec = []
    for a in audits[:15]:
        recent_sec.append({
            "created_at": a["created_at"],
            "actor": a.get("admin_email") or "system",
            "action": a.get("action") or "ADMIN",
            "detail": f"{a.get('target_email') or ''} • {a.get('detail') or ''}".strip(" •"),
            "is_warn": str(a.get("action") or "").upper() == "ACCESS_DENIED" or a.get("result") == "Thất bại",
        })
    for lg in logins[:15]:
        cls_l = _classify_login_status(lg["status"])
        if cls_l != "Thành công":
            recent_sec.append({
                "created_at": lg["created_at"],
                "actor": lg["email"],
                "action": f"Đăng nhập ({cls_l})",
                "detail": f"{lg['status']} • IP {lg.get('ip_address') or '127.0.0.1'}",
                "is_warn": cls_l in ("Thất bại", "Truy cập bị từ chối"),
            })
    recent_sec.sort(key=lambda x: str(x["created_at"]), reverse=True)

    return {
        "total_activities": total_activities,
        "login_success": login_succ,
        "login_failed": login_fail,
        "admin_actions": admin_ops,
        "access_denied": access_denied,
        "unresolved_alerts": unresolved_alerts,
        "activity_series": activity_series,
        "event_distribution": event_distribution,
        "login_breakdown": [(k, v) for k, v in [("Đăng nhập thành công", login_succ), ("Đăng nhập thất bại", login_fail)] if v > 0],
        "recent_events": recent_sec[:12],
        "attention_alerts": [al for al in alerts if al.get("resolution_status") != "da_xu_ly"][:8],
    }


# ================= B. NHẬT KÝ HOẠT ĐỘNG (AUDIT LOG – CHỈ ĐỌC) =================
def get_audit_logs_paginated(
    start_dt: str,
    end_dt: str,
    search: str = "",
    actor: str = "Tất cả",
    action: str = "Tất cả",
    target_type: str = "Tất cả",
    result_filter: str = "Tất cả",
    page: int = 1,
    page_size: int = 12,
) -> Tuple[List[Dict[str, Any]], int, Dict[str, List[str]]]:
    ensure_security_tables()
    conn = _get_conn()
    try:
        actors = [r[0] for r in conn.execute("SELECT DISTINCT admin_email FROM admin_audit_logs WHERE admin_email IS NOT NULL AND admin_email != '' ORDER BY admin_email").fetchall()]
        actions = [r[0] for r in conn.execute("SELECT DISTINCT action FROM admin_audit_logs WHERE action IS NOT NULL ORDER BY action").fetchall()]

        where = ["created_at >= ?", "created_at <= ?"]
        params: List[Any] = [start_dt, end_dt]
        if actor != "Tất cả":
            where.append("admin_email = ?")
            params.append(actor)
        if action != "Tất cả":
            where.append("action = ?")
            params.append(action)
        if target_type != "Tất cả":
            where.append("COALESCE(target_type, 'user') = ?")
            params.append(target_type)
        if result_filter != "Tất cả":
            where.append("COALESCE(result, 'Thành công') = ?")
            params.append(result_filter)
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(COALESCE(event_id,'') LIKE ? OR admin_email LIKE ? OR action LIKE ? OR COALESCE(target_email,'') LIKE ? OR COALESCE(detail,'') LIKE ?)")
            params.extend([like, like, like, like, like])

        w_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) FROM admin_audit_logs WHERE {w_sql}", params).fetchone()[0]
        offset = max(0, (int(page) - 1) * int(page_size))
        rows = [
            dict(r) for r in conn.execute(
                f"SELECT * FROM admin_audit_logs WHERE {w_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [int(page_size), offset],
            ).fetchall()
        ]
        for r in rows:
            if not r.get("event_id"):
                r["event_id"] = f"EVT-LEGACY-{r['id']:04d}"
            if not r.get("actor_role"):
                r["actor_role"] = "admin"
            if not r.get("target_type"):
                r["target_type"] = "user"
            if not r.get("result"):
                r["result"] = "Thất bại" if str(r.get("action") or "").upper() == "ACCESS_DENIED" else "Thành công"
        return rows, int(total), {"actors": actors, "actions": actions}
    finally:
        conn.close()


def export_audit_logs_csv(rows: List[Dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Mã sự kiện", "Người thực hiện", "Vai trò", "Hành động", "Loại đối tượng", "Đối tượng", "Kết quả", "Mô tả", "Trước", "Sau", "Thời gian"])
    for r in rows:
        w.writerow([
            r.get("event_id", ""),
            r.get("admin_email", ""),
            r.get("actor_role", ""),
            r.get("action", ""),
            r.get("target_type", ""),
            r.get("target_email", ""),
            r.get("result", ""),
            r.get("detail", ""),
            r.get("before_value", ""),
            r.get("after_value", ""),
            r.get("created_at", ""),
        ])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


# ================= C. NHẬT KÝ ĐĂNG NHẬP =================
def get_login_logs_paginated(
    start_dt: str,
    end_dt: str,
    search: str = "",
    status_filter: str = "Tất cả",
    page: int = 1,
    page_size: int = 12,
) -> Tuple[List[Dict[str, Any]], int]:
    ensure_security_tables()
    conn = _get_conn()
    try:
        rows = [
            dict(r) for r in conn.execute(
                """
                SELECT l.id, l.email, l.status, l.ip_address, l.user_agent, l.created_at,
                       u.id AS user_id, COALESCE(u.role, 'unknown') AS user_role, u.full_name
                FROM login_logs l
                LEFT JOIN users u ON LOWER(u.email) = LOWER(l.email)
                WHERE l.created_at >= ? AND l.created_at <= ?
                ORDER BY l.id DESC LIMIT 1000
                """,
                (start_dt, end_dt),
            ).fetchall()
        ]
    finally:
        conn.close()

    q_low = search.strip().lower()
    filtered = []
    for r in rows:
        cls = _classify_login_status(r["status"])
        r["status_class"] = cls
        r["session_ref"] = f"SES-{r['id']:05d}"
        if status_filter != "Tất cả" and cls != status_filter:
            continue
        if q_low and q_low not in f"{r['email']} {r['status']} {r.get('ip_address') or ''}".lower():
            continue
        filtered.append(r)

    total = len(filtered)
    start = max(0, (int(page) - 1) * int(page_size))
    return filtered[start : start + int(page_size)], total


# ================= D. PHÂN QUYỀN & KIỂM SOÁT TRUY CẬP =================
def get_rbac_matrix_and_history() -> Dict[str, Any]:
    ensure_security_tables()
    conn = _get_conn()
    try:
        role_counts = {
            r["role"]: {"total": r["total"], "active": r["active"]}
            for r in conn.execute(
                "SELECT role, COUNT(*) AS total, SUM(CASE WHEN is_active=1 THEN 1 ELSE 0 END) AS active FROM users GROUP BY role"
            ).fetchall()
        }
        role_history = [
            dict(r) for r in conn.execute(
                """
                SELECT * FROM admin_audit_logs
                WHERE UPPER(action) LIKE '%ROLE%' OR UPPER(action) LIKE '%LOCK%' OR UPPER(action) LIKE '%STATUS%'
                ORDER BY id DESC LIMIT 25
                """
            ).fetchall()
        ]
        denied_history = [
            dict(r) for r in conn.execute(
                "SELECT * FROM admin_audit_logs WHERE UPPER(action) = 'ACCESS_DENIED' ORDER BY id DESC LIMIT 25"
            ).fetchall()
        ]
    finally:
        conn.close()

    return {
        "roles": [
            {
                "role": "admin",
                "label": "Quản trị viên (Admin)",
                "total": role_counts.get("admin", {}).get("total", 0),
                "active": role_counts.get("admin", {}).get("active", 0),
                "scope": "Toàn quyền truy cập 7 phân khu Admin Panel & Chatbot",
            },
            {
                "role": "user",
                "label": "Người dùng (User)",
                "total": role_counts.get("user", {}).get("total", 0),
                "active": role_counts.get("user", {}).get("active", 0),
                "scope": "Chỉ sử dụng giao diện Chatbot du lịch ĐBSCL & lịch sử cá nhân",
            },
        ],
        "permissions": ADMIN_PERMISSION_MATRIX,
        "guard_rules": RBAC_GUARD_RULES,
        "role_history": role_history,
        "denied_history": denied_history,
    }


# ================= E. CẢNH BÁO BẢO MẬT (TRUY VẤN & XỬ LÝ) =================
def get_security_alerts_paginated(
    start_dt: str,
    end_dt: str,
    search: str = "",
    severity: str = "Tất cả",
    res_status: str = "Tất cả",
    page: int = 1,
    page_size: int = 10,
) -> Tuple[List[Dict[str, Any]], int]:
    sync_real_security_alerts()
    conn = _get_conn()
    try:
        where = ["created_at >= ?", "created_at <= ?"]
        params: List[Any] = [start_dt, end_dt]
        if severity != "Tất cả":
            where.append("severity = ?")
            params.append(severity)
        if res_status != "Tất cả":
            where.append("resolution_status = ?")
            params.append(res_status)
        if search.strip():
            like = f"%{search.strip()}%"
            where.append("(alert_code LIKE ? OR alert_type LIKE ? OR COALESCE(account_email,'') LIKE ? OR description LIKE ?)")
            params.extend([like, like, like, like])
        w_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) FROM security_alerts WHERE {w_sql}", params).fetchone()[0]
        offset = max(0, (int(page) - 1) * int(page_size))
        rows = [
            dict(r) for r in conn.execute(
                f"SELECT * FROM security_alerts WHERE {w_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [int(page_size), offset],
            ).fetchall()
        ]
        return rows, int(total)
    finally:
        conn.close()


def update_security_alert_backend(
    admin_user: Dict[str, Any],
    alert_id: int,
    new_status: str,
    resolution_note: str,
) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    if new_status not in ("chua_xu_ly", "dang_xu_ly", "da_xu_ly"):
        return False, "Trạng thái cảnh báo không hợp lệ."
    ensure_security_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn()
    try:
        row = conn.execute("SELECT alert_code, alert_type, resolution_status FROM security_alerts WHERE id=?", (int(alert_id),)).fetchone()
        if not row:
            return False, f"Không tìm thấy cảnh báo #{alert_id}."
        old_st = row["resolution_status"]
        conn.execute(
            """
            UPDATE security_alerts
            SET resolution_status=?, resolution_note=?, resolved_by=?, resolved_at=?
            WHERE id=?
            """,
            (new_status, str(resolution_note or "").strip()[:500], fresh_adm["email"], now_str, int(alert_id)),
        )
        conn.commit()
    finally:
        conn.close()

    log_admin_action(
        fresh_adm,
        "SEC_ALERT_UPDATE",
        None,
        str(row["alert_code"]),
        f"{row['alert_type']}: {resolution_note[:140]}",
        target_type="security",
        result="Thành công",
        before_value=str(old_st),
        after_value=new_status,
    )
    st.cache_data.clear()
    return True, f"Đã cập nhật cảnh báo {row['alert_code']} -> {new_status}."


# ================= F. SAO LƯU & KHÔI PHỤC TOÀN HỆ THỐNG (ZIP + SHA-256) =================
def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _create_zip_snapshot(prefix: str, actor_email: str, note: str = "") -> Tuple[bool, str, Optional[str]]:
    os.makedirs(SYS_BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
    zname = f"{prefix}_{ts}.zip"
    zpath = os.path.join(SYS_BACKUP_DIR, zname)

    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_files: Dict[str, Dict[str, Any]] = {}
        staged_paths: List[Tuple[str, str]] = []

        # 1. Kho tri thức JSON
        if os.path.exists(TRAIN_JSON):
            with open(TRAIN_JSON, "r", encoding="utf-8") as f:
                kb_data = json.load(f)
            if not isinstance(kb_data, list):
                return False, "File JSON kho tri thức không hợp lệ.", None
            dst_kb = os.path.join(tmpdir, "du_lieu_huan_luyen_1600_cau.json")
            shutil.copy2(TRAIN_JSON, dst_kb)
            manifest_files["du_lieu_huan_luyen_1600_cau.json"] = {
                "sha256": _sha256_file(dst_kb),
                "size_bytes": os.path.getsize(dst_kb),
                "records": len(kb_data),
            }
            staged_paths.append((dst_kb, "du_lieu_huan_luyen_1600_cau.json"))

        # 2. SQLite users.db (dùng sqlite3.Connection.backup để an toàn tuyệt đối khi DB đang chạy)
        if os.path.exists(DB_PATH):
            dst_db = os.path.join(tmpdir, "users.db")
            src_c = sqlite3.connect(DB_PATH, timeout=15)
            dst_c = sqlite3.connect(dst_db)
            try:
                src_c.backup(dst_c)
                u_cnt = dst_c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                c_cnt = dst_c.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
                m_cnt = dst_c.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            finally:
                dst_c.close()
                src_c.close()
            manifest_files["users.db"] = {
                "sha256": _sha256_file(dst_db),
                "size_bytes": os.path.getsize(dst_db),
                "users": u_cnt,
                "conversations": c_cnt,
                "messages": m_cnt,
            }
            staged_paths.append((dst_db, "users.db"))

        # 3. Lịch sử hội thoại JSON (nếu có)
        if os.path.exists(CHAT_HISTORY_JSON):
            dst_ch = os.path.join(tmpdir, "chat_history.json")
            shutil.copy2(CHAT_HISTORY_JSON, dst_ch)
            manifest_files["chat_history.json"] = {
                "sha256": _sha256_file(dst_ch),
                "size_bytes": os.path.getsize(dst_ch),
            }
            staged_paths.append((dst_ch, "chat_history.json"))

        manifest = {
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "created_by": actor_email,
            "note": str(note or "").strip()[:200],
            "files": manifest_files,
        }
        m_path = os.path.join(tmpdir, "manifest.json")
        with open(m_path, "w", encoding="utf-8") as mf:
            json.dump(manifest, mf, ensure_ascii=False, indent=2)

        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(m_path, "manifest.json")
            for src_p, arc_name in staged_paths:
                zf.write(src_p, arc_name)

    return True, f"Đã tạo bản sao lưu toàn hệ thống: {zname}", zname


def create_system_backup_backend(admin_user: Dict[str, Any], note: str = "") -> Tuple[bool, str, Optional[str]]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny, None
    ok_b, msg_b, zname = _create_zip_snapshot("system_backup", fresh_adm["email"], note=note)
    if ok_b and zname:
        log_admin_action(
            fresh_adm,
            "SYS_BACKUP",
            None,
            zname,
            f"Sao lưu toàn hệ thống (JSON + SQLite + Chat History){' • ' + note if note else ''}",
            target_type="system",
            result="Thành công",
        )
        st.cache_data.clear()
    return ok_b, msg_b, zname


def list_system_backups() -> List[Dict[str, Any]]:
    if not os.path.exists(SYS_BACKUP_DIR):
        return []
    out = []
    for fn in sorted(os.listdir(SYS_BACKUP_DIR), reverse=True):
        if not fn.endswith(".zip"):
            continue
        fp = os.path.join(SYS_BACKUP_DIR, fn)
        st_i = os.stat(fp)
        manifest = {}
        try:
            with zipfile.ZipFile(fp, "r") as zf:
                if "manifest.json" in zf.namelist():
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        except Exception:
            pass
        files_meta = manifest.get("files") or {}
        out.append({
            "filename": fn,
            "path": fp,
            "size_kb": round(st_i.st_size / 1024, 1),
            "created_at": manifest.get("created_at") or datetime.fromtimestamp(st_i.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "created_by": manifest.get("created_by") or "admin",
            "note": manifest.get("note") or "",
            "file_count": len(files_meta),
            "kb_records": (files_meta.get("du_lieu_huan_luyen_1600_cau.json") or {}).get("records"),
            "users_count": (files_meta.get("users.db") or {}).get("users"),
        })
    return out[:25]


def verify_system_backup_integrity(filename: str) -> Tuple[bool, str, Dict[str, Any]]:
    safe_name = os.path.basename(filename)
    zpath = os.path.join(SYS_BACKUP_DIR, safe_name)
    if not os.path.exists(zpath):
        return False, "Không tìm thấy tệp sao lưu.", {}
    try:
        with zipfile.ZipFile(zpath, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                return False, f"Tệp ZIP bị hỏng tại: {bad}", {}
            if "manifest.json" not in zf.namelist():
                return False, "Thiếu manifest.json xác thực tính toàn vẹn.", {}
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            files_meta = manifest.get("files") or {}
            if not files_meta:
                return False, "Manifest rỗng, không có dữ liệu khôi phục.", {}

            with tempfile.TemporaryDirectory() as tmpdir:
                for arc_name, meta in files_meta.items():
                    if arc_name not in zf.namelist():
                        return False, f"Thiếu thành phần bắt buộc trong gói sao lưu: {arc_name}", {}
                    out_p = os.path.join(tmpdir, os.path.basename(arc_name))
                    with open(out_p, "wb") as out_f:
                        out_f.write(zf.read(arc_name))
                    actual_hash = _sha256_file(out_p)
                    if actual_hash != meta.get("sha256"):
                        return False, f"Sai mã kiểm tra SHA-256 tại tệp {arc_name}!", {}
                    if arc_name.endswith(".json"):
                        with open(out_p, "r", encoding="utf-8") as jf:
                            parsed = json.load(jf)
                        if arc_name == "du_lieu_huan_luyen_1600_cau.json" and not isinstance(parsed, list):
                            return False, "Kho tri thức JSON trong bản sao lưu không đúng định dạng mảng.", {}
                    elif arc_name.endswith(".db"):
                        c = sqlite3.connect(out_p)
                        try:
                            chk = c.execute("PRAGMA integrity_check").fetchone()[0]
                            if str(chk).lower() != "ok":
                                return False, f"SQLite integrity_check thất bại: {chk}", {}
                        finally:
                            c.close()
        return True, f"Toàn vẹn hợp lệ (SHA-256 & SQLite OK • {len(files_meta)} thành phần).", manifest
    except Exception as exc:
        return False, f"Tệp sao lưu không hợp lệ: {exc}", {}


def safe_restore_system_backup_backend(admin_user: Dict[str, Any], filename: str) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny

    # 1. Kiểm tra tính toàn vẹn trước khi khôi phục
    ok_v, msg_v, manifest = verify_system_backup_integrity(filename)
    if not ok_v:
        log_admin_action(fresh_adm, "SYS_RESTORE", None, filename, f"Từ chối khôi phục: {msg_v}", target_type="system", result="Thất bại")
        return False, f"Không thể khôi phục: {msg_v}"

    # 2. Tự động sao lưu hiện trạng trước khi ghi đè
    ok_pre, msg_pre, pre_name = _create_zip_snapshot("pre_restore", fresh_adm["email"], note=f"Auto-backup trước khi khôi phục {filename}")
    if not ok_pre:
        return False, f"Không thể tạo bản sao lưu an toàn trước khi khôi phục: {msg_pre}"

    safe_name = os.path.basename(filename)
    zpath = os.path.join(SYS_BACKUP_DIR, safe_name)
    files_meta = manifest.get("files") or {}

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            with zipfile.ZipFile(zpath, "r") as zf:
                for arc_name in files_meta.keys():
                    out_p = os.path.join(tmpdir, os.path.basename(arc_name))
                    with open(out_p, "wb") as out_f:
                        out_f.write(zf.read(arc_name))

            # Khôi phục JSON kho tri thức nguyên tử
            kb_src = os.path.join(tmpdir, "du_lieu_huan_luyen_1600_cau.json")
            if os.path.exists(kb_src):
                tmp_kb = TRAIN_JSON + ".restore_tmp"
                shutil.copy2(kb_src, tmp_kb)
                os.replace(tmp_kb, TRAIN_JSON)

            # Khôi phục chat_history.json nếu có
            ch_src = os.path.join(tmpdir, "chat_history.json")
            if os.path.exists(ch_src):
                tmp_ch = CHAT_HISTORY_JSON + ".restore_tmp"
                shutil.copy2(ch_src, tmp_ch)
                os.replace(tmp_ch, CHAT_HISTORY_JSON)

            # Khôi phục SQLite users.db an toàn qua sqlite3.Connection.backup
            db_src = os.path.join(tmpdir, "users.db")
            if os.path.exists(db_src):
                src_c = sqlite3.connect(db_src)
                dst_c = sqlite3.connect(DB_PATH, timeout=15)
                try:
                    src_c.backup(dst_c)
                finally:
                    dst_c.close()
                    src_c.close()

        # Vô hiệu hóa chỉ mục FAISS & cache Streamlit để Chatbot đồng bộ lại
        if os.path.exists(FAISS_META_JSON):
            try:
                os.remove(FAISS_META_JSON)
            except Exception:
                pass
        try:
            st.cache_data.clear()
            st.cache_resource.clear()
        except Exception:
            pass

        ensure_security_tables()
        log_admin_action(
            fresh_adm,
            "SYS_RESTORE",
            None,
            safe_name,
            f"Khôi phục thành công từ {safe_name} (bản an toàn trước khôi phục: {pre_name})",
            target_type="system",
            result="Thành công",
        )
        sync_real_security_alerts()
        return True, f"Đã khôi phục toàn hệ thống từ {safe_name} (đã lưu bản dự phòng trước đó: {pre_name})."
    except Exception as exc:
        return False, f"Lỗi khi khôi phục (dữ liệu trước đó đã được bảo vệ tại {pre_name}): {exc}"
