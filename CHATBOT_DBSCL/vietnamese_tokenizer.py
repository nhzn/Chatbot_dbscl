# -*- coding: utf-8 -*-
"""
Module Tách Từ Tiếng Việt (Vietnamese Word Segmenter / Tokenizer)
Dành cho Chatbot Du Lịch Đồng Bằng Sông Cửu Long (ĐBSCL).

Đặc điểm:
- 100% Thuần Python (Pure-Python), chạy Offline hoàn toàn, không phụ thuộc thư viện nặng.
- Sử dụng thuật toán Maximum Matching (Khớp từ dài nhất - MaxMatch) kết hợp phân tích âm tiết.
- Tích hợp sẵn bộ từ điển tiếng Việt phổ thông và Từ điển chuyên ngành Du lịch ĐBSCL:
  + Tên 13 tỉnh thành ĐBSCL và các đơn vị hành chính sau sáp nhập.
  + Hơn 100+ địa danh nổi tiếng (Chợ nổi Cái Răng, Cồn Sơn, Rừng tràm Trà Sư, Đất Mũi Cà Mau...).
  + Danh mục ẩm thực miền Tây (lẩu mắm, cá lóc nướng trui, bông điên điển, nem Lai Vung...).
  + Thuật ngữ du lịch, phương tiện di chuyển sông nước (xuồng ba lá, đò ngang, ghe tam bản, giờ mở cửa, giá vé...).
- Hỗ trợ nối từ ghép bằng dấu gạch dưới '_' (e.g. 'chợ_nổi Cái_Răng') phục vụ mô hình BM25 / TF-IDF.
"""

import re
import os
import sys
from typing import List, Set, Dict, Optional, Tuple

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')


# ==============================================================================
# 1. BỘ TỪ ĐIỂN CHUYÊN NGÀNH DU LỊCH ĐỒNG BẰNG SÔNG CỬU LONG (ĐBSCL)
# ==============================================================================
DBSCL_TOURISM_DICT: Set[str] = {
    # Tỉnh thành & Đơn vị hành chính
    "đồng bằng sông cửu long", "sông cửu long", "miền tây", "nam bộ", "tây nam bộ",
    "cần thơ", "thành phố cần thơ", "an giang", "cà mau", "vĩnh long", "đồng tháp",
    "tây ninh", "bạc liêu", "sóc trăng", "kiên giang", "hậu giang", "trà vinh",
    "tiền giang", "bến tre", "long an", "phú quốc", "hà tiên", "châu đốc",
    "long xuyên", "sa đéc", "cao lãnh", "ngã bảy", "vị thanh", "ngã năm",

    # Địa danh Cần Thơ
    "chợ nổi cái răng", "cái răng", "cồn sơn", "nhà cổ bình thủy", "bình thủy",
    "bến ninh kiều", "ninh kiều", "thiền viện trúc lâm phương nam", "lò hủ tiếu sáu hoài",
    "sáu hoài", "giàn gừa", "chợ đêm tây đô", "chợ đêm ninh kiều", "làng du lịch mỹ khánh",
    "mỹ khánh", "chùa ông cần thơ", "cồn ấu", "cồn khương", "bến tàu ninh kiều",

    # Địa danh An Giang
    "rừng tràm trà sư", "trà sư", "miếu bà chúa xứ", "núi sam", "núi cấm",
    "chùa bà chúa xứ", "chùa bà núi sam", "đồi tức dụp", "tức dụp", "chùa tây an",
    "lăng thoại ngọc hầu", "thoại ngọc hầu", "chùa lầu", "chùa hang châu đốc",
    "chợ châu đốc", "thánh đường hồi giáo jamiul azhar", "chợ nổi long xuyên",
    "hồ tà pạ", "tà pạ", "thất sơn", "bảy núi", "cánh đồng thốt nốt",

    # Địa danh Cà Mau
    "đất mũi cà mau", "đất mũi", "mũi cà mau", "vườn quốc gia u minh hạ", "u minh hạ",
    "rừng u minh", "đầm thị tường", "thị tường", "hòn đá bạc", "khu du lịch khai long",
    "khai long", "chợ nổi cà mau", "cột mốc tọa độ quốc gia", "mốc tọa độ gps 0001",
    "rừng ngập mặn cà mau", "năm căn", "ngọc hiển",

    # Địa danh Đồng Tháp
    "làng hoa sa đéc", "sa đéc", "khu di tích xẻo quýt", "xẻo quýt",
    "vườn quốc gia tràm chim", "tràm chim", "nhà cổ huỳnh thủy lê", "huỳnh thủy lê",
    "khu du lịch gáo giồng", "gáo giồng", "chùa lá sen", "chùa phước kiển",
    "lăng cụ phó bảng nguyễn sinh sắc", "nguyễn sinh sắc", "đồng sen tháp mười",
    "tháp mười", "lai vung",

    # Địa danh Vĩnh Long
    "cù lao an bình", "an bình", "cầu mỹ thuận", "lò gạch mang thít", "mang thít",
    "vương quốc đỏ", "văn thánh miếu vĩnh long", "chùa tiên châu", "tiên châu",
    "chợ nổi trà ôn", "trà ôn", "khu du lịch vinh sang", "vinh sang",

    # Địa danh các tỉnh lân cận
    "chùa dơi", "chùa chén kiểu", "chùa sà lôn", "chùa đất sét", "hồ nước ngọt",
    "sông maspéro", "maspéro", "lễ hội oóc om bóc", "đua ghe ngo", "nhà công tử bạc liêu",
    "công tử bạc liêu", "cánh đồng điện gió bạc liêu", "nhà thờ tắc sậy", "cha diệp",
    "chợ nổi ngã năm", "khu căn cứ xẻo quýt", "hồ dầu tiếng", "núi bà đen",

    # Khái niệm & Thuật ngữ Du lịch
    "khu du lịch", "khu di tích", "khu sinh thái", "du lịch sinh thái",
    "du lịch cộng đồng", "du lịch miệt vườn", "du lịch sông nước", "vườn sinh thái",
    "vườn quốc gia", "rừng đặc dụng", "khu bảo tồn", "làng nghề", "làng hoa",
    "chợ nổi", "chợ đêm", "bến đò", "bến tàu", "bến xe", "bến phà",
    "thiền viện", "nhà cổ", "chùa chiền", "miếu bà", "lăng mộ", "cột mốc",

    # Giá vé & Dịch vụ & Trải nghiệm
    "giá vé", "vé tham quan", "vé vào cổng", "chi phí", "bảng giá", "miễn phí",
    "giờ mở cửa", "giờ hoạt động", "thời gian tham quan", "khung giờ",
    "đường đi", "cách đi", "di chuyển", "phương tiện", "kinh nghiệm",
    "trải nghiệm", "hoạt động", "điểm đến", "điểm tham quan", "check-in",
    "chụp ảnh", "lưu trú", "khách sạn", "nhà nghỉ", "homestay", "resort",
    "hướng dẫn viên", "tour du lịch", "chuyến đi", "lịch trình",

    # Phương tiện sông nước
    "tàu cao tốc", "thuyền ba lá", "xuồng ba lá", "đò ngang", "đò chèo",
    "ghe tam bản", "vỏ lãi", "tắc ráng", "ca nô", "tàu du lịch", "phà ngang",

    # Ẩm thực & Đặc sản miền Tây
    "ẩm thực", "đặc sản", "món ngon", "ăn uống", "quán ăn", "nhà hàng",
    "cá lóc nướng trui", "nướng trui", "cá lóc bay", "lẩu mắm", "lẩu cá linh",
    "bông điên điển", "cá linh bông điên điển", "bánh xèo", "bánh xèo miền tây",
    "bánh cóng", "bánh cống", "bánh pía", "bánh tét", "bánh tét lá cẩm",
    "hủ tiếu", "hủ tiếu sa đéc", "nem lai vung", "kẹo dừa", "mắm châu đốc",
    "chuột đồng quay lu", "bún nước lèo", "bún mắm", "bún cá", "bún kèn",
    "cua năm căn", "tôm khô rạch gốc", "ba khía", "ba khía muối",
    "trái cây miệt vườn", "vú sữa lò rèn", "xoài cát hòa lộc", "bưởi năm roi",
    "sầu riêng ri6", "dừa sáp", "thốt nốt", "rượu sen", "rượu xuân thạnh"
}

# ==============================================================================
# 2. BỘ TỪ GHÉP TIẾNG VIỆT THÔNG DỤNG (GENERAL VIETNAMESE LEXICON)
# ==============================================================================
GENERAL_VIETNAMESE_DICT: Set[str] = {
    # Đại từ & xưng hô & giao tiếp
    "xin chào", "chào bạn", "cảm ơn", "tạm biệt", "hẹn gặp lại", "làm ơn",
    "cho hỏi", "làm phiền", "giúp đỡ", "hỗ trợ", "tư vấn", "thông tin",
    "trợ lý", "trợ lý ảo", "người dùng", "du khách", "khách du lịch",

    # Từ chỉ thời gian & không gian
    "buổi sáng", "buổi trưa", "buổi chiều", "buổi tối", "ban ngày", "ban đêm",
    "hôm nay", "ngày mai", "hôm qua", "cuối tuần", "ngày lễ", "mùa nước nổi",
    "mùa khô", "mùa mưa", "thời tiết", "khí hậu", "thời điểm", "thời gian",
    "bình minh", "hoàng hôn", "sáng sớm", "chiều tà", "quanh năm",

    # Hoạt động & Cảm xúc & Đánh giá
    "tham quan", "khám phá", "nghỉ dưỡng", "thư giãn", "vui chơi", "giải trí",
    "thưởng thức", "mua sắm", "chụp hình", "sống ảo", "tận hưởng", "trải nghiệm",
    "yên bình", "thanh bình", "mộc mạc", "dân dã", "hấp dẫn", "độc đáo",
    "tuyệt vời", "đẹp đẽ", "thú vị", "hài lòng", "nổi tiếng", "phong phú",
    "thân thiện", "nhiệt tình", "hiếu khách", "ngon miệng", "đậm đà",

    # Từ ghép thông dụng khác
    "văn hóa", "lịch sử", "truyền thống", "dân gian", "tôn giáo", "tín ngưỡng",
    "kiến trúc", "di sản", "bảo tàng", "tượng đài", "danh lam thắng cảnh",
    "thiên nhiên", "môi trường", "sinh vật", "chim muông", "thực vật",
    "an toàn", "giao thông", "khoảng cách", "km", "cây số", "bản đồ",
    "chỉ đường", "vị trí", "địa chỉ", "liên hệ", "số điện thoại", "trang web",
    "chính quyền", "hành chính", "sáp nhập", "tỉnh lỵ", "trung tâm"
}

# Hợp nhất toàn bộ từ điển
FULL_DICTIONARY: Set[str] = DBSCL_TOURISM_DICT.union(GENERAL_VIETNAMESE_DICT)

# Độ dài từ ghép tối đa (tính theo số tiếng / syllables)
MAX_WORD_LENGTH = 6


# ==============================================================================
# 3. LỚP XỬ LÝ TÁCH TỪ (VIETNAMESE TOKENIZER CLASS)
# ==============================================================================
class VietnameseTokenizer:
    """
    Bộ tách từ tiếng Việt độc lập phục vụ Chatbot và Truy xuất thông tin (IR/NLP).
    """

    def __init__(self, custom_words: Optional[Set[str]] = None):
        """Khởi tạo với từ điển mặc định và từ vựng mở rộng nếu có."""
        self.dictionary: Set[str] = set(FULL_DICTIONARY)
        if custom_words:
            for w in custom_words:
                self.dictionary.add(w.strip().lower())
        self._max_word_len = MAX_WORD_LENGTH

    def add_words(self, words: List[str]) -> None:
        """Bổ sung danh sách từ ghép vào từ điển."""
        for w in words:
            self.dictionary.add(w.strip().lower())

    def remove_words(self, words: List[str]) -> None:
        """Xóa từ khỏi từ điển."""
        for w in words:
            self.dictionary.discard(w.strip().lower())

    @property
    def vocab_size(self) -> int:
        """Tổng số từ ghép trong từ điển."""
        return len(self.dictionary)

    def tokenize_words(self, text: str) -> List[str]:
        """
        Tách văn bản thành danh sách các từ/cụm từ (Tokens).
        Các từ ghép sẽ được giữ nguyên hoặc nối dấu gạch dưới.

        Ví dụ:
        Input:  "Tôi muốn đi tham quan chợ nổi Cái Răng ở Cần Thơ"
        Output: ['Tôi', 'muốn', 'đi', 'tham quan', 'chợ nổi', 'Cái Răng', 'ở', 'Cần Thơ']
        """
        if not text:
            return []

        # Chuẩn hóa khoảng trắng cơ bản
        text = text.strip()
        tokens: List[str] = []

        # Tách theo từng câu/dấu câu để bảo toàn ngữ nghĩa
        sentence_parts = re.split(r'([,.;:?!()\n\t]+)', text)

        for part in sentence_parts:
            if not part:
                continue
            # Nếu là dấu câu thì giữ nguyên
            if re.match(r'^[,.;:?!()\n\t]+$', part):
                tokens.append(part.strip())
                continue

            syllables = part.strip().split()
            if not syllables:
                continue

            i = 0
            n = len(syllables)

            while i < n:
                matched = False
                # Thử ghép từ dài nhất xuống 1 tiếng (MaxMatch)
                max_k = min(self._max_word_len, n - i)
                for k in range(max_k, 1, -1):
                    cand_phrase = " ".join(syllables[i:i + k])
                    cand_lower = cand_phrase.lower()

                    if cand_lower in self.dictionary:
                        tokens.append(cand_phrase)
                        i += k
                        matched = True
                        break

                if not matched:
                    # Là từ đơn
                    tokens.append(syllables[i])
                    i += 1

        return [t for t in tokens if t]

    def tokenize(self, text: str, join_char: str = "_") -> str:
        """
        Tách từ và nối các tiếng trong từ ghép bằng ký tự `join_char` (mặc định là '_').

        Ví dụ:
        Input:  "Khám phá rừng tràm Trà Sư và ăn cá lóc nướng trui"
        Output: "Khám_phá rừng_tràm Trà_Sư và ăn cá_lóc_nướng_trui"
        """
        words = self.tokenize_words(text)
        result = []
        for w in words:
            if " " in w and not re.match(r'^[,.;:?!()]+$', w):
                result.append(w.replace(" ", join_char))
            else:
                result.append(w)
        return " ".join(result)

    def extract_dbscl_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Trích xuất các thực thể Du lịch ĐBSCL có trong câu:
        - provinces: Tỉnh thành
        - destinations: Địa danh cụ thể
        - cuisines: Món ăn đặc sản
        - tourism_terms: Thuật ngữ giá vé/giờ giấc
        """
        text_lower = text.lower()
        found: Dict[str, List[str]] = {
            "provinces": [],
            "destinations": [],
            "cuisines": [],
            "tourism_terms": []
        }

        # Kiểm tra qua tập từ điển đã gắn nhãn
        PROVINCES_LIST = [
            "cần thơ", "an giang", "cà mau", "vĩnh long", "đồng tháp",
            "tây ninh", "bạc liêu", "sóc trăng", "kiên giang", "hậu giang",
            "trà vinh", "tiền giang", "bến tre", "long an"
        ]
        DESTINATIONS_LIST = [
            "chợ nổi cái răng", "cồn sơn", "nhà cổ bình thủy", "bến ninh kiều",
            "thiền viện trúc lâm phương nam", "lò hủ tiếu sáu hoài", "giàn gừa",
            "rừng tràm trà sư", "núi sam", "núi cấm", "chùa bà chúa xứ",
            "đồi tức dụp", "đất mũi cà mau", "vườn quốc gia u minh hạ",
            "đầm thị tường", "hòn đá bạc", "làng hoa sa đéc", "khu di tích xẻo quýt",
            "vườn quốc gia tràm chim", "gáo giồng", "cù lao an bình", "cầu mỹ thuận",
            "chùa dơi", "chùa chén kiểu", "nhà thờ tắc sậy", "chùa đất sét"
        ]
        CUISINES_LIST = [
            "cá lóc nướng trui", "lẩu mắm", "lẩu cá linh", "bông điên điển",
            "bánh xèo", "bánh cóng", "bánh pía", "nem lai vung", "hủ tiếu sa đéc",
            "chuột đồng quay lu", "bún nước lèo", "cua năm căn", "ba khía"
        ]
        TERMS_LIST = [
            "giá vé", "vé vào cổng", "giờ mở cửa", "kinh nghiệm", "đường đi",
            "cách đi", "xuồng ba lá", "đò ngang", "mùa nước nổi"
        ]

        for p in PROVINCES_LIST:
            if p in text_lower:
                found["provinces"].append(p.title())

        for d in DESTINATIONS_LIST:
            if d in text_lower:
                found["destinations"].append(d.title())

        for c in CUISINES_LIST:
            if c in text_lower:
                found["cuisines"].append(c.title())

        for t in TERMS_LIST:
            if t in text_lower:
                found["tourism_terms"].append(t)

        return found


# ==============================================================================
# 4. SINGLETON VÀ CÁC HÀM TIỆN ÍCH DÙNG TRỰC TIẾP (HELPER FUNCTIONS)
# ==============================================================================
_default_tokenizer = VietnameseTokenizer()

def tokenize(text: str, join_char: str = "_") -> str:
    """Tách từ tiếng Việt dạng chuỗi nối dấu '_'."""
    return _default_tokenizer.tokenize(text, join_char=join_char)

def tokenize_words(text: str) -> List[str]:
    """Tách từ tiếng Việt dạng danh sách từ (Tokens)."""
    return _default_tokenizer.tokenize_words(text)

def tach_tu(text: str) -> List[str]:
    """Hàm tách từ chuẩn tiếng Việt (Alias cho tokenize_words)."""
    return _default_tokenizer.tokenize_words(text)

def extract_entities(text: str) -> Dict[str, List[str]]:
    """Trích xuất thực thể du lịch ĐBSCL."""
    return _default_tokenizer.extract_dbscl_entities(text)


# ==============================================================================
# 5. DEMO VÀ KIỂM THỬ KHI CHẠY TRỰC TIẾP FILE
# ==============================================================================
if __name__ == "__main__":
    print("=" * 75)
    print("DEMO BỘ TÁCH TỪ TIẾNG VIỆT CHUYÊN BIỆT DU LỊCH ĐBSCL")
    print("=" * 75)
    print(f"Tổng số từ vựng trong từ điển: {_default_tokenizer.vocab_size:,} từ ghép")

    sample_sentences = [
        "Dạ cho em hỏi kinh nghiệm đi tham quan Cồn Sơn Cần Thơ qua bến đò Cô Bắc ạ?",
        "Giá vé vào cổng Rừng tràm Trà Sư An Giang mùa nước nổi là bao nhiêu?",
        "Tới Đất Mũi Cà Mau ăn cá lóc nướng trui và cua Năm Căn ở đâu ngon?",
        "Làng hoa Sa Đéc và khu di tích Xẻo Quýt Đồng Tháp mở cửa mấy giờ?"
    ]

    for idx, sentence in enumerate(sample_sentences, 1):
        print(f"\n--- Câu {idx} ---")
        print(f"[Gốc]:      {sentence}")
        print(f"[Tách từ]:  {tokenize(sentence)}")
        print(f"[Tokens]:   {tokenize_words(sentence)}")
        entities = extract_entities(sentence)
        print(f"[Thực thể]: {entities}")
