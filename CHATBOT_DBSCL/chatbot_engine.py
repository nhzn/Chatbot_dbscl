# -*- coding: utf-8 -*-
"""
Trái tim của Chatbot Du Lịch ĐBSCL sử dụng LangChain LCEL (100% Local / Không dùng API ngoài).
Kiến trúc nâng cấp:
1. Hybrid Ensemble Retrieval: LangChain BM25Retriever (từ khóa) + FAISS Vector Store
   (ngữ nghĩa tiếng Việt offline) + TF-IDF Cosine Reranker (Reciprocal Rank Fusion).
2. Multi-turn Conversation Memory: Tự động nhận diện ngữ cảnh hội thoại nối tiếp
   ("ở đó giá vé bao nhiêu?", "đi tới đó bằng gì?", "ăn gì gần đó?").
3. Local Ollama RAG (tùy chọn tự động): Nếu máy cục bộ đang chạy Ollama (localhost:11434),
   tổng hợp câu trả lời tự nhiên bằng LLM cục bộ bám sát ngữ cảnh truy xuất; nếu chưa bật
   Ollama, dùng bộ định dạng tri thức chuẩn hóa (Zero Hallucination).
4. Rule-based Domain Guard & Geographic Boundary (5 cụm tỉnh ĐBSCL, ranh giới Tây Ninh).
"""

import os
import sys
import re
import time
import difflib
import unicodedata
import warnings
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

warnings.filterwarnings("ignore", category=DeprecationWarning)

from knowledge_loader import load_tourism_documents, load_vector_documents, remove_accents
from tourism_knowledge_base import (
    PROVINCES_DATA,
    SPECIFIC_DESTINATIONS,
    DESTINATION_FULL_DETAILS,
    format_destination_detail,
    get_dbscl_overview
)
from rag_components import LocalVectorStoreManager, LocalOllamaSynthesizer

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

# Từ điển chuẩn hóa viết tắt tiếng Việt
ABBREVIATIONS = {
    r"\bkdl\b": "khu du lịch",
    r"\btp\b": "thành phố",
    r"\bđbscl\b": "đồng bằng sông cửu long",
    r"\bvs\b": "với",
    r"\bmn\b": "mọi người",
    r"\bmng\b": "mọi người",
    r"\bko\b": "không",
    r"\bk\b": "không",
    r"\bkh\b": "không",
    r"\bkhong\b": "không",
    r"\bdc\b": "được",
    r"\bđc\b": "được",
    r"\bntn\b": "như thế nào",
    r"\bbn\b": "bao nhiêu",
    r"\bbnh\b": "bao nhiêu",
    r"\bbao nhiu\b": "bao nhiêu",
    r"\btks\b": "cảm ơn",
    r"\bthanks\b": "cảm ơn",
    r"\bae\b": "anh em",
    r"\bad\b": "admin",
    r"\be\b": "em",
    r"\bbentre\b": "bến tre",
    r"\bcantho\b": "cần thơ",
    r"\bcamau\b": "cà mau",
    r"\bangiang\b": "an giang",
    r"\bdongthap\b": "đồng tháp",
    r"\bvinhlong\b": "vĩnh long",
    r"\bsoctrang\b": "sóc trăng",
    r"\bbaclieu\b": "bạc liêu",
    r"\bkiengiang\b": "kiên giang",
    r"\bhaugiang\b": "hậu giang",
    r"\btiengiang\b": "tiền giang",
    r"\btravinh\b": "trà vinh",
}

GREETING_PATTERNS = [
    r"^(xin\s+)?chào(\s+bot|\s+ad|\s+bạn)?$",
    r"^(hello|hi|helo|hey)(\s+bot|\s+ad)?$",
    r"^bạn\s+là\s+ai",
    r"^bot\s+là\s+ai",
    r"^bạn\s+giúp\s+được\s+gì",
    r"^giới\s+thiệu(\s+về\s+bạn)?"
]

FOLLOWUP_PRONOUNS = [
    "ở đó", "o do", "nơi đó", "noi do", "chỗ đó", "cho do", "địa điểm đó", "dia diem do",
    "tới đó", "toi do", "đến đó", "den do", "gần đó", "gan do", "bên đó", "ben do",
    "khu đó", "khu do", "tỉnh đó", "tinh do", "vùng đó", "vung do", "nó", "đây"
]


def preprocess_query(query: str) -> str:
    """Chuẩn hóa Unicode NFC, chữ thường, viết tắt và dấu câu đầu vào."""
    q = unicodedata.normalize("NFC", str(query or "")).strip().lower()
    q = re.sub(r"\s+", " ", q)
    for pattern, replacement in ABBREVIATIONS.items():
        q = re.sub(pattern, replacement, q, flags=re.IGNORECASE)
    q = re.sub(r"[?!.,]+$", "", q).strip()
    return q


def is_greeting(query: str) -> bool:
    q = query.strip().lower()
    for pat in GREETING_PATTERNS:
        if re.search(pat, q):
            return True
    return False


def detect_province(query: str) -> Optional[str]:
    """Phát hiện Tỉnh/Thành phố được nhắc tới trong câu hỏi."""
    q = query.lower()
    q_no = remove_accents(q)
    for prov_key, pdata in PROVINCES_DATA.items():
        if prov_key in q or remove_accents(prov_key) in q_no:
            return prov_key
        for alias in pdata.get("aliases", []):
            if alias in q or remove_accents(alias) in q_no:
                return prov_key
    return None


def detect_specific_destination(query: str) -> Optional[str]:
    """
    Phát hiện điểm đến cụ thể được nêu rõ trong câu hỏi.
    Sắp xếp các alias theo độ dài giảm dần để ưu tiên khớp từ dài trước.
    """
    q = query.lower()
    q_no = remove_accents(q)

    all_alias_pairs = []
    for dest_name, aliases in SPECIFIC_DESTINATIONS.items():
        for alias in aliases:
            all_alias_pairs.append((alias, dest_name))

    all_alias_pairs.sort(key=lambda x: len(x[0]), reverse=True)

    for alias, dest_name in all_alias_pairs:
        if alias in q or alias in q_no:
            return dest_name

    # Fuzzy fallback cho lỗi chính tả nhẹ trên tên địa danh (>= 2 từ)
    q_words = q_no.split()
    if len(q_words) >= 2:
        best_ratio = 0.0
        best_dest = None
        for alias, dest_name in all_alias_pairs:
            a_no = remove_accents(alias.lower())
            a_words = a_no.split()
            if len(a_words) < 3 or len(a_no) < 10 or len(a_words) > len(q_words):
                continue
            win = len(a_words)
            for i in range(len(q_words) - win + 1):
                chunk = " ".join(q_words[i : i + win])
                ratio = difflib.SequenceMatcher(None, a_no, chunk).ratio()
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_dest = dest_name
        if best_ratio >= 0.84:
            return best_dest

    return None


def detect_intents(query: str) -> List[str]:
    """Phát hiện ý định của người dùng (Giờ giấc, Giá vé, Ẩm thực, Di chuyển, Trải nghiệm, Địa chỉ)."""
    q = query.lower()
    q_no = remove_accents(q)
    intents = []

    time_kw = [
        "may gio", "mấy giờ", "gio mo cua", "giờ mở cửa", "dong cua", "đóng cửa",
        "thoi gian", "thời gian", "thoi diem", "thời điểm", "checkin", "check in",
        "check-in", "buoi sang", "buổi sáng", "sang som", "sáng sớm", "buoi chieu", "buổi chiều",
        "buoi toi", "buổi tối", "mua nao", "mùa nào", "thang nao", "tháng nào",
        "don khach", "đón khách", "ngay nao", "ngày nào", "khi nao", "khi nào", "gio le", "giờ lễ", "tầm mấy giờ"
    ]
    if any(kw in q or kw in q_no for kw in time_kw):
        intents.append("time_hours")

    ticket_kw = [
        "gia ve", "ve", "bao nhieu tien", "chi phi", "gia", "bang gia", "phi",
        "thue thuyen", "thue tau", "cap treo", "mien phi", "mat bao nhieu", "tien ve", "ve vao cong", "vé vào cổng"
    ]
    if any(kw in q or kw in q_no for kw in ticket_kw):
        intents.append("ticket_price")

    food_kw = [
        "an gi", "mon ngon", "dac san", "quan an", "am thuc", "uong gi",
        "mua gi lam qua", "cua", "banh pia", "lau mam", "dua sap", "hu tieu",
        "bun nuoc leo"
    ]
    if any(kw in q or kw in q_no for kw in food_kw):
        intents.append("food_specialty")

    transport_kw = [
        "cach di", "cách đi", "duong di", "đường đi", "di duong nao", "đi đường nào",
        "bao nhieu cay so", "bao nhiêu cây số", "cay so", "cây số", "bao xa", "km",
        "khoang cach", "khoảng cách", "nhanh nhat", "nhanh nhất", "cach trung tam", "cách trung tâm",
        "tuyen duong", "tuyến đường", "lo trinh", "lộ trình", "xe gi", "xe gì", "pha", "phà",
        "thuyen", "thuyền", "cano", "di chuyen", "di chuyển", "tu dau", "từ đâu",
        "phuong tien", "phương tiện", "ben xe", "bến xe", "xe khach", "xe khách", "xe buyt", "xe bus"
    ]
    if any(kw in q or kw in q_no for kw in transport_kw):
        intents.append("transport")

    exp_kw = [
        "choi gi", "co gi", "tham quan", "check-in", "checkin", "song ao",
        "chup anh", "chup hinh", "canh dep", "trai nghiem", "kham pha", "di dau"
    ]
    if any(kw in q or kw in q_no for kw in exp_kw):
        intents.append("experience")

    address_kw = [
        "dia chi", "địa chỉ", "o dau", "ở đâu", "vi tri", "vị trí", "toa lac", "tọa lạc",
        "thuoc quan", "thuộc quận", "thuoc huyen", "thuộc huyện", "thuoc tinh", "thuộc tỉnh",
        "thuoc xa", "thuộc xã", "thuoc phuong", "thuộc phường", "thuoc thi xa", "thuộc thị xã",
        "thuoc tp", "thuộc tp", "thuoc thanh pho", "thuộc thành phố", "nam o dau", "nằm ở đâu",
        "dia diem o", "địa điểm ở", "cho nao", "chỗ nào", "hanh chinh", "hành chính"
    ]
    if any(kw in q or kw in q_no for kw in address_kw):
        intents.append("address")

    return intents


def is_pure_destination_lookup(clean_q: str, spec_dest: str) -> bool:
    """Kiểm tra xem người dùng chỉ gõ tên điểm đến / hỏi giới thiệu chung hay hỏi câu hỏi cụ thể."""
    q = clean_q.strip().lower()
    q_no = remove_accents(q)
    words = q.split()

    question_markers = [
        "khong", "không", "co duoc", "có được", "bao nhieu", "bao nhiêu", "may gio", "mấy giờ",
        "o dau", "ở đâu", "the nao", "thế nào", "nhu the nao", "như thế nào", "sao", "tai sao", "tại sao",
        "gia", "giá", "ve", "vé", "thue", "thuê", "an gi", "ăn gì", "tam", "tắm", "chup anh", "chụp ảnh",
        "ao dai", "áo dài", "ban ve", "bán vé", "tu do", "tự do", "sau khong", "sâu không", "chay", "chạy",
        "may cay so", "mấy cây số", "bao xa", "thu phi", "thu phí", "dong cua", "đóng cửa", "mo cua", "mở cửa",
        "an kem", "ăn kèm", "rau song", "rau sống", "dac biet", "đặc biệt", "chuan vi", "chuẩn vị",
        "bai do xe", "bãi đỗ xe", "gui xe", "gửi xe", "du thuyen", "du thuyền", "sau sap nhap", "sau sáp nhập",
        "ban ghe", "bàn ghế", "hien vat", "hiện vật", "cong tu bac lieu", "công tử bạc liêu", "doi ngua", "dơi ngựa",
        "say song", "say sóng", "lo hu tieu", "lò hủ tiếu", "cam sanh", "cam sành", "ghe xuong", "ghe xuồng",
        "cua com", "cua cốm", "hai da", "dong thung xop", "đóng thùng xốp", "tua bin", "tua-bin",
        "homestay", "chom chom", "chôm chôm", "nhan xuong", "nhãn xuồng", "xe ngua", "xe ngựa", "xuong ba la", "xuồng ba lá",
        "ca loc bay", "cá lóc bay", "be ca", "bè cá", "tam tinh dau", "tắm tinh dầu", "giao lien", "giao liên",
        "dao dua", "đạo dừa", "cot co", "cột cờ", "thang may", "thang máy", "mat troi moc", "mặt trời mọc",
        "sau rieng", "sầu riêng", "cay giong", "cây giống", "gian noi", "giàn nổi", "con duong be tong", "con đường bê tông",
        "cung trang", "cúng trăng", "com dep", "cốm dẹp", "le hoi via ba", "lễ hội vía bà", "cap treo", "cáp treo",
        "ba non la", "ba nón lá", "dan kim", "đàn kìm", "tram cot", "trăm cột", "gio le", "giờ lễ", "cho nghi chan", "chỗ nghỉ chân",
        "cay co thu", "cây cổ thụ", "angkor", "cau tre van buoc", "cầu tre vạn bước", "thach sanh", "thạch sanh", "vinwonders", "safari",
        "ran doc", "rắn độc", "ga dot", "gà đốt", "thot not", "thốt nốt", "van xuong cac", "văn xương các", "seu dau do", "sếu đầu đỏ",
        "gac keo ong", "gác kèo ong", "bun suong", "bún suông", "banh tet", "bánh tét", "dam sua", "dầm sữa"
    ]
    if any(m in q or m in q_no for m in question_markers):
        return False

    overview_kw = ["gioi thieu", "giới thiệu", "tong quan", "tổng quan", "thong tin chung", "thông tin chung", "review", "kinh nghiem", "kinh nghiệm"]
    if any(k in q or k in q_no for k in overview_kw):
        return True

    if len(words) <= 4:
        return True

    return False


def is_pure_province_lookup(clean_q: str, prov_key: str) -> bool:
    """Kiểm tra xem câu hỏi có phải là tìm kiếm chung về tỉnh/thành không."""
    q = clean_q.strip().lower()
    q_no = remove_accents(q)
    words = q.split()

    specific_markers = [
        "cua com", "cua cốm", "hai da", "gach son", "gạch son", "dong thung xop", "đóng thùng xốp",
        "bao nhieu tien", "bao nhiêu tiền", "gia bao nhieu", "giá bao nhiêu", "may gio", "mấy giờ",
        "duoc khong", "được không", "co khong", "có không", "co duoc", "có được", "o dau", "ở đâu",
        "nhu the nao", "như thế nào", "the nao", "thế nào", "tai sao", "tại sao", "sau khong", "sâu không",
        "chay tu", "chạy từ", "may cay so", "mấy cây số", "mat bao lau", "mất bao lâu", "tam", "tắm",
        "thue", "thuê", "ban ve", "bán vé", "tu do", "tự do", "ao dai", "áo dài", "ban ghe", "bàn ghế",
        "hien vat", "hiện vật", "thang may", "thang máy", "mat troi moc", "mặt trời mọc", "cay giong", "cây giống"
    ]
    if any(m in q or m in q_no for m in specific_markers):
        return False

    if len(words) <= 3:
        return True

    prov_general_kw = [
        "tong quan", "tổng quan", "gioi thieu", "giới thiệu", "co gi choi", "có gì chơi",
        "di dau", "đi đâu", "cac diem", "các điểm", "dia diem nao", "địa điểm nào",
        "kinh nghiem", "kinh nghiệm", "lich trinh", "lịch trình"
    ]
    if any(k in q or k in q_no for k in prov_general_kw):
        return True

    return False


class DBSCLTourismChatbot:
    """
    Hệ thống Chatbot Du lịch ĐBSCL 100% Local / Offline qua LangChain LCEL:
    - Hybrid Ensemble Retrieval: BM25Retriever + FAISS Semantic Vector Store + TF-IDF Cosine.
    - Multi-turn Conversation Memory: Tự động giải quyết câu hỏi nối tiếp theo ngữ cảnh.
    - Optional Local Ollama LLM: Tổng hợp câu trả lời tự nhiên khi Ollama đang chạy cục bộ.
    """

    def __init__(
        self,
        data_path: Optional[str] = None,
        split_filter: Optional[str] = None,
        enable_vector_store: bool = True,
        enable_ollama: bool = True,
    ):
        print("Đang khởi tạo Chatbot Du lịch ĐBSCL (LangChain Hybrid RAG Engine)...")
        from langchain_community.retrievers import BM25Retriever

        self.documents: List[Document] = load_tourism_documents(
            data_path=data_path, split_filter=split_filter, include_answer=True
        )
        if not self.documents:
            raise ValueError("Không có tài liệu nào được nạp vào Chatbot!")

        # 1. LangChain BM25Retriever
        print(f"  -> Xây dựng LangChain BM25Retriever trên kho {len(self.documents):,} Documents...")
        self.bm25_retriever = BM25Retriever.from_documents(self.documents, k=10)

        # 2. TF-IDF Vectorizer (Lexical Reranker)
        print("  -> Xây dựng bộ đo tương đồng ngữ nghĩa TF-IDF cục bộ...")
        self.corpus = [doc.page_content for doc in self.documents]
        self.tfidf_vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(self.corpus)

        # 3. FAISS Vector Store (Semantic Embeddings tiếng Việt offline)
        self.vector_manager: Optional[LocalVectorStoreManager] = None
        if enable_vector_store:
            print("  -> Đang nạp/xây dựng FAISS Vector Store (Embeddings cục bộ)...")
            vector_docs = load_vector_documents(data_path=data_path, split_filter=split_filter)
            self.vector_manager = LocalVectorStoreManager(vector_docs)
            if self.vector_manager.ready:
                print(f"     [OK] FAISS Vector Store sẵn sàng ({len(vector_docs)} tri thức gốc).")
            else:
                print(f"     [Fallback] Chưa nạp được FAISS ({self.vector_manager.error_msg}); dùng BM25 + TF-IDF.")

        # 4. Local Ollama LLM (Optional, 100% Localhost)
        self.ollama_synthesizer: Optional[LocalOllamaSynthesizer] = None
        if enable_ollama:
            self.ollama_synthesizer = LocalOllamaSynthesizer()
            if self.ollama_synthesizer.ready:
                print(f"  -> [OK] Phát hiện Ollama cục bộ: {self.ollama_synthesizer.model_name}")
            else:
                print("  -> [Info] Không phát hiện Ollama cục bộ; dùng chế độ Grounded Template (0ms).")

        # 5. Bộ nhớ hội thoại ngắn hạn (dùng mặc định cho CLI / gọi trực tiếp)
        self.last_destination: Optional[str] = None
        self.last_province: Optional[str] = None
        self.recent_turns: List[Tuple[str, str]] = []
        self._last_retrieval_trace: List[Dict[str, Any]] = []

        # 6. LangChain LCEL Chain nhận dict payload {"query": ..., "chat_history": ...}
        self.chain = RunnableLambda(self._handle_payload)
        print("Chatbot Du lịch ĐBSCL đã sẵn sàng hoạt động 100% Offline!")

    @property
    def retrieval_mode(self) -> str:
        if self.vector_manager and self.vector_manager.ready:
            return "Hybrid (BM25 + FAISS Vector + TF-IDF)"
        return "Hybrid (BM25 + TF-IDF)"

    @property
    def llm_mode(self) -> str:
        if self.ollama_synthesizer and self.ollama_synthesizer.ready:
            return f"Ollama Local ({self.ollama_synthesizer.model_name})"
        return "Grounded Template (Zero-Hallucination)"

    def _get_dest_province(self, dest: str) -> str:
        if dest in DESTINATION_FULL_DETAILS:
            return DESTINATION_FULL_DETAILS[dest].get("province", "Đồng bằng sông Cửu Long")
        for doc in self.documents:
            if doc.metadata.get("dia_diem") == dest:
                return doc.metadata.get("tinh_thanh", "Đồng bằng sông Cửu Long")
        return "Đồng bằng sông Cửu Long"

    def _get_dest_source(self, dest: str) -> str:
        if dest in DESTINATION_FULL_DETAILS:
            return DESTINATION_FULL_DETAILS[dest].get("source", "https://canthotourism.vn/")
        for doc in self.documents:
            if doc.metadata.get("dia_diem") == dest:
                return doc.metadata.get("nguon", "https://canthotourism.vn/")
        return "https://canthotourism.vn/"

    def _extract_context_from_history(
        self, chat_history: Optional[List[Dict[str, Any]]]
    ) -> Tuple[Optional[str], Optional[str], str]:
        """Trích xuất điểm đến/tỉnh gần nhất và đoạn hội thoại ngắn từ lịch sử.
        Phân biệt rõ chat_history is None (CLI) và chat_history == [] (phiên web mới — không rò rỉ ngữ cảnh).
        """
        if chat_history is None:
            hist_lines = [f"User: {u}\nBot: {b[:150]}" for u, b in self.recent_turns[-2:]]
            return self.last_destination, self.last_province, "\n".join(hist_lines)
        if len(chat_history) == 0:
            return None, None, ""

        last_dest: Optional[str] = None
        last_prov: Optional[str] = None
        recent_lines: List[str] = []

        for msg in reversed(chat_history):
            if not isinstance(msg, dict):
                continue
            meta = msg.get("meta") or {}
            if not last_dest and meta.get("status") == "success":
                cand_dest = meta.get("destination", "")
                if cand_dest and cand_dest in DESTINATION_FULL_DETAILS:
                    last_dest = cand_dest
                cand_prov = meta.get("province", "")
                if not last_prov and cand_prov:
                    last_prov = detect_province(cand_prov)
            if last_dest and last_prov:
                break

        for msg in chat_history[-4:]:
            if not isinstance(msg, dict):
                continue
            role = "User" if msg.get("role") == "user" else "Bot"
            content = str(msg.get("content", ""))[:180]
            if content:
                recent_lines.append(f"{role}: {content}")

        return last_dest, last_prov, "\n".join(recent_lines)

    def _contextualize_query(
        self,
        clean_q: str,
        spec_dest: Optional[str],
        prov_key: Optional[str],
        last_dest: Optional[str],
        last_prov: Optional[str],
    ) -> Tuple[str, bool]:
        """Giải quyết đại từ hoặc câu hỏi nối tiếp dựa trên ngữ cảnh trước đó."""
        if spec_dest or prov_key:
            return clean_q, False

        q_no = remove_accents(clean_q)
        has_pronoun = any(p in clean_q or p in q_no for p in FOLLOWUP_PRONOUNS)
        intents = detect_intents(clean_q)

        if (has_pronoun or intents) and last_dest:
            return f"{clean_q} {last_dest}".strip(), True
        if (has_pronoun or intents) and last_prov:
            prov_name = PROVINCES_DATA[last_prov]["name"]
            return f"{clean_q} {prov_name}".strip(), True

        return clean_q, False

    def _update_internal_memory(self, query: str, result: Dict[str, Any]) -> None:
        if result.get("status") == "success":
            dest = result.get("destination", "")
            prov = result.get("province", "")
            if dest in DESTINATION_FULL_DETAILS:
                self.last_destination = dest
            prov_detected = detect_province(prov)
            if prov_detected:
                self.last_province = prov_detected
        self.recent_turns.append((query, result.get("raw_answer", result.get("answer", ""))))
        if len(self.recent_turns) > 6:
            self.recent_turns = self.recent_turns[-6:]

    def _hybrid_retrieve(
        self, clean_q: str, q_no_accent: str
    ) -> Tuple[List[Document], np.ndarray, Optional[Document]]:
        """
        Kết hợp BM25Retriever + FAISS Semantic Vector Store bằng Reciprocal Rank Fusion (RRF)
        và tính TF-IDF Cosine Similarity để chấm điểm chuẩn xác.
        """
        search_query = f"{clean_q} {q_no_accent}"
        bm25_docs: List[Document] = self.bm25_retriever.invoke(search_query)

        # Kết hợp ứng viên từ FAISS Vector Store (nếu sẵn sàng)
        vector_pairs: List[Tuple[Document, float]] = []
        if self.vector_manager and self.vector_manager.ready:
            vector_pairs = self.vector_manager.search_with_scores(clean_q, k=6)

        # Hợp nhất & khử trùng lặp ứng viên giữ thứ tự RRF
        rrf_scores: Dict[str, float] = {}
        bm25_rank_map: Dict[str, int] = {}
        doc_map: Dict[str, Document] = {}
        k_rrf = 60.0

        for rank, doc in enumerate(bm25_docs):
            key = f"{doc.metadata.get('dia_diem', '')}||{doc.metadata.get('cau_tra_loi', doc.page_content[:120])}"
            doc_map[key] = doc
            if key not in bm25_rank_map:
                bm25_rank_map[key] = rank + 1
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (k_rrf + rank + 1)

        for rank, (doc, sim) in enumerate(vector_pairs):
            key = f"{doc.metadata.get('dia_diem', '')}||{doc.metadata.get('cau_tra_loi', doc.page_content[:120])}"
            if key not in doc_map:
                doc_map[key] = doc
            # Trọng số cao hơn nhẹ cho semantic vector nếu độ tương đồng tốt
            weight = 1.15 if sim >= 0.65 else 0.90
            rrf_scores[key] = rrf_scores.get(key, 0.0) + weight / (k_rrf + rank + 1)

        if not doc_map:
            self._last_retrieval_trace = []
            return [], np.array([]), None

        ranked_keys = sorted(rrf_scores.keys(), key=lambda k: rrf_scores[k], reverse=True)
        candidates = [doc_map[k] for k in ranked_keys[:12]]

        doc_texts = [d.page_content for d in candidates]
        doc_vecs = self.tfidf_vectorizer.transform(doc_texts)
        q_vec = self.tfidf_vectorizer.transform([search_query])
        sim_scores = cosine_similarity(q_vec, doc_vecs)[0]

        # Áp dụng thêm điểm cộng từ FAISS semantic similarity & RRF
        vector_sim_map: Dict[str, float] = {}
        for doc, sim in vector_pairs:
            key = f"{doc.metadata.get('dia_diem', '')}||{doc.metadata.get('cau_tra_loi', doc.page_content[:120])}"
            vector_sim_map[key] = max(vector_sim_map.get(key, 0.0), sim)

        combined_scores = []
        trace_items: List[Dict[str, Any]] = []
        for i, doc in enumerate(candidates):
            key = f"{doc.metadata.get('dia_diem', '')}||{doc.metadata.get('cau_tra_loi', doc.page_content[:120])}"
            tfidf_val = float(sim_scores[i])
            faiss_val = float(vector_sim_map.get(key, 0.0))
            score = tfidf_val
            if key in vector_sim_map:
                score = max(score, 0.55 * score + 0.45 * faiss_val)

            dest = doc.metadata.get("dia_diem", "")
            dest_lower = dest.lower()
            dest_no = remove_accents(dest_lower)
            dest_aliases = [dest_lower, dest_no]
            if dest in SPECIFIC_DESTINATIONS:
                dest_aliases.extend(SPECIFIC_DESTINATIONS[dest])

            if any(alias in clean_q or alias in q_no_accent for alias in dest_aliases):
                score += 0.35

            combined_scores.append(score)
            trace_items.append({
                "doc_stt": doc.metadata.get("stt"),
                "destination": dest,
                "province": doc.metadata.get("tinh_thanh", ""),
                "question_snippet": str(doc.metadata.get("cau_hoi_goc") or doc.page_content[:110])[:160],
                "bm25_rank": bm25_rank_map.get(key),
                "faiss_sim": round(faiss_val, 4) if key in vector_sim_map else None,
                "tfidf_sim": round(tfidf_val, 4),
                "rrf_score": round(float(rrf_scores.get(key, 0.0)), 5),
                "combined_score": round(float(score), 4),
            })

        trace_items.sort(key=lambda x: x["combined_score"], reverse=True)
        for idx_t, it in enumerate(trace_items[:5]):
            it["doc_rank"] = idx_t + 1
        self._last_retrieval_trace = trace_items[:5]

        best_idx = int(np.argmax(combined_scores))
        return candidates, np.array(combined_scores, dtype=float), candidates[best_idx]

    def _handle_payload(self, payload: Any) -> Dict[str, Any]:
        if isinstance(payload, str):
            query = payload
            chat_history = None
        else:
            query = payload.get("query", "")
            chat_history = payload.get("chat_history")

        res = self._handle_query(query, chat_history=chat_history)
        self._update_internal_memory(query, res)
        return res

    def _handle_query(
        self, query: str, chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Phương thức xử lý câu hỏi qua LangChain Pipeline kèm đo telemetry thực tế từng bước."""
        t_start = time.perf_counter()
        self._last_retrieval_trace = []

        def _attach_tel(
            res: Dict[str, Any],
            route: str,
            preprocess_ms: float,
            retrieval_ms: float = 0.0,
            postprocess_ms: float = 0.0,
            generation_ms: float = 0.0,
            docs_returned: int = 0,
            top_score: Optional[float] = None,
            retrieved_docs: Optional[List[Dict[str, Any]]] = None,
        ) -> Dict[str, Any]:
            total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
            res["telemetry"] = {
                "pipeline_route": route,
                "preprocess_ms": round(preprocess_ms, 2),
                "retrieval_ms": round(retrieval_ms, 2),
                "postprocess_ms": round(postprocess_ms, 2),
                "generation_ms": round(generation_ms, 2),
                "total_engine_ms": total_ms,
                "docs_returned": int(docs_returned),
                "top_score": round(float(top_score), 4) if top_score is not None else None,
                "retrieved_docs": list(retrieved_docs or []),
            }
            return res

        t_pre0 = time.perf_counter()
        clean_q = preprocess_query(query)
        q_no_accent = remove_accents(clean_q)

        # 1. Trường hợp chào hỏi
        if is_greeting(clean_q):
            pre_ms = (time.perf_counter() - t_pre0) * 1000.0
            t_gen0 = time.perf_counter()
            greeting_msg = (
                "Dạ chào bạn nhen! Rất vui được đồng hành cùng bạn khám phá miền Tây sông nước Đồng bằng sông Cửu Long.\n\n"
                "Bạn có thể hỏi mình bất cứ điều gì về du lịch miền Tây nè:\n"
                "• Hỏi theo **tên tỉnh/thành** (như **'Cần Thơ'**, **'An Giang'**, **'Cà Mau'**...) để xem trọn bộ kinh nghiệm, các điểm chơi và chỗ ăn uống ngon.\n"
                "• Hoặc hỏi thẳng **địa điểm cụ thể** (như **'Chợ nổi Cái Răng'**, **'Cồn Sơn'**, **'Nhà cổ Bình Thủy'**...) để mình mách bạn chi tiết về giờ mở cửa, giá vé, đường đi và mẹo tham quan nhé.\n\n"
                "Bạn đang tính đi đâu hay muốn tìm hiểu thông tin ở tỉnh nào trước nè?"
            )
            gen_ms = (time.perf_counter() - t_gen0) * 1000.0
            return _attach_tel({
                "answer": greeting_msg,
                "destination": "Lời chào & Hướng dẫn khám phá",
                "province": "Đồng bằng sông Cửu Long",
                "source": "https://canthotourism.vn/",
                "confidence": 1.0,
                "related_questions": [
                    "Cần Thơ",
                    "Chợ nổi Cái Răng Cần Thơ",
                    "Cồn Sơn Cần Thơ",
                    "Nhà cổ Bình Thủy"
                ],
                "status": "greeting",
                "raw_answer": greeting_msg,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="greeting", preprocess_ms=pre_ms, generation_ms=gen_ms)

        # 2. Giải quyết ngữ cảnh hội thoại nhiều lượt (Multi-turn Memory)
        last_dest, last_prov, history_text = self._extract_context_from_history(chat_history)
        spec_dest = detect_specific_destination(clean_q)
        prov_key = detect_province(clean_q)

        effective_q, context_used = self._contextualize_query(
            clean_q, spec_dest, prov_key, last_dest, last_prov
        )
        effective_q_no_accent = remove_accents(effective_q)
        if context_used:
            spec_dest = detect_specific_destination(effective_q)
            prov_key = detect_province(effective_q)

        is_dbscl_general = any(
            kw in effective_q or kw in effective_q_no_accent for kw in [
                "đbscl", "dbscl", "dong bang song cuu long", "đồng bằng sông cửu long",
                "mien tay", "miền tây", "cac tinh mien tay", "các tỉnh miền tây", "du lich mien tay", "du lịch miền tây"
            ]
        )
        intents = detect_intents(effective_q)
        pre_ms = (time.perf_counter() - t_pre0) * 1000.0

        # Kiểm tra câu hỏi mơ hồ thiếu chủ ngữ / địa điểm khi chưa có ngữ cảnh hội thoại trước đó
        has_ambig_pronoun = any(
            p in effective_q or p in effective_q_no_accent
            for p in FOLLOWUP_PRONOUNS + ["nơi này", "noi nay", "chỗ này", "cho nay"]
        )
        if (
            spec_dest is None
            and prov_key is None
            and not is_dbscl_general
            and not context_used
            and (has_ambig_pronoun or (intents and len(effective_q.split()) <= 5))
        ):
            clar_msg = (
                "Dạ bạn đang muốn hỏi thông tin cho **địa điểm du lịch hoặc tỉnh/thành nào** ở Đồng bằng sông Cửu Long ạ?\n\n"
                "Bạn vui lòng nêu rõ tên địa điểm (ví dụ: **Chợ nổi Cái Răng**, **Nhà cổ Bình Thủy**, **Vườn quốc gia Tràm Chim**, **Rừng tràm Trà Sư**...) "
                "hoặc tên tỉnh (**Cần Thơ**, **An Giang**, **Đồng Tháp**, **Cà Mau**, **Vĩnh Long**) để mình tra cứu chính xác giúp bạn nhé!"
            )
            return _attach_tel({
                "answer": clar_msg,
                "destination": "Cần làm rõ địa điểm",
                "province": "ĐBSCL",
                "source": "https://canthotourism.vn/",
                "confidence": 0.0,
                "related_questions": [
                    "Chợ nổi Cái Răng mở cửa mấy giờ?",
                    "Giá vé Nhà cổ Bình Thủy",
                    "Vườn quốc gia Tràm Chim có gì đặc biệt?",
                    "Rừng tràm Trà Sư An Giang",
                ],
                "status": "need_clarification",
                "raw_answer": clar_msg,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="need_clarification", preprocess_ms=pre_ms)

        # Kiểm tra nhanh các thực thể ngoài phạm vi / tiền đề không tồn tại tại ĐBSCL
        non_dbscl_markers = [
            "disneyland", "nui tuyet", "núi tuyết", "tau dien ngam", "tàu điện ngầm",
            "nhat ban", "nhật bản", "tokyo", "han quoc", "hàn quốc", "chau au", "châu âu",
            "python", "mysql", "javascript", "lap trinh", "lập trình", "code ",
        ]
        if any(m in effective_q or m in effective_q_no_accent for m in non_dbscl_markers):
            return _attach_tel(
                self._out_of_scope_response(query),
                route="out_of_scope",
                preprocess_ms=pre_ms,
                docs_returned=0,
                top_score=0.0,
                retrieved_docs=[],
            )

        # Kiểm tra nếu người dùng hỏi về Tây Ninh (thuộc Đông Nam Bộ - ngoài phạm vi ĐBSCL)
        is_tayninh = any(kw in effective_q or kw in effective_q_no_accent for kw in ["tây ninh", "tay ninh"])
        if is_tayninh and spec_dest is None:
            t_gen0 = time.perf_counter()
            tn_explanation = (
                "Dạ chào bạn nhen! Tỉnh **Tây Ninh (mới)** (hợp nhất từ Tây Ninh và Long An theo Nghị quyết 202/2025/QH15) thuộc vùng **Đông Nam Bộ** (miền Đông), "
                "không thuộc phạm vi vùng Đồng bằng sông Cửu Long (ĐBSCL).\n\n"
                "Vùng ĐBSCL sau khi sắp xếp địa giới hành chính hiện nay gồm **5 đơn vị hành chính cấp tỉnh/thành phố**:\n"
                "1. **Thành phố Cần Thơ** (gồm Cần Thơ, Hậu Giang, Sóc Trăng)\n"
                "2. **Tỉnh An Giang** (gồm An Giang & Kiên Giang)\n"
                "3. **Tỉnh Cà Mau** (gồm Cà Mau & Bạc Liêu)\n"
                "4. **Tỉnh Đồng Tháp** (gồm Đồng Tháp & Tiền Giang)\n"
                "5. **Tỉnh Vĩnh Long** (gồm Vĩnh Long, Bến Tre, Trà Vinh)\n\n"
                "Nếu bạn quan tâm đến du lịch miền Tây sông nước ĐBSCL, bạn hãy chọn một trong 5 tỉnh/thành trên để mình tư vấn chi tiết nhen!"
            )
            conf_tn = 1.0 if any(w in effective_q for w in ["tây ninh", "tay ninh"]) else 0.95
            gen_ms = (time.perf_counter() - t_gen0) * 1000.0
            return _attach_tel({
                "answer": tn_explanation,
                "destination": "Chỉ dẫn địa lý: Tây Ninh thuộc Đông Nam Bộ",
                "province": "Đông Nam Bộ (Ngoài phạm vi ĐBSCL)",
                "source": "https://canthotourism.vn/",
                "confidence": conf_tn,
                "related_questions": [
                    "Tổng quan du lịch ĐBSCL",
                    "Cần Thơ",
                    "An Giang",
                    "Đồng Tháp",
                    "Cà Mau",
                    "Vĩnh Long"
                ],
                "status": "success",
                "raw_answer": tn_explanation,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="domain_boundary", preprocess_ms=pre_ms, generation_ms=gen_ms)

        if is_dbscl_general and spec_dest is None and prov_key is None:
            t_ret0 = time.perf_counter()
            overview_text = get_dbscl_overview()
            ret_ms = (time.perf_counter() - t_ret0) * 1000.0
            dbscl_kws = ["đbscl", "dbscl", "miền tây", "mien tay", "đồng bằng sông cửu long", "dong bang song cuu long"]
            matched_kws = [k for k in dbscl_kws if k in effective_q or k in effective_q_no_accent]
            conf_dbscl = round(float(np.clip(0.90 + 0.04 * len(matched_kws), 0.88, 0.98)), 2)
            return _attach_tel({
                "answer": overview_text,
                "destination": "Tổng quan toàn vùng ĐBSCL (5 Cụm Tỉnh/Thành)",
                "province": "Toàn vùng Đồng bằng sông Cửu Long",
                "source": "https://canthotourism.vn/",
                "confidence": conf_dbscl,
                "related_questions": [
                    "Cần Thơ",
                    "An Giang",
                    "Cà Mau",
                    "Đồng Tháp",
                    "Vĩnh Long"
                ],
                "status": "success",
                "raw_answer": overview_text,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="dbscl_overview", preprocess_ms=pre_ms, retrieval_ms=ret_ms, docs_returned=1, top_score=conf_dbscl)

        # 3. Tra cứu tổng quan tỉnh/thành
        if spec_dest is None and prov_key and is_pure_province_lookup(effective_q, prov_key):
            t_ret0 = time.perf_counter()
            pdata = PROVINCES_DATA[prov_key]
            all_info = pdata["all_info"]
            ret_ms = (time.perf_counter() - t_ret0) * 1000.0
            q_tokens = set(effective_q.split())
            prov_tokens = set(prov_key.split())
            jaccard_overlap = len(q_tokens.intersection(prov_tokens)) / max(1, len(q_tokens))
            prov_confidence = round(float(np.clip(0.88 + 0.10 * jaccard_overlap, 0.85, 0.98)), 2)
            return _attach_tel({
                "answer": all_info,
                "destination": f"Tổng quan {pdata['name']}",
                "province": pdata["full_name"],
                "source": pdata["source"],
                "confidence": prov_confidence,
                "related_questions": [
                    f"Thông tin chi tiết {d}" for d in pdata["destinations"][:4]
                ],
                "status": "success",
                "raw_answer": all_info,
                "context_used": context_used,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="province_lookup", preprocess_ms=pre_ms, retrieval_ms=ret_ms, docs_returned=1, top_score=prov_confidence)

        # 4. Tra cứu điểm đến cụ thể (nếu hỏi tổng quan hoặc hỏi trực tiếp các mục chuẩn)
        if spec_dest and is_pure_destination_lookup(effective_q, spec_dest):
            t_ret0 = time.perf_counter()
            spec_intent = None
            if "address" in intents:
                spec_intent = "address"
            elif "time_hours" in intents:
                spec_intent = "time_hours"
            elif "ticket_price" in intents:
                spec_intent = "ticket_price"
            elif "transport" in intents:
                spec_intent = "transport"

            detailed_answer = format_destination_detail(spec_dest, specific_intent=spec_intent)
            prov_name = self._get_dest_province(spec_dest)
            source_url = self._get_dest_source(spec_dest)
            ret_ms = (time.perf_counter() - t_ret0) * 1000.0

            q_tokens = set(effective_q.split())
            dest_tokens = set(spec_dest.lower().split())
            overlap_ratio = len(q_tokens.intersection(dest_tokens)) / max(1, len(q_tokens))
            dest_confidence = round(float(np.clip(0.88 + 0.10 * overlap_ratio, 0.85, 0.98)), 2)

            related = [
                f"Giá vé tham quan {spec_dest}",
                f"Khung giờ đẹp nhất tại {spec_dest}",
                f"Cách di chuyển đến {spec_dest}"
            ]

            return _attach_tel({
                "answer": detailed_answer,
                "destination": spec_dest,
                "province": prov_name,
                "source": source_url,
                "confidence": dest_confidence,
                "related_questions": related,
                "status": "success",
                "raw_answer": detailed_answer,
                "matched_question": query,
                "context_used": context_used,
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }, route="destination_lookup", preprocess_ms=pre_ms, retrieval_ms=ret_ms, docs_returned=1, top_score=dest_confidence)

        # 5. Hybrid Retrieval (BM25 + FAISS Vector + TF-IDF Cosine)
        t_ret0 = time.perf_counter()
        candidates, combined_scores, best_doc = self._hybrid_retrieve(effective_q, effective_q_no_accent)
        ret_ms = (time.perf_counter() - t_ret0) * 1000.0

        t_post0 = time.perf_counter()
        if best_doc is None or len(combined_scores) == 0:
            post_ms = (time.perf_counter() - t_post0) * 1000.0
            return _attach_tel(
                self._out_of_scope_response(query),
                route="out_of_scope",
                preprocess_ms=pre_ms,
                retrieval_ms=ret_ms,
                postprocess_ms=post_ms,
                docs_returned=0,
                top_score=0.0,
                retrieved_docs=[],
            )

        best_idx = int(np.argmax(combined_scores))
        best_score = float(combined_scores[best_idx])
        best_tfidf = float(self._last_retrieval_trace[0].get("tfidf_sim", 0.0)) if self._last_retrieval_trace else 0.0

        if best_score < 0.20 or (
            best_tfidf < 0.08 and spec_dest is None and prov_key is None and not is_dbscl_general
        ):
            post_ms = (time.perf_counter() - t_post0) * 1000.0
            fallback_res = self._ask_clarification_or_out_of_scope(effective_q, prov_key, spec_dest)
            fb_route = "province_fallback" if fallback_res.get("status") == "success" else "out_of_scope"
            return _attach_tel(
                fallback_res,
                route=fb_route,
                preprocess_ms=pre_ms,
                retrieval_ms=ret_ms,
                postprocess_ms=post_ms,
                docs_returned=len(candidates),
                top_score=best_score,
                retrieved_docs=self._last_retrieval_trace,
            )

        meta = best_doc.metadata
        dest_found = meta.get("dia_diem")
        prov_name = meta.get("tinh_thanh", self._get_dest_province(dest_found))
        source_url = meta.get("nguon", self._get_dest_source(dest_found))
        raw_ans = meta.get("cau_tra_loi", "")

        addr_line = ""
        if dest_found in DESTINATION_FULL_DETAILS:
            official_addr = DESTINATION_FULL_DETAILS[dest_found].get("address")
            if official_addr and (
                "address" in intents
                or any(
                    k in effective_q or k in effective_q_no_accent
                    for k in [
                        "dia chi", "địa chỉ", "o dau", "ở đâu", "vi tri", "vị trí", "toa lac", "tọa lạc",
                        "thuoc quan", "thuộc quận", "thuoc huyen", "thuộc huyện", "thuoc tinh", "thuộc tỉnh",
                        "thuoc xa", "thuộc xã", "thuoc phuong", "thuộc phường", "thuoc thi xa", "thuộc thị xã",
                        "thuoc tp", "thuộc tp"
                    ]
                )
            ):
                addr_line = f"📍 **Địa chỉ hành chính hiện hành:** {official_addr}\n\n"

        # Tính Confidence Score kết hợp
        dest_found_lower = dest_found.lower()
        dest_found_no = remove_accents(dest_found_lower)
        dest_aliases = [dest_found_lower, dest_found_no]
        if dest_found in SPECIFIC_DESTINATIONS:
            dest_aliases.extend(SPECIFIC_DESTINATIONS[dest_found])
        has_entity_match = any(alias in effective_q or alias in effective_q_no_accent for alias in dest_aliases)

        tau = 0.15
        cand_scores = np.array(combined_scores[:10], dtype=float)
        if has_entity_match and best_idx < len(cand_scores):
            cand_scores[best_idx] += 0.20
        exp_cand = np.exp((cand_scores - np.max(cand_scores)) / tau)
        p_softmax = float(exp_cand[best_idx] / np.sum(exp_cand))

        norm_semantic = min(1.0, best_score / 0.70)
        reciprocal_rank = 1.0
        entity_weight = 1.0 if has_entity_match else 0.80

        prob_confidence = (0.50 * norm_semantic + 0.30 * p_softmax + 0.20 * reciprocal_rank) * entity_weight
        display_confidence = round(float(np.clip(prob_confidence, 0.15, 0.98)), 2)
        post_ms = (time.perf_counter() - t_post0) * 1000.0

        # 6. Tạo câu trả lời (Ollama cục bộ nếu bật, hoặc Grounded Template)
        t_gen0 = time.perf_counter()
        synthesized_ans = None
        if self.ollama_synthesizer and self.ollama_synthesizer.ready:
            synthesized_ans = self.ollama_synthesizer.synthesize(
                question=effective_q,
                context_docs=candidates[:3],
                history_text=history_text,
            )

        final_body = synthesized_ans if synthesized_ans else raw_ans

        formatted_answer = (
            f"Dạ, về câu hỏi của bạn tại **{dest_found}** ({prov_name}):\n\n"
            f"{addr_line}"
            f"{final_body}\n\n"
            f"🔗 **Cổng du lịch chính thức:** [{source_url}]({source_url})\n\n"
            f"Nếu bạn cần mình mách thêm chỗ ăn ngon, khách sạn hoặc cách di chuyển đến đây thì cứ nhắn nhé!"
        )
        gen_ms = (time.perf_counter() - t_gen0) * 1000.0

        return _attach_tel({
            "answer": formatted_answer,
            "destination": dest_found,
            "province": prov_name,
            "source": source_url,
            "confidence": display_confidence,
            "related_questions": [
                f"Giá vé tham quan {dest_found}",
                f"Khung giờ đẹp nhất tại {dest_found}",
                f"Ẩm thực đặc sản gần {dest_found}"
            ],
            "raw_answer": final_body,
            "matched_question": meta.get("cau_hoi_goc"),
            "status": "success",
            "context_used": context_used,
            "retrieval_mode": self.retrieval_mode,
            "llm_mode": self.llm_mode,
        }, route="hybrid_rag", preprocess_ms=pre_ms, retrieval_ms=ret_ms, postprocess_ms=post_ms, generation_ms=gen_ms, docs_returned=len(candidates), top_score=best_score, retrieved_docs=self._last_retrieval_trace)

    def _ask_clarification_or_out_of_scope(
        self, query: str, prov_key: Optional[str], spec_dest: Optional[str]
    ) -> Dict[str, Any]:
        clean_q = preprocess_query(query)
        if prov_key and prov_key in PROVINCES_DATA:
            pdata = PROVINCES_DATA[prov_key]
            q_tokens = set(clean_q.split())
            prov_tokens = set(prov_key.split())
            jaccard_overlap = len(q_tokens.intersection(prov_tokens)) / max(1, len(q_tokens))
            prov_conf = round(float(np.clip(0.85 + 0.10 * jaccard_overlap, 0.80, 0.95)), 2)
            return {
                "answer": pdata["all_info"],
                "destination": f"Tổng quan {pdata['name']}",
                "province": pdata["full_name"],
                "source": pdata["source"],
                "confidence": prov_conf,
                "related_questions": [f"Thông tin {d}" for d in pdata["destinations"][:4]],
                "status": "success",
                "raw_answer": pdata["all_info"],
                "retrieval_mode": self.retrieval_mode,
                "llm_mode": self.llm_mode,
            }

        return self._out_of_scope_response(query)

    def _out_of_scope_response(self, query: str) -> Dict[str, Any]:
        out_msg = (
            f"Dạ, câu hỏi về: '{query}' nằm ngoài cẩm nang du lịch miền Tây rồi bạn ơi! "
            "Mình chỉ rành nhất về các điểm tham quan, ẩm thực, giá vé và kinh nghiệm du lịch tại các tỉnh Đồng bằng sông Cửu Long thôi nè.\n\n"
            "Bạn thử hỏi mình về các điểm du lịch nổi tiếng miền Tây xem sao nha:\n"
            "• Hỏi theo tỉnh/thành: Gõ 'Cần Thơ', 'An Giang', 'Cà Mau', 'Đồng Tháp', 'Vĩnh Long' để xem trọn gói thông tin.\n"
            "• Hỏi điểm đến cụ thể: Gõ 'Chợ nổi Cái Răng', 'Cồn Sơn', 'Bến Ninh Kiều', 'Nhà cổ Bình Thủy', 'Rừng tràm Trà Sư', 'Mũi Cà Mau'...\n\n"
            "Bạn đang lên kế hoạch đi đâu ở miền Tây, nhắn mình hỗ trợ nhé!"
        )
        return {
            "answer": out_msg,
            "destination": "Ngoài phạm vi tra cứu",
            "province": "ĐBSCL",
            "source": "https://canthotourism.vn/",
            "confidence": 0.0,
            "related_questions": [
                "Cần Thơ",
                "Chợ nổi Cái Răng Cần Thơ",
                "Cồn Sơn Cần Thơ",
                "Nhà cổ Bình Thủy"
            ],
            "status": "out_of_scope",
            "raw_answer": out_msg,
            "retrieval_mode": self.retrieval_mode,
            "llm_mode": self.llm_mode,
        }

    def ask(
        self, query: str, chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Giao diện gọi Chatbot qua LangChain Runnable Chain (hỗ trợ lịch sử hội thoại)."""
        return self.chain.invoke({"query": query, "chat_history": chat_history})


if __name__ == "__main__":
    bot = DBSCLTourismChatbot()
    test_queries = [
        "Chợ nổi Cái Răng",
        "ở đó mấy giờ đi đẹp nhất?",
        "giá vé Nhà cổ Bình Thủy",
    ]

    print("\n" + "=" * 70)
    print(f"DEMO CHATBOT ĐBSCL | {bot.retrieval_mode} | {bot.llm_mode}")
    print("=" * 70)
    for q in test_queries:
        print(f"\n[User]: {q}")
        res = bot.ask(q)
        print(f"[Bot] (Status: {res.get('status')}, Điểm đến: {res.get('destination')}, Context: {res.get('context_used', False)}):")
        print(res["answer"][:300] + "..." if len(res["answer"]) > 300 else res["answer"])
