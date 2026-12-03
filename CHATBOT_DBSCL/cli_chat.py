# -*- coding: utf-8 -*-
"""
Chương trình Chatbot Du Lịch ĐBSCL chạy trên giao diện dòng lệnh (CLI - Terminal).
Dành cho Thầy hoặc sinh viên muốn demo/test nhanh trực tiếp trong PowerShell/CMD.
"""

import sys
from chatbot_engine import DBSCLTourismChatbot

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

def main():
    print("="*75)
    print("🛶 CHATBOT DU LỊCH ĐỒNG BẰNG SÔNG CỬU LONG (LANGCHAIN LOCAL - NO API)")
    print("="*75)
    print("• Hệ thống hoạt động 100% Offline, không dùng API ngoài.")
    print("• Dữ liệu chuẩn 2.000 câu hỏi - đáp đã cập nhật địa giới sau sáp nhập.")
    print("• Gõ câu hỏi của bạn và nhấn Enter để nhận câu trả lời.")
    print("• Lưu ý: Chatbot là AI có thể mắc lỗi. Hãy kiểm tra thông tin quan trọng.")
    print("• Gõ 'exit' hoặc 'quit' để thoát chương trình.\n")

    bot = DBSCLTourismChatbot()
    print("\n" + "-"*75)
    print("Bot đã sẵn sàng! Mời bạn nhập câu hỏi:")
    print("-"*75)

    while True:
        try:
            user_q = input("\n[Bạn]: ").strip()
            if not user_q:
                continue
            if user_q.lower() in ["exit", "quit", "thoat", "bye"]:
                print("\nCảm ơn bạn đã sử dụng Chatbot Du Lịch ĐBSCL. Chúc bạn có những chuyến đi tuyệt vời!")
                break

            response = bot.ask(user_q)
            print(f"\n[Bot - Độ tin cậy: {int(response['confidence']*100)}%]:")
            print(response["answer"])

            if response.get("related_questions"):
                print("\n💡 Gợi ý câu hỏi liên quan:")
                for rq in response["related_questions"][:2]:
                    print(f"   * {rq}")

        except (KeyboardInterrupt, EOFError):
            print("\nĐã dừng chương trình.")
            break

if __name__ == "__main__":
    main()
