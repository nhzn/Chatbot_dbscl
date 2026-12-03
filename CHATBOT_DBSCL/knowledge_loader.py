# -*- coding: utf-8 -*-
"""
Module Knowledge Loader cho Chatbot Du Lịch ĐBSCL sử dụng LangChain LCEL.
Chuyển đổi kho tri thức du lịch chuẩn hóa thành danh sách LangChain Document:
1. load_tourism_documents(): Dùng cho BM25Retriever & TF-IDF (hỗ trợ song ngữ có dấu + không dấu,
   bao gồm cả nội dung câu trả lời để truy xuất được các chi tiết trong văn bản).
2. load_vector_documents(): Dùng cho FAISS Vector Store (khử trùng lặp các câu hỏi paraphrase
   từ 1.600 dòng xuống các tri thức gốc độc nhất + tích hợp hồ sơ 39 điểm đến & 5 cụm tỉnh).
"""

import os
import sys
import json
import unicodedata
from typing import List, Optional, Tuple
from langchain_core.documents import Document

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

TRAIN_DATA_PATH = os.path.join(os.path.dirname(__file__), "du_lieu_huan_luyen_1600_cau.json")
DEFAULT_DATA_PATH = (
    TRAIN_DATA_PATH
    if os.path.exists(TRAIN_DATA_PATH)
    else os.path.join(os.path.dirname(__file__), "2_FILE_JSON_NOP_THAY_2000_CAU.json")
)


def remove_accents(input_str: str) -> str:
    """Chuẩn hóa Unicode NFC và loại bỏ dấu tiếng Việt để hỗ trợ tìm kiếm không dấu."""
    input_str = unicodedata.normalize("NFC", str(input_str or ""))
    s1 = u'ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúýĂăĐđĨĩŨũƠơƯưẠạẢảẤấẦầẨẩẪẫẬậẮắẰằẲẳẴẵẶặẸẹẺẻẼẽẾếỀềỂểỄễỆệỈỉỊịỌọỎỏỐốỒồỔổỖỗỘộỚớỜờỞởỠỡỢợỤụỦủỨứỪừỬửỮữỰựỲỳỴỵỶỷỸỹ'
    s0 = u'AAAAEEEIIOOOOUUYaaaaeeeiioooouuyAaDdIiUuOoUuAaAaAaAaAaAaAaAaAaAaAaAaEeEeEeEeEeEeEeEeIiIiOoOoOoOoOoOoOoOoOoOoOoOoUuUuUuUuUuUuUuYyYyYyYy'
    s = ''
    for c in input_str:
        if c in s1:
            s += s0[s1.index(c)]
        else:
            s += c
    return s


def load_tourism_documents(
    data_path: Optional[str] = None,
    split_filter: Optional[str] = None,
    include_answer: bool = True,
) -> List[Document]:
    """
    Nạp dữ liệu tri thức du lịch ĐBSCL và chuyển đổi thành danh sách LangChain Documents
    phục vụ BM25Retriever và TF-IDF.
    """
    if not data_path:
        data_path = DEFAULT_DATA_PATH

    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Không tìm thấy file tri thức tại: {data_path}")

    with open(data_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    documents: List[Document] = []
    for item in raw_data:
        if split_filter and item.get("phan_loai") != split_filter:
            continue

        q = item.get("cau_hoi", "")
        ans = item.get("cau_tra_loi", "")
        dest = item.get("dia_diem", "")
        prov = item.get("tinh_thanh", "")

        q_no_accent = remove_accents(q)
        dest_no_accent = remove_accents(dest)
        prov_no_accent = remove_accents(prov)

        parts = [
            f"{q} {q_no_accent}",
            f"Điểm đến: {dest} ({dest_no_accent})",
            f"Tỉnh/Thành: {prov} ({prov_no_accent})",
        ]
        if include_answer and ans:
            parts.append(f"Nội dung: {ans}")

        page_content = " | ".join(parts)

        doc = Document(
            page_content=page_content,
            metadata={
                "stt": item.get("stt"),
                "tinh_thanh": prov,
                "dia_diem": dest,
                "cau_hoi_goc": q,
                "cau_tra_loi": ans,
                "nguon": item.get("nguon"),
                "phan_loai": item.get("phan_loai"),
                "doc_type": "faq",
            },
        )
        documents.append(doc)

    return documents


def load_vector_documents(
    data_path: Optional[str] = None,
    split_filter: Optional[str] = None,
) -> List[Document]:
    """
    Nạp tập tri thức đã khử trùng lặp (Deduplicated Knowledge Chunks) phục vụ FAISS Vector Store:
    - Khử trùng lặp các câu hỏi paraphrase có cùng (dia_diem, cau_tra_loi) để Vector Store không bị loãng.
    - Bổ sung hồ sơ chi tiết 39 điểm đến và 5 cụm tỉnh từ tourism_knowledge_base.py.
    """
    if not data_path:
        data_path = DEFAULT_DATA_PATH

    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Không tìm thấy file tri thức tại: {data_path}")

    with open(data_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    seen_pairs: set[Tuple[str, str]] = set()
    vector_docs: List[Document] = []

    for item in raw_data:
        if split_filter and item.get("phan_loai") != split_filter:
            continue

        q = item.get("cau_hoi", "").strip()
        ans = item.get("cau_tra_loi", "").strip()
        dest = item.get("dia_diem", "").strip()
        prov = item.get("tinh_thanh", "").strip()

        key = (dest, ans)
        if not ans or key in seen_pairs:
            continue
        seen_pairs.add(key)

        page_content = (
            f"Địa điểm: {dest} ({prov}). "
            f"Câu hỏi thường gặp: {q} "
            f"Thông tin chi tiết: {ans}"
        )
        vector_docs.append(
            Document(
                page_content=page_content,
                metadata={
                    "stt": item.get("stt"),
                    "tinh_thanh": prov,
                    "dia_diem": dest,
                    "cau_hoi_goc": q,
                    "cau_tra_loi": ans,
                    "nguon": item.get("nguon"),
                    "phan_loai": item.get("phan_loai"),
                    "doc_type": "faq_unique",
                },
            )
        )

    # Bổ sung hồ sơ chuẩn hóa của 39 điểm đến & 5 cụm tỉnh (nếu có)
    try:
        from tourism_knowledge_base import DESTINATION_FULL_DETAILS, PROVINCES_DATA

        for dest_name, info in DESTINATION_FULL_DETAILS.items():
            prov = info.get("province", "Đồng bằng sông Cửu Long")
            src = info.get("source", "https://canthotourism.vn/")
            addr = info.get("address", "")
            overview = info.get("overview", "")
            hours = info.get("hours", "")
            ticket = info.get("ticket", "")
            transport = info.get("transport", "")
            food = info.get("food", "")

            full_text = (
                f"Hồ sơ điểm đến {dest_name} ({prov}). "
                f"Địa chỉ: {addr}. Tổng quan: {overview}. "
                f"Giờ mở cửa: {hours}. Giá vé: {ticket}. "
                f"Di chuyển: {transport}. Ẩm thực đặc sản: {food}."
            )
            vector_docs.append(
                Document(
                    page_content=full_text,
                    metadata={
                        "tinh_thanh": prov,
                        "dia_diem": dest_name,
                        "cau_hoi_goc": f"Thông tin tổng quan về {dest_name}",
                        "cau_tra_loi": full_text,
                        "nguon": src,
                        "doc_type": "destination_profile",
                    },
                )
            )

        for _, pdata in PROVINCES_DATA.items():
            pname = pdata.get("name", "")
            full_name = pdata.get("full_name", pname)
            all_info = pdata.get("all_info", "")
            src = pdata.get("source", "https://canthotourism.vn/")
            if all_info:
                vector_docs.append(
                    Document(
                        page_content=f"Tổng quan du lịch {full_name}: {all_info}",
                        metadata={
                            "tinh_thanh": full_name,
                            "dia_diem": f"Tổng quan {pname}",
                            "cau_hoi_goc": f"Tổng quan du lịch {pname}",
                            "cau_tra_loi": all_info,
                            "nguon": src,
                            "doc_type": "province_profile",
                        },
                    )
                )
    except Exception:
        pass

    return vector_docs


if __name__ == "__main__":
    docs = load_tourism_documents()
    vdocs = load_vector_documents()
    print(f"Đã nạp {len(docs)} BM25 Documents và {len(vdocs)} FAISS Vector Documents (đã khử trùng lặp).")
