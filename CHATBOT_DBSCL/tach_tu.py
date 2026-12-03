# -*- coding: utf-8 -*-
"""
File Tách Từ Tiếng Việt (Alias / Giao diện gọi nhanh cho `vietnamese_tokenizer.py`)
Chatbot Du Lịch Đồng Bằng Sông Cửu Long.
"""

from vietnamese_tokenizer import (
    VietnameseTokenizer,
    tokenize,
    tokenize_words,
    tach_tu,
    extract_entities,
    DBSCL_TOURISM_DICT,
    GENERAL_VIETNAMESE_DICT,
    FULL_DICTIONARY
)

__all__ = [
    "VietnameseTokenizer",
    "tokenize",
    "tokenize_words",
    "tach_tu",
    "extract_entities",
    "DBSCL_TOURISM_DICT",
    "GENERAL_VIETNAMESE_DICT",
    "FULL_DICTIONARY"
]

if __name__ == "__main__":
    import sys
    test_text = "Tôi muốn đi chợ nổi Cái Răng Cần Thơ thưởng thức hủ tiếu và ăn lẩu mắm cá linh bông điên điển"
    if len(sys.argv) > 1:
        test_text = " ".join(sys.argv[1:])

    print("=" * 65)
    print("CHƯƠNG TRÌNH TÁCH TỪ TIẾNG VIỆT ĐBSCL")
    print("=" * 65)
    print("Câu đầu vào :", test_text)
    print("Đã tách từ  :", tokenize(test_text))
    print("Danh sách từ:", tokenize_words(test_text))
    print("=" * 65)
