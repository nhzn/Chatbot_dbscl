# -*- coding: utf-8 -*-
"""
Module RAG Offline (FAISS Vector Store + Vietnamese Embeddings + Local Ollama LLM)
được điều phối qua LangChain LCEL (100% Local / Không API ngoài).
"""

import os
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
import json
import urllib.request
from typing import List, Optional, Tuple, Dict, Any

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

DEFAULT_EMBEDDING_MODEL = os.environ.get(
    "EMBEDDING_MODEL_NAME", "intfloat/multilingual-e5-small"
)
DEFAULT_OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
DEFAULT_OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "")
FAISS_INDEX_DIR = os.path.join(os.path.dirname(__file__), "faiss_index")


def _get_embeddings(model_name: str = DEFAULT_EMBEDDING_MODEL):
    """Khởi tạo mô hình Embedding tiếng Việt/đa ngôn ngữ chạy 100% cục bộ trên CPU."""
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except ImportError:
        from langchain_community.embeddings import HuggingFaceEmbeddings

    model_kwargs = {"device": "cpu"}
    encode_kwargs = {"normalize_embeddings": True}
    try:
        # Ưu tiên nạp từ cache local nếu đã tải sẵn để chạy 100% offline
        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={**model_kwargs, "local_files_only": True},
            encode_kwargs=encode_kwargs,
        )
    except Exception:
        # Lần đầu chưa có cache local sẽ tải về cache máy cục bộ
        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs=model_kwargs,
            encode_kwargs=encode_kwargs,
        )


class LocalVectorStoreManager:
    """Quản lý FAISS Vector Store cục bộ cho truy xuất ngữ nghĩa tiếng Việt."""

    def __init__(
        self,
        vector_docs: List[Document],
        index_dir: str = FAISS_INDEX_DIR,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
    ):
        self.index_dir = index_dir
        self.model_name = model_name
        self.vector_store = None
        self.embeddings = None
        self.ready = False
        self.error_msg: Optional[str] = None
        self._init_store(vector_docs)

    def _init_store(self, vector_docs: List[Document]) -> None:
        try:
            from langchain_community.vectorstores import FAISS

            self.embeddings = _get_embeddings(self.model_name)
            meta_file = os.path.join(self.index_dir, "index_meta.json")
            bin_file = os.path.join(self.index_dir, "faiss_store.bin")
            expected_count = len(vector_docs)

            if os.path.exists(bin_file) and os.path.exists(meta_file):
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                    if (
                        meta.get("doc_count") == expected_count
                        and meta.get("model_name") == self.model_name
                    ):
                        with open(bin_file, "rb") as bf:
                            raw_bytes = bf.read()
                        self.vector_store = FAISS.deserialize_from_bytes(
                            embeddings=self.embeddings,
                            serialized=raw_bytes,
                            allow_dangerous_deserialization=True,
                        )
                        self.ready = True
                        return
                except Exception:
                    pass

            if not vector_docs:
                self.error_msg = "Không có tài liệu để xây dựng FAISS index."
                return

            os.makedirs(self.index_dir, exist_ok=True)
            self.vector_store = FAISS.from_documents(vector_docs, self.embeddings)
            raw_bytes = self.vector_store.serialize_to_bytes()
            with open(bin_file, "wb") as bf:
                bf.write(raw_bytes)
            with open(meta_file, "w", encoding="utf-8") as f:
                json.dump(
                    {"doc_count": expected_count, "model_name": self.model_name},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            self.ready = True
        except Exception as exc:
            self.ready = False
            self.error_msg = str(exc)

    def search_with_scores(self, query: str, k: int = 6) -> List[Tuple[Document, float]]:
        """Tìm kiếm ngữ nghĩa trên FAISS, trả về (Document, similarity_score trong [0, 1])."""
        if not self.ready or self.vector_store is None:
            return []
        try:
            # FAISS với normalize_embeddings=True trả về khoảng cách L2 bình phương: d^2 = 2 - 2*cos
            results = self.vector_store.similarity_search_with_score(query, k=k)
            normalized: List[Tuple[Document, float]] = []
            for doc, dist in results:
                sim = max(0.0, min(1.0, 1.0 - float(dist) / 2.0))
                normalized.append((doc, sim))
            return normalized
        except Exception:
            return []


def detect_local_ollama_model(
    base_url: str = DEFAULT_OLLAMA_BASE_URL,
    preferred_model: str = DEFAULT_OLLAMA_MODEL,
) -> Optional[str]:
    """Kiểm tra Ollama cục bộ đang chạy và chọn model phù hợp nhất."""
    try:
        req = urllib.request.Request(f"{base_url.rstrip('/')}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=0.6) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        if not models:
            return None

        if preferred_model:
            for m in models:
                if preferred_model in m:
                    return m

        priority_prefixes = ["qwen2.5", "qwen2", "llama3.2", "llama3", "gemma2", "mistral"]
        for prefix in priority_prefixes:
            for m in models:
                if m.lower().startswith(prefix):
                    return m
        return models[0]
    except Exception:
        return None


class LocalOllamaSynthesizer:
    """
    Bộ tổng hợp câu trả lời tự nhiên chạy hoàn toàn cục bộ qua Ollama + LangChain LCEL.
    Chỉ tổng hợp dựa trên ngữ cảnh đã truy xuất (Grounded RAG) để chống ảo giác.
    """

    def __init__(
        self,
        base_url: str = DEFAULT_OLLAMA_BASE_URL,
        model_name: Optional[str] = None,
    ):
        self.base_url = base_url
        self.model_name = model_name or detect_local_ollama_model(base_url)
        self.chain = None
        self.ready = False

        if self.model_name:
            self._build_chain()

    def _build_chain(self) -> None:
        try:
            try:
                from langchain_ollama import ChatOllama
            except ImportError:
                from langchain_community.chat_models import ChatOllama

            llm = ChatOllama(
                model=self.model_name,
                base_url=self.base_url,
                temperature=0.1,
                num_predict=450,
            )

            prompt = ChatPromptTemplate.from_messages([
                (
                    "system",
                    "Bạn là trợ lý ảo du lịch Đồng bằng sông Cửu Long (ĐBSCL) thân thiện, xưng 'mình' và gọi 'bạn'.\n"
                    "QUY TẮC BẮT BUỘC:\n"
                    "1. CHỈ sử dụng thông tin có trong phần NGỮ CẢNH TRI THỨC bên dưới để trả lời.\n"
                    "2. KHÔNG tự bịa đặt giá vé, giờ mở cửa, địa chỉ hoặc sự kiện không có trong ngữ cảnh.\n"
                    "3. Nếu ngữ cảnh có địa chỉ hành chính, giá vé, giờ mở cửa, hãy trình bày rõ ràng, mạch lạc bằng tiếng Việt tự nhiên.\n"
                    "4. Trả lời ngắn gọn, súc tích (khoảng 3-6 câu hoặc gạch đầu dòng dễ đọc)."
                ),
                (
                    "human",
                    "LỊCH SỬ HỘI THOẠI GẦN ĐÂY:\n{history}\n\n"
                    "NGỮ CẢNH TRI THỨC ĐBSCL:\n{context}\n\n"
                    "CÂU HỎI HIỆN TẠI: {question}"
                ),
            ])

            self.chain = prompt | llm | StrOutputParser()
            self.ready = True
        except Exception:
            self.ready = False

    def synthesize(
        self,
        question: str,
        context_docs: List[Document],
        history_text: str = "Không có",
    ) -> Optional[str]:
        """Tổng hợp câu trả lời tự nhiên từ các Document đã truy xuất."""
        if not self.ready or self.chain is None or not context_docs:
            return None
        try:
            context_blocks = []
            for idx, doc in enumerate(context_docs[:3], start=1):
                meta = doc.metadata or {}
                dest = meta.get("dia_diem", "")
                prov = meta.get("tinh_thanh", "")
                ans = meta.get("cau_tra_loi") or doc.page_content
                context_blocks.append(f"[{idx}] {dest} ({prov}): {ans}")

            context_str = "\n\n".join(context_blocks)
            result = self.chain.invoke({
                "history": history_text or "Không có",
                "context": context_str,
                "question": question,
            })
            cleaned = (result or "").strip()
            return cleaned if len(cleaned) >= 15 else None
        except Exception:
            return None
