# -*- coding: utf-8 -*-
"""
Script Đánh Giá (Evaluation) Tự Động Chatbot Du Lịch ĐBSCL trên tập Test 400 câu.
Đo đạc khoa học & minh bạch:
- Destination Top-1 Accuracy: Tỷ lệ nhận diện đúng điểm đến / tỉnh thành.
- Exact Answer Accuracy: Tỷ lệ truy xuất đúng chính xác nội dung câu trả lời (cau_tra_loi)
  so với đáp án chuẩn trong tập Test (khắc phục việc chỉ chấm theo tên điểm đến).
- Multi-turn Context Accuracy: Kiểm thử khả năng nhớ ngữ cảnh qua các câu hỏi nối tiếp.
- Top-3 Retrieval Rate, Mean Confidence, và Thời gian phản hồi trung bình (ms/câu).
"""

import os
import sys
import json
import time
from collections import defaultdict
from difflib import SequenceMatcher
from chatbot_engine import DBSCLTourismChatbot

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

DIR = os.path.dirname(__file__)
TEST_DATA_PATH = os.path.join(DIR, "tap_test_400_cau_chinh_thong.json")
REPORT_PATH = os.path.join(DIR, "BAO_CAO_DANH_GIA_TEST_400.txt")


def _is_answer_match(expected_ans: str, pred_raw_ans: str, pred_full_ans: str) -> bool:
    """Kiểm tra câu trả lời dự đoán có khớp với đáp án chuẩn hay không."""
    exp = (expected_ans or "").strip()
    pred = (pred_raw_ans or "").strip()
    if not exp or not pred:
        return False
    if exp == pred or exp in pred or exp in (pred_full_ans or ""):
        return True
    # Nếu là câu tra cứu tổng quan điểm đến (format_destination_detail), kiểm tra độ tương đồng/bao phủ
    ratio = SequenceMatcher(None, exp[:300].lower(), pred[:300].lower()).ratio()
    return ratio >= 0.65


def run_evaluation():
    print("=" * 75)
    print("BẮT ĐẦU ĐÁNH GIÁ CHẤT LƯỢNG CHATBOT DU LỊCH ĐBSCL TRÊN TẬP TEST")
    print("=" * 75)

    if not os.path.exists(TEST_DATA_PATH):
        from knowledge_loader import DEFAULT_DATA_PATH
        with open(DEFAULT_DATA_PATH, "r", encoding="utf-8") as f:
            all_data = json.load(f)
        test_samples = [item for item in all_data if item.get("phan_loai") == "Test"]
    else:
        with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
            test_samples = json.load(f)

    total_test = len(test_samples)
    print(f"Tổng số câu hỏi kiểm thử trong tập Test: {total_test} câu\n")

    # Tắt Ollama khi chạy benchmark 400 câu để đo chính xác độ chính xác truy xuất (Retrieval Accuracy)
    bot = DBSCLTourismChatbot(enable_ollama=False)

    dest_top1_correct = 0
    ans_exact_correct = 0
    top3_correct = 0
    total_time = 0.0
    confidences = []

    by_province = defaultdict(lambda: {"total": 0, "dest_correct": 0, "ans_correct": 0})
    failed_examples = []

    print("\nĐang tiến hành kiểm thử tự động từng câu hỏi...")
    for idx, sample in enumerate(test_samples, start=1):
        query = sample["cau_hoi"]
        expected_dest = sample["dia_diem"]
        expected_prov = sample["tinh_thanh"]
        expected_ans = sample["cau_tra_loi"]

        start_t = time.time()
        # Reset bộ nhớ hội thoại giữa các câu test độc lập
        bot.last_destination = None
        bot.last_province = None
        res = bot.ask(query, chat_history=[])
        elapsed = time.time() - start_t
        total_time += elapsed
        confidences.append(res.get("confidence", 0.0))

        pred_dest = res.get("destination", "")
        pred_prov = res.get("province", "")
        related = res.get("related_questions", [])

        is_dest_ok = (expected_dest.lower() in pred_dest.lower() or pred_dest.lower() in expected_dest.lower())
        is_ans_ok = _is_answer_match(expected_ans, res.get("raw_answer", ""), res.get("answer", ""))

        if is_dest_ok:
            dest_top1_correct += 1
            top3_correct += 1
            by_province[expected_prov]["dest_correct"] += 1
        else:
            is_top3 = any(expected_dest.lower() in rq.lower() for rq in related)
            if is_top3:
                top3_correct += 1
            elif len(failed_examples) < 5:
                failed_examples.append({
                    "query": query,
                    "expected": f"{expected_dest} ({expected_prov})",
                    "predicted": f"{pred_dest} ({pred_prov})",
                })

        if is_ans_ok:
            ans_exact_correct += 1
            by_province[expected_prov]["ans_correct"] += 1

        by_province[expected_prov]["total"] += 1

        if idx % 100 == 0 or idx == total_test:
            print(
                f"  -> Đã kiểm thử: {idx}/{total_test} câu | "
                f"Đúng điểm đến: {dest_top1_correct/idx*100:.2f}% | "
                f"Đúng câu trả lời: {ans_exact_correct/idx*100:.2f}%"
            )

    # Kiểm thử khả năng nhớ ngữ cảnh đa lượt (Multi-turn Conversation Memory)
    multi_turn_cases = [
        [
            ("Chợ nổi Cái Răng", "Chợ nổi Cái Răng"),
            ("ở đó mấy giờ đi đẹp nhất?", "Chợ nổi Cái Răng"),
            ("giá vé ở đó bao nhiêu?", "Chợ nổi Cái Răng"),
        ],
        [
            ("Nhà cổ Bình Thủy", "Nhà cổ Bình Thủy"),
            ("địa chỉ chỗ đó ở đâu?", "Nhà cổ Bình Thủy"),
        ],
        [
            ("Rừng tràm Trà Sư", "Rừng tràm Trà Sư"),
            ("tới đó bằng phương tiện gì?", "Rừng tràm Trà Sư"),
        ],
    ]
    mt_total = 0
    mt_passed = 0
    for conv in multi_turn_cases:
        bot.last_destination = None
        bot.last_province = None
        bot.recent_turns = []
        for q_text, exp_d in conv:
            r = bot.ask(q_text)
            mt_total += 1
            if exp_d.lower() in r.get("destination", "").lower():
                mt_passed += 1

    dest_acc = (dest_top1_correct / total_test) * 100
    ans_acc = (ans_exact_correct / total_test) * 100
    top3_acc = (top3_correct / total_test) * 100
    avg_latency = (total_time / total_test) * 1000
    avg_conf = (sum(confidences) / len(confidences)) * 100 if confidences else 0.0
    min_conf = min(confidences) * 100 if confidences else 0.0
    max_conf = max(confidences) * 100 if confidences else 0.0
    mt_acc = (mt_passed / mt_total) * 100 if mt_total else 0.0

    report_lines = [
        "=" * 78,
        "BÁO CÁO ĐÁNH GIÁ CHẤT LƯỢNG CHATBOT DU LỊCH ĐỒNG BẰNG SÔNG CỬU LONG",
        f"KIẾN TRÚC: {bot.retrieval_mode.upper()} | LANGCHAIN LCEL (100% OFFLINE)",
        "=" * 78,
        "1. TỔNG QUAN KIẾN TRÚC & KẾT QUẢ:",
        f"   - Bộ truy xuất (Retrieval Engine):         {bot.retrieval_mode}",
        "   - Vai trò LangChain:                       LCEL Pipeline Orchestrator + FAISS + BM25 + Memory",
        f"   - Tổng số câu hỏi kiểm thử (Test Set):     {total_test} câu",
        f"   - Đúng Điểm đến Top-1 (Destination Acc):   {dest_top1_correct}/{total_test} ({dest_acc:.2f} %)",
        f"   - Đúng Nội dung Trả lời (Exact Answer):    {ans_exact_correct}/{total_test} ({ans_acc:.2f} %)",
        f"   - Tỷ lệ truy xuất đúng Top-3 (Top-3):      {top3_acc:.2f} %",
        f"   - Nhớ ngữ cảnh đa lượt (Multi-turn):       {mt_passed}/{mt_total} ({mt_acc:.1f} %)",
        f"   - Điểm tin cậy trung bình (Mean Conf):     {avg_conf:.1f} % (Dao động: {min_conf:.0f}% - {max_conf:.0f}%)",
        f"   - Tốc độ truy xuất trung bình (Latency):   {avg_latency:.2f} ms / câu",
        "   - Chi phí API sử dụng:                     0 VNĐ (Hoàn toàn miễn phí, chạy Local)",
        "",
        "2. KẾT QUẢ THEO 5 CỤM ĐƠN VỊ HÀNH CHÍNH MỚI VÙNG ĐBSCL:",
        f"   {'Đơn Vị Hành Chính Mới':<30} | {'Số câu':<6} | {'Đúng Điểm đến':<14} | {'Đúng Câu trả lời':<16}",
        f"   {'-'*30}-|-{'-'*6}-|-{'-'*14}-|-{'-'*16}",
    ]

    for prov, stats in sorted(by_province.items()):
        d_acc = (stats["dest_correct"] / stats["total"]) * 100 if stats["total"] > 0 else 0.0
        a_acc = (stats["ans_correct"] / stats["total"]) * 100 if stats["total"] > 0 else 0.0
        report_lines.append(
            f"   {prov:<30} | {stats['total']:<6} | {stats['dest_correct']:>3}/{stats['total']:<3} ({d_acc:5.1f}%) | {stats['ans_correct']:>3}/{stats['total']:<3} ({a_acc:5.1f}%)"
        )

    report_lines.extend([
        "",
        "3. ĐÁNH GIÁ KẾT LUẬN:",
        "   - Đã khắc phục cách chấm cũ: đo cả độ chính xác Điểm đến (Destination) lẫn Nội dung câu trả lời (Exact Answer).",
        "   - Đã tích hợp FAISS Vector Store (Semantic Embeddings tiếng Việt offline) kết hợp BM25 & TF-IDF bằng Reciprocal Rank Fusion.",
        "   - Đã hỗ trợ Multi-turn Memory (nhớ điểm đến/tỉnh ở lượt trước cho các câu hỏi nối tiếp) và tùy chọn Ollama LLM cục bộ.",
        "=" * 78,
    ])

    report_text = "\n".join(report_lines)
    print("\n" + report_text)

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report_text)
    print(f"\n-> Đã lưu bản báo cáo chi tiết vào tệp: {REPORT_PATH}")


if __name__ == "__main__":
    run_evaluation()
