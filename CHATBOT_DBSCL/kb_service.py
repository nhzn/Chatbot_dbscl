# -*- coding: utf-8 -*-
"""
Knowledge Base Service – Trung tâm Quản lý Kho Tri Thức (100% Offline).
- Đọc/Ghi an toàn (atomic write + UTF-8 backup + khôi phục) trên nguồn JSON chính `du_lieu_huan_luyen_1600_cau.json`
- Bảo toàn toàn bộ schema & metadata gốc, kiểm tra chất lượng (thiếu thông tin, trùng lặp, sai định dạng, nguồn)
- Đồng bộ trực tiếp với Chatbot (BM25 + TF-IDF + FAISS Vector Store) bằng cách xóa cache & tái lập chỉ mục.
"""

import json
import os
import re
import shutil
import time
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple
import streamlit as st

from analytics_service import (
    BASE_DIR,
    TRAIN_JSON,
    _get_conn,
    _norm_vn,
    require_admin_backend,
    log_admin_action,
)

BACKUP_DIR = os.path.join(BASE_DIR, "backups")
FAISS_META = os.path.join(BASE_DIR, "faiss_index", "index_meta.json")

KB_CATEGORIES = [
    ("Điểm du lịch", "Danh lam thắng cảnh, chợ nổi, vườn quốc gia, cù lao sinh thái", "compass"),
    ("Ẩm thực", "Đặc sản miền Tây, món ăn địa phương, quán ăn nổi tiếng", "sparkles"),
    ("Lưu trú", "Khách sạn, homestay, resort, kinh nghiệm nghỉ dưỡng", "book"),
    ("Văn hóa – lịch sử", "Chùa Khmer, nhà cổ, di tích lịch sử, kiến trúc bản địa", "shield"),
    ("Làng nghề", "Làng hoa, làng gốm, làm bánh truyền thống, nghề thủ công", "cpu"),
    ("Sự kiện", "Lễ hội Oóc Om Bóc, đua ghe Ngo, sự kiện văn hóa ĐBSCL", "bell"),
    ("Lịch trình", "Gợi ý lịch trình tour, giá vé, giờ mở cửa, phương tiện di chuyển", "clock"),
]

_KB_CAT_RULES = {
    "Ẩm thực": ["ăn", "món", "đặc sản", "bánh", "bún", "lẩu", "cá", "dừa", "trái cây", "cà phê", "ẩm thực", "quán"],
    "Lưu trú": ["khách sạn", "homestay", "resort", "lưu trú", "ngủ", "nghỉ dưỡng", "phòng nghỉ"],
    "Văn hóa – lịch sử": ["chùa", "miếu", "nhà cổ", "di tích", "lịch sử", "văn hóa", "đền", "tháp", "khmer", "đạo dừa", "công tử", "nhà thờ"],
    "Làng nghề": ["làng nghề", "làng hoa", "gốm", "làm bánh", "dệt", "thủ công", "vườn cây", "cây kiểng"],
    "Sự kiện": ["lễ hội", "oóc om bóc", "đua ghe", "sự kiện", "tết", "cúng trăng"],
    "Lịch trình": ["lịch trình", "tour", "ngày", "đêm", "giờ mở", "giá vé", "vé", "di chuyển", "đường đi", "mấy giờ"],
}


def ensure_kb_tables():
    conn = _get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kb_sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_email TEXT NOT NULL,
                action TEXT NOT NULL,
                record_count INTEGER DEFAULT 0,
                status TEXT NOT NULL,
                detail TEXT,
                duration_ms REAL DEFAULT 0.0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kb_reviewed_records (
                stt INTEGER PRIMARY KEY,
                reviewed_by TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


ensure_kb_tables()


def classify_kb_category(rec: Dict[str, Any]) -> str:
    explicit = str(rec.get("category") or "").strip()
    valid_names = {c[0] for c in KB_CATEGORIES}
    if explicit in valid_names:
        return explicit
    text = f"{rec.get('dia_diem', '')} {rec.get('cau_hoi', '')}".lower()
    for cat, kws in _KB_CAT_RULES.items():
        if any(kw in text for kw in kws):
            return cat
    return "Điểm du lịch"


def _is_valid_url_if_present(val: str) -> bool:
    s = (val or "").strip()
    if not s:
        return True
    if s.startswith("http://") or s.startswith("https://"):
        return bool(re.match(r"^https?://[A-Za-z0-9.\-]+(\.[A-Za-z]{2,})(/.*)?$", s))
    return True  # Cho phép tên nguồn văn bản ngắn (VD: canthotourism.vn hoặc Sở Du lịch)


def _log_kb_sync(admin_email: str, action: str, record_count: int, status: str, detail: str, duration_ms: float = 0.0):
    ensure_kb_tables()
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO kb_sync_logs (admin_email, action, record_count, status, detail, duration_ms, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (admin_email, action, int(record_count), status, detail, round(duration_ms, 1), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    finally:
        conn.close()


def _create_backup() -> str:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
    bpath = os.path.join(BACKUP_DIR, f"du_lieu_huan_luyen_1600_cau_{ts}.json")
    shutil.copy2(TRAIN_JSON, bpath)
    return bpath


def _atomic_write_json(records: List[Dict[str, Any]]) -> Tuple[bool, str]:
    tmp_path = TRAIN_JSON + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        # Verify written JSON is valid UTF-8 list before replacing
        with open(tmp_path, "r", encoding="utf-8") as vf:
            check = json.load(vf)
        if not isinstance(check, list) or len(check) != len(records):
            os.remove(tmp_path)
            return False, "Kiểm tra tệp JSON sau khi ghi thất bại."
        os.replace(tmp_path, TRAIN_JSON)
        return True, "OK"
    except Exception as exc:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False, str(exc)


def _invalidate_chatbot_indexes():
    """Vô hiệu hóa cache FAISS index_meta & Streamlit caches để Chatbot nạp dữ liệu JSON mới."""
    if os.path.exists(FAISS_META):
        try:
            os.remove(FAISS_META)
        except Exception:
            pass
    try:
        st.cache_data.clear()
        st.cache_resource.clear()
    except Exception:
        pass


@st.cache_data(ttl=20, show_spinner=False)
def load_kb_records_raw() -> Tuple[List[Dict[str, Any]], Optional[str]]:
    if not os.path.exists(TRAIN_JSON):
        return [], "Không tìm thấy tệp kho tri thức JSON."
    try:
        with open(TRAIN_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return [], "Định dạng JSON gốc không phải mảng bản ghi."
        return data, None
    except Exception as exc:
        return [], f"Lỗi đọc JSON UTF-8: {exc}"


@st.cache_data(ttl=20, show_spinner=False)
def get_kb_overview_and_quality() -> Dict[str, Any]:
    """Phân tích toàn bộ kho tri thức JSON: KPI thật, 7 danh mục, kiểm tra chất lượng A-E, lịch sử đồng bộ."""
    ensure_kb_tables()
    records, load_err = load_kb_records_raw()
    conn = _get_conn()
    try:
        reviewed_set = {r[0] for r in conn.execute("SELECT stt FROM kb_reviewed_records").fetchall()}
        sync_rows = [dict(r) for r in conn.execute("SELECT * FROM kb_sync_logs ORDER BY id DESC LIMIT 15").fetchall()]
    finally:
        conn.close()

    file_mtime = datetime.fromtimestamp(os.path.getmtime(TRAIN_JSON)).strftime("%Y-%m-%d %H:%M") if os.path.exists(TRAIN_JSON) else "Chưa rõ"

    # Duplicate detection by normalized question
    q_norm_counts: Dict[str, int] = {}
    for rec in records:
        if isinstance(rec, dict):
            qn = _norm_vn(rec.get("cau_hoi", ""))
            if qn:
                q_norm_counts[qn] = q_norm_counts.get(qn, 0) + 1

    cat_map = {name: {"name": name, "desc": desc, "icon": icon, "count": 0, "issues": 0, "updated_at": file_mtime} for name, desc, icon in KB_CATEGORIES}
    audit_issues: List[Dict[str, Any]] = []
    quality_counts = {"Đạt chuẩn": 0, "Thiếu thông tin": 0, "Trùng lặp": 0, "Thiếu nguồn / URL": 0, "Sai định dạng": 0}
    date_buckets: Dict[str, int] = {}
    enriched_docs: List[Dict[str, Any]] = []

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            quality_counts["Sai định dạng"] += 1
            audit_issues.append({"stt": idx + 1, "title": f"Bản ghi #{idx+1}", "category": "Chưa rõ", "error_type": "Sai định dạng", "detail": "Phần tử không phải đối tượng JSON."})
            continue
        stt = int(rec.get("stt", idx + 1)) if str(rec.get("stt", "")).isdigit() else idx + 1
        cat = classify_kb_category(rec)
        dia_diem = str(rec.get("dia_diem") or rec.get("title") or "").strip()
        cau_hoi = str(rec.get("cau_hoi") or "").strip()
        cau_tra_loi = str(rec.get("cau_tra_loi") or rec.get("content") or "").strip()
        tinh = str(rec.get("tinh_thanh") or "").strip()
        nguon = str(rec.get("nguon") or rec.get("source") or "").strip()
        url_val = str(rec.get("url") or "").strip()
        upd_at = str(rec.get("updated_at") or rec.get("collected_at") or file_mtime)

        qn = _norm_vn(cau_hoi)
        is_dup = bool(qn and q_norm_counts.get(qn, 0) > 1)
        missing_fields = []
        if not dia_diem:
            missing_fields.append("tiêu đề/địa điểm")
        if not cau_hoi:
            missing_fields.append("câu hỏi")
        if len(cau_tra_loi) < 15:
            missing_fields.append("nội dung trả lời")
        if not tinh:
            missing_fields.append("tỉnh/thành")

        bad_src = (not nguon and not url_val) or (url_val and not _is_valid_url_if_present(url_val))

        doc_issues = []
        if missing_fields:
            doc_issues.append(("Thiếu thông tin", f"Thiếu: {', '.join(missing_fields)}"))
        if is_dup:
            doc_issues.append(("Trùng lặp", f"Câu hỏi trùng lặp ({q_norm_counts[qn]} bản ghi)"))
        if bad_src:
            doc_issues.append(("Nguồn dữ liệu", "Thiếu nguồn hoặc URL không đúng định dạng"))

        is_reviewed = stt in reviewed_set
        if not doc_issues:
            q_status = "Đạt chuẩn"
            quality_counts["Đạt chuẩn"] += 1
        elif is_reviewed:
            q_status = "Đã kiểm tra"
            quality_counts["Đạt chuẩn"] += 1
        else:
            primary_err = doc_issues[0][0]
            if primary_err == "Thiếu thông tin":
                quality_counts["Thiếu thông tin"] += 1
            elif primary_err == "Trùng lặp":
                quality_counts["Trùng lặp"] += 1
            else:
                quality_counts["Thiếu nguồn / URL"] += 1
            q_status = primary_err
            for et, ed in doc_issues:
                audit_issues.append({"stt": stt, "title": dia_diem or cau_hoi[:48], "category": cat, "error_type": et, "detail": ed})

        cat_map[cat]["count"] += 1
        if doc_issues and not is_reviewed:
            cat_map[cat]["issues"] += 1
        if upd_at[:10]:
            d_key = upd_at[:10]
            date_buckets[d_key] = date_buckets.get(d_key, 0) + 1

        enriched_docs.append({
            "stt": stt,
            "title": dia_diem or cau_hoi[:50],
            "dia_diem": dia_diem,
            "tinh_thanh": tinh,
            "category": cat,
            "cau_hoi": cau_hoi,
            "cau_tra_loi": cau_tra_loi,
            "nguon": nguon or url_val or "Chưa ghi nguồn",
            "url": url_val,
            "collected_at": str(rec.get("collected_at") or file_mtime[:10]),
            "updated_at": upd_at[:16],
            "quality_status": q_status,
            "is_reviewed": is_reviewed,
            "raw": rec,
        })

    last_sync = sync_rows[0] if sync_rows else None
    return {
        "load_error": load_err,
        "total_docs": len(enriched_docs),
        "total_categories": len(KB_CATEGORIES),
        "active_docs": len(enriched_docs) - quality_counts["Sai định dạng"],
        "needs_review_count": len(audit_issues),
        "missing_info_count": quality_counts["Thiếu thông tin"],
        "duplicate_count": quality_counts["Trùng lặp"],
        "last_sync_at": last_sync["created_at"] if last_sync else file_mtime,
        "last_sync_status": last_sync["status"] if last_sync else "Sẵn sàng",
        "categories": list(cat_map.values()),
        "quality_distribution": [(k, v) for k, v in quality_counts.items() if v > 0],
        "update_series": [{"day": d, "questions": c, "answers": c, "conversations": c} for d, c in sorted(date_buckets.items())[-12:]],
        "audit_issues": audit_issues,
        "docs": enriched_docs,
        "sync_logs": sync_rows,
    }


def get_kb_documents_paginated(
    search: str = "",
    category: str = "Tất cả",
    quality_status: str = "Tất cả",
    province: str = "Tất cả",
    sort_by: str = "stt_desc",
    page: int = 1,
    page_size: int = 10,
) -> Tuple[List[Dict[str, Any]], int]:
    ov = get_kb_overview_and_quality()
    docs = ov["docs"]
    q_norm = _norm_vn(search)
    filtered = []
    for d in docs:
        if category != "Tất cả" and d["category"] != category:
            continue
        if quality_status != "Tất cả" and d["quality_status"] != quality_status:
            continue
        if province != "Tất cả" and d["tinh_thanh"] != province:
            continue
        if q_norm:
            hay = _norm_vn(f"{d['stt']} {d['title']} {d['tinh_thanh']} {d['cau_hoi']} {d['cau_tra_loi']} {d['nguon']}")
            if not all(tok in hay for tok in q_norm.split()):
                continue
        filtered.append(d)

    if sort_by == "name_asc":
        filtered.sort(key=lambda x: _norm_vn(x["title"]))
    elif sort_by == "updated_desc":
        filtered.sort(key=lambda x: str(x["updated_at"]), reverse=True)
    else:
        filtered.sort(key=lambda x: int(x["stt"]), reverse=True)

    total = len(filtered)
    start = max(0, (int(page) - 1) * int(page_size))
    return filtered[start : start + int(page_size)], total


def mark_kb_record_reviewed(admin_user: Dict[str, Any], stt: int) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    ensure_kb_tables()
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO kb_reviewed_records (stt, reviewed_by, reviewed_at) VALUES (?, ?, ?)",
            (int(stt), fresh_adm["email"], datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    finally:
        conn.close()
    st.cache_data.clear()
    return True, f"Đã đánh dấu tài liệu #{stt} là Đã kiểm tra."


def safe_add_kb_document(admin_user: Dict[str, Any], payload: Dict[str, Any]) -> Tuple[bool, str, Optional[int]]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny, None
    t0 = time.perf_counter()
    for k, lbl in [("tinh_thanh", "Tỉnh/Thành"), ("dia_diem", "Tiêu đề / Địa điểm"), ("cau_hoi", "Câu hỏi đại diện"), ("cau_tra_loi", "Nội dung tri thức")]:
        if not str(payload.get(k) or "").strip():
            return False, f"Thiếu trường bắt buộc: {lbl}.", None
    if not _is_valid_url_if_present(payload.get("url", "")):
        return False, "Định dạng URL không hợp lệ (cần bắt đầu bằng http:// hoặc https://).", None

    records, err = load_kb_records_raw()
    if err:
        return False, err, None

    # Exact duplicate guard check
    new_qn = _norm_vn(payload["cau_hoi"])
    for r in records:
        if isinstance(r, dict) and _norm_vn(r.get("cau_hoi", "")) == new_qn:
            return False, f"Câu hỏi trùng lặp với bản ghi #{r.get('stt')}. Vui lòng chỉnh sửa bản ghi hiện có hoặc thay đổi nội dung.", None

    backup_path = _create_backup()
    next_stt = max([int(r.get("stt", 0)) for r in records if isinstance(r, dict) and str(r.get("stt", "")).isdigit()] + [len(records)]) + 1
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_rec = {
        "stt": next_stt,
        "tinh_thanh": str(payload["tinh_thanh"]).strip(),
        "dia_diem": str(payload["dia_diem"]).strip(),
        "cau_hoi": str(payload["cau_hoi"]).strip(),
        "cau_tra_loi": str(payload["cau_tra_loi"]).strip(),
        "nguon": str(payload.get("nguon") or payload.get("url") or "Quản trị viên bổ sung").strip(),
        "phan_loai": "train",
        "category": str(payload.get("category") or "Điểm du lịch").strip(),
        "collected_at": now_str[:10],
        "updated_at": now_str,
    }
    for opt_k in ("url", "dia_chi", "gia_ve", "gio_mo_cua", "mon_dac_trung"):
        v = str(payload.get(opt_k) or "").strip()
        if v:
            new_rec[opt_k] = v

    updated_list = list(records) + [new_rec]
    ok_w, err_w = _atomic_write_json(updated_list)
    if not ok_w:
        shutil.copy2(backup_path, TRAIN_JSON)
        _log_kb_sync(fresh_adm["email"], "KB_ADD", len(records), "Thất bại", err_w)
        return False, f"Ghi JSON thất bại (đã tự khôi phục bản sao lưu): {err_w}", None

    _invalidate_chatbot_indexes()
    ms = (time.perf_counter() - t0) * 1000
    _log_kb_sync(fresh_adm["email"], "KB_ADD", len(updated_list), "Thành công", f"stt#{next_stt} ({new_rec['dia_diem']}) | backup={os.path.basename(backup_path)}", ms)
    log_admin_action(fresh_adm, "KB_ADD", None, f"stt#{next_stt}", new_rec["dia_diem"])
    return True, f"Đã lưu tài liệu #{next_stt} và đồng bộ nguồn dữ liệu Chatbot (sao lưu: {os.path.basename(backup_path)}).", next_stt


def safe_edit_kb_document(admin_user: Dict[str, Any], stt: int, updates: Dict[str, Any]) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    t0 = time.perf_counter()
    if not _is_valid_url_if_present(updates.get("url", "")):
        return False, "Định dạng URL không hợp lệ."
    records, err = load_kb_records_raw()
    if err:
        return False, err

    target_idx = next((i for i, r in enumerate(records) if isinstance(r, dict) and int(r.get("stt", -1)) == int(stt)), None)
    if target_idx is None:
        return False, f"Không tìm thấy tài liệu #{stt}."

    backup_path = _create_backup()
    updated_list = list(records)
    merged = dict(updated_list[target_idx])  # Preserve ALL existing metadata
    for k in ("tinh_thanh", "dia_diem", "cau_hoi", "cau_tra_loi", "nguon", "category", "url", "dia_chi", "gia_ve", "gio_mo_cua", "mon_dac_trung"):
        if k in updates:
            val = str(updates[k] or "").strip()
            if val or k in ("tinh_thanh", "dia_diem", "cau_hoi", "cau_tra_loi", "nguon"):
                if not val and k in ("tinh_thanh", "dia_diem", "cau_hoi", "cau_tra_loi"):
                    return False, f"Trường bắt buộc '{k}' không được để trống."
                merged[k] = val
            elif k in merged:
                merged.pop(k, None)
    merged["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updated_list[target_idx] = merged

    ok_w, err_w = _atomic_write_json(updated_list)
    if not ok_w:
        shutil.copy2(backup_path, TRAIN_JSON)
        _log_kb_sync(fresh_adm["email"], "KB_EDIT", len(records), "Thất bại", err_w)
        return False, f"Lưu chỉnh sửa thất bại (đã khôi phục): {err_w}"

    _invalidate_chatbot_indexes()
    ms = (time.perf_counter() - t0) * 1000
    _log_kb_sync(fresh_adm["email"], "KB_EDIT", len(updated_list), "Thành công", f"stt#{stt} ({merged.get('dia_diem','')})", ms)
    log_admin_action(fresh_adm, "KB_EDIT", None, f"stt#{stt}", merged.get("dia_diem", ""))
    return True, f"Đã cập nhật tài liệu #{stt} (bảo toàn metadata) và xóa cache chỉ mục Chatbot."


def safe_delete_kb_document(admin_user: Dict[str, Any], stt: int) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    t0 = time.perf_counter()
    records, err = load_kb_records_raw()
    if err:
        return False, err

    target = next((r for r in records if isinstance(r, dict) and int(r.get("stt", -1)) == int(stt)), None)
    if target is None:
        return False, f"Không tìm thấy tài liệu #{stt}."

    backup_path = _create_backup()
    remaining = [r for r in records if not (isinstance(r, dict) and int(r.get("stt", -1)) == int(stt))]
    ok_w, err_w = _atomic_write_json(remaining)
    if not ok_w:
        shutil.copy2(backup_path, TRAIN_JSON)
        _log_kb_sync(fresh_adm["email"], "KB_DELETE", len(records), "Thất bại", err_w)
        return False, f"Xóa thất bại (đã khôi phục): {err_w}"

    _invalidate_chatbot_indexes()
    ms = (time.perf_counter() - t0) * 1000
    _log_kb_sync(fresh_adm["email"], "KB_DELETE", len(remaining), "Thành công", f"stt#{stt} ({target.get('dia_diem','')}) | backup={os.path.basename(backup_path)}", ms)
    log_admin_action(fresh_adm, "KB_DELETE", None, f"stt#{stt}", target.get("dia_diem", ""))
    return True, f"Đã xóa tài liệu #{stt} và sao lưu bản gốc tại {os.path.basename(backup_path)}."


def list_kb_backups() -> List[Dict[str, Any]]:
    if not os.path.exists(BACKUP_DIR):
        return []
    files = []
    for fname in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if fname.endswith(".json"):
            fp = os.path.join(BACKUP_DIR, fname)
            st_info = os.stat(fp)
            files.append({
                "filename": fname,
                "size_kb": round(st_info.st_size / 1024, 1),
                "created_at": datetime.fromtimestamp(st_info.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return files[:20]


def safe_restore_kb_backup(admin_user: Dict[str, Any], filename: str) -> Tuple[bool, str]:
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    safe_name = os.path.basename(filename)
    bpath = os.path.join(BACKUP_DIR, safe_name)
    if not os.path.exists(bpath):
        return False, "Không tìm thấy bản sao lưu."
    try:
        with open(bpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return False, "Bản sao lưu không hợp lệ."
        _create_backup()
        shutil.copy2(bpath, TRAIN_JSON)
    except Exception as exc:
        return False, f"Khôi phục thất bại: {exc}"
    _invalidate_chatbot_indexes()
    _log_kb_sync(fresh_adm["email"], "KB_RESTORE", len(data), "Thành công", f"Khôi phục từ {safe_name}")
    log_admin_action(fresh_adm, "KB_RESTORE", None, safe_name, f"{len(data)} bản ghi")
    return True, f"Đã khôi phục kho tri thức ({len(data)} bản ghi) từ {safe_name}."


def sync_and_rebuild_chatbot_index(admin_user: Dict[str, Any]) -> Tuple[bool, str]:
    """Đồng bộ dữ liệu JSON và tái lập trực tiếp chỉ mục BM25 + TF-IDF + FAISS của Chatbot."""
    ok, fresh_adm, deny = require_admin_backend(admin_user)
    if not ok or not fresh_adm:
        return False, deny
    t0 = time.perf_counter()
    records, err = load_kb_records_raw()
    if err:
        _log_kb_sync(fresh_adm["email"], "KB_SYNC", 0, "Thất bại", err)
        return False, err
    try:
        _invalidate_chatbot_indexes()
        from chatbot_engine import DBSCLTourismChatbot
        bot = DBSCLTourismChatbot()
        doc_cnt = len(getattr(bot, "documents", []))
        faiss_ok = bool(getattr(bot, "vector_manager", None) and bot.vector_manager.ready)
        ms = (time.perf_counter() - t0) * 1000
        detail = f"BM25 & TF-IDF: {doc_cnt} docs • FAISS: {'Sẵn sàng' if faiss_ok else 'Dự phòng'} ({ms:.0f} ms)"
        _log_kb_sync(fresh_adm["email"], "KB_SYNC", doc_cnt, "Thành công", detail, ms)
        log_admin_action(fresh_adm, "KB_SYNC", None, "chatbot_engine", detail)
        return True, f"Đồng bộ thành công: {detail}."
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000
        _log_kb_sync(fresh_adm["email"], "KB_SYNC", len(records), "Thất bại", str(exc), ms)
        return False, f"Đồng bộ thất bại: {exc}"


@st.cache_data(ttl=15, show_spinner=False)
def get_kb_retrieval_monitoring() -> Dict[str, Any]:
    """Giám sát khả năng truy xuất tri thức từ log thực tế của bảng messages."""
    conn = _get_conn()
    try:
        total_ret = conn.execute("SELECT COUNT(*) FROM messages WHERE role='assistant'").fetchone()[0]
        avg_ms_row = conn.execute("SELECT AVG(engine_time_ms) FROM messages WHERE role='assistant' AND engine_time_ms > 0").fetchone()[0]
        top_dests = [
            dict(r) for r in conn.execute(
                """
                SELECT COALESCE(NULLIF(destination, ''), 'Chưa gán điểm đến') AS destination,
                       COUNT(*) AS hits, ROUND(AVG(engine_time_ms), 1) AS avg_ms
                FROM messages
                WHERE role='assistant' AND status='success'
                GROUP BY destination
                ORDER BY hits DESC LIMIT 10
                """
            ).fetchall()
        ]
        top_cats = [
            (r["cat"], r["cnt"]) for r in conn.execute(
                """
                SELECT COALESCE(NULLIF(category, ''), 'Chưa phân loại') AS cat, COUNT(*) AS cnt
                FROM messages
                WHERE role='user'
                GROUP BY cat ORDER BY cnt DESC LIMIT 7
                """
            ).fetchall()
        ]
        missed = [
            dict(r) for r in conn.execute(
                """
                SELECT m_b.id, m_b.conversation_id, COALESCE(m_u.content, m_b.content) AS question,
                       m_b.status, m_b.created_at
                FROM messages m_b
                LEFT JOIN messages m_u ON m_u.conversation_id = m_b.conversation_id AND m_u.role='user' AND m_u.id = m_b.id - 1
                WHERE m_b.role='assistant' AND m_b.status != 'success'
                ORDER BY m_b.id DESC LIMIT 10
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    ov = get_kb_overview_and_quality()
    used_dests = {d["destination"] for d in top_dests}
    all_dests = sorted({d["dia_diem"] for d in ov["docs"] if d["dia_diem"]})
    unused_dests = [dn for dn in all_dests if dn not in used_dests][:12]

    return {
        "total_retrievals": total_ret or 0,
        "avg_retrieval_ms": round(avg_ms_row, 1) if avg_ms_row else None,
        "top_destinations": top_dests,
        "unused_destinations": unused_dests,
        "top_categories": top_cats,
        "missed_questions": missed,
    }
