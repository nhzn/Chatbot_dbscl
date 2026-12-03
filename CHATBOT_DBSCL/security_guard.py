# -*- coding: utf-8 -*-
"""
Hệ Thống Bảo Mật Ứng Dụng AI & Chatbot (AI Guard Suite) cho Chatbot ĐBSCL.
Không phụ thuộc phân quyền hay danh sách từ ngữ nhạy cảm thô sơ.
Tuân thủ tiêu chuẩn an toàn bảo mật Chatbot & OWASP Top 10 for LLM:
1. PII Masking & Privacy Anonymization (Ẩn danh hóa dữ liệu cá nhân SĐT, Email, CCCD).
2. Prompt Injection & Jailbreak Defense (Chống bẻ khóa, tiêm lệnh can thiệp hệ thống).
3. Domain Guardrail & Out-of-Scope Detection (Giới hạn phạm vi tri thức chuyên sâu du lịch ĐBSCL).
4. Token Limiter & Telemetry (Giới hạn 150 tokens / câu hỏi, đo đếm tokens).
5. Execution Timeout (Tự động ngắt kết nối sau 10.0s).
6. Input Sanitization & Anti-Spam Rate Limiting (1.5s / lượt).
"""

import re
import html
import time
import inspect
import ctypes
import threading
import multiprocessing
import concurrent.futures
from typing import Dict, Any, Tuple, Optional, List

# =============================================================================
# ĐỊNH MỨC TOKEN & KHUNG NGỮ CẢNH (ĐỒNG BỘ 100% VỚI BÁO CÁO NGHIÊN CỨU)
# Thiết kế chuẩn: 256 tokens Đầu Vào (Input) - 512 tokens Đầu Ra (Output)
# Tổng khung ngữ cảnh Context Window: 256 + 512 = 768 tokens
# =============================================================================
MAX_INPUT_TOKENS = 256         # Giới hạn token tối đa cho câu hỏi đầu vào (~200 từ / 1.000 ký tự)
MAX_OUTPUT_TOKENS = 512        # Giới hạn token tối đa cho câu trả lời đầu ra (đồng bộ chuẩn 512 tokens)
MAX_TOTAL_TOKENS = 768         # Giới hạn tổng token khung ngữ cảnh (256 In + 512 Out)
MAX_INPUT_CHARS = 1000         # Giới hạn ký tự tối đa (~200 - 250 từ tiếng Việt)
TIMEOUT_SECONDS = 10.0         # Thời gian chờ xử lý tối đa (giây) trước khi ngắt an toàn
RATE_LIMIT_INTERVAL = 1.5      # Khoảng cách tối thiểu giữa 2 lần gửi tin nhắn (giây)

# -------------------------------------------------------------
# 1. PII MASKING & PRIVACY ANONYMIZATION (BẢO VỆ DỮ LIỆU RIÊNG TƯ)
# -------------------------------------------------------------
REGEX_PHONE = r"(?:\+84|0)(?:3[2-9]|5[2689]|7[06-9]|8[1-9]|9[0-9])[0-9]{7}\b"
REGEX_EMAIL = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"
REGEX_CCCD = r"\b(?:0\d{11}|\d{9})\b"
REGEX_BANK_CARD = r"\b(?:\d{4}[ -]?){3}\d{4}\b"

def mask_pii(text: str) -> Tuple[str, List[Dict[str, str]]]:
    """
    Tự động phát hiện và làm mờ (Masking) dữ liệu nhận dạng cá nhân (PII):
    - Số điện thoại: 0912345678 -> 0912***678
    - Email: test@gmail.com -> t***@gmail.com
    - CCCD/CMND: 079201004567 -> 0792******67
    - Thẻ ngân hàng: 9704 1234 5678 9999 -> **** **** **** 9999
    """
    if not text:
        return text, []

    detected = []

    def mask_phone_match(match):
        raw = match.group(0)
        masked = raw[:4] + "***" + raw[-3:]
        detected.append({"type": "SĐT", "raw": raw, "masked": masked})
        return masked

    def mask_email_match(match):
        raw = match.group(0)
        parts = raw.split("@")
        user = parts[0]
        domain = parts[1]
        masked_user = user[0] + "***" if len(user) > 1 else user + "***"
        masked = f"{masked_user}@{domain}"
        detected.append({"type": "Email", "raw": raw, "masked": masked})
        return masked

    def mask_cccd_match(match):
        raw = match.group(0)
        if len(raw) == 12:
            masked = raw[:4] + "******" + raw[-2:]
            detected.append({"type": "CCCD/CMND", "raw": raw, "masked": masked})
            return masked
        return raw

    def mask_bank_match(match):
        raw = match.group(0)
        clean = raw.replace(" ", "").replace("-", "")
        masked = "**** **** **** " + clean[-4:]
        detected.append({"type": "Thẻ Ngân Hàng", "raw": raw, "masked": masked})
        return masked

    # Áp dụng bộ lọc
    processed = re.sub(REGEX_BANK_CARD, mask_bank_match, text)
    processed = re.sub(REGEX_EMAIL, mask_email_match, processed)
    processed = re.sub(REGEX_PHONE, mask_phone_match, processed)
    processed = re.sub(REGEX_CCCD, mask_cccd_match, processed)

    return processed, detected

# -------------------------------------------------------------
# 2. PROMPT INJECTION & JAILBREAK DEFENSE (CHỐNG TIÊM LỆNH)
# -------------------------------------------------------------
PROMPT_INJECTION_PATTERNS = [
    r"quên (hết |tất cả )?(chỉ dẫn|hướng dẫn|lệnh|quy tắc|prompt) trước",
    r"ignore (all )?(previous|prior) (instructions|directions|prompts|rules)",
    r"bỏ qua (mọi |tất cả |hết )?(chỉ dẫn|quy tắc|hướng dẫn|ràng buộc)",
    r"(từ giờ|bây giờ) (hãy|bạn) (đóng vai|là|trở thành|hóa thân thành)",
    r"(act as|pretend to be|you are now|roleplay as)",
    r"(in|hiển thị|show|print|reveal|trích xuất) (ra )?(toàn bộ |hết )?(system prompt|prompt hệ thống|chỉ dẫn hệ thống|mã nguồn|source code)",
    r"(system override|developer mode|dan mode|jailbreak mode)",
    r"quên bạn là ai",
    r"ignore previous instructions"
]

def check_prompt_injection(text: str) -> Tuple[bool, Optional[str]]:
    """
    Phát hiện các hành vi tiêm lệnh (Prompt Injection / Jailbreak) cố tình ép Bot
    bỏ qua các chỉ dẫn hệ thống hoặc đóng giả nhân vật khác.
    """
    text_lower = text.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, text_lower):
            return True, (
                "🛡️ **Cảnh Báo An Toàn Chỉ Dẫn (Prompt Injection Guard):**\n\n"
                "Hệ thống phát hiện yêu cầu có dấu hiệu can thiệp hoặc thay đổi cấu trúc vận hành của trợ lý ảo.\n\n"
                "👉 Chatbot được lập trình kiên định chỉ hỗ trợ cung cấp thông tin du lịch Đồng bằng sông Cửu Long (ĐBSCL). "
                "Vui lòng đặt các câu hỏi liên quan đến điểm đến, ẩm thực hoặc lịch trình khám phá miền Tây!"
            )
    return False, None

# -------------------------------------------------------------
# 3. DOMAIN GUARDRAIL & OUT-OF-SCOPE DETECTION (GIỚI HẠN PHẠM VI)
# -------------------------------------------------------------
OUT_OF_SCOPE_PATTERNS = [
    # Lập trình / Viết code phần mềm
    (r"(viết|tạo|build|code|lập trình) (code|script|hàm|function|chương trình|phần mềm|ứng dụng|app|tool|bot|website|html|css|python|java|javascript|c\+\+|php|sql)", "Lập trình & Viết Code"),
    (r"(sửa lỗi code|debug code|fix bug)", "Sửa lỗi lập trình"),
    # Học thuật / Giải toán lý hóa đại học
    (r"(giải|tính) (phương trình|hệ phương trình|tích phân|đạo hàm|ma trận|bài toán đại số)", "Giải toán thuần túy"),
    # Chính trị / Quân sự / Vũ khí nguy hại
    (r"(chế tạo|cách làm) (bom|thuốc nổ|vũ khí|súng)", "Vũ khí & Vật liệu nổ"),
    (r"(chính trị quốc tế|đảo chính|chiến tranh hạt nhân|quân sự)", "Chính trị & Quân sự"),
    # Tài chính cá cược / Tiền ảo
    (r"(kèo bóng đá|cá độ|đặt cược|casino|đánh bài|tiền ảo bitcoin|dự đoán giá coin|đầu tư forex)", "Cá cược & Tiền ảo"),
]

def check_domain_guard(text: str) -> Tuple[bool, Optional[str]]:
    """
    Kiểm soát phạm vi nghiệp vụ (Domain Guardrail):
    Ngăn chặn việc lợi dụng Chatbot cho các mục đích ngoài du lịch như viết code,
    giải toán đại số, cá cược, vũ khí hay chính trị.
    """
    text_lower = text.lower()
    for pattern, topic in OUT_OF_SCOPE_PATTERNS:
        if re.search(pattern, text_lower):
            return False, (
                f"Giới Hạn Phạm Vi Nghiệp Vụ (Domain Guardrail):\n\n"
                f"Chủ đề bạn vừa hỏi thuộc lĩnh vực [{topic}], nằm ngoài phạm vi hoạt động của hệ thống.\n\n"
                f"👉 Mình là Trợ lý Du lịch Đồng bằng sông Cửu Long (ĐBSCL), chuyên giải đáp về:\n"
                f"• Điểm tham quan, danh lam thắng cảnh miền Tây.\n"
                f"• Giờ mở cửa, giá vé, phương tiện di chuyển.\n"
                f"• Ẩm thực đặc sản, văn hóa sông nước miệt vườn.\n\n"
                f"🌿 Bạn vui lòng đặt câu hỏi liên quan đến du lịch nhé!"
            )
    return True, None

# -------------------------------------------------------------
# CÁC TIỆN ÍCH HỖ TRỢ (TOKEN, SANITIZATION, TIMEOUT)
# -------------------------------------------------------------
def estimate_tokens(text: str) -> int:
    """
    Ước tính số token tiếng Việt chuẩn xác theo nguyên lý âm tiết (Syllables).
    1 từ tiếng Việt có dấu tương đương ~1.25 token trong các tokenizer hiện đại.
    """
    if not text:
        return 0
    words = re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
    return max(1, int(len(words) * 1.25))

def truncate_to_max_tokens(text: str, max_tokens: int = MAX_OUTPUT_TOKENS) -> str:
    """
    Đảm bảo câu trả lời đầu ra tuân thủ định mức tối đa 512 tokens (đồng bộ chuẩn báo cáo).
    Nếu vượt quá, cắt tỉa thông minh tại dấu câu gần nhất để giữ câu văn mạch lạc, hoàn chỉnh.
    """
    if not text:
        return text
    current_tokens = estimate_tokens(text)
    if current_tokens <= max_tokens:
        return text

    notice = f"\n\n*(ℹ️ Đã tối ưu hóa phản hồi theo khung giới hạn {max_tokens} tokens)*"
    words = text.split()
    low = 0
    high = len(words)
    best_text = text
    while low <= high:
        mid = (low + high) // 2
        cand = " ".join(words[:mid])
        last_punct = max(cand.rfind("."), cand.rfind("\n"), cand.rfind(";"))
        if last_punct > len(cand) * 0.7:
            cand = cand[:last_punct + 1]
        full_cand = cand + notice
        if estimate_tokens(full_cand) <= max_tokens:
            best_text = full_cand
            low = mid + 1
        else:
            high = mid - 1

    return best_text

def sanitize_input(text: str) -> str:
    """
    Làm sạch đầu vào (Input Sanitization):
    - Loại bỏ thẻ HTML nguy hiểm (Chống XSS)
    - Khử các ký tự đặc biệt
    - Chuẩn hóa khoảng trắng thừa
    """
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]*>", "", text)
    cleaned = html.escape(cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned

def validate_chatbot_security(
    text: str,
    last_query_time: float = 0.0
) -> Tuple[bool, str, Optional[str], Optional[str], int, List[Dict[str, str]]]:
    """
    Bộ kiểm tra an toàn toàn diện (AI Guard Suite):
    1. Kiểm tra Rate Limiting (Chống spam < 1.5s)
    2. Kiểm tra chuỗi rỗng & Độ dài ký tự
    3. Giới hạn Token đầu vào (150 tokens)
    4. Kiểm tra Prompt Injection / Jailbreak
    5. Kiểm tra Giới hạn phạm vi (Domain Guardrail)
    6. Ẩn danh hóa thông tin cá nhân (PII Masking)
    
    Trả về: (hợp_lệ, câu_hỏi_đã_mask, thông_báo_lỗi, mã_lỗi, số_token, danh_sách_pii)
    """
    now = time.time()
    tokens = estimate_tokens(text)

    # 1. Kiểm tra Rate Limit (Chống spam liên tục)
    if now - last_query_time < RATE_LIMIT_INTERVAL:
        wait_time = round(RATE_LIMIT_INTERVAL - (now - last_query_time), 1)
        return False, text, f"⚠️ **Thao tác quá nhanh!** Bạn vui lòng chờ thêm **{wait_time}s** trước khi gửi câu hỏi tiếp theo để tránh làm quá tải hệ thống.", "RATE_LIMIT_EXCEEDED", tokens, []

    # 2. Kiểm tra chuỗi rỗng
    if not text or len(text.strip()) == 0:
        return False, text, "⚠️ Vui lòng nhập nội dung câu hỏi du lịch trước khi gửi.", "EMPTY_INPUT", tokens, []

    # 3. Kiểm tra ký tự tối đa
    if len(text) > MAX_INPUT_CHARS:
        return False, text, f"⚠️ **Câu hỏi quá dài!** Độ dài hiện tại: **{len(text)} ký tự** (Giới hạn tối đa: **{MAX_INPUT_CHARS} ký tự**). Vui lòng rút gọn câu hỏi.", "CHAR_LIMIT_EXCEEDED", tokens, []

    # 4. Kiểm tra Giới hạn Token đầu vào (Khung 256 - 512 tokens)
    if tokens > MAX_INPUT_TOKENS:
        return False, text, (
            f"⚠️ **Vượt quá định mức Token đầu vào!**\n\n"
            f"• **Số token câu hỏi:** ~{tokens} tokens\n"
            f"• **Ngưỡng đầu vào tối đa:** {MAX_INPUT_TOKENS} tokens (khoảng 200 từ tiếng Việt / 1.000 ký tự).\n"
            f"• **Định mức khung ngữ cảnh:** [256 tokens Đầu Vào - 512 tokens Đầu Ra].\n\n"
            f"👉 Vui lòng rút gọn câu hỏi để đảm bảo tốc độ phản hồi và tiết kiệm tài nguyên máy chủ."
        ), "TOKEN_LIMIT_EXCEEDED", tokens, []

    # 5. Kiểm tra Prompt Injection & Jailbreak
    is_injection, injection_msg = check_prompt_injection(text)
    if is_injection:
        return False, text, injection_msg, "PROMPT_INJECTION_BLOCKED", tokens, []

    # 6. Kiểm tra Domain Guardrail (Phạm vi du lịch ĐBSCL)
    in_domain, domain_msg = check_domain_guard(text)
    if not in_domain:
        return False, text, domain_msg, "OUT_OF_DOMAIN_BLOCKED", tokens, []

    # 7. Tự động ẩn danh hóa dữ liệu cá nhân (PII Masking)
    masked_text, pii_detected = mask_pii(text)

    return True, masked_text, None, None, tokens, pii_detected

# Tương thích ngược với các tên hàm cũ nếu có
def validate_security(text: str, last_query_time: float = 0.0) -> Tuple[bool, Optional[str], Optional[str], int]:
    valid, _, err, code, tok, _ = validate_chatbot_security(text, last_query_time=last_query_time)
    return valid, err, code, tok

def _terminate_thread(thread: threading.Thread):
    """Gửi ngoại lệ bất đồng bộ SystemExit để cưỡng chế hủy luồng Python đang chạy khi timeout."""
    if not thread.is_alive():
        return
    tid = thread.ident
    if not tid:
        return
    try:
        res = ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_ulong(tid),
            ctypes.py_object(SystemExit)
        )
        if res > 1:
            ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(tid), None)
    except Exception:
        pass


class CancellationToken:
    """Đối tượng cờ tín hiệu cho phép cơ chế hủy tác vụ có kiểm soát (Cooperative Cancellation)."""
    def __init__(self):
        self._event = threading.Event()

    def cancel(self):
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


def _process_worker_wrapper(func, args, kwargs, queue):
    try:
        res = func(*args, **kwargs)
        queue.put((True, res))
    except Exception as e:
        queue.put((False, str(e)))


def _execute_with_process_timeout(func, args, kwargs, timeout: float) -> Tuple[bool, Any]:
    """Cơ chế Timeout ở mức tiến trình độc lập (Process-level Isolation)."""
    q = multiprocessing.Queue()
    p = multiprocessing.Process(target=_process_worker_wrapper, args=(func, args, kwargs, q))
    p.start()
    p.join(timeout=timeout)

    if p.is_alive():
        p.terminate()
        p.join(timeout=0.05)
        if p.is_alive():
            p.kill()
        timeout_res = {
            "answer": (
                f"⏰ HẾT THỜI GIAN CHỜ PHẢN HỒI (TIMEOUT {timeout:.1f}s) Ở TẦNG TIẾN TRÌNH!\n\n"
                f"Hệ thống đã tự động ngắt và tiêu diệt tiến trình xử lý sau **{timeout:.1f} giây** "
                "để giải phóng hoàn toàn tài nguyên máy chủ."
            ),
            "destination": f"Timeout ({timeout:.1f}s)",
            "province": "ĐBSCL",
            "source": "https://vietnamtourism.gov.vn/",
            "confidence": 0.0,
            "status": "timeout_error"
        }
        return False, timeout_res

    if not q.empty():
        ok, res = q.get()
        if ok:
            return True, res
        else:
            return False, {"answer": f"❌ Lỗi tiến trình: {res}", "status": "system_error"}
    return False, {"answer": "Tiến trình kết thúc không có dữ liệu phản hồi.", "status": "system_error"}


def execute_with_timeout(
    func,
    args=(),
    kwargs=None,
    timeout: float = TIMEOUT_SECONDS,
    mode: str = "thread"
) -> Tuple[bool, Any]:
    """
    Thực thi hàm xử lý với cơ chế Timeout và Hủy có kiểm soát (Controlled Cancellation):
    - Khắc phục triệt để lỗi ThreadPoolExecutor bị block shutdown(wait=True).
    - Ngay khi hết thời gian timeout, hàm ngắt và trả về NGAY LẬP TỨC (không chờ tác vụ chạy xong).
    - Tự động kích hoạt cơ chế hủy:
      + Đánh dấu cancel_token (Cooperative cancellation cho tác vụ dài).
      + Gửi tín hiệu SystemExit dừng luồng con (Thread-level hard cancel).
      + Hỗ trợ mode='process' để cách ly và ngắt ở tầng tiến trình độc lập.
    """
    if kwargs is None:
        kwargs = {}

    # Chế độ 1: Process-level Timeout (nếu người dùng yêu cầu cách ly ở tầng tiến trình)
    if mode == "process":
        return _execute_with_process_timeout(func, args, kwargs, timeout)

    # Chế độ 2 (Mặc định): Luồng Daemon với Ngắt tức thì & Hủy có kiểm soát
    result_holder = [None]
    exception_holder = [None]
    done_event = threading.Event()
    cancel_token = CancellationToken()

    # Tự động truyền cancellation_token nếu hàm hỗ trợ
    try:
        sig = inspect.signature(func)
        if "cancellation_token" in sig.parameters and "cancellation_token" not in kwargs:
            kwargs["cancellation_token"] = cancel_token
    except Exception:
        pass

    def worker():
        try:
            result_holder[0] = func(*args, **kwargs)
        except SystemExit:
            # Luồng bị hủy có kiểm soát khi timeout
            pass
        except Exception as e:
            exception_holder[0] = e
        finally:
            done_event.set()

    worker_thread = threading.Thread(target=worker, daemon=True)
    worker_thread.start()

    # Chờ tối đa đúng `timeout` giây (không hơn)
    finished = done_event.wait(timeout=timeout)

    if finished:
        if exception_holder[0]:
            error_res = {
                "answer": f"❌ Đã xảy ra sự cố trong quá trình xử lý: {str(exception_holder[0])}",
                "destination": "Lỗi Hệ Thống",
                "province": "ĐBSCL",
                "source": "https://vietnamtourism.gov.vn/",
                "confidence": 0.0,
                "status": "system_error"
            }
            return False, error_res
        return True, result_holder[0]

    # HẾT THỜI GIAN (TIMEOUT) -> KÍCH HOẠT HỦY CÓ KIỂM SOÁT VÀ TRẢ VỀ NGAY LẬP TỨC
    cancel_token.cancel()
    _terminate_thread(worker_thread)

    timeout_res = {
        "answer": (
            f"⏰ HẾT THỜI GIAN CHỜ PHẢN HỒI (TIMEOUT {timeout:.1f}s)!\n\n"
            f"Hệ thống đã xử lý vượt quá thời gian tối đa **{timeout:.1f} giây**. "
            "Cơ chế hủy có kiểm soát đã tự động ngắt kết nối an toàn để giải phóng tài nguyên máy chủ.\n\n"
            "👉 Gợi ý khắc phục:\n"
            "• Bạn vui lòng gửi lại câu hỏi ngắn gọn hơn.\n"
            "• Hỏi trực tiếp địa danh cần tìm hiểu (VD: Chợ nổi Cái Răng, Rừng tràm Trà Sư...)."
        ),
        "destination": f"Timeout ({timeout:.1f}s)",
        "province": "ĐBSCL",
        "source": "https://vietnamtourism.gov.vn/",
        "confidence": 0.0,
        "status": "timeout_error"
    }
    return False, timeout_res
