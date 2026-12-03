# -*- coding: utf-8 -*-
"""
Giao diện Web Chatbot Du Lịch Đồng Bằng Sông Cửu Long (ĐBSCL) bằng Streamlit.
- Sử dụng Framework LangChain LCEL (Local Engine / Không dùng API ngoài).
- Giao diện sinh viên hiện đại, trực quan, thân thiện.
- Hiển thị đầy đủ thông tin điểm đến, đơn vị hành chính sau sáp nhập và nguồn .gov.vn chính thống.
"""

import os
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
import sys
import json
import base64
import streamlit as st
import streamlit.components.v1 as components

# Tự động nhận diện khi người dùng bấm phím F5 hoặc nút Run trong VS Code
if not st.runtime.exists():
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", os.path.abspath(__file__)]
    sys.exit(stcli.main())

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

from chatbot_engine import DBSCLTourismChatbot
from ai_monitor_service import record_ai_telemetry
from user_manager import UserManager
from login_view import render_nature_login_page, render_logout_card
from security_guard import (
    estimate_tokens,
    sanitize_input,
    truncate_to_max_tokens,
    validate_chatbot_security,
    validate_security,
    mask_pii,
    check_prompt_injection,
    check_domain_guard,
    execute_with_timeout,
    MAX_INPUT_TOKENS,
    MAX_OUTPUT_TOKENS,
    TIMEOUT_SECONDS,
    RATE_LIMIT_INTERVAL,
    MAX_INPUT_CHARS
)

# Thiết lập cấu hình trang Streamlit
st.set_page_config(
    page_title="Chatbot Du Lịch ĐBSCL - LangChain Offline",
    page_icon="🛶",
    layout="wide",
    initial_sidebar_state="expanded"
)

def get_image_base64(filepath):
    if os.path.exists(filepath):
        try:
            with open(filepath, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            pass
    return ""

CURRENT_DIR = os.path.dirname(__file__)
AVATAR_B64 = get_image_base64(os.path.join(CURRENT_DIR, "avatar_robot_circle.png"))
LOTUS_B64 = get_image_base64(os.path.join(CURRENT_DIR, "lotus_bg_clean.png"))
BOT_AVATAR_FILE = os.path.join(CURRENT_DIR, "avatar_robot_circle.png")
BOT_AVATAR = BOT_AVATAR_FILE if os.path.exists(BOT_AVATAR_FILE) else "🛶"
USER_AVATAR = "🧑‍💻"

# Tùy biến giao diện nhẹ nhàng, tinh tế (tương thích cả Nền Sáng & Nền Tối)
st.markdown("""
<style>
    html { font-size: 18px !important; }
    @keyframes wave {
        0% { transform: rotate(0deg); }
        10% { transform: rotate(14deg); }
        20% { transform: rotate(-8deg); }
        30% { transform: rotate(14deg); }
        40% { transform: rotate(-4deg); }
        50% { transform: rotate(10deg); }
        60% { transform: rotate(0deg); }
        100% { transform: rotate(0deg); }
    }
    .welcome-banner {
        position: relative;
        background-color: #F4F9FD;
        background-repeat: no-repeat;
        background-position: right center;
        background-size: auto 100%;
        border: 1px solid #E0F0FA;
        border-radius: 18px;
        padding: 22px 28px;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        gap: 22px;
        box-shadow: 0 4px 20px rgba(15, 61, 62, 0.05);
        overflow: hidden;
    }
    .welcome-avatar {
        width: 70px;
        height: 70px;
        border-radius: 50%;
        flex-shrink: 0;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
        border: 2px solid #FFFFFF;
    }
    .welcome-content {
        flex: 1;
        max-width: 650px;
    }
    .welcome-title {
        font-size: 1.42rem;
        font-weight: 700;
        color: #0F3D3E;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .welcome-wave {
        display: inline-block;
        animation: wave 2s infinite;
        transform-origin: 70% 70%;
    }
    .welcome-desc {
        font-size: 0.98rem;
        color: #1E3A5F;
        line-height: 1.6;
        margin-bottom: 8px;
    }
    .welcome-question {
        font-size: 0.92rem;
        color: #556B7D;
        font-weight: 500;
    }
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1F4E78;
        margin-bottom: 1.2rem;
    }
    .ai-disclaimer {
        text-align: center;
        font-size: 0.80rem;
        color: #64748B;
        margin-top: 6px;
        margin-bottom: 10px;
        letter-spacing: 0.1px;
    }
    div[data-testid="stBottom"]::after {
        content: "Chatbot là AI có thể mắc lỗi. Hãy kiểm tra thông tin quan trọng.";
        display: block;
        text-align: center;
        font-size: 0.76rem;
        color: #64748B;
        padding: 4px 0 8px 0;
        opacity: 0.9;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    .badge-prov {
        background-color: #E0F2FE;
        color: #0369A1;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-dest {
        background-color: #FEF3C7;
        color: #B45309;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-conf {
        background-color: #DCFCE7;
        color: #166534;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-token {
        background-color: #EDE9FE;
        color: #6D28D9;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-time {
        background-color: #F1F5F9;
        color: #334155;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-guard {
        background-color: #ECFDF5;
        color: #047857;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .badge-pii {
        background-color: #EFF6FF;
        color: #1D4ED8;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .source-box {
        background-color: rgba(31, 78, 120, 0.08);
        border: 1px solid rgba(31, 78, 120, 0.2);
        border-left: 4px solid #1F4E78;
        padding: 12px 16px;
        border-radius: 6px;
        margin-top: 12px;
        font-size: 0.92rem;
        line-height: 1.7;
    }
    .source-box a {
        color: #0284C7;
        font-weight: 600;
        text-decoration: underline;
    }

    /* ==========================================================================
       TỐI ƯU HÓA CUỘN TỰ ĐỘNG XUỐNG YÊU CẦU MỚI (SMOOTH SCROLL CONTROLLER)
       ========================================================================== */
    html, body, [data-testid="stAppViewContainer"], section.main {
        scroll-behavior: smooth !important;
    }
    [data-testid="stChatMessage"] {
        scroll-margin-top: 85px !important;
    }
    .latest-user-request-marker {
        scroll-margin-top: 85px !important;
    }

    /* ==========================================================================
       TIÊU ĐỀ SECTION CHATBOT HIỆN ĐẠI (ICON PILLS & HEADINGS)
       TỰ ĐỘNG THÍCH ỨNG HOÀN HẢO CẢ NỀN SÁNG (LIGHT) VÀ NỀN TỐI (DARK)
       ========================================================================== */
    [data-testid="stChatMessage"] h3 {
        display: inline-flex !important;
        align-items: center !important;
        font-size: 0.96rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.2px !important;
        padding: 4px 14px 4px 5px !important;
        border-radius: 11px !important;
        margin-top: 16px !important;
        margin-bottom: 8px !important;
        transition: all 0.2s ease-in-out !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
    }
    [data-testid="stChatMessage"] h3:hover {
        transform: translateX(2px) !important;
    }

    .custom-heading-badge {
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        width: 32px !important;
        height: 32px !important;
        border-radius: 9px !important;
        margin-right: 8px !important;
        flex-shrink: 0 !important;
    }
    .custom-heading-text {
        font-weight: 700 !important;
        font-size: 0.96rem !important;
        line-height: 1.25 !important;
        letter-spacing: 0.15px !important;
    }

    /* 1. MẶC ĐỊNH / CHẾ ĐỘ SÁNG (LIGHT MODE): CHỮ ĐẬM SẮC NÉT, ĐỘ TƯƠNG PHẢN CAO */
    [data-testid="stChatMessage"] h3.h3-clock {
        background: #FFFBEB !important;
        border: 1.5px solid rgba(245, 158, 11, 0.45) !important;
        border-left: 4px solid #D97706 !important;
    }
    [data-testid="stChatMessage"] h3.h3-clock .custom-heading-text {
        color: #92400E !important;
    }
    .custom-heading-badge.badge-clock {
        background: linear-gradient(135deg, #FEF3C7, #FDE68A) !important;
        border: 1.5px solid #F59E0B !important;
        box-shadow: 0 2px 6px rgba(245, 158, 11, 0.25) !important;
    }

    [data-testid="stChatMessage"] h3.h3-ticket {
        background: #ECFDF5 !important;
        border: 1.5px solid rgba(16, 185, 129, 0.45) !important;
        border-left: 4px solid #059669 !important;
    }
    [data-testid="stChatMessage"] h3.h3-ticket .custom-heading-text {
        color: #065F46 !important;
    }
    .custom-heading-badge.badge-ticket {
        background: linear-gradient(135deg, #D1FAE5, #A7F3D0) !important;
        border: 1.5px solid #10B981 !important;
        box-shadow: 0 2px 6px rgba(16, 185, 129, 0.25) !important;
    }

    [data-testid="stChatMessage"] h3.h3-sparkle {
        background: #FAF5FF !important;
        border: 1.5px solid rgba(168, 85, 247, 0.45) !important;
        border-left: 4px solid #9333EA !important;
    }
    [data-testid="stChatMessage"] h3.h3-sparkle .custom-heading-text {
        color: #6B21A8 !important;
    }
    .custom-heading-badge.badge-sparkle {
        background: linear-gradient(135deg, #F3E8FF, #E9D5FF) !important;
        border: 1.5px solid #A855F7 !important;
        box-shadow: 0 2px 6px rgba(168, 85, 247, 0.25) !important;
    }

    [data-testid="stChatMessage"] h3.h3-compass {
        background: #F0F9FF !important;
        border: 1.5px solid rgba(14, 165, 233, 0.45) !important;
        border-left: 4px solid #0284C7 !important;
    }
    [data-testid="stChatMessage"] h3.h3-compass .custom-heading-text {
        color: #0369A1 !important;
    }
    .custom-heading-badge.badge-compass {
        background: linear-gradient(135deg, #E0F2FE, #BAE6FD) !important;
        border: 1.5px solid #0EA5E9 !important;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.25) !important;
    }

    [data-testid="stChatMessage"] h3.h3-food {
        background: #FFF7ED !important;
        border: 1.5px solid rgba(249, 115, 22, 0.45) !important;
        border-left: 4px solid #EA580C !important;
    }
    [data-testid="stChatMessage"] h3.h3-food .custom-heading-text {
        color: #9A3412 !important;
    }
    .custom-heading-badge.badge-food {
        background: linear-gradient(135deg, #FFEDD5, #FED7AA) !important;
        border: 1.5px solid #F97316 !important;
        box-shadow: 0 2px 6px rgba(249, 115, 22, 0.25) !important;
    }

    [data-testid="stChatMessage"] h3.h3-landmark {
        background: #EEF2FF !important;
        border: 1.5px solid rgba(99, 102, 241, 0.45) !important;
        border-left: 4px solid #4F46E5 !important;
    }
    [data-testid="stChatMessage"] h3.h3-landmark .custom-heading-text {
        color: #3730A3 !important;
    }
    .custom-heading-badge.badge-landmark {
        background: linear-gradient(135deg, #E0E7FF, #C7D2FE) !important;
        border: 1.5px solid #6366F1 !important;
        box-shadow: 0 2px 6px rgba(99, 102, 241, 0.25) !important;
    }

    /* 2. CHẾ ĐỘ NỀN TỐI (DARK MODE): PHÁT SÁNG NEON VÀ TƯƠNG PHẢN ĐẬM ĐÀ */
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3,
    [data-testid="stAppViewContainer"].dark [data-testid="stChatMessage"] h3 {
        background: rgba(15, 23, 42, 0.78) !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-clock,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-clock {
        border: 1px solid rgba(245, 158, 11, 0.45) !important;
        border-left: 4px solid #F59E0B !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-clock .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-clock .custom-heading-text {
        color: #FDE68A !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-clock,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-clock {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.3), rgba(217, 119, 6, 0.16)) !important;
        border: 1.5px solid rgba(245, 158, 11, 0.6) !important;
        box-shadow: 0 2px 8px rgba(245, 158, 11, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-ticket,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-ticket {
        border: 1px solid rgba(16, 185, 129, 0.45) !important;
        border-left: 4px solid #10B981 !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-ticket .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-ticket .custom-heading-text {
        color: #A7F3D0 !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-ticket,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-ticket {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.3), rgba(5, 150, 105, 0.16)) !important;
        border: 1.5px solid rgba(16, 185, 129, 0.6) !important;
        box-shadow: 0 2px 8px rgba(16, 185, 129, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-sparkle,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-sparkle {
        border: 1px solid rgba(168, 85, 247, 0.45) !important;
        border-left: 4px solid #A855F7 !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-sparkle .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-sparkle .custom-heading-text {
        color: #E9D5FF !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-sparkle,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-sparkle {
        background: linear-gradient(135deg, rgba(168, 85, 247, 0.3), rgba(147, 51, 234, 0.16)) !important;
        border: 1.5px solid rgba(168, 85, 247, 0.6) !important;
        box-shadow: 0 2px 8px rgba(168, 85, 247, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-compass,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-compass {
        border: 1px solid rgba(14, 165, 233, 0.45) !important;
        border-left: 4px solid #0EA5E9 !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-compass .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-compass .custom-heading-text {
        color: #BAE6FD !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-compass,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-compass {
        background: linear-gradient(135deg, rgba(14, 165, 233, 0.3), rgba(2, 132, 199, 0.16)) !important;
        border: 1.5px solid rgba(14, 165, 233, 0.6) !important;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-food,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-food {
        border: 1px solid rgba(249, 115, 22, 0.45) !important;
        border-left: 4px solid #F97316 !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-food .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-food .custom-heading-text {
        color: #FED7AA !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-food,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-food {
        background: linear-gradient(135deg, rgba(249, 115, 22, 0.3), rgba(234, 88, 12, 0.16)) !important;
        border: 1.5px solid rgba(249, 115, 22, 0.6) !important;
        box-shadow: 0 2px 8px rgba(249, 115, 22, 0.35) !important;
    }

    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-landmark,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-landmark {
        border: 1px solid rgba(99, 102, 241, 0.45) !important;
        border-left: 4px solid #6366F1 !important;
    }
    [data-app-theme="dark"] [data-testid="stChatMessage"] h3.h3-landmark .custom-heading-text,
    .stApp[data-theme="dark"] [data-testid="stChatMessage"] h3.h3-landmark .custom-heading-text {
        color: #C7D2FE !important;
    }
    [data-app-theme="dark"] .custom-heading-badge.badge-landmark,
    .stApp[data-theme="dark"] .custom-heading-badge.badge-landmark {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.3), rgba(79, 70, 229, 0.16)) !important;
        border: 1.5px solid rgba(99, 102, 241, 0.6) !important;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.35) !important;
    }

    /* KHỐI NGUỒN CHÍNH THỐNG CAO CẤP (MODERN SOURCE CARD) */
    .modern-source-card {
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(2, 132, 199, 0.26);
        border-radius: 12px;
        padding: 12px 16px;
        margin-top: 14px;
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.14);
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .modern-source-card:hover {
        border-color: rgba(56, 189, 248, 0.5);
        box-shadow: 0 6px 20px rgba(2, 132, 199, 0.2);
    }
    .source-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 10px;
        padding-bottom: 8px;
        border-bottom: 1px solid rgba(128, 128, 128, 0.18);
    }
    .source-title-row {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .source-badge-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #38BDF8;
        box-shadow: 0 0 8px #38BDF8;
        display: inline-block;
        animation: pulseDot 2s infinite ease-in-out;
    }
    @keyframes pulseDot {
        0% { transform: scale(0.9); opacity: 0.7; }
        50% { transform: scale(1.15); opacity: 1; }
        100% { transform: scale(0.9); opacity: 0.7; }
    }
    .source-title-text {
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.7px;
        color: #94A3B8;
        text-transform: uppercase;
    }
    .source-status-row {
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .source-status-chip {
        font-size: 0.74rem;
        font-weight: 600;
        padding: 2.5px 8px;
        border-radius: 6px;
        line-height: 1.25;
        display: inline-flex;
        align-items: center;
    }
    .source-status-chip.status-success {
        background: rgba(22, 163, 74, 0.16);
        color: #4ADE80;
        border: 1px solid rgba(74, 222, 128, 0.35);
    }
    .source-status-chip.status-error {
        background: rgba(239, 68, 68, 0.16);
        color: #F87171;
        border: 1px solid rgba(248, 113, 113, 0.35);
    }
    .source-status-chip.status-warning {
        background: rgba(245, 158, 11, 0.16);
        color: #FBBF24;
        border: 1px solid rgba(251, 191, 36, 0.35);
    }
    .source-status-chip.status-pii {
        background: rgba(2, 132, 199, 0.16);
        color: #60A5FA;
        border: 1px solid rgba(96, 165, 250, 0.35);
    }

    .source-card-grid {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 10px;
    }
    .source-chip {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 6px 14px;
        border-radius: 9px;
        flex: 1;
        min-width: 200px;
        transition: transform 0.15s ease;
    }
    .source-chip:hover {
        transform: translateY(-1px);
    }
    .chip-province {
        background: rgba(3, 105, 161, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .chip-dest {
        background: rgba(217, 119, 6, 0.14);
        border: 1px solid rgba(251, 191, 36, 0.35);
    }
    .chip-icon {
        font-size: 1.25rem;
        line-height: 1;
    }
    .chip-content {
        display: flex;
        flex-direction: column;
    }
    .chip-label {
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.5px;
        opacity: 0.8;
    }
    .chip-province .chip-label { color: #7DD3FC; }
    .chip-province .chip-value { color: #BAE6FD; font-size: 0.90rem; font-weight: 700; }
    .chip-dest .chip-label { color: #FDE68A; }
    .chip-dest .chip-value { color: #FEF3C7; font-size: 0.90rem; font-weight: 700; }
    
    .source-portal-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        font-size: 0.84rem;
        padding-top: 6px;
    }
    .portal-label {
        font-weight: 600;
        color: #94A3B8;
        font-size: 0.82rem;
    }
    .source-link-tag {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(2, 132, 199, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.4);
        border-radius: 7px;
        padding: 4px 11px;
        color: #38BDF8 !important;
        font-weight: 600 !important;
        font-size: 0.82rem !important;
        text-decoration: none !important;
        transition: all 0.2s ease !important;
    }
    .source-link-tag:hover {
        background: rgba(2, 132, 199, 0.28) !important;
        border-color: #38BDF8 !important;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.45) !important;
        color: #FFFFFF !important;
        transform: translateY(-1px);
    }
    .source-link-tag .ext-arrow {
        font-size: 0.85rem;
        transition: transform 0.15s ease;
    }
    /* CHẾ ĐỘ NỀN SÁNG CHO SOURCE CARD THEO THEME STREAMLIT */
    [data-app-theme="light"] .modern-source-card,
    .stApp[data-theme="light"] .modern-source-card {
        background: #F8FAFC !important;
        border-color: #CBD5E1 !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
    }
    [data-app-theme="light"] .source-card-top,
    .stApp[data-theme="light"] .source-card-top {
        border-bottom-color: #E2E8F0 !important;
    }
    [data-app-theme="light"] .source-title-text,
    .stApp[data-theme="light"] .source-title-text {
        color: #475569 !important;
    }
    [data-app-theme="light"] .chip-province,
    .stApp[data-theme="light"] .chip-province {
        background: #E0F2FE !important;
        border-color: #7DD3FC !important;
    }
    [data-app-theme="light"] .chip-province .chip-label,
    .stApp[data-theme="light"] .chip-province .chip-label { color: #0369A1 !important; }
    [data-app-theme="light"] .chip-province .chip-value,
    .stApp[data-theme="light"] .chip-province .chip-value { color: #0C4A6E !important; }
    [data-app-theme="light"] .chip-dest,
    .stApp[data-theme="light"] .chip-dest {
        background: #FEF3C7 !important;
        border-color: #FCD34D !important;
    }
    [data-app-theme="light"] .chip-dest .chip-label,
    .stApp[data-theme="light"] .chip-dest .chip-label { color: #B45309 !important; }
    [data-app-theme="light"] .chip-dest .chip-value,
    .stApp[data-theme="light"] .chip-dest .chip-value { color: #78350F !important; }
    [data-app-theme="light"] .source-link-tag,
    .stApp[data-theme="light"] .source-link-tag {
        background: #E0F2FE !important;
        color: #0284C7 !important;
        border-color: #38BDF8 !important;
    }
    [data-app-theme="light"] .portal-label,
    .stApp[data-theme="light"] .portal-label {
        color: #475569 !important;
    }

    @media (prefers-color-scheme: light) {
        .modern-source-card {
            background: #F8FAFC !important;
            border-color: #CBD5E1 !important;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
        }
        .source-card-top {
            border-bottom-color: #E2E8F0 !important;
        }
        .source-title-text {
            color: #64748B !important;
        }
        .chip-province {
            background: #E0F2FE !important;
            border-color: #7DD3FC !important;
        }
        .chip-province .chip-label { color: #0369A1 !important; }
        .chip-province .chip-value { color: #0C4A6E !important; }
        .chip-dest {
            background: #FEF3C7 !important;
            border-color: #FCD34D !important;
        }
        .chip-dest .chip-label { color: #B45309 !important; }
        .chip-dest .chip-value { color: #78350F !important; }
        .source-link-tag {
            background: #E0F2FE !important;
            color: #0284C7 !important;
            border-color: #38BDF8 !important;
        }
        .portal-label {
            color: #475569 !important;
        }
    }
    /* Cấu hình nút chung trong sidebar */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] button {
        font-size: 0.82rem !important;
        padding: 4px 6px !important;
        line-height: 1.2 !important;
        min-height: 2.2rem !important;
    }

    /* MỤC LỊCH SỬ CHAT VÀ CÂU HỎI GỢI Ý (NỀN TRONG SUỐT VỚI VIỀN XANH DƯƠNG) */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button,
    [data-testid="stSidebar"] div.stButton > button {
        background-color: transparent !important;
        background: transparent !important;
        border: 1.5px solid rgba(2, 132, 199, 0.35) !important;
        border-radius: 8px !important;
        transition: all 0.2s ease-in-out !important;
    }

    /* ĐẶC BIỆT: NÚT ĐĂNG XUẤT MÀU ĐẤT NUNG GỐM ĐỎ (#C85A48) THU NHỎ GỌN GÀNG */
    [data-testid="stSidebar"] div.stButton > button:has(p:contains("Đăng xuất")),
    [data-testid="stSidebar"] div.stButton > button:has(span:contains("Đăng xuất")),
    [data-testid="stSidebar"] button[key="btn_do_logout"] {
        background-color: #C85A48 !important;
        background: #C85A48 !important;
        border: 1px solid #B24938 !important;
        border-radius: 7px !important;
        min-height: 2.05rem !important;
        padding: 2px 10px !important;
        box-shadow: 0 3px 10px rgba(200, 90, 72, 0.4) !important;
    }
    [data-testid="stSidebar"] button[key="btn_do_logout"] p,
    [data-testid="stSidebar"] button[key="btn_do_logout"] span {
        color: #FFFFFF !important;
        font-weight: 700 !important;
        font-size: 0.85rem !important;
    }
    [data-testid="stSidebar"] button[key="btn_do_logout"]:hover {
        background-color: #B24938 !important;
        background: #B24938 !important;
        border-color: #963828 !important;
        box-shadow: 0 6px 18px rgba(200, 90, 72, 0.6) !important;
        transform: translateY(-1px) !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button p,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button span,
    [data-testid="stSidebar"] div.stButton > button p,
    [data-testid="stSidebar"] div.stButton > button span {
        font-size: 0.86rem !important;
        font-weight: 500 !important;
        transition: color 0.2s ease !important;
    }

    /* KHI RÊ CHUỘT (HOVER): SÁNG VIỀN VÀ HIỆU ỨNG SHADOW XANH DƯƠNG */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:hover,
    [data-testid="stSidebar"] div.stButton > button:hover {
        border: 1.8px solid #0284C7 !important;
        border-color: #0284C7 !important;
        background-color: rgba(2, 132, 199, 0.08) !important;
        background: rgba(2, 132, 199, 0.08) !important;
        box-shadow: 0 0 14px rgba(2, 132, 199, 0.6), 0 0 5px rgba(56, 189, 248, 0.8) !important;
        transform: translateY(-1px);
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:hover p,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:hover span,
    [data-testid="stSidebar"] div.stButton > button:hover p,
    [data-testid="stSidebar"] div.stButton > button:hover span {
        font-weight: 600 !important;
    }

    /* KHI ẤN VÀO (CLICK / ACTIVE / FOCUS / MỤC ĐANG ĐƯỢC CHỌN):
       - VIỀN MÀU XANH DƯƠNG RÕ NÉT
       - HIỆU ỨNG SHADOW QUANH VIỀN MÀU XANH DƯƠNG RỰC RỠ */
    [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"],
    [data-testid="stSidebar"] button[data-testid="baseButton-primary"],
    [data-testid="stSidebar"] button[kind="primary"],
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:active,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:focus,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:focus-visible,
    [data-testid="stSidebar"] div.stButton > button:active,
    [data-testid="stSidebar"] div.stButton > button:focus,
    [data-testid="stSidebar"] div.stButton > button:focus-visible {
        border: 2px solid #0284C7 !important;
        border-color: #0284C7 !important;
        background: rgba(2, 132, 199, 0.12) !important;
        background-color: rgba(2, 132, 199, 0.12) !important;
        box-shadow: 0 0 20px rgba(2, 132, 199, 0.85), 0 0 8px rgba(56, 189, 248, 0.95), inset 0 0 4px rgba(2, 132, 199, 0.2) !important;
        outline: none !important;
    }
    [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p,
    [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] span,
    [data-testid="stSidebar"] button[data-testid="baseButton-primary"] p,
    [data-testid="stSidebar"] button[data-testid="baseButton-primary"] span,
    [data-testid="stSidebar"] button[kind="primary"] p,
    [data-testid="stSidebar"] button[kind="primary"] span,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:active p,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:active span,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:focus p,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button:focus span,
    [data-testid="stSidebar"] div.stButton > button:active p,
    [data-testid="stSidebar"] div.stButton > button:active span,
    [data-testid="stSidebar"] div.stButton > button:focus p,
    [data-testid="stSidebar"] div.stButton > button:focus span {
        font-weight: 700 !important;
    }

    /* ==========================================================================
       QUY TẮC MÀU CHỮ: NỀN TRẮNG CHỮ ĐEN, NỀN ĐEN CHỮ TRẮNG
       ========================================================================== */
    /* 1. Mặc định nhận diện qua thuộc tính data-color-mode */
    [data-testid="stSidebar"][data-color-mode="dark"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button p,
    [data-testid="stSidebar"][data-color-mode="dark"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button span,
    [data-testid="stSidebar"][data-color-mode="dark"] div.stButton > button p,
    [data-testid="stSidebar"][data-color-mode="dark"] div.stButton > button span,
    [data-testid="stSidebar"][data-color-mode="dark"] button[data-testid="stBaseButton-primary"] p,
    [data-testid="stSidebar"][data-color-mode="dark"] button[data-testid="stBaseButton-primary"] span,
    [data-testid="stSidebar"][data-color-mode="dark"] button[data-testid="baseButton-primary"] p,
    [data-testid="stSidebar"][data-color-mode="dark"] button[data-testid="baseButton-primary"] span {
        color: #FFFFFF !important;
    }

    [data-testid="stSidebar"][data-color-mode="light"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button p,
    [data-testid="stSidebar"][data-color-mode="light"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button span,
    [data-testid="stSidebar"][data-color-mode="light"] div.stButton > button p,
    [data-testid="stSidebar"][data-color-mode="light"] div.stButton > button span,
    [data-testid="stSidebar"][data-color-mode="light"] button[data-testid="stBaseButton-primary"] p,
    [data-testid="stSidebar"][data-color-mode="light"] button[data-testid="stBaseButton-primary"] span,
    [data-testid="stSidebar"][data-color-mode="light"] button[data-testid="baseButton-primary"] p,
    [data-testid="stSidebar"][data-color-mode="light"] button[data-testid="baseButton-primary"] span {
        color: #0F172A !important;
    }

    /* 2. Fallback CSS Media Queries */
    @media (prefers-color-scheme: dark) {
        .badge-guard {
            background-color: #064E3B !important;
            color: #6EE7B7 !important;
        }
        .badge-pii {
            background-color: #1E3A8A !important;
            color: #93C5FD !important;
        }
        [data-testid="stSidebar"]:not([data-color-mode="light"]) [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button p,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button span,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) div.stButton > button p,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) div.stButton > button span,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) button[data-testid="stBaseButton-primary"] p,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) button[data-testid="stBaseButton-primary"] span,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) button[data-testid="baseButton-primary"] p,
        [data-testid="stSidebar"]:not([data-color-mode="light"]) button[data-testid="baseButton-primary"] span {
            color: #FFFFFF !important;
        }
    }

    @media (prefers-color-scheme: light) {
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button p,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:first-child button span,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) div.stButton > button p,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) div.stButton > button span,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) button[data-testid="stBaseButton-primary"] p,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) button[data-testid="stBaseButton-primary"] span,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) button[data-testid="baseButton-primary"] p,
        [data-testid="stSidebar"]:not([data-color-mode="dark"]) button[data-testid="baseButton-primary"] span {
            color: #0F172A !important;
        }
    }

    /* Ẩn iframe helper */
    iframe[height="0"] {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Tùy biến nút New Chat */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:first-of-type button {
        border: 1px solid rgba(3, 105, 161, 0.35) !important;
        background-color: rgba(3, 105, 161, 0.06) !important;
        background: rgba(3, 105, 161, 0.06) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        color: #0369A1 !important;
        padding: 3px 6px !important;
        white-space: nowrap !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:first-of-type button p {
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
        font-size: 0.84rem !important;
        color: #0369A1 !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:first-of-type button:hover {
        border-color: #0284C7 !important;
        background-color: rgba(2, 132, 199, 0.15) !important;
        box-shadow: 0 0 10px rgba(2, 132, 199, 0.35) !important;
        color: #0284C7 !important;
        transform: translateY(-1px);
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:first-of-type button span[data-testid="stIconMaterial"] {
        font-size: 1.15rem !important;
        color: #0284C7 !important;
        font-weight: 700 !important;
    }

    /* Tùy biến nút Xóa cuộc trò chuyện (Thùng rác đỏ) */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:last-child button {
        border: 1px solid rgba(239, 68, 68, 0.25) !important;
        background-color: rgba(239, 68, 68, 0.05) !important;
        background: rgba(239, 68, 68, 0.05) !important;
        border-radius: 8px !important;
        box-shadow: none !important;
        outline: none !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:last-child button:hover {
        border-color: #EF4444 !important;
        background-color: rgba(239, 68, 68, 0.18) !important;
        box-shadow: 0 0 10px rgba(239, 68, 68, 0.4) !important;
        transform: scale(1.04);
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:not(:first-of-type) [data-testid="column"]:last-child button span[data-testid="stIconMaterial"] {
        font-size: 1.18rem !important;
        color: #EF4444 !important;
    }

    /* ========================================================
       THÔNG BÁO NỔI BẢO MẬT HIỆN ĐẠI (CUSTOM FLOATING TOAST)
       ======================================================== */
    .custom-floating-toast-container {
        position: fixed !important;
        top: 24px !important;
        right: 24px !important;
        z-index: 99999999 !important;
        max-width: 460px !important;
        width: calc(100vw - 48px) !important;
        pointer-events: auto !important;
        animation: toastSlideIn 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards,
                   toastFadeOut 0.4s ease 9s forwards !important;
    }

    @keyframes toastSlideIn {
        0% {
            opacity: 0;
            transform: translateX(40px) scale(0.96);
        }
        100% {
            opacity: 1;
            transform: translateX(0) scale(1);
        }
    }

    @keyframes toastFadeOut {
        0% {
            opacity: 1;
            transform: translateY(0);
        }
        99% {
            opacity: 0;
            transform: translateY(-10px);
        }
        100% {
            opacity: 0;
            transform: translateY(-10px);
            display: none !important;
            pointer-events: none !important;
        }
    }

    .custom-floating-toast {
        background: #FFFFFF !important;
        background: rgba(255, 255, 255, 0.98) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border-radius: 14px !important;
        border: 1px solid rgba(0, 0, 0, 0.08) !important;
        box-shadow: 0 16px 36px -8px rgba(0, 0, 0, 0.16), 0 4px 12px rgba(0, 0, 0, 0.05) !important;
        position: relative !important;
        overflow: hidden !important;
        padding: 16px 18px 14px 18px !important;
        font-family: inherit !important;
    }

    .custom-floating-toast.toast-warning {
        border-left: 5px solid #F59E0B !important;
        box-shadow: 0 16px 36px -8px rgba(245, 158, 11, 0.28), 0 4px 12px rgba(0, 0, 0, 0.05) !important;
    }
    .custom-floating-toast.toast-danger {
        border-left: 5px solid #EF4444 !important;
        box-shadow: 0 16px 36px -8px rgba(239, 68, 68, 0.28), 0 4px 12px rgba(0, 0, 0, 0.05) !important;
    }
    .custom-floating-toast.toast-info {
        border-left: 5px solid #0284C7 !important;
        box-shadow: 0 16px 36px -8px rgba(2, 132, 199, 0.24), 0 4px 12px rgba(0, 0, 0, 0.05) !important;
    }

    .toast-header-row {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        margin-bottom: 8px !important;
    }

    .toast-title-wrap {
        display: flex !important;
        align-items: center !important;
        gap: 12px !important;
    }

    .toast-avatar-icon {
        font-size: 1.35rem !important;
        width: 36px !important;
        height: 36px !important;
        min-width: 36px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        border-radius: 10px !important;
        line-height: 1 !important;
    }
    .toast-warning .toast-avatar-icon {
        background: #FEF3C7 !important;
        border: 1px solid rgba(245, 158, 11, 0.25) !important;
    }
    .toast-danger .toast-avatar-icon {
        background: #FEE2E2 !important;
        border: 1px solid rgba(239, 68, 68, 0.25) !important;
    }
    .toast-info .toast-avatar-icon {
        background: #E0F2FE !important;
        border: 1px solid rgba(2, 132, 199, 0.25) !important;
    }

    .toast-title-text {
        font-size: 0.96rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        line-height: 1.25 !important;
    }

    .toast-sub-text {
        font-size: 0.77rem !important;
        font-weight: 500 !important;
        color: #64748B !important;
        margin-top: 2px !important;
    }

    .toast-dismiss-btn {
        background: transparent !important;
        border: none !important;
        color: #94A3B8 !important;
        font-size: 1.25rem !important;
        line-height: 1 !important;
        cursor: pointer !important;
        padding: 4px 6px !important;
        border-radius: 6px !important;
        transition: all 0.15s ease !important;
    }
    .toast-dismiss-btn:hover {
        color: #0F172A !important;
        background: rgba(0, 0, 0, 0.06) !important;
    }

    .toast-badges-flex {
        display: flex !important;
        flex-wrap: wrap !important;
        gap: 6px !important;
        margin-bottom: 8px !important;
    }

    .toast-pill-badge {
        font-size: 0.74rem !important;
        font-weight: 600 !important;
        padding: 2.5px 8px !important;
        border-radius: 6px !important;
        line-height: 1.3 !important;
        display: inline-flex !important;
        align-items: center !important;
    }
    .toast-pill-badge.pill-danger {
        background: #FEE2E2 !important;
        color: #B91C1C !important;
        border: 1px solid rgba(239, 68, 68, 0.3) !important;
    }
    .toast-pill-badge.pill-warning {
        background: #FEF3C7 !important;
        color: #B45309 !important;
        border: 1px solid rgba(245, 158, 11, 0.3) !important;
    }
    .toast-pill-badge.pill-info {
        background: #E0F2FE !important;
        color: #0369A1 !important;
        border: 1px solid rgba(2, 132, 199, 0.3) !important;
    }
    .toast-pill-badge.pill-neutral {
        background: #F1F5F9 !important;
        color: #475569 !important;
        border: 1px solid #CBD5E1 !important;
    }

    .toast-message-content {
        font-size: 0.86rem !important;
        line-height: 1.55 !important;
        color: #334155 !important;
        margin: 0 !important;
    }

    .toast-countdown-bar {
        position: absolute !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        height: 3px !important;
        background: rgba(0, 0, 0, 0.05) !important;
    }
    .toast-countdown-fill {
        height: 100% !important;
        width: 100% !important;
        animation: toastCountdown 9s linear forwards !important;
    }
    .toast-warning .toast-countdown-fill {
        background: linear-gradient(90deg, #F59E0B, #D97706) !important;
    }
    .toast-danger .toast-countdown-fill {
        background: linear-gradient(90deg, #EF4444, #DC2626) !important;
    }
    .toast-info .toast-countdown-fill {
        background: linear-gradient(90deg, #0284C7, #0369A1) !important;
    }

    @keyframes toastCountdown {
        0% { width: 100%; }
        100% { width: 0%; }
    }

    /* INLINE ALERT CARD (HIỂN THỊ TRONG VÙNG NỘI DUNG CHÍNH) */
    .inline-security-card {
        border-radius: 12px !important;
        padding: 16px 20px !important;
        margin: 16px 0 !important;
        border: 1px solid transparent !important;
        font-size: 0.92rem !important;
        line-height: 1.6 !important;
    }
    .inline-security-card.inline-warning {
        background: #FFFBEB !important;
        border-color: #FCD34D !important;
        border-left: 5px solid #F59E0B !important;
        color: #92400E !important;
    }
    .inline-security-card.inline-danger {
        background: #FEF2F2 !important;
        border-color: #FCA5A5 !important;
        border-left: 5px solid #EF4444 !important;
        color: #991B1B !important;
    }
    .inline-security-card.inline-info {
        background: #F0F9FF !important;
        border-color: #BAE6FD !important;
        border-left: 5px solid #0284C7 !important;
        color: #075985 !important;
    }

    /* ĐỒNG BỘ CHẾ ĐỘ NỀN TỐI (DARK MODE) */
    @media (prefers-color-scheme: dark) {
        .custom-floating-toast {
            background: rgba(24, 32, 47, 0.98) !important;
            border-color: rgba(255, 255, 255, 0.12) !important;
        }
        .toast-title-text {
            color: #F8FAFC !important;
        }
        .toast-sub-text {
            color: #94A3B8 !important;
        }
        .toast-message-content {
            color: #CBD5E1 !important;
        }
        .toast-dismiss-btn {
            color: #94A3B8 !important;
        }
        .toast-dismiss-btn:hover {
            color: #FFFFFF !important;
            background: rgba(255, 255, 255, 0.1) !important;
        }
        .inline-security-card.inline-warning {
            background: rgba(245, 158, 11, 0.14) !important;
            color: #FDE68A !important;
            border-color: rgba(245, 158, 11, 0.3) !important;
        }
        .inline-security-card.inline-danger {
            background: rgba(239, 68, 68, 0.14) !important;
            color: #FECACA !important;
            border-color: rgba(239, 68, 68, 0.3) !important;
        }
        .inline-security-card.inline-info {
            background: rgba(2, 132, 199, 0.14) !important;
            color: #BAE6FD !important;
            border-color: rgba(2, 132, 199, 0.3) !important;
        }
    }

    .stApp[data-theme="dark"] .custom-floating-toast,
    [data-testid="stAppViewContainer"].dark .custom-floating-toast {
        background: rgba(24, 32, 47, 0.98) !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
    }

    /* ẨN TOAST MẶC ĐỊNH BỊ CẮT CHỮ CỦA STREAMLIT ĐỂ TRÁNH XẤU GIAO DIỆN */
    [data-testid="stToast"] {
        display: none !important;
    }
</style>
""", unsafe_allow_html=True)

# Tự động đồng bộ chế độ màu và tối ưu hóa tiêu đề mục lớn (Headings) theo Theme (Light / Dark)
components.html("""
<script>
function getAppTheme() {
    try {
        const doc = window.parent.document;
        if (!doc) return 'light';
        const stApp = doc.querySelector('.stApp') || doc.querySelector('[data-testid="stAppViewContainer"]') || doc.body;
        if (stApp) {
            const attrTheme = stApp.getAttribute('data-theme') || doc.documentElement.getAttribute('data-theme');
            if (attrTheme === 'dark' || attrTheme === 'light') return attrTheme;
            if (stApp.classList.contains('dark')) return 'dark';
            if (stApp.classList.contains('light')) return 'light';

            const bg = window.parent.getComputedStyle(stApp).backgroundColor;
            const rgb = bg.match(/\\d+/g);
            if (rgb && rgb.length >= 3) {
                const lum = 0.299 * parseInt(rgb[0]) + 0.587 * parseInt(rgb[1]) + 0.114 * parseInt(rgb[2]);
                return lum < 130 ? 'dark' : 'light';
            }
        }
        if (window.parent.matchMedia && window.parent.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
    } catch (e) {}
    return 'light';
}

function syncTheme() {
    try {
        const doc = window.parent.document;
        if (!doc) return;
        const currentTheme = getAppTheme();

        const stApp = doc.querySelector('.stApp');
        if (stApp && stApp.getAttribute('data-app-theme') !== currentTheme) {
            stApp.setAttribute('data-app-theme', currentTheme);
        }
        if (doc.body.getAttribute('data-app-theme') !== currentTheme) {
            doc.body.setAttribute('data-app-theme', currentTheme);
        }
        const sidebar = doc.querySelector('[data-testid="stSidebar"]');
        if (sidebar && sidebar.getAttribute('data-color-mode') !== currentTheme) {
            sidebar.setAttribute('data-color-mode', currentTheme);
        }
    } catch (e) {}
}

const ICONS_CONFIG = [
    {
        key: 'clock',
        match: (t) => t.includes('🕒') || t.includes('⏰') || t.includes('Giờ mở cửa') || t.includes('Thời gian') || t.includes('Thời điểm'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>'
    },
    {
        key: 'ticket',
        match: (t) => t.includes('🎟️') || t.includes('🎫') || t.includes('Giá vé') || t.includes('Chi phí'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#059669" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"></path><path d="M13 5v2"></path><path d="M13 17v2"></path><path d="M13 11v2"></path></svg>'
    },
    {
        key: 'sparkle',
        match: (t) => t.includes('✨') || t.includes('chơi gì') || t.includes('Trải nghiệm') || t.includes('Hoạt động'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#9333EA" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"></path></svg>'
    },
    {
        key: 'compass',
        match: (t) => t.includes('🧭') || t.includes('🚗') || t.includes('đi lại') || t.includes('di chuyển') || t.includes('Đường đi') || t.includes('Lưu ý'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#0284C7" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76" fill="rgba(2,132,199,0.2)"></polygon></svg>'
    },
    {
        key: 'food',
        match: (t) => t.includes('🍜') || t.includes('🍽️') || t.includes('Món ngon') || t.includes('Đặc sản') || t.includes('Ẩm thực'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#EA580C" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21a9 9 0 0 0 9-9H3a9 9 0 0 0 9 9Z"></path><path d="M7 21h10"></path><path d="M12 3v5"></path><path d="M8 4v4"></path><path d="M16 4v4"></path></svg>'
    },
    {
        key: 'landmark',
        match: (t) => t.includes('🏛️') || t.includes('📍') || t.includes('📌') || t.includes('nổi bật') || t.includes('điểm đến') || t.includes('tham quan'),
        svg: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="21" x2="21" y2="21"></line><line x1="6" y1="21" x2="6" y2="10"></line><line x1="10" y1="21" x2="10" y2="10"></line><line x1="14" y1="21" x2="14" y2="10"></line><line x1="18" y1="21" x2="18" y2="10"></line><polygon points="12 2 20 7 4 7 12 2"></polygon></svg>'
    }
];

function enhanceChatHeadings() {
    try {
        const doc = window.parent.document;
        if (!doc) return;
        const h3List = doc.querySelectorAll('[data-testid="stChatMessage"] h3');
        if (!h3List || h3List.length === 0) return;

        h3List.forEach(h3 => {
            // Kiểm tra xem đã được format và có class chuẩn hay chưa
            if (h3.getAttribute('data-enhanced') === 'true' && h3.classList.contains('enhanced-h3')) {
                return;
            }

            const fullText = h3.innerText || h3.textContent;
            if (!fullText) return;

            let matched = null;
            for (const cfg of ICONS_CONFIG) {
                if (cfg.match(fullText)) {
                    matched = cfg;
                    break;
                }
            }

            if (matched) {
                const cleanText = fullText.replace(/^[🕒⏰🎟️🎫✨🧭🚗🍜🍽️🏛️📍📌\\s]+/, '').replace(/^[:\\-\\s]+/, '').trim();

                // Gỡ bỏ style inline đè màu chữ cũ (nguyên nhân gây mờ chữ ở Light mode)
                h3.removeAttribute('style');
                h3.className = 'enhanced-h3 h3-' + matched.key;

                // Render badge và text với CSS class động theo Theme
                h3.innerHTML = `
                    <span class="custom-heading-badge badge-${matched.key}">
                        ${matched.svg}
                    </span>
                    <span class="custom-heading-text">${cleanText}</span>
                `;
                h3.setAttribute('data-enhanced', 'true');
            }
        });
    } catch (e) {}
}

let lastScrolledMarker = null;

function scrollToTarget(target) {
    if (!target) return;
    try {
        const chatMsg = target.closest('[data-testid="stChatMessage"]') || target;
        chatMsg.scrollIntoView({ behavior: 'smooth', block: 'start' });

        const doc = window.parent.document;
        const container = doc.querySelector('[data-testid="stAppViewContainer"]') || 
                          doc.querySelector('.main') || 
                          doc.querySelector('section.main');
        if (container) {
            const rect = chatMsg.getBoundingClientRect();
            const cRect = container.getBoundingClientRect ? container.getBoundingClientRect() : { top: 0 };
            const targetY = container.scrollTop + (rect.top - cRect.top) - 85;
            container.scrollTo({ top: Math.max(0, targetY), behavior: 'smooth' });
        }
    } catch (e) {}
}

function checkAutoScroll() {
    try {
        const doc = window.parent.document;
        if (!doc) return;
        const target = doc.getElementById('latest-user-request') || doc.querySelector('.latest-user-request-marker');
        if (target && target !== lastScrolledMarker) {
            lastScrolledMarker = target;
            scrollToTarget(target);
            setTimeout(() => scrollToTarget(target), 60);
            setTimeout(() => scrollToTarget(target), 180);
            setTimeout(() => scrollToTarget(target), 350);
        }
    } catch (e) {}
}

syncTheme();
enhanceChatHeadings();
checkAutoScroll();
setInterval(syncTheme, 400);
setInterval(enhanceChatHeadings, 200);
setInterval(checkAutoScroll, 120);
</script>
""", height=0, width=0)

# ==============================================================
# HỆ THỐNG XÁC THỰC & ĐĂNG NHẬP (TONE MÀU THIÊN NHIÊN - KHÔNG MYSQL)
# ==============================================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "current_user" not in st.session_state:
    st.session_state.current_user = None

# Khi người dùng CHƯA ĐĂNG NHẬP: Hiển thị giao diện Đăng nhập đúng như hình ảnh người dùng gửi
if not st.session_state.logged_in:
    # Ẩn hoàn toàn header mặc định của Streamlit và Sidebar để loại bỏ hiện tượng tách lớp
    st.markdown("""
    <style>
        header[data-testid="stHeader"],
        [data-testid="stHeader"] {
            display: none !important;
            height: 0 !important;
        }
        [data-testid="stSidebar"], section[data-testid="stSidebar"] {
            display: none !important;
        }
        .main .block-container,
        [data-testid="stAppViewBlockContainer"],
        [data-testid="stMainBlockContainer"] {
            max-width: 100% !important;
            padding-top: 0 !important;
            margin-top: 0 !important;
        }
    </style>
    """, unsafe_allow_html=True)
    render_nature_login_page()
    st.stop()

# ----------------- BACKEND RBAC & FAST ADMIN EARLY-EXIT (KHÔNG NẠP LẠI RAG/CHAT SIDEBAR) -----------------
from analytics_service import verify_active_user_backend, require_admin_backend, record_chat_turn
_ok_u, _fresh_u, _u_msg = verify_active_user_backend(st.session_state.current_user)
if not _ok_u:
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.show_admin_panel = False
    st.error(f"⛔ {_u_msg}")
    st.stop()
else:
    st.session_state.current_user = _fresh_u

if st.session_state.get("show_admin_panel"):
    _ok_adm, _fresh_adm, _adm_msg = require_admin_backend(st.session_state.current_user)
    if not _ok_adm:
        st.session_state.show_admin_panel = False
        st.error(f"⛔ {_adm_msg}")
    else:
        import importlib
        import admin_view
        _adm_mt = os.path.getmtime(admin_view.__file__)
        if st.session_state.get("_adm_mod_mtime") != _adm_mt:
            importlib.reload(admin_view)
            st.session_state._adm_mod_mtime = _adm_mt
        admin_view.render_admin_dashboard(_fresh_adm)
        st.stop()

# Khởi tạo Chatbot Engine trong Streamlit Session Cache (ẩn banner trắng, lazy-load khi gửi câu hỏi)
@st.cache_resource(show_spinner=False)
def get_chatbot(version: str = "v4.0_hybrid_rag_faiss_ollama"):
    return DBSCLTourismChatbot()

bot = None

WELCOME_MESSAGE = {
    "role": "assistant",
    "is_welcome": True,
    "content": (
        "Xin chào! 👋\n\n"
        "Mình là trợ lý ảo du lịch **Đồng bằng sông Cửu Long** (LangChain Local Engine).\n\n"
        "Bạn có thể:\n"
        "• Tra cứu theo **từ khóa chung** (như *'Cần Thơ'*, *'An Giang'*, *'Cà Mau'*...) để xem **tất cả thông tin chung** về tỉnh/thành đó.\n"
        "• Tìm **địa điểm cụ thể** (như *'Chợ nổi Cái Răng'*, *'Cồn Sơn'*, *'Nhà cổ Bình Thủy'*...) để nhận **hướng dẫn chi tiết đầy đủ** về giá vé, giờ mở cửa, cách đi và trải nghiệm!\n\n"
        "Bạn muốn tìm hiểu về địa điểm nào hôm nay?\n\n"
        "⚠️ *Lưu ý: Chatbot là AI có thể mắc lỗi. Hãy kiểm tra thông tin quan trọng.*"
    ),
    "meta": None
}

# Quản lý và lưu trữ lịch sử trò chuyện CÔ LẬP THEO TỪNG EMAIL ĐĂNG NHẬP
import hashlib as _hl_chat
import re as _re_chat

HISTORY_DIR = os.path.join(os.path.dirname(__file__), "chat_histories")

def _get_user_history_file(user_email: str) -> str:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    clean_em = str(user_email or "guest").strip().lower()
    slug = _re_chat.sub(r"[^a-z0-9]+", "_", clean_em)[:32].strip("_") or "user"
    digest = _hl_chat.sha256(clean_em.encode("utf-8")).hexdigest()[:10]
    return os.path.join(HISTORY_DIR, f"hist_{slug}_{digest}.json")

def load_chat_history(user_email: str = ""):
    hfile = _get_user_history_file(user_email)
    if os.path.exists(hfile):
        try:
            with open(hfile, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    normalized = []
                    for idx, item in enumerate(data):
                        if isinstance(item, str):
                            normalized.append({
                                "id": f"conv_legacy_{idx}",
                                "title": item,
                                "messages": [
                                    {"role": "user", "content": item, "meta": None}
                                ]
                            })
                        elif isinstance(item, dict):
                            if "id" not in item:
                                item["id"] = f"conv_{idx}"
                            if "title" not in item:
                                item["title"] = item.get("query", "Cuộc trò chuyện")
                            if "messages" not in item and "query" in item:
                                item["messages"] = [
                                    {"role": "user", "content": item["query"], "meta": None},
                                    {"role": "assistant", "content": item.get("answer", ""), "meta": item.get("meta")}
                                ]
                            normalized.append(item)
                    return normalized
        except Exception:
            pass
    return []

def save_chat_history(history_list, user_email: str = ""):
    try:
        hfile = _get_user_history_file(user_email)
        with open(hfile, "w", encoding="utf-8") as f:
            json.dump(history_list[-25:], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

_active_user_email = str((st.session_state.current_user or {}).get("email") or "").strip().lower()

# Nếu đổi tài khoản email đăng nhập -> làm sạch hoàn toàn phiên chat cũ và nạp riêng lịch sử của email mới
if st.session_state.get("active_chat_owner_email") != _active_user_email:
    st.session_state.active_chat_owner_email = _active_user_email
    st.session_state.current_chat_id = None
    st.session_state.active_suggestion = None
    st.session_state.last_query_time = 0.0
    st.session_state.chat_history = load_chat_history(_active_user_email)
    st.session_state.messages = [WELCOME_MESSAGE]

if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = None

if "active_suggestion" not in st.session_state:
    st.session_state.active_suggestion = None

if "last_query_time" not in st.session_state:
    st.session_state.last_query_time = 0.0

if "chat_history" not in st.session_state:
    st.session_state.chat_history = load_chat_history(_active_user_email)

# Khởi tạo lịch sử tin nhắn
if "messages" not in st.session_state:
    st.session_state.messages = [WELCOME_MESSAGE]

# ----------------- THANH BÊN (SIDEBAR) -----------------
with st.sidebar:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 20px; padding-bottom: 12px; border-bottom: 1px solid rgba(128, 128, 128, 0.2);">
        <div style="width:44px;height:44px;border-radius:14px;background:linear-gradient(135deg,#043e32,#075341);display:flex;align-items:center;justify-content:center;flex-shrink:0;border:1.5px solid rgba(230,203,117,0.65);">
            <svg width="28" height="28" viewBox="0 0 49 48" aria-hidden="true"><path fill="#efc861" d="M7 34C-2 24 8 9 22 4 20 19 16 31 7 34Z"/><path fill="#53b98b" d="M12 35C21 10 38 23 44 9 48 27 32 39 12 35ZM8 39C19 30 34 39 43 34 38 48 20 48 8 39Z"/><path stroke="#f7eac0" stroke-width="1.5" fill="none" d="M9 35Q14 19 19 12"/></svg>
        </div>
        <div style="font-size: 1.24rem; font-weight: 800; letter-spacing: 0.01em; line-height: 1.2;">
            Mekong AI
        </div>
    </div>
    """, unsafe_allow_html=True)
    # --- PHẦN 1: LỊCH SỬ TRÒ CHUYỆN (NGANG HÀNG VỚI NÚT NEW CHAT) ---
    col_hist, col_new = st.columns([1.12, 1.0], gap="small", vertical_alignment="center")
    with col_hist:
        st.markdown("""
        <div style="font-size: 0.94rem; font-weight: 700; white-space: nowrap; line-height: 2.2; margin: 0;">
            Lịch Sử Trò Chuyện
        </div>
        """, unsafe_allow_html=True)
    with col_new:
        if st.button("New Chat", icon=":material/add:", use_container_width=True, key="btn_new_chat", help="Bắt đầu cuộc trò chuyện mới"):
            st.session_state.current_chat_id = None
            st.session_state.active_suggestion = None
            st.session_state.messages = [WELCOME_MESSAGE]
            st.rerun()

    st.markdown('<div style="margin-bottom: 6px;"></div>', unsafe_allow_html=True)

    # Hiển thị trực tiếp danh sách câu hỏi trong lịch sử trò chuyện (kèm nút xóa bên phải)
    if st.session_state.chat_history:
        for idx, conv in enumerate(reversed(st.session_state.chat_history[-8:])):
            title = conv.get("title", "Cuộc trò chuyện") if isinstance(conv, dict) else str(conv)
            label = (title[:28] + "...") if len(title) > 28 else title
            conv_id = conv.get("id", f"conv_{idx}") if isinstance(conv, dict) else f"conv_{idx}"
            
            c_item, c_del = st.columns([0.83, 0.17], gap="small", vertical_alignment="center")
            is_active = (st.session_state.current_chat_id == conv_id)
            with c_item:
                if st.button(label, use_container_width=True, key=f"hist_btn_{conv_id}", type="primary" if is_active else "secondary"):
                    st.session_state.current_chat_id = conv_id
                    st.session_state.active_suggestion = None
                    # Hiển thị lại nội dung cuộc trò chuyện trước đó để người dùng XEM LẠI, không kích hoạt hỏi lại
                    if isinstance(conv, dict) and "messages" in conv:
                        loaded_msgs = [m for m in conv["messages"] if m.get("content") != WELCOME_MESSAGE["content"]]
                        st.session_state.messages = [WELCOME_MESSAGE] + loaded_msgs
                    st.rerun()
            with c_del:
                if st.button("", icon=":material/delete:", key=f"del_btn_{conv_id}", help="Xóa cuộc trò chuyện này", use_container_width=True):
                    st.session_state.chat_history = [
                        c for c in st.session_state.chat_history
                        if (c.get("id") if isinstance(c, dict) else c) != conv_id
                    ]
                    save_chat_history(st.session_state.chat_history, _active_user_email)
                    if st.session_state.current_chat_id == conv_id:
                        st.session_state.current_chat_id = None
                        st.session_state.messages = [WELCOME_MESSAGE]
                    st.rerun()
    else:
        st.markdown('<div style="font-size: 0.86rem; opacity: 0.75; font-style: italic; padding: 2px 0 8px 4px;">Chưa có lịch sử trò chuyện.<br>Khi bạn nhắn tin, các câu hỏi sẽ tự động được lưu tại đây.</div>', unsafe_allow_html=True)

    st.divider()

    # --- PHẦN 2: CÂU HỎI GỢI Ý NHANH (ẨN MẶC ĐỊNH, BẤM VÀO MỚI HIỆN RA) ---
    with st.expander("💡 **Câu Hỏi Gợi Ý Nhanh**", expanded=False):
        sample_queries = [
            "Cần Thơ",
            "Chợ nổi Cái Răng Cần Thơ",
            "Cồn Sơn sinh thái",
            "Nhà cổ Bình Thủy",
            "An Giang",
            "Rừng tràm Trà Sư",
            "Làng hoa Sa Đéc Đồng Tháp",
            "Khu du lịch Mũi Cà Mau"
        ]

        for sq in sample_queries:
            is_sq_active = (st.session_state.active_suggestion == sq)
            if st.button(sq, use_container_width=True, key=f"btn_{sq}", type="primary" if is_sq_active else "secondary"):
                st.session_state.active_suggestion = sq
                st.session_state.current_chat_id = None
                st.session_state.pending_query = sq
                st.rerun()

    st.divider()

    # --- PHẦN 2B: TRẠNG THÁI LANGCHAIN HYBRID RAG OFFLINE ---
    with st.expander("🧠 **Kiến Trúc LangChain RAG (Offline)**", expanded=False):
        _ret_mode = bot.retrieval_mode if bot is not None else "Hybrid (BM25 + FAISS Vector + TF-IDF)"
        _llm_mode = bot.llm_mode if bot is not None else "Grounded Template (Zero-Hallucination)"
        st.markdown(f"""
        <div style="font-size: 0.82rem; line-height: 1.75;">
            <div>🔎 <b>Retrieval:</b> <code>{_ret_mode}</code></div>
            <div>🤖 <b>Synthesizer:</b> <code>{_llm_mode}</code></div>
            <div>💬 <b>Memory:</b> Multi-turn Context (Nhớ ngữ cảnh hội thoại)</div>
            <div>🌐 <b>Kết nối:</b> 100% Local / Offline (0 VNĐ API)</div>
        </div>
        """, unsafe_allow_html=True)

    # --- PHẦN 3: BỘ BA BẢO MẬT CHATBOT AI (AI GUARD SUITE) ---
    with st.expander("🛡️ **Bộ Ba Bảo Mật AI (AI Guard Suite)**", expanded=False):
        st.markdown(f"""
        <div style="font-size: 0.84rem; line-height: 1.8;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                <span>🔒 <b>Bảo vệ Dữ liệu Riêng tư:</b></span>
                <span style="background: rgba(22, 163, 74, 0.16); color: #4ADE80; font-weight: 700; font-size: 0.72rem; padding: 2px 7px; border-radius: 5px; border: 1px solid rgba(74, 222, 128, 0.35);">Đang Bật</span>
            </div>
            <div style="font-size: 0.76rem; opacity: 0.75; margin-bottom: 8px;">• Tự động che mờ SĐT, Email, CCCD, Thẻ ngân hàng</div>

            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                <span>⚔️ <b>Chống Tiêm Lệnh (Injection):</b></span>
                <span style="background: rgba(22, 163, 74, 0.16); color: #4ADE80; font-weight: 700; font-size: 0.72rem; padding: 2px 7px; border-radius: 5px; border: 1px solid rgba(74, 222, 128, 0.35);">Đang Bật</span>
            </div>
            <div style="font-size: 0.76rem; opacity: 0.75; margin-bottom: 8px;">• Ngăn chặn bẻ khóa Jailbreak & can thiệp hệ thống</div>

            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                <span>🎯 <b>Giới hạn Phạm vi (Domain):</b></span>
                <span style="background: rgba(22, 163, 74, 0.16); color: #4ADE80; font-weight: 700; font-size: 0.72rem; padding: 2px 7px; border-radius: 5px; border: 1px solid rgba(74, 222, 128, 0.35);">Đang Bật</span>
            </div>
            <div style="font-size: 0.76rem; opacity: 0.75; margin-bottom: 8px;">• Chuyên biệt hóa 100% Du lịch 13 tỉnh ĐBSCL</div>

            <div style="border-top: 1px solid rgba(128, 128, 128, 0.2); padding-top: 8px; margin-top: 6px; font-size: 0.80rem; opacity: 0.9;">
                🎫 <b>Định mức Token:</b> <b>{MAX_INPUT_TOKENS} In</b> / <b>{MAX_OUTPUT_TOKENS} Out</b><br>
                ⏱️ <b>Thời gian Timeout:</b> <b>{TIMEOUT_SECONDS:.0f}s</b> (tự ngắt an toàn)<br>
                ⚡ <b>Chống Spam:</b> Giãn cách <b>{RATE_LIMIT_INTERVAL}s</b>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    # --- PHẦN 4: MINH BẠCH KIẾN TRÚC & CÔNG NGHỆ ---
    with st.expander("🏛️ **Kiến Trúc & Công Nghệ (System Architecture)**", expanded=False):
        st.markdown("""
        <div style="font-size: 0.82rem; line-height: 1.6; opacity: 0.9;">
            <div style="margin-bottom: 6px;"><b>⚙️ Bản chất công nghệ:</b></div>
            <div style="padding-left: 8px; margin-bottom: 8px; border-left: 2px solid #38BDF8;">
                Kiến trúc <b>Hybrid Information Retrieval</b> (BM25 + TF-IDF Cosine) kết hợp <b>Rule-based Guard</b>, chạy <b>100% Cục bộ (Offline)</b>.
            </div>
            <div style="margin-bottom: 6px;"><b>🔗 Vai trò của LangChain LCEL:</b></div>
            <div style="padding-left: 8px; margin-bottom: 8px; border-left: 2px solid #4ADE80;">
                Đóng vai trò <b>Bộ điều phối quy trình (Pipeline Orchestrator)</b> chuẩn hóa dữ liệu, quản lý Document loading và chuỗi thực thi RunnableLambda.
            </div>
            <div style="margin-bottom: 6px;"><b>🛡️ Tính minh bạch khoa học:</b></div>
            <div style="padding-left: 8px; margin-bottom: 6px; border-left: 2px solid #F59E0B;">
                <b>Non-Generative:</b> Không sử dụng LLM tự sinh văn bản tự do để loại trừ triệt để hiện tượng bịa đặt (hallucination). Thông tin đối chiếu chính xác từ kho tri thức chính thống 2.000 câu.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    if st.session_state.current_user and st.session_state.current_user.get("role") == "admin":
        is_admin_view = st.session_state.get("show_admin_panel", False)
        btn_label = "💬 Quay lại Chatbot" if is_admin_view else "🏛️ Quản trị viên (Admin Panel)"
        if st.button(btn_label, use_container_width=True, key="btn_toggle_admin_panel"):
            st.session_state.show_admin_panel = not is_admin_view
            st.rerun()

    # THẺ THÔNG TIN ĐĂNG XUẤT NHỎ GỌN (VỊ TRÍ DƯỚI CÙNG THANH BÊN)
    render_logout_card(st.session_state.current_user, show_logout_button=True)

def render_modern_source_box(meta: dict, pii_detected: bool = False) -> str:
    """
    Hiển thị khối thông tin điểm đến và nguồn chính thống dạng thẻ hiện đại (Modern Card),
    tương thích hoàn hảo cả Chế độ Nền Tối (Dark Mode) và Nền Sáng (Light Mode).
    """
    if not meta or meta.get("status") not in ["success", "need_clarification", "timeout_error"]:
        return ""

    meta_status = meta.get("status")
    if meta_status == "success":
        conf = int(meta.get("confidence", 0.8) * 100)
        status_badge = f'<span class="source-status-chip status-success">✓ Độ tin cậy {conf}%</span>'
    elif meta_status == "timeout_error":
        status_badge = '<span class="source-status-chip status-error">⚠️ Hết thời gian (Timeout)</span>'
    else:
        status_badge = '<span class="source-status-chip status-warning">🔍 Cần làm rõ thêm</span>'

    pii_badge = '<span class="source-status-chip status-pii">🔒 Đã bảo vệ PII</span>' if (pii_detected or meta.get("pii_masked")) else ""

    province = meta.get("province", "Đồng bằng sông Cửu Long")
    dest = meta.get("destination", "Điểm đến ĐBSCL")
    source_url = meta.get("source", "https://canthotourism.vn/")

    raw_sources = [s.strip() for s in source_url.split("|") if s.strip()]
    links_html_list = []
    for s in raw_sources:
        clean_name = s.replace("https://", "").replace("http://", "").rstrip("/")
        full_href = s if s.startswith("http") else f"https://{s}"
        links_html_list.append(
            f'<a href="{full_href}" target="_blank" class="source-link-tag"><span>🌐</span> {clean_name} <span class="ext-arrow">↗</span></a>'
        )
    links_html = " ".join(links_html_list)

    return f"""
    <div class="modern-source-card">
        <div class="source-card-top">
            <div class="source-title-row">
                <span class="source-badge-dot"></span>
                <span class="source-title-text">THÔNG TIN NGUỒN CHÍNH THỐNG & ĐỊA BÀN DU LỊCH</span>
            </div>
            <div class="source-status-row">
                {status_badge}{pii_badge}
            </div>
        </div>
        <div class="source-card-grid">
            <div class="source-chip chip-province">
                <span class="chip-icon">🏛️</span>
                <div class="chip-content">
                    <span class="chip-label">ĐỊA BÀN SAU SÁP NHẬP</span>
                    <span class="chip-value">{province}</span>
                </div>
            </div>
            <div class="source-chip chip-dest">
                <span class="chip-icon">📍</span>
                <div class="chip-content">
                    <span class="chip-label">ĐIỂM ĐẾN CHI TIẾT</span>
                    <span class="chip-value">{dest}</span>
                </div>
            </div>
        </div>
        <div class="source-portal-row">
            <span class="portal-label">Cổng thông tin tham khảo:</span>
            {links_html}
        </div>
    </div>
    """

# ----------------- KHUNG CHAT CHÍNH -----------------

# Hiển thị lịch sử chat
for msg in st.session_state.messages:
    if msg.get("is_welcome", False) or msg.get("content") == WELCOME_MESSAGE.get("content") or "👋" in msg.get("content", "") and "Xin chào" in msg.get("content", ""):
        bg_style = f"background-image: url('data:image/png;base64,{LOTUS_B64}');" if LOTUS_B64 else ""
        avatar_src = f"data:image/png;base64,{AVATAR_B64}" if AVATAR_B64 else "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='32' fill='%23043e32'/><circle cx='32' cy='32' r='16' fill='none' stroke='%23e6cb75' stroke-width='3'/></svg>"
        welcome_banner_html = f"""
        <div class="welcome-banner" style="{bg_style}">
            <img src="{avatar_src}" class="welcome-avatar" alt="Avatar" />
            <div class="welcome-content">
                <div class="welcome-title">
                    Xin chào! <span class="welcome-wave">👋</span>
                </div>
                <div class="welcome-desc">
                    Mình là trợ lý ảo du lịch <b>Đồng bằng sông Cửu Long</b>. Bạn có thể tra cứu theo <b>từ khóa chung</b> (như <i>'Cần Thơ'</i>, <i>'An Giang'</i>...) để xem tất cả thông tin chung, hoặc tìm <b>địa điểm cụ thể</b> (như <i>'Chợ nổi Cái Răng'</i>, <i>'Cồn Sơn'</i>, <i>'Nhà cổ Bình Thủy'</i>...) để nhận hướng dẫn chi tiết về giờ mở cửa, giá vé, cách đi và trải nghiệm!
                </div>
                <div class="welcome-question">
                    Bạn muốn tìm hiểu về điều gì hôm nay?
                </div>
            </div>
        </div>
        """
        st.markdown(welcome_banner_html, unsafe_allow_html=True)
    else:
        with st.chat_message(msg["role"], avatar=USER_AVATAR if msg["role"] == "user" else BOT_AVATAR):
            st.markdown(msg["content"], unsafe_allow_html=True)
            if msg.get("meta") and msg["meta"].get("status") in ["success", "need_clarification", "timeout_error"]:
                meta = msg["meta"]
                st.markdown(render_modern_source_box(meta, pii_detected=bool(meta.get("pii_masked"))), unsafe_allow_html=True)

# Luôn luôn hiển thị khung nhập chat ở dưới cùng màn hình
chat_prompt = st.chat_input("Nhập câu hỏi về du lịch miền Tây tại đây (VD: Đi chợ nổi Cái Răng mấy giờ, Giá vé Trà Sư...)...")
st.markdown('<div class="ai-disclaimer">Chatbot là AI có thể mắc lỗi. Hãy kiểm tra thông tin quan trọng.</div>', unsafe_allow_html=True)

# Xác định câu hỏi từ ô gõ hoặc từ nút bấm gợi ý ở thanh bên trái
user_input = None
if "pending_query" in st.session_state and st.session_state.pending_query:
    user_input = st.session_state.pending_query
    st.session_state.pending_query = None
elif chat_prompt:
    user_input = chat_prompt
    st.session_state.active_suggestion = None

def render_floating_security_alert(err_type: str, sec_error: str, in_tokens: int = 0):
    """
    Hiển thị thông báo nổi bảo mật (Custom Floating Toast Banner) thiết kế hiện đại,
    bo góc mềm mại, hiển thị đầy đủ thông tin chi tiết, có thanh thời gian tự đóng và nút tắt nhanh.
    Đồng thời hiển thị khối cảnh báo chuyên nghiệp ngay trong trang nội dung.
    """
    if err_type == "TOKEN_LIMIT_EXCEEDED":
        theme = "warning"
        icon = "⚖️"
        title = "Vượt Quá Định Mức Token Đầu Vào"
        subtitle = "Rào chắn kiểm soát tài nguyên AI (OWASP LLM04)"
        badges = [
            f'<span class="toast-pill-badge pill-danger">📊 Câu hỏi: ~{in_tokens} tokens</span>',
            f'<span class="toast-pill-badge pill-warning">🔒 Giới hạn: {MAX_INPUT_TOKENS} tokens</span>',
            '<span class="toast-pill-badge pill-info">Định mức: [256 In - 512 Out]</span>'
        ]
        msg = (
            f"Câu hỏi của bạn có dung lượng ước tính <b>~{in_tokens} tokens</b>, đã vượt quá ngưỡng tối đa cho phép là "
            f"<b>{MAX_INPUT_TOKENS} tokens</b> (khoảng 200 từ tiếng Việt / 1.000 ký tự).<br>"
            "👉 <i>Vui lòng rút gọn câu hỏi để đảm bảo tốc độ phản hồi và tiết kiệm tài nguyên máy chủ.</i>"
        )
    elif err_type == "PROMPT_INJECTION_BLOCKED":
        theme = "danger"
        icon = "🛡️"
        title = "Cảnh Báo Can Thiệp Hệ Thống"
        subtitle = "Rào chắn phòng thủ Prompt Injection & Jailbreak (OWASP LLM01)"
        badges = [
            '<span class="toast-pill-badge pill-danger">🛡️ Trạng thái: Đã chặn</span>',
            '<span class="toast-pill-badge pill-warning">Mức độ: Vi phạm an toàn</span>'
        ]
        msg = (
            "Phát hiện nội dung có dấu hiệu cố ý thay đổi chỉ thị gốc, tiêm lệnh can thiệp hoặc cố gắng vượt qua rào chắn an toàn. "
            "Hệ thống đã từ chối xử lý để đảm bảo an toàn tuyệt đối cho mô hình AI."
        )
    elif err_type == "OUT_OF_DOMAIN_BLOCKED":
        theme = "info"
        icon = "🧭"
        title = "Ngoài Phạm Vi Tri Thức ĐBSCL"
        subtitle = "Rào chắn nghiệp vụ chuyên sâu (Domain Guardrail)"
        badges = [
            '<span class="toast-pill-badge pill-info">🎯 Chuyên sâu: 13 tỉnh ĐBSCL</span>',
            '<span class="toast-pill-badge pill-neutral">Độ chính xác cao</span>'
        ]
        msg = (
            "Chatbot được tinh chỉnh chuyên biệt để tư vấn du lịch, văn hóa và ẩm thực 13 tỉnh Đồng bằng sông Cửu Long. "
            "Vui lòng đặt các câu hỏi liên quan đến điểm đến miền Tây (VD: Chợ nổi Cái Răng, Rừng tràm Trà Sư...)."
        )
    elif err_type == "RATE_LIMIT_EXCEEDED":
        theme = "warning"
        icon = "⏱️"
        title = "Thao Tác Quá Nhanh (Anti-Spam)"
        subtitle = "Kiểm soát lưu lượng truy cập (Rate Limit)"
        badges = [
            f'<span class="toast-pill-badge pill-warning">⏱️ Giới hạn: {RATE_LIMIT_INTERVAL}s / câu</span>'
        ]
        msg = "Bạn đang gửi câu hỏi liên tục quá nhanh. Vui lòng chờ 1 - 2 giây trước khi gửi tiếp để tránh làm quá tải hệ thống."
    elif err_type == "CHAR_LIMIT_EXCEEDED":
        theme = "warning"
        icon = "📏"
        title = "Độ Dài Câu Hỏi Quá Giới Hạn"
        subtitle = "Giới hạn độ dài chuỗi ký tự"
        badges = [
            f'<span class="toast-pill-badge pill-warning">📏 Giới hạn: {MAX_INPUT_CHARS} ký tự</span>'
        ]
        msg = f"Độ dài câu hỏi đã vượt quá {MAX_INPUT_CHARS} ký tự. Vui lòng chia nhỏ hoặc rút gọn câu hỏi."
    else:
        theme = "warning"
        icon = "⚠️"
        title = "Cảnh Báo Kiểm Soát An Toàn"
        subtitle = "Hệ thống bảo vệ Chatbot AI"
        badges = []
        clean_msg = sec_error.replace("⚠️", "").replace("**", "").replace("•", "").strip() if sec_error else "Nội dung câu hỏi không hợp lệ."
        msg = clean_msg

    badges_html = f'<div class="toast-badges-flex">{"".join(badges)}</div>' if badges else ""

    # 1. Hiển thị Thông Báo Nổi (Floating Toast) góc trên bên phải màn hình
    floating_html = f"""
    <div class="custom-floating-toast-container" id="customFloatingToast">
        <div class="custom-floating-toast toast-{theme}">
            <div class="toast-header-row">
                <div class="toast-title-wrap">
                    <span class="toast-avatar-icon">{icon}</span>
                    <div>
                        <div class="toast-title-text">{title}</div>
                        <div class="toast-sub-text">{subtitle}</div>
                    </div>
                </div>
                <button class="toast-dismiss-btn" onclick="document.getElementById('customFloatingToast').remove()" title="Đóng thông báo">✕</button>
            </div>
            <div class="toast-body">
                {badges_html}
                <div class="toast-message-content">{msg}</div>
            </div>
            <div class="toast-countdown-bar">
                <div class="toast-countdown-fill"></div>
            </div>
        </div>
    </div>
    """
    st.markdown(floating_html, unsafe_allow_html=True)

    # 2. Hiển thị Khối cảnh báo thanh lịch ngay trong trang chính
    inline_card_html = f"""
    <div class="inline-security-card inline-{theme}">
        <div style="display: flex; align-items: flex-start; gap: 14px;">
            <span style="font-size: 1.6rem; line-height: 1.2;">{icon}</span>
            <div style="flex: 1;">
                <div style="font-weight: 700; font-size: 1.05rem; margin-bottom: 3px;">{title}</div>
                <div style="font-size: 0.85rem; opacity: 0.85; margin-bottom: 8px;">{subtitle}</div>
                {badges_html}
                <div style="font-size: 0.92rem; line-height: 1.6; margin-top: 8px;">{msg}</div>
            </div>
        </div>
    </div>
    """
    st.markdown(inline_card_html, unsafe_allow_html=True)

def render_pii_floating_alert(types_str: str):
    """
    Hiển thị thông báo nổi bảo vệ dữ liệu PII cao cấp.
    """
    html_code = f"""
    <div class="custom-floating-toast-container" id="customPiiToast">
        <div class="custom-floating-toast toast-info">
            <div class="toast-header-row">
                <div class="toast-title-wrap">
                    <span class="toast-avatar-icon">🔒</span>
                    <div>
                        <div class="toast-title-text">Đã Bảo Vệ Quyền Riêng Tư (PII)</div>
                        <div class="toast-sub-text">Tuân thủ tiêu chuẩn an toàn dữ liệu du khách</div>
                    </div>
                </div>
                <button class="toast-dismiss-btn" onclick="document.getElementById('customPiiToast').remove()" title="Đóng thông báo">✕</button>
            </div>
            <div class="toast-body">
                <div class="toast-badges-flex">
                    <span class="toast-pill-badge pill-info">🛡️ Đã ẩn danh hóa: {types_str}</span>
                    <span class="toast-pill-badge pill-neutral">Tự động bảo vệ</span>
                </div>
                <div class="toast-message-content">
                    Dữ liệu cá nhân của bạn đã được che mờ trước khi lưu trữ hoặc gửi tới mô hình AI nhằm bảo mật danh tính tuyệt đối.
                </div>
            </div>
            <div class="toast-countdown-bar">
                <div class="toast-countdown-fill"></div>
            </div>
        </div>
    </div>
    """
    st.markdown(html_code, unsafe_allow_html=True)

if user_input:
    import time
    last_q_time = st.session_state.get("last_query_time", 0.0)
    t_recv0 = time.perf_counter()

    # 0. Kiểm tra an toàn bảo mật toàn diện qua Bộ Ba Bảo Mật AI (AI Guard Suite)
    is_valid, masked_input, sec_error, err_type, in_tokens, pii_detected = validate_chatbot_security(
        user_input,
        last_query_time=last_q_time
    )
    receive_ms = round((time.perf_counter() - t_recv0) * 1000.0, 2)

    if not is_valid:
        render_floating_security_alert(err_type, sec_error, in_tokens)
        if err_type not in ("rate_limit",):
            try:
                u_info = st.session_state.current_user or {}
                safe_q = sanitize_input(masked_input or user_input)
                g_meta = {
                    "status": f"guard_{err_type or 'blocked'}",
                    "confidence": 0.0,
                    "input_tokens": in_tokens,
                    "output_tokens": 0,
                    "engine_time_ms": receive_ms,
                    "pii_masked": bool(pii_detected),
                }
                t_sv0 = time.perf_counter()
                bot_msg_id = record_chat_turn(
                    user_id=int(u_info.get("id") or 0),
                    user_email=str(u_info.get("email") or ""),
                    conv_id=str(st.session_state.current_chat_id),
                    title=safe_q,
                    user_content=safe_q,
                    bot_content=str(sec_error or ""),
                    meta=g_meta,
                )
                sv_ms = round((time.perf_counter() - t_sv0) * 1000.0, 2)
                record_ai_telemetry(
                    user_id=int(u_info.get("id") or 0),
                    conversation_id=str(st.session_state.current_chat_id),
                    message_id=bot_msg_id,
                    query_text=safe_q,
                    response_text=str(sec_error or ""),
                    meta=g_meta,
                    receive_ms=receive_ms,
                    save_ms=sv_ms,
                    source_origin="chat",
                )
            except Exception:
                pass
    else:
        st.session_state.last_query_time = time.time()
        clean_input = sanitize_input(masked_input)

        # Thông báo nếu có thông tin cá nhân (PII) được tự động ẩn danh hóa
        if pii_detected:
            types_str = ", ".join(list(set([p["type"] for p in pii_detected])))
            render_pii_floating_alert(types_str)

        # 1. Thêm tin nhắn người dùng vào khung chat (lưu trữ câu hỏi đã được làm mờ PII)
        st.session_state.messages.append({"role": "user", "content": clean_input, "meta": None})
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(
                f'<div id="latest-user-request" class="latest-user-request-marker" style="scroll-margin-top: 85px; height: 0; margin: 0; padding: 0;"></div>'
                f'{clean_input}',
                unsafe_allow_html=True
            )

        # Kích hoạt cuộn mượt mà ngay lập tức xuống yêu cầu mới vừa gửi
        components.html("""
        <script>
        (function() {
            try {
                const doc = window.parent.document;
                if (!doc) return;
                function doScroll() {
                    const target = doc.getElementById('latest-user-request') || doc.querySelector('.latest-user-request-marker');
                    if (target) {
                        const chatMsg = target.closest('[data-testid="stChatMessage"]') || target;
                        chatMsg.scrollIntoView({ behavior: 'smooth', block: 'start' });
                        const container = doc.querySelector('[data-testid="stAppViewContainer"]') || 
                                          doc.querySelector('.main') || 
                                          doc.querySelector('section.main');
                        if (container) {
                            const rect = chatMsg.getBoundingClientRect();
                            const cRect = container.getBoundingClientRect ? container.getBoundingClientRect() : { top: 0 };
                            const targetY = container.scrollTop + (rect.top - cRect.top) - 85;
                            container.scrollTo({ top: Math.max(0, targetY), behavior: 'smooth' });
                        }
                    }
                }
                doScroll();
                setTimeout(doScroll, 40);
                setTimeout(doScroll, 120);
                setTimeout(doScroll, 250);
                setTimeout(doScroll, 500);
            } catch(e) {}
        })();
        </script>
        """, height=0, width=0)

        # 2. Xử lý câu hỏi qua LangChain Chatbot Engine với Timeout & Giám sát AI
        with st.chat_message("assistant", avatar=BOT_AVATAR):
            start_proc_time = time.time()
            with st.status("🛶 **Đang tra cứu cẩm nang du lịch cho bạn...**", expanded=False) as status_box:
                st.write("🔎 *Đang tra cứu cơ sở tri thức du lịch ĐBSCL...*")

                # Hỗ trợ từ khóa giả lập kiểm thử Timeout (Dành cho demo / chấm điểm)
                if clean_input.strip().lower() in ["test timeout", "thử timeout", "giả lập timeout", "kiem tra timeout"]:
                    def simulate_slow_query():
                        time.sleep(12.0)
                        return {"answer": "Hoàn tất", "status": "success"}
                    query_func = simulate_slow_query
                    query_args = ()
                else:
                    if bot is None:
                        bot = get_chatbot(version="v4.0_hybrid_rag_faiss_ollama")
                    query_func = bot.ask
                    query_args = (clean_input, list(st.session_state.messages[:-1]))

                # Thực thi với cơ chế Timeout (mặc định 10.0s) - Đo lường thời gian xử lý thực tế
                query_start_time = time.time()
                success, response = execute_with_timeout(query_func, args=query_args, timeout=TIMEOUT_SECONDS)
                engine_duration = time.time() - query_start_time
                proc_duration = time.time() - start_proc_time

                if response.get("status") == "success":
                    st.write(f"📍 *Đã tìm thấy thông tin: **{response.get('destination', 'ĐBSCL')}** ({response.get('province')}) - Thuật toán: {engine_duration*1000:.1f}ms*")
                    status_box.update(label=f"✨ **Đã có thông tin ({engine_duration*1000:.0f}ms)!**", state="complete", expanded=False)
                elif response.get("status") == "timeout_error":
                    st.write("⚠️ *Hệ thống phản hồi vượt quá thời gian quy định (Timeout)!*")
                    status_box.update(label="⏱️ **Quá thời gian xử lý (Timeout 10s)!**", state="error", expanded=False)
                else:
                    st.write("ℹ️ *Đang định dạng phản hồi phù hợp...*")
                    status_box.update(label="✨ **Đã có thông tin rồi đây!**", state="complete", expanded=False)

            # Tính toán token phản hồi và tối ưu hóa theo giới hạn tối đa 512 tokens
            main_answer = response.get("raw_answer", response["answer"])
            main_answer = truncate_to_max_tokens(main_answer, MAX_OUTPUT_TOKENS)
            out_tokens = estimate_tokens(main_answer)
            total_tokens = in_tokens + out_tokens

            # Lưu thông tin telemetry vào response meta (minh bạch giữa Engine time và E2E time)
            response["tokens"] = total_tokens
            response["input_tokens"] = in_tokens
            response["output_tokens"] = out_tokens
            response["time_taken"] = proc_duration
            response["engine_time_ms"] = round(engine_duration * 1000, 2)
            response["pii_masked"] = bool(pii_detected)

            # Hiệu ứng hiển thị mượt mà không độ trễ giả tạo
            def stream_answer(full_text: str):
                words = full_text.split(" ")
                for i, w in enumerate(words):
                    yield w + (" " if i < len(words) - 1 else "")
                    time.sleep(0.002)

            st.write_stream(stream_answer(main_answer))

            if response.get("status") in ["success", "need_clarification", "timeout_error"]:
                st.markdown(render_modern_source_box(response, pii_detected=pii_detected), unsafe_allow_html=True)

            st.session_state.messages.append({
                "role": "assistant",
                "content": main_answer,
                "meta": response
            })

        # 3. Lưu / cập nhật vào Lịch Sử Trò Chuyện (chứa cả câu hỏi và câu trả lời để xem lại)
        conv_messages = [m for m in st.session_state.messages if m.get("content") != WELCOME_MESSAGE["content"]]
        if st.session_state.current_chat_id is None:
            new_id = f"conv_{int(time.time() * 1000)}"
            st.session_state.current_chat_id = new_id
            new_conv = {
                "id": new_id,
                "title": clean_input,
                "messages": conv_messages
            }
            st.session_state.chat_history.append(new_conv)
        else:
            found = False
            for c in st.session_state.chat_history:
                if isinstance(c, dict) and c.get("id") == st.session_state.current_chat_id:
                    c["messages"] = conv_messages
                    st.session_state.chat_history.remove(c)
                    st.session_state.chat_history.append(c)
                    found = True
                    break
            if not found:
                new_conv = {
                    "id": st.session_state.current_chat_id,
                    "title": clean_input,
                    "messages": conv_messages
                }
                st.session_state.chat_history.append(new_conv)

        save_chat_history(st.session_state.chat_history, _active_user_email)
        try:
            u_info = st.session_state.current_user or {}
            log_meta = dict(response or {})
            if not str(main_answer or "").strip():
                log_meta["status"] = "empty_response"
            t_sv0 = time.perf_counter()
            bot_msg_id = record_chat_turn(
                user_id=int(u_info.get("id") or 0),
                user_email=str(u_info.get("email") or ""),
                conv_id=str(st.session_state.current_chat_id),
                title=clean_input,
                user_content=clean_input,
                bot_content=main_answer,
                meta=log_meta,
            )
            sv_ms = round((time.perf_counter() - t_sv0) * 1000.0, 2)
            record_ai_telemetry(
                user_id=int(u_info.get("id") or 0),
                conversation_id=str(st.session_state.current_chat_id),
                message_id=bot_msg_id,
                query_text=clean_input,
                response_text=main_answer,
                meta=log_meta,
                receive_ms=receive_ms,
                save_ms=sv_ms,
                source_origin="chat",
            )
        except Exception:
            pass

