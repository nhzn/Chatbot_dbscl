# -*- coding: utf-8 -*-
"""
Admin Panel – Glassy Dashboard V30 (Mekong AI Edition, 100% Offline).
- Phong cách Frosted Charcoal-Emerald Glassmorphism lấy cảm hứng từ Glassy Dashboard V30
- Đồng bộ nhận diện Mekong AI (Deep Emerald #043e32, Champagne Gold #e6cb75, Luminous Mint #34d399)
- Rail icon tối giản bên trái (có tooltip hover & nút mở rộng), header pill tabs, Bento Grid đa tầng
- 100% dữ liệu thật từ SQLite (users.db), kho tri thức ĐBSCL, evaluate & login_logs; 0 CDN / 0 API ngoài.
"""

import html
import json
import math
import os
from datetime import datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from user_manager import UserManager
from analytics_service import (
    require_admin_backend,
    log_admin_action,
    get_dashboard_overview,
    get_conversations_paginated,
    get_conversation_messages,
    get_conversation_module_stats,
    get_conversations_advanced,
    get_attention_conversations,
    get_conversation_detail_safe,
    safe_delete_conversation,
    get_unanswered_or_flagged_messages,
    UNANSWERED_CAUSES,
    UNANSWERED_STATUS_LABELS,
    get_unanswered_advanced,
    get_unanswered_module_stats,
    get_unanswered_history,
    safe_update_unanswered_workflow,
    safe_bulk_update_unanswered,
    search_existing_kb_for_draft,
    save_kb_draft,
    commit_kb_draft_to_json,
    retest_question_with_chatbot,
    get_knowledge_base_stats,
    get_knowledge_destinations,
    get_system_health_real,
    get_eval_metrics_parsed,
    get_users_cached,
    get_users_enriched,
    get_user_conversations_by_id,
    safe_toggle_user_status,
    safe_update_user_role,
    safe_update_user_profile,
    safe_reset_user_password,
    safe_create_user,
    safe_bulk_toggle_status,
    update_unanswered_resolution,
    get_security_and_audit_logs,
)
from kb_service import (
    KB_CATEGORIES,
    get_kb_overview_and_quality,
    get_kb_documents_paginated,
    mark_kb_record_reviewed,
    safe_add_kb_document,
    safe_edit_kb_document,
    safe_delete_kb_document,
    list_kb_backups,
    safe_restore_kb_backup,
    sync_and_rebuild_chatbot_index,
    get_kb_retrieval_monitoring,
)
from ai_monitor_service import (
    AI_ERROR_TYPES,
    ADMIN_TEST_SCENARIOS,
    resolve_date_range,
    get_ai_monitor_bundle,
    get_ai_error_logs_paginated,
    resolve_ai_error_backend,
    export_ai_errors_csv,
    run_admin_ai_test,
    get_ai_test_history,
    get_cached_chatbot_for_admin,
)
from security_service import (
    record_logout_event,
    get_security_overview_bundle,
    get_audit_logs_paginated,
    export_audit_logs_csv,
    get_login_logs_paginated,
    get_rbac_matrix_and_history,
    get_security_alerts_paginated,
    update_security_alert_backend,
    create_system_backup_backend,
    list_system_backups,
    verify_system_backup_integrity,
    safe_restore_system_backup_backend,
)


def _lucide_paths() -> dict:
    return {
        "sparkles": '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
        "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
        "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
        "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
        "dashboard": '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
        "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
        "message": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
        "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
        "book": '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
        "cpu": '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
        "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
        "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
        "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
        "compass": '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
        "panel-left": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/>',
        "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
        "lock": '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
        "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
        "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    }


def _lucide(name: str, size: int = 16, color: str = "currentColor") -> str:
    paths = _lucide_paths()
    inner = paths.get(name, paths["sparkles"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" '
        f'style="vertical-align:middle;flex-shrink:0;">{inner}</svg>'
    )


def _lucide_btn_icon_css() -> str:
    """Tạo CSS mask-image nội sinh (100% Offline) gắn icon Lucide đồng bộ cho nút Streamlit theo key."""
    from urllib.parse import quote
    paths = _lucide_paths()
    key_map = {
        "v30_toggle": "panel-left",
        "v30_nav_overview": "dashboard",
        "v30_nav_users": "users",
        "v30_nav_conversations": "message",
        "v30_nav_unanswered": "alert",
        "v30_nav_knowledge": "book",
        "v30_nav_rag": "cpu",
        "v30_nav_logs": "shield",
        "v30_back": "message",
        "v30_logout": "logout",
        "v30_refresh": "refresh",
        "u_refresh_btn": "refresh",
        "v30_lock": "lock",
        "v30_role": "shield",
        "u_bulk_lock": "lock",
        "u_bulk_unlock": "check",
        "v30_go_kb": "book",
        "v30_go_rag": "cpu",
        "v30_go_users": "users",
        "v30_go_conv": "message",
        "v30_go_unans": "alert",
        "v30_mark_res": "check",
        "v30_mark_prop": "book",
        "u_new_jump_btn": "arrow-right",
        "c_refresh_btn": "refresh",
        "c_go_user_btn": "users",
        "c_back_list_btn": "arrow-right",
        "c_del_btn": "alert",
        "uq_refresh_btn": "refresh",
        "uq_open_conv": "message",
        "uq_open_kb": "book",
        "uq_retest_btn": "cpu",
        "uq_commit_btn": "check",
        "kb_refresh_btn": "refresh",
        "kb_sync_top_btn": "cpu",
        "kb_sync_now_btn": "cpu",
        "kb_del_btn": "alert",
        "kb_jump_uq_btn": "alert",
    }
    rules = []
    for k, icon_name in key_map.items():
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{paths[icon_name]}</svg>'
        uri = "data:image/svg+xml," + quote(svg)
        rules.append(
            f'.st-key-{k} button::before {{'
            f'content:"";display:inline-block;width:15px;height:15px;margin-right:6px;flex-shrink:0;'
            f'background-color:currentColor;-webkit-mask-image:url("{uri}");mask-image:url("{uri}");'
            f'-webkit-mask-size:contain;mask-size:contain;-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;'
            f'-webkit-mask-position:center;mask-position:center;transition:transform 0.16s ease;}}'
            f'.st-key-{k} button:hover::before {{transform:scale(1.08);}}'
        )
    return "\n".join(rules)


def _inject_v30_glass_system():
    st.markdown(
        """
        <style>
        :root {
            --em-deep: #043e32;
            --em-mid: #075341;
            --em-glow: #34d399;
            --gold: #e6cb75;
            --gold-soft: rgba(230, 203, 117, 0.24);
            --glass-shell: rgba(8, 22, 19, 0.62);
            --glass-card: rgba(15, 36, 31, 0.56);
            --glass-card-hover: rgba(20, 48, 41, 0.72);
            --glass-border: rgba(255, 255, 255, 0.14);
            --glass-border-hi: rgba(230, 203, 117, 0.34);
            --text-main: #F3F8F5;
            --text-muted: rgba(220, 235, 228, 0.66);
        }

        @keyframes v30FadeUp {
            from { opacity: 0; transform: translateY(10px) scale(0.99); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes v30PulseDot {
            0%, 100% { transform: scale(1); opacity: 0.9; }
            50% { transform: scale(1.28); opacity: 1; }
        }
        @keyframes v30DrawArc {
            from { stroke-dashoffset: 340; }
        }

        [data-testid="stSidebar"], [data-testid="collapsedControl"],
        header[data-testid="stHeader"], #MainMenu, footer { display: none !important; }

        /* 1. ATMOSPHERIC FROSTED BACKDROP (100% OFFLINE) */
        html, body, .stApp, [data-testid="stAppViewContainer"] {
            background-color: #061411 !important;
            background-image:
                radial-gradient(ellipse 65% 55% at 15% 18%, rgba(16, 185, 129, 0.22), transparent 65%),
                radial-gradient(ellipse 55% 50% at 85% 14%, rgba(230, 203, 117, 0.16), transparent 62%),
                radial-gradient(ellipse 60% 60% at 50% 95%, rgba(7, 83, 65, 0.48), transparent 70%),
                linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px) !important;
            background-size: 100% 100%, 100% 100%, 100% 100%, 34px 34px, 34px 34px !important;
            color: var(--text-main) !important;
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif !important;
        }
        .block-container {
            max-width: 1460px !important;
            padding: 1.05rem 1.4rem 1.6rem 1.4rem !important;
        }

        /* GLOBAL DARK GLASS TYPOGRAPHY FOR STREAMLIT WIDGETS */
        .stMarkdown p, .stMarkdown li, .stCaption, label, [data-testid="stWidgetLabel"] * {
            color: var(--text-main) !important;
        }
        [data-testid="stSelectbox"] > div > div,
        [data-testid="stSelectbox"] > div > div *,
        [data-testid="stTextInput"] > div > div > input,
        [data-testid="stNumberInput"] input,
        [data-testid="stNumberInput"] > div > div,
        [data-testid="stMultiSelect"] > div > div,
        [data-testid="stTextArea"] textarea {
            background: rgba(12, 30, 26, 0.78) !important;
            color: #F3F8F5 !important;
            border-color: rgba(255, 255, 255, 0.16) !important;
            border-radius: 12px !important;
            transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
        }
        [data-testid="stTextInput"] > div > div > input:focus,
        [data-testid="stNumberInput"] input:focus,
        [data-testid="stTextArea"] textarea:focus {
            border-color: rgba(230, 203, 117, 0.55) !important;
            box-shadow: 0 0 0 2px rgba(230, 203, 117, 0.20) !important;
        }
        [data-testid="stNumberInput"] button {
            background: rgba(255, 255, 255, 0.08) !important;
            color: #F3F8F5 !important;
            border-color: rgba(255, 255, 255, 0.14) !important;
        }
        [data-testid="stSelectbox"] > div > div {
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            backdrop-filter: blur(16px);
        }
        [data-baseweb="popover"] ul, [data-baseweb="menu"] {
            background: #0a221c !important;
            border: 1px solid rgba(230, 203, 117, 0.24) !important;
            border-radius: 12px !important;
        }
        [data-baseweb="popover"] li, [data-baseweb="menu"] li {
            color: #F3F8F5 !important;
        }
        [data-baseweb="popover"] li:hover {
            background: rgba(230, 203, 117, 0.14) !important;
        }
        [data-testid="stDataFrame"], [data-testid="stExpander"] {
            background: rgba(14, 34, 29, 0.62) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-radius: 16px !important;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] details[open] > summary,
        [data-testid="stExpander"] summary:hover {
            background: rgba(12, 32, 27, 0.78) !important;
            color: #F3F8F5 !important;
            border-radius: 14px !important;
            transition: background 0.16s ease !important;
        }
        [data-testid="stExpander"] summary * {
            color: #F3F8F5 !important;
        }

        /* 2. LEFT FROSTED ICON RAIL (V30-STYLE) */
        div[data-testid="stColumn"]:has(.v30-rail-anchor) {
            background: linear-gradient(180deg, rgba(10, 34, 28, 0.84) 0%, rgba(6, 22, 18, 0.90) 100%) !important;
            backdrop-filter: blur(26px) saturate(160%) !important;
            -webkit-backdrop-filter: blur(26px) saturate(160%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-top-color: rgba(230, 203, 117, 0.28) !important;
            border-radius: 26px !important;
            padding: 14px 8px !important;
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
        }
        .v30-rail-logo {
            display: flex; align-items: center; justify-content: center; gap: 8px;
            padding: 4px 2px 12px 2px; margin-bottom: 10px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.10);
            color: #e6cb75; font-weight: 700; font-size: 0.86rem;
        }
        .v30-logo-orb {
            width: 34px; height: 34px; border-radius: 12px;
            display: flex; align-items: center; justify-content: center;
            background: linear-gradient(135deg, rgba(230, 203, 117, 0.25), rgba(52, 211, 153, 0.18));
            border: 1px solid rgba(230, 203, 117, 0.42);
            box-shadow: 0 0 18px rgba(230, 203, 117, 0.22);
        }

        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[data-testid="stBaseButton-secondary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[kind="secondary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) .stButton > button {
            min-height: 40px !important;
            border-radius: 13px !important;
            margin: 0 auto 5px auto !important;
            background: transparent !important;
            background-color: transparent !important;
            border: 1px solid transparent !important;
            color: rgba(229, 240, 234, 0.82) !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: all 0.2s cubic-bezier(.22,.61,.36,1) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[data-testid="stBaseButton-secondary"] *,
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[kind="secondary"] * {
            color: rgba(229, 240, 234, 0.82) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[data-testid="stBaseButton-secondary"]:hover {
            background: rgba(255, 255, 255, 0.10) !important;
            border-color: rgba(255, 255, 255, 0.16) !important;
            color: #FFFFFF !important;
            transform: translateY(-1px);
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[data-testid="stBaseButton-primary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[kind="primary"] {
            background: linear-gradient(135deg, rgba(230, 203, 117, 0.28), rgba(52, 211, 153, 0.18)) !important;
            border: 1px solid rgba(230, 203, 117, 0.45) !important;
            box-shadow: 0 6px 20px rgba(230, 203, 117, 0.18), inset 0 1px 0 rgba(255,255,255,0.28) !important;
            color: #e6cb75 !important;
            font-weight: 700 !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[data-testid="stBaseButton-primary"] *,
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) button[kind="primary"] * {
            color: #e6cb75 !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) .stButton:last-child button[data-testid="stBaseButton-secondary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) .stButton:last-child button[data-testid="stBaseButton-secondary"] * {
            color: #FCA5A5 !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:has(.v30-rail-anchor) .stButton:last-child button[data-testid="stBaseButton-secondary"]:hover {
            background: rgba(220, 38, 38, 0.22) !important;
            border-color: rgba(252, 165, 165, 0.35) !important;
        }

        /* 3. MAIN GLASS SHELL & CARDS */
        .v30-topbar {
            display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px;
            background: rgba(12, 30, 26, 0.56);
            backdrop-filter: blur(24px) saturate(150%);
            -webkit-backdrop-filter: blur(24px) saturate(150%);
            border: 1px solid var(--glass-border);
            border-top-color: rgba(255, 255, 255, 0.22);
            border-radius: 20px;
            padding: 10px 18px;
            margin-bottom: 14px;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.16);
        }
        .v30-title { font-size: 1.32rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.2px; margin: 0; }
        .v30-sub { font-size: 0.76rem; color: var(--text-muted); margin-top: 2px; }
        .v30-pill-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
        .v30-pill-tab {
            padding: 6px 14px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
            color: var(--text-muted); background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.08);
        }
        .v30-pill-tab.active {
            color: #042921; background: linear-gradient(135deg, #e6cb75, #f5e2a4);
            border-color: rgba(255,255,255,0.45);
            box-shadow: 0 4px 14px rgba(230, 203, 117, 0.30);
        }
        .v30-action-chip {
            display: inline-flex; align-items: center; gap: 6px;
            padding: 6px 12px; border-radius: 999px;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.16);
            color: #F3F8F5; font-size: 0.76rem; font-weight: 600;
        }
        .v30-avatar-ring {
            width: 34px; height: 34px; border-radius: 50%;
            background: linear-gradient(135deg, #075341, #043e32);
            border: 2px solid #e6cb75;
            box-shadow: 0 0 14px rgba(230, 203, 117, 0.35);
            display: flex; align-items: center; justify-content: center;
            color: #e6cb75; font-weight: 800; font-size: 0.82rem;
        }

        .v30-card {
            background: var(--glass-card);
            backdrop-filter: blur(26px) saturate(160%);
            -webkit-backdrop-filter: blur(26px) saturate(160%);
            border: 1px solid var(--glass-border);
            border-top-color: rgba(255, 255, 255, 0.24);
            border-left-color: rgba(255, 255, 255, 0.20);
            border-radius: 22px;
            padding: 16px 18px;
            margin-bottom: 12px;
            box-shadow: 0 16px 40px rgba(0, 0, 0, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.16);
            animation: v30FadeUp 0.26s ease-out both;
            transition: transform 0.22s ease, border-color 0.22s ease, background 0.22s ease;
        }
        .v30-card:hover {
            transform: translateY(-4px);
            background: var(--glass-card-hover);
            border-color: var(--glass-border-hi);
        }
        .v30-card-hd {
            display: flex; align-items: center; justify-content: space-between;
            margin-bottom: 10px;
        }
        .v30-card-title {
            display: flex; align-items: center; gap: 7px;
            font-size: 0.84rem; font-weight: 700; color: #FFFFFF;
        }
        .v30-badge {
            font-size: 0.70rem; font-weight: 700; padding: 3px 9px; border-radius: 999px;
            background: rgba(52, 211, 153, 0.16); color: #6ee7b7;
            border: 1px solid rgba(52, 211, 153, 0.30);
        }
        .v30-badge-gold {
            background: rgba(230, 203, 117, 0.18); color: #e6cb75;
            border: 1px solid rgba(230, 203, 117, 0.34);
        }
        .v30-badge-red {
            background: rgba(248, 113, 113, 0.18); color: #fca5a5;
            border: 1px solid rgba(248, 113, 113, 0.34);
        }
        .v30-kpi-big { font-size: 1.78rem; font-weight: 800; color: #FFFFFF; line-height: 1.15; letter-spacing: -0.4px; }
        .v30-kpi-sub { font-size: 0.74rem; color: var(--text-muted); margin-top: 3px; }
        .v30-pulse {
            width: 8px; height: 8px; border-radius: 50%; display: inline-block;
            background: #34d399; box-shadow: 0 0 10px #34d399;
            animation: v30PulseDot 2.2s infinite ease-in-out;
        }

        /* 2x2 MINI KPI CLUSTER (V30 TOP-RIGHT) */
        .v30-mini-grid {
            display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px;
        }
        .v30-mini {
            background: rgba(16, 40, 34, 0.60);
            backdrop-filter: blur(22px);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-top-color: rgba(255, 255, 255, 0.22);
            border-radius: 18px;
            padding: 13px 14px;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.14);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        .v30-mini:hover { transform: translateY(-3px); border-color: rgba(230, 203, 117, 0.38); }
        .v30-mini-lbl { font-size: 0.72rem; font-weight: 600; color: var(--text-muted); }
        .v30-mini-val { font-size: 1.42rem; font-weight: 800; color: #FFFFFF; margin: 2px 0; }
        .v30-mini-foot { display: flex; align-items: center; justify-content: space-between; font-size: 0.69rem; color: #6ee7b7; }

        /* TEAM AVATAR STACK */
        .v30-avatar-stack { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 6px; }
        .v30-member-dot {
            width: 34px; height: 34px; border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            font-size: 0.76rem; font-weight: 700; color: #FFFFFF;
            border: 1.5px solid rgba(230, 203, 117, 0.55);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.28);
        }

        /* TOPIC & RECENT LIST */
        .v30-row-item {
            display: flex; align-items: flex-start; gap: 10px;
            padding: 9px 10px; border-radius: 12px;
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.07);
            margin-bottom: 7px;
        }
        .v30-row-item:last-child { margin-bottom: 0; }
        .v30-bar-track {
            width: 100%; height: 7px; border-radius: 999px;
            background: rgba(255, 255, 255, 0.10); overflow: hidden; margin-top: 4px;
        }
        .v30-bar-fill {
            height: 100%; border-radius: 999px;
            background: linear-gradient(90deg, #34d399, #e6cb75);
        }

        /* PRODUCTS-STYLE DESTINATION GRID (V30 KHO TRI THỨC) */
        .v30-dest-grid {
            display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px;
        }
        .v30-dest-card {
            background: rgba(14, 34, 29, 0.58);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 18px;
            padding: 14px;
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        .v30-dest-card:hover { transform: translateY(-3px); border-color: rgba(230, 203, 117, 0.42); }
        .v30-squircle {
            width: 38px; height: 38px; border-radius: 12px;
            display: flex; align-items: center; justify-content: center;
            margin-bottom: 8px;
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25);
        }

        /* ACTION BUTTONS IN MAIN AREA (UNIFORM HEIGHT, HOVER, ACTIVE & DISABLED) */
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[data-testid="stBaseButton-primary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[kind="primary"] {
            min-height: 38px !important;
            padding: 0 14px !important;
            background: linear-gradient(135deg, #e6cb75 0%, #d4b054 100%) !important;
            color: #042921 !important;
            border: none !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            box-shadow: 0 6px 18px rgba(230, 203, 117, 0.24) !important;
            transition: all 0.16s cubic-bezier(.22,.61,.36,1) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[data-testid="stBaseButton-primary"] *,
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[kind="primary"] * {
            color: #042921 !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[data-testid="stBaseButton-secondary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button[kind="secondary"],
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stDownloadButton"] button {
            min-height: 38px !important;
            padding: 0 14px !important;
            background: rgba(255, 255, 255, 0.08) !important;
            color: #F3F8F5 !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            border-radius: 12px !important;
            font-weight: 600 !important;
            transition: all 0.16s cubic-bezier(.22,.61,.36,1) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button:hover:not(:disabled) {
            transform: translateY(-1px);
            border-color: rgba(230, 203, 117, 0.44) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) button:active:not(:disabled) {
            transform: scale(0.98) !important;
        }
        html body [data-testid="stAppViewContainer"] button:disabled {
            opacity: 0.38 !important;
            filter: grayscale(45%) !important;
            cursor: not-allowed !important;
            transform: none !important;
            box-shadow: none !important;
        }
        .v30-row-item {
            transition: background 0.16s ease, border-color 0.16s ease;
            min-height: 52px;
        }
        .v30-row-item:hover {
            background: rgba(255, 255, 255, 0.08) !important;
            border-color: rgba(230, 203, 117, 0.24) !important;
        }
        .v30-badge-neutral {
            background: rgba(255, 255, 255, 0.09); color: rgba(220, 235, 228, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.18);
        }

        /* ── PREMIUM FUTURISTIC GLASS: RBAC & PERMISSION ANIMATIONS (100% OFFLINE CSS) ── */
        @keyframes rbacFadeUp {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes rbacModalIn {
            from { opacity: 0; transform: scale(0.97) translateY(4px); }
            to { opacity: 1; transform: scale(1) translateY(0); }
        }
        @keyframes rbacAccordionOpen {
            from { opacity: 0; transform: translateY(-4px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes rbacFlowPulse {
            from { stroke-dashoffset: 24; }
            to { stroke-dashoffset: 0; }
        }
        @keyframes rbacFlashOk {
            0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.55); border-color: rgba(52, 211, 153, 0.85); }
            100% { box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25); border-color: rgba(255, 255, 255, 0.14); }
        }
        @keyframes rbacShakeWarn {
            0%, 100% { transform: translateX(0); }
            25% { transform: translateX(-4px); }
            75% { transform: translateX(4px); }
        }
        .rbac-aurora-zone {
            position: relative;
            border-radius: 20px;
            padding: 2px;
            background: radial-gradient(circle at 14% 18%, rgba(52, 211, 153, 0.14), transparent 46%),
                        radial-gradient(circle at 86% 24%, rgba(230, 203, 117, 0.10), transparent 44%);
        }
        .rbac-role-card {
            position: relative;
            background: rgba(14, 34, 29, 0.62);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 18px;
            padding: 16px;
            animation: rbacFadeUp 200ms cubic-bezier(.22,.61,.36,1) both;
            transition: transform 180ms cubic-bezier(.22,.61,.36,1),
                        box-shadow 180ms ease,
                        border-color 180ms ease,
                        background 180ms ease;
        }
        .rbac-role-card:hover {
            transform: translateY(-3px);
            border-color: rgba(52, 211, 153, 0.52);
            box-shadow: 0 12px 28px rgba(4, 30, 24, 0.45), 0 0 0 1px rgba(230, 203, 117, 0.22);
            background: rgba(18, 44, 37, 0.74);
        }
        .rbac-role-card.active {
            border-color: rgba(52, 211, 153, 0.72);
            background: linear-gradient(145deg, rgba(16, 48, 39, 0.82), rgba(11, 32, 27, 0.74));
            box-shadow: 0 10px 26px rgba(4, 30, 24, 0.42), inset 0 0 22px rgba(52, 211, 153, 0.08);
        }
        .rbac-role-icon {
            width: 38px; height: 38px; border-radius: 12px;
            display: inline-flex; align-items: center; justify-content: center;
            background: linear-gradient(135deg, rgba(52, 211, 153, 0.22), rgba(230, 203, 117, 0.16));
            border: 1px solid rgba(52, 211, 153, 0.35);
            transition: transform 180ms cubic-bezier(.22,.61,.36,1), box-shadow 180ms ease;
        }
        .rbac-role-card:hover .rbac-role-icon {
            transform: scale(1.08);
            box-shadow: 0 0 16px rgba(52, 211, 153, 0.38);
        }
        .rbac-perm-row {
            display: flex; align-items: center; justify-content: space-between; gap: 12px;
            padding: 10px 12px; margin-bottom: 6px;
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.035);
            border: 1px solid rgba(255, 255, 255, 0.08);
            animation: rbacFadeUp 180ms cubic-bezier(.22,.61,.36,1) both;
            transition: background 150ms ease, border-color 150ms ease, transform 150ms ease;
        }
        .rbac-perm-row:hover {
            background: rgba(52, 211, 153, 0.09);
            border-color: rgba(52, 211, 153, 0.34);
            transform: translateX(3px);
        }
        .rbac-switch {
            width: 36px; height: 20px; border-radius: 999px;
            position: relative; display: inline-flex; align-items: center;
            padding: 2px; flex-shrink: 0;
            transition: background 180ms ease, border-color 180ms ease;
        }
        .rbac-switch.on {
            background: rgba(52, 211, 153, 0.28);
            border: 1px solid rgba(52, 211, 153, 0.72);
        }
        .rbac-switch.off {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(248, 113, 113, 0.36);
        }
        .rbac-switch-thumb {
            width: 14px; height: 14px; border-radius: 50%;
            transition: transform 180ms cubic-bezier(.22,.61,.36,1), background 180ms ease;
        }
        .rbac-switch.on .rbac-switch-thumb {
            transform: translateX(16px);
            background: #34d399;
            box-shadow: 0 0 8px rgba(52, 211, 153, 0.65);
        }
        .rbac-switch.off .rbac-switch-thumb {
            transform: translateX(0);
            background: #fca5a5;
        }
        .rbac-pill {
            display: inline-flex; align-items: center; gap: 5px;
            padding: 3px 9px; border-radius: 999px; font-size: 0.71rem; font-weight: 700;
            transition: background 180ms ease, color 180ms ease, border-color 180ms ease;
        }
        .rbac-pill.granted {
            background: rgba(52, 211, 153, 0.16); color: #34d399;
            border: 1px solid rgba(52, 211, 153, 0.42);
        }
        .rbac-pill.denied {
            background: rgba(248, 113, 113, 0.12); color: #fca5a5;
            border: 1px solid rgba(248, 113, 113, 0.32);
        }
        .rbac-accordion {
            background: rgba(14, 34, 29, 0.56);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 14px;
            padding: 10px 14px;
            margin-top: 8px;
            transition: border-color 180ms ease;
        }
        .rbac-accordion:hover { border-color: rgba(230, 203, 117, 0.34); }
        .rbac-accordion summary {
            cursor: pointer; list-style: none; display: flex; align-items: center; justify-content: space-between;
            font-size: 0.80rem; font-weight: 700; color: #e6cb75; user-select: none;
        }
        .rbac-accordion summary::-webkit-details-marker { display: none; }
        .rbac-accordion[open] .rbac-acc-body {
            animation: rbacAccordionOpen 220ms cubic-bezier(.22,.61,.36,1) both;
            margin-top: 10px;
        }
        .rbac-avatar-ring {
            width: 44px; height: 44px; border-radius: 14px; padding: 2px;
            background: linear-gradient(135deg, #34d399, #e6cb75);
            display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
            box-shadow: 0 6px 18px rgba(52, 211, 153, 0.24);
        }
        .rbac-avatar-inner {
            width: 100%; height: 100%; border-radius: 12px;
            background: #062c24; color: #e6cb75; font-weight: 800; font-size: 1.02rem;
            display: flex; align-items: center; justify-content: center;
        }
        .rbac-confirm-box {
            background: rgba(20, 32, 29, 0.72);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(248, 113, 113, 0.34);
            border-radius: 14px;
            padding: 10px 12px;
            margin: 8px 0;
            animation: rbacModalIn 220ms cubic-bezier(.22,.61,.36,1) both;
        }
        .rbac-flash-ok { animation: rbacFlashOk 1.1s ease-out; }
        .rbac-flash-err { animation: rbacShakeWarn 260ms ease-in-out; }
        .rbac-svg-path-on {
            stroke-dasharray: 6 6;
            animation: rbacFlowPulse 2.4s linear infinite;
        }
        .rbac-svg-node {
            transition: transform 160ms ease, filter 160ms ease;
            transform-box: fill-box; transform-origin: center;
        }
        .rbac-svg-node:hover {
            filter: drop-shadow(0 0 8px rgba(52, 211, 153, 0.55));
        }
        @media (prefers-reduced-motion: reduce) {
            .rbac-role-card, .rbac-perm-row, .rbac-accordion[open] .rbac-acc-body,
            .rbac-confirm-box, .rbac-flash-ok, .rbac-flash-err, .rbac-svg-path-on {
                animation: none !important;
            }
            .rbac-role-card, .rbac-role-icon, .rbac-perm-row, .rbac-switch, .rbac-switch-thumb,
            .rbac-pill, .rbac-svg-node {
                transition: none !important;
            }
        }

        /* ── CHỐNG CHỒNG & CHỐNG GIẬT KHI CHUYỂN TAB TRONG ADMIN ── */
        html {
            font-size: 18px !important;
        }
        html body [data-testid="stBottom"],
        html body [data-testid="stChatInput"] {
            display: none !important;
        }
        html body [data-testid="stAppViewContainer"] [data-stale="true"] {
            opacity: 1 !important;
            transition: none !important;
        }
        .v30-kpi-sub { font-size: 0.85rem !important; line-height: 1.5 !important; }
        .v30-card-title { font-size: 0.98rem !important; }

        /* ── TOÀN BỘ Ô KPI Ở CẢ 7 DANH MỤC ĐỀU TO RÕ & Ô ĐẦU TIÊN MÀU ĐỎ ĐÔ SÁNG ── */
        .v30-mini, .v30-dash-kpi {
            padding: 20px 18px !important;
            min-height: 134px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            border-radius: 18px !important;
        }
        .v30-mini .v30-mini-lbl, .v30-dash-kpi .v30-mini-lbl {
            font-size: 0.86rem !important;
            font-weight: 700 !important;
        }
        .v30-mini .v30-mini-val, .v30-dash-kpi .v30-mini-val {
            font-size: 2.20rem !important;
            line-height: 1.15 !important;
            margin: 6px 0 !important;
        }
        .v30-mini .v30-mini-foot, .v30-dash-kpi .v30-mini-foot {
            font-size: 0.78rem !important;
            font-weight: 600 !important;
        }
        .v30-mini-grid > .v30-mini:first-child,
        .v30-kpi-crimson {
            background: linear-gradient(145deg, rgba(190, 18, 60, 0.86) 0%, rgba(136, 19, 55, 0.90) 60%, rgba(96, 12, 38, 0.94) 100%) !important;
            border: 1.5px solid rgba(253, 164, 175, 0.72) !important;
            box-shadow: 0 12px 30px rgba(190, 18, 60, 0.42), 0 0 22px rgba(244, 63, 94, 0.24), inset 0 1px 0 rgba(255, 228, 230, 0.28) !important;
        }
        .v30-mini-grid > .v30-mini:first-child:hover,
        .v30-kpi-crimson:hover {
            border-color: #fda4af !important;
            box-shadow: 0 14px 34px rgba(190, 18, 60, 0.54), 0 0 28px rgba(251, 113, 133, 0.34) !important;
            transform: translateY(-2px);
        }
        .v30-mini-grid > .v30-mini:first-child .v30-mini-lbl,
        .v30-kpi-crimson .v30-mini-lbl { color: #ffe4e6 !important; }
        .v30-mini-grid > .v30-mini:first-child .v30-mini-val,
        .v30-kpi-crimson .v30-mini-val { color: #ffffff !important; text-shadow: 0 2px 14px rgba(255, 228, 230, 0.38); }
        .v30-mini-grid > .v30-mini:first-child .v30-mini-foot,
        .v30-kpi-crimson .v30-mini-foot { color: #fecdd3 !important; }

        /* ── ANIMATION MƯỢT CHẬM RÃI CHO BIỂU ĐỒ & THẺ KPI TOÀN BỘ 7 DANH MỤC ── */
        @keyframes v30BarGrow {
            from { transform: scaleX(0); opacity: 0.45; }
            to { transform: scaleX(1); opacity: 1; }
        }
        @keyframes v30LineDraw {
            from { stroke-dashoffset: 1200; }
            to { stroke-dashoffset: 0; }
        }
        @keyframes v30AreaFade {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes v30DonutIn {
            from { opacity: 0; transform: scale(0.88) rotate(-26deg); }
            to { opacity: 1; transform: scale(1) rotate(0deg); }
        }
        @keyframes v30CardReveal {
            from { opacity: 0; transform: translateY(7px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .v30-bar-fill {
            transform-origin: left center !important;
            animation: v30BarGrow 920ms cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        .v30-anim-line {
            stroke-dasharray: 1200;
            stroke-dashoffset: 1200;
            animation: v30LineDraw 1180ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
        .v30-anim-area {
            animation: v30AreaFade 950ms cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        .v30-anim-donut {
            transform-origin: 70px 70px;
            animation: v30DonutIn 980ms cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        .v30-mini {
            animation: v30CardReveal 420ms cubic-bezier(0.16, 1, 0.3, 1) both;
            transition: transform 220ms ease, border-color 220ms ease, box-shadow 220ms ease;
        }
        @media (prefers-reduced-motion: reduce) {
            .v30-bar-fill, .v30-anim-line, .v30-anim-area, .v30-anim-donut, .v30-mini {
                animation: none !important;
                stroke-dashoffset: 0 !important;
            }
        }

        /* ── CỐ ĐỊNH THANH DANH MỤC BÊN TRÁI (STICKY SIDEBAR KHI CUỘN) ── */
        html body [data-testid="stAppViewContainer"] .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type {
            align-items: flex-start !important;
        }
        html body [data-testid="stAppViewContainer"] .block-container > div > div > div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(1) {
            position: sticky !important;
            top: 14px !important;
            align-self: flex-start !important;
            max-height: calc(100vh - 28px) !important;
            overflow-y: auto !important;
            z-index: 20 !important;
        }

        /* ── Ô TÌM KIẾM MÀU VÀNG CHAMPAGNE & PHÁT SÁNG KHI FOCUS ── */
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] > div > div,
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] [data-baseweb="input"] {
            background: rgba(230, 203, 117, 0.11) !important;
            border: 1.5px solid rgba(230, 203, 117, 0.55) !important;
            border-radius: 12px !important;
            transition: border-color 160ms ease, box-shadow 160ms ease, background 160ms ease !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] [data-baseweb="input"]:focus-within,
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] > div > div:focus-within {
            background: rgba(230, 203, 117, 0.19) !important;
            border-color: #f6e095 !important;
            box-shadow: 0 0 0 3px rgba(230, 203, 117, 0.32), 0 0 20px rgba(230, 203, 117, 0.24) !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] input {
            color: #FFF9E6 !important;
            background: transparent !important;
            caret-color: #f6e095 !important;
        }
        html body [data-testid="stAppViewContainer"] div[data-testid="stColumn"]:nth-child(2) [data-testid="stTextInput"] input::placeholder {
            color: rgba(230, 203, 117, 0.78) !important;
        }

        /* ── DANH SÁCH CLICK TRỰC TIẾP ĐỂ MỞ CHI TIẾT KẾ BÊN ── */
        html body [data-testid="stAppViewContainer"] div[class*="st-key-pick_"] button {
            text-align: left !important;
            justify-content: flex-start !important;
            padding: 10px 14px !important;
            min-height: 52px !important;
            height: auto !important;
            border-radius: 14px !important;
            white-space: pre-line !important;
            line-height: 1.42 !important;
            font-size: 0.80rem !important;
            margin-bottom: 4px !important;
        }
        html body [data-testid="stAppViewContainer"] div[class*="st-key-pick_"] button[kind="secondary"] {
            background: rgba(14, 34, 29, 0.62) !important;
            border: 1px solid rgba(255, 255, 255, 0.13) !important;
            color: #F3F8F5 !important;
        }
        html body [data-testid="stAppViewContainer"] div[class*="st-key-pick_"] button[kind="secondary"]:hover {
            background: rgba(230, 203, 117, 0.12) !important;
            border-color: rgba(230, 203, 117, 0.48) !important;
            transform: translateX(2px);
        }
        html body [data-testid="stAppViewContainer"] div[class*="st-key-pick_"] button[kind="primary"] {
            background: linear-gradient(135deg, rgba(230, 203, 117, 0.24), rgba(52, 211, 153, 0.16)) !important;
            border: 1.5px solid #e6cb75 !important;
            color: #FFFFFF !important;
            box-shadow: 0 6px 18px rgba(230, 203, 117, 0.18) !important;
        }
        html body [data-testid="stAppViewContainer"] div[class*="st-key-pick_"] button[kind="primary"] * {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f"<style>{_lucide_btn_icon_css()}</style>", unsafe_allow_html=True)


def _svg_v30_area_chart(series: list) -> str:
    if not series:
        return (
            '<div style="height:210px;display:flex;align-items:center;justify-content:center;'
            'color:rgba(220,235,228,0.62);font-size:0.84rem;border:1px dashed rgba(255,255,255,0.12);border-radius:14px;">'
            'Chưa có dữ liệu hội thoại trong khoảng thời gian đã chọn.</div>'
        )
    w, h, pad_l, pad_r, pad_t, pad_b = 640, 210, 32, 22, 20, 32
    cw, ch = w - pad_l - pad_r, h - pad_t - pad_b
    max_v = max([max(int(x.get("questions", 0)), int(x.get("answers", 0)), int(x.get("conversations", 0))) for x in series] + [1])
    n = len(series)
    step = cw / max(n - 1, 1)

    pts_q, pts_a, pts_c = [], [], []
    for i, item in enumerate(series):
        x = pad_l + (cw / 2 if n == 1 else i * step)
        yq = pad_t + ch - (int(item.get("questions", 0)) / max_v) * (ch - 10)
        ya = pad_t + ch - (int(item.get("answers", 0)) / max_v) * (ch - 10)
        yc = pad_t + ch - (int(item.get("conversations", 0)) / max_v) * (ch - 10)
        pts_q.append((x, yq, item))
        pts_a.append((x, ya, item))
        pts_c.append((x, yc, item))

    def _build_line(pts):
        if len(pts) == 1:
            x0, y0, _ = pts[0]
            return f"M {max(pad_l, x0 - 40):.1f},{y0:.1f} L {min(w - pad_r, x0 + 40):.1f},{y0:.1f}"
        return "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)

    path_q = _build_line(pts_q)
    path_a = _build_line(pts_a)
    path_c = _build_line(pts_c)
    if len(pts_q) == 1:
        x0, y0, _ = pts_q[0]
        area_q = f"M {max(pad_l, x0 - 40):.1f},{pad_t+ch:.1f} L {max(pad_l, x0 - 40):.1f},{y0:.1f} L {min(w - pad_r, x0 + 40):.1f},{y0:.1f} L {min(w - pad_r, x0 + 40):.1f},{pad_t+ch:.1f} Z"
    else:
        area_q = path_q + f" L {pts_q[-1][0]:.1f},{pad_t+ch:.1f} L {pts_q[0][0]:.1f},{pad_t+ch:.1f} Z"

    grid = "".join(
        f'<line x1="{pad_l}" y1="{pad_t + ch * g / 3:.1f}" x2="{w - pad_r}" y2="{pad_t + ch * g / 3:.1f}" '
        f'stroke="rgba(255,255,255,0.08)" stroke-dasharray="3 4"/>'
        f'<text x="{pad_l - 6}" y="{pad_t + ch * g / 3 + 3:.1f}" text-anchor="end" fill="rgba(220,235,228,0.52)" font-size="9">{int(round(max_v * (3 - g) / 3))}</text>'
        for g in range(4)
    )
    dots = "".join(
        f'<circle cx="{xq:.1f}" cy="{yq:.1f}" r="4.2" fill="#34d399" stroke="#061411" stroke-width="1.8"/>'
        f'<circle cx="{xa:.1f}" cy="{ya:.1f}" r="3.6" fill="#e6cb75" stroke="#061411" stroke-width="1.5"/>'
        f'<circle cx="{xc:.1f}" cy="{yc:.1f}" r="3.4" fill="#60a5fa" stroke="#061411" stroke-width="1.5"/>'
        f'<text x="{xq:.1f}" y="{max(12, min(yq, ya) - 8):.1f}" text-anchor="middle" fill="#e6cb75" font-size="10" font-weight="700">{it.get("questions", 0)}/{it.get("answers", 0)}</text>'
        f'<text x="{xq:.1f}" y="{h - 8}" text-anchor="middle" fill="rgba(220,235,228,0.68)" font-size="10">{html.escape(str(it.get("day", ""))[-5:])}</text>'
        for (xq, yq, it), (xa, ya, _), (xc, yc, _) in zip(pts_q, pts_a, pts_c)
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="display:block;overflow:visible;">'
        f'<defs><linearGradient id="v30AreaGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#34d399" stop-opacity="0.34"/>'
        f'<stop offset="100%" stop-color="#043e32" stop-opacity="0.0"/></linearGradient></defs>'
        f'{grid}'
        f'<path d="{area_q}" fill="url(#v30AreaGrad)" class="v30-anim-area"/>'
        f'<path d="{path_c}" fill="none" stroke="#60a5fa" stroke-width="2.0" stroke-dasharray="4 3" stroke-linecap="round" class="v30-anim-area"/>'
        f'<path d="{path_a}" fill="none" stroke="#e6cb75" stroke-width="2.2" stroke-linecap="round" class="v30-anim-line"/>'
        f'<path d="{path_q}" fill="none" stroke="#34d399" stroke-width="2.6" stroke-linecap="round" class="v30-anim-line"/>'
        f'{dots}</svg>'
        f'<div style="display:flex;gap:16px;flex-wrap:wrap;margin-top:6px;font-size:0.74rem;color:rgba(220,235,228,0.8);">'
        f'<span><span style="display:inline-block;width:10px;height:3px;background:#34d399;vertical-align:middle;margin-right:5px;"></span>Câu hỏi người dùng</span>'
        f'<span><span style="display:inline-block;width:10px;height:3px;background:#e6cb75;vertical-align:middle;margin-right:5px;"></span>Phản hồi chatbot</span>'
        f'<span><span style="display:inline-block;width:10px;height:3px;background:#60a5fa;vertical-align:middle;margin-right:5px;"></span>Cuộc hội thoại</span>'
        f'</div>'
    )


def _svg_v30_topic_donut(categories: list) -> str:
    norm = [
        (str(t[0]), int(t[1])) if isinstance(t, (list, tuple)) else (str(t.get("category", "")), int(t.get("count", 0)))
        for t in (categories or [])
    ]
    norm = [(k, v) for k, v in norm if v > 0]
    total = sum(v for _, v in norm)
    if total == 0:
        return (
            '<div style="height:210px;display:flex;align-items:center;justify-content:center;'
            'color:rgba(220,235,228,0.62);font-size:0.82rem;text-align:center;">'
            'Chưa có dữ liệu chủ đề du lịch trong kỳ.</div>'
        )
    palette = ["#34d399", "#e6cb75", "#60a5fa", "#2dd4bf", "#f59e0b", "#a78bfa"]
    r = 46
    c = 2 * math.pi * r
    offset = 0.0
    segs = []
    legend = []
    for i, (cat, cnt) in enumerate(norm[:6]):
        col = palette[i % len(palette)]
        pct = cnt * 100.0 / total
        seg_len = c * (cnt / total)
        segs.append(
            f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="{col}" stroke-width="14" '
            f'stroke-dasharray="{seg_len:.2f} {c - seg_len:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 70 70)"/>'
        )
        offset += seg_len
        legend.append(
            f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:0.75rem;margin-bottom:5px;">'
            f'<span style="color:#F3F8F5;"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{col};margin-right:6px;"></span>{html.escape(cat)}</span>'
            f'<span style="color:#e6cb75;font-weight:700;">{cnt} ({pct:.0f}%)</span></div>'
        )
    svg = (
        f'<svg viewBox="0 0 140 140" width="136" height="136" style="display:block;margin:0 auto 10px auto;">'
        f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="14"/>'
        f'<g class="v30-anim-donut">' + "".join(segs) + '</g>'
        + f'<text x="70" y="68" text-anchor="middle" fill="#FFFFFF" font-size="19" font-weight="800">{total}</text>'
        f'<text x="70" y="85" text-anchor="middle" fill="rgba(220,235,228,0.68)" font-size="9.5">Chủ đề</text></svg>'
    )
    return svg + "".join(legend)


def _svg_v30_radial_gauge(pct: float, label: str = "Đạt chuẩn") -> str:
    r = 50
    c = 2 * math.pi * r
    dash = c * max(0.0, min(100.0, pct)) / 100.0
    return (
        f'<svg viewBox="0 0 140 140" width="132" height="132" style="display:block;margin:0 auto;">'
        f'<defs><linearGradient id="v30RingGrad" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="#34d399"/><stop offset="100%" stop-color="#e6cb75"/></linearGradient></defs>'
        f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="rgba(255,255,255,0.10)" stroke-width="11"/>'
        f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="url(#v30RingGrad)" stroke-width="11" '
        f'stroke-dasharray="{dash:.1f} {c:.1f}" stroke-linecap="round" transform="rotate(-90 70 70)" '
        f'style="animation:v30DrawArc 0.7s ease-out;"/>'
        f'<text x="70" y="68" text-anchor="middle" fill="#FFFFFF" font-size="20" font-weight="800">{pct:.1f}%</text>'
        f'<text x="70" y="86" text-anchor="middle" fill="rgba(220,235,228,0.68)" font-size="10">{html.escape(label)}</text></svg>'
    )


def _svg_v30_sparkline(vals: list, color: str = "#34d399") -> str:
    if not vals:
        vals = [1, 2, 1, 3, 2]
    w, h = 92, 28
    mx = max(vals + [1])
    step = w / max(len(vals) - 1, 1)
    pts = " ".join(f"{i * step:.1f},{h - 4 - (v / mx) * (h - 8):.1f}" for i, v in enumerate(vals))
    return (
        f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" style="display:block;">'
        f'<polyline fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="{pts}"/></svg>'
    )


def _svg_rbac_permission_diagram(selected_role: str, permissions: list) -> str:
    """
    Sơ đồ liên kết trực quan giữa Vai trò (Admin/User) và 7 phân khu Admin + Chatbot User.
    100% SVG cục bộ + CSS light-flow animation (chỉ sáng các đường quyền thực sự được cấp bởi Backend RBAC).
    """
    is_admin = (selected_role == "admin")
    role_title = "Quản trị viên (ADMIN)" if is_admin else "Người dùng (USER)"
    role_sub = "Toàn quyền 7 phân khu + Chatbot" if is_admin else "Chỉ sử dụng Chatbot Du lịch ĐBSCL"
    role_stroke = "#34d399" if is_admin else "#e6cb75"

    nodes = [
        ("Chatbot Du lịch ĐBSCL", True, "Tra cứu & lịch sử cá nhân"),
    ] + [
        (p["module"].split(". ", 1)[-1], bool(p["admin"] if is_admin else p["user"]), p["scope"])
        for p in permissions
    ]

    total_n = len(nodes)
    h_svg = max(296, 24 + total_n * 35)
    role_y = h_svg // 2

    paths_svg = []
    nodes_svg = []
    for idx, (label, granted, tip) in enumerate(nodes):
        ny = 28 + idx * 34
        path_d = f"M 208 {role_y} C 248 {role_y}, 338 {ny}, 380 {ny}"
        if granted:
            paths_svg.append(
                f'<path d="{path_d}" fill="none" stroke="rgba(52,211,153,0.26)" stroke-width="3"/>'
                f'<path d="{path_d}" fill="none" stroke="#34d399" stroke-width="1.8" class="rbac-svg-path-on"/>'
            )
            n_fill = "rgba(16, 52, 42, 0.85)"
            n_stroke = "rgba(52, 211, 153, 0.65)"
            dot_fill = "#34d399"
            txt_fill = "#F3F8F5"
            badge_txt = "Cấp quyền"
            badge_col = "#34d399"
        else:
            paths_svg.append(
                f'<path d="{path_d}" fill="none" stroke="rgba(255,255,255,0.14)" stroke-width="1.2" stroke-dasharray="4 5"/>'
            )
            n_fill = "rgba(255, 255, 255, 0.04)"
            n_stroke = "rgba(255, 255, 255, 0.14)"
            dot_fill = "rgba(248, 113, 113, 0.72)"
            txt_fill = "rgba(220, 235, 228, 0.50)"
            badge_txt = "Từ chối"
            badge_col = "#fca5a5"

        nodes_svg.append(
            f'<g class="rbac-svg-node"><title>{html.escape(label)}: {html.escape(tip)} ({badge_txt})</title>'
            f'<rect x="380" y="{ny - 13}" width="268" height="26" rx="9" fill="{n_fill}" stroke="{n_stroke}" stroke-width="1.1"/>'
            f'<circle cx="394" cy="{ny}" r="4" fill="{dot_fill}"/>'
            f'<text x="406" y="{ny + 4}" fill="{txt_fill}" font-size="11.2" font-weight="600">{html.escape(label)}</text>'
            f'<text x="638" y="{ny + 3.5}" text-anchor="end" fill="{badge_col}" font-size="9.5" font-weight="700">{badge_txt}</text>'
            f'</g>'
        )

    role_box = (
        f'<g class="rbac-svg-node">'
        f'<rect x="14" y="{role_y - 34}" width="194" height="68" rx="14" fill="rgba(12, 42, 35, 0.92)" stroke="{role_stroke}" stroke-width="1.8"/>'
        f'<circle cx="34" cy="{role_y - 8}" r="5.5" fill="{role_stroke}"/>'
        f'<text x="47" y="{role_y - 4}" fill="#ffffff" font-size="12" font-weight="800">{html.escape(role_title)}</text>'
        f'<text x="26" y="{role_y + 16}" fill="rgba(220,235,228,0.75)" font-size="9.6">{html.escape(role_sub)}</text>'
        f'</g>'
    )
    return (
        f'<svg viewBox="0 0 662 {h_svg}" style="width:100%;height:{h_svg}px;display:block;">'
        f'{"".join(paths_svg)}{role_box}{"".join(nodes_svg)}</svg>'
    )


def _svg_v30_hourly_bars(hourly: list) -> str:
    if not hourly:
        return '<div style="font-size:0.78rem;color:rgba(220,235,228,0.62);padding:16px 0;">Chưa có tương tác theo giờ.</div>'
    norm_hourly = [
        (str(x[0]), int(x[1])) if isinstance(x, (list, tuple)) else (str(x.get("hour", "")), int(x.get("count", 0)))
        for x in hourly
    ]
    mx = max([cnt for _, cnt in norm_hourly] + [1])
    w, h = 420, 118
    bw = min(22, max(12, int(260 / max(len(norm_hourly), 1))))
    gap = max(8, int((w - 40 - len(norm_hourly) * bw) / max(len(norm_hourly), 1)))
    bars = []
    for i, (hr, cnt) in enumerate(norm_hourly):
        bh = max(10, int((cnt / mx) * 68))
        x = 24 + i * (bw + gap)
        y = 84 - bh
        is_peak = cnt == mx
        fill = "url(#v30BarPeak)" if is_peak else "rgba(255, 255, 255, 0.22)"
        bars.append(
            f'<rect x="{x}" y="14" width="{bw}" height="70" rx="6" fill="rgba(255,255,255,0.06)"/>'
            f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="6" fill="{fill}"/>'
            f'<text x="{x + bw/2:.1f}" y="{y - 5}" text-anchor="middle" fill="#e6cb75" font-size="9" font-weight="700">{cnt}</text>'
            f'<text x="{x + bw/2:.1f}" y="102" text-anchor="middle" fill="rgba(220,235,228,0.65)" font-size="9">{html.escape(hr)}h</text>'
        )
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="display:block;">'
        f'<defs><linearGradient id="v30BarPeak" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#e6cb75"/><stop offset="100%" stop-color="#34d399"/></linearGradient></defs>'
        + "".join(bars)
        + "</svg>"
    )


def render_admin_dashboard(current_user: dict):
    allowed, verified_user, deny_msg = require_admin_backend(current_user)
    if not allowed or not verified_user:
        st.error(deny_msg or "Truy cập bị từ chối: Tài khoản không có quyền Quản trị viên hoặc đã bị khóa.")
        if st.button("Quay lại Chatbot"):
            st.session_state.admin_mode = False
            st.rerun()
        return

    _inject_v30_glass_system()
    um = UserManager()

    if "admin_nav" not in st.session_state:
        st.session_state.admin_nav = "overview"
    if "admin_sidebar_collapsed" not in st.session_state:
        st.session_state.admin_sidebar_collapsed = False

    nav_items = [
        ("overview", "Tổng quan", "Tổng Quan Dashboard", "Phân tích tổng hợp thời gian thực • Dữ liệu nội bộ 100% Offline"),
        ("users", "Người dùng", "Quản Lý Người Dùng", "Danh sách tài khoản, phân quyền RBAC và kiểm soát trạng thái"),
        ("conversations", "Hội thoại", "Quản Lý Hội Thoại", "Tra cứu, lọc lịch sử trò chuyện liên kết user_id và conversation_id"),
        ("unanswered", "Chưa giải đáp", "Câu Hỏi Chưa Giải Đáp", "Phân loại vấn đề, đánh dấu xử lý và đề xuất bổ sung tri thức"),
        ("knowledge", "Kho tri thức", "Quản Lý Kho Tri Thức", "Phân loại dữ liệu du lịch ĐBSCL, nguồn chuẩn JSON và chi tiết bản ghi"),
        ("rag", "Giám sát AI", "Giám Sát Chatbot AI", "Trạng thái hoạt động, truy xuất tri thức, hiệu suất và thuật toán hiện tại"),
        ("logs", "Nhật ký & Bảo mật", "Nhật Ký & Bảo Mật", "Lịch sử đăng nhập, thao tác Admin, sự kiện lỗi và thay đổi phân quyền"),
    ]

    collapsed = st.session_state.admin_sidebar_collapsed
    col_rail, col_main = st.columns([0.62, 9.38] if collapsed else [2.22, 7.78], gap="medium")

    # ── LEFT FROSTED ICON RAIL (100% LUCIDE SVG, ZERO EMOJI) ──
    with col_rail:
        st.markdown('<div class="v30-rail-anchor"></div>', unsafe_allow_html=True)
        _mk_logo = '<svg width="24" height="24" viewBox="0 0 49 48" aria-hidden="true"><path fill="#efc861" d="M7 34C-2 24 8 9 22 4 20 19 16 31 7 34Z"/><path fill="#53b98b" d="M12 35C21 10 38 23 44 9 48 27 32 39 12 35ZM8 39C19 30 34 39 43 34 38 48 20 48 8 39Z"/><path stroke="#f7eac0" stroke-width="1.5" fill="none" d="M9 35Q14 19 19 12"/></svg>'
        if collapsed:
            st.markdown(f'<div class="v30-rail-logo"><div class="v30-logo-orb">{_mk_logo}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown(
                f'<div class="v30-rail-logo"><div class="v30-logo-orb">{_mk_logo}</div>'
                f'<span>Mekong AI</span></div>',
                unsafe_allow_html=True,
            )

        if st.button("" if collapsed else "Thu gọn", key="v30_toggle", use_container_width=True, help="Thu gọn / Mở rộng thanh điều hướng"):
            st.session_state.admin_sidebar_collapsed = not collapsed
            st.rerun()

        for key, label, _, _ in nav_items:
            active = st.session_state.admin_nav == key
            btn_label = "" if collapsed else label
            if st.button(
                btn_label,
                key=f"v30_nav_{key}",
                use_container_width=True,
                type="primary" if active else "secondary",
                help=label if collapsed else None,
            ):
                st.session_state.admin_nav = key
                st.rerun()

        st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
        if st.button("" if collapsed else "Về Chatbot", key="v30_back", use_container_width=True, help="Quay lại giao diện Chatbot" if collapsed else None):
            st.session_state.admin_mode = False
            st.session_state.show_admin_panel = False
            st.rerun()
        if st.button("" if collapsed else "Đăng xuất", key="v30_logout", use_container_width=True, help="Đăng xuất hệ thống" if collapsed else None):
            record_logout_event(verified_user)
            st.session_state.logged_in = False
            st.session_state.authenticated = False
            st.session_state.current_user = None
            st.session_state.admin_mode = False
            st.session_state.show_admin_panel = False
            st.rerun()

    # ── MAIN GLASS WORKSPACE ──
    with col_main:
        cur_item = next((x for x in nav_items if x[0] == st.session_state.admin_nav), nav_items[0])
        _, _, page_title, page_sub = cur_item
        admin_name = html.escape(str(verified_user.get("full_name") or "Quản trị viên"))
        avatar_char = (str(verified_user.get("full_name") or "A").strip()[:1] or "A").upper()

        # V30 Top Header Bar (gọn sạch, không lặp lại các mục điều hướng đã có ở Sidebar)
        st.markdown(
            f'<div class="v30-topbar">'
            f'<div><div class="v30-title">{html.escape(page_title)}</div><div class="v30-sub">{html.escape(page_sub)}</div></div>'
            f'<div class="v30-pill-row">'
            f'<span class="v30-action-chip"><span class="v30-pulse"></span>Offline Engine</span>'
            f'<span class="v30-action-chip">{_lucide("bell", 13, "#e6cb75")} {admin_name}</span>'
            f'<div class="v30-avatar-ring">{html.escape(avatar_char)}</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        nav = st.session_state.admin_nav

        # =====================================================================
        # PAGE 1: TỔNG QUAN (TÁI CẤU TRÚC 6 KHU VỰC KHOA HỌC — GIỮ NGUYÊN DESIGN SYSTEM)
        # =====================================================================
        if nav == "overview":
            f1, f2, f3 = st.columns([2.5, 5.3, 2.2])
            with f1:
                days_map = {"Hôm nay": 1, "7 ngày": 7, "30 ngày": 30, "90 ngày": 90}
                days_label = st.selectbox("Khoảng thời gian", list(days_map.keys()), index=2, label_visibility="collapsed")
                days_val = days_map[days_label]
            with f2:
                st.markdown('<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.68);">Cập nhật tự động theo bộ lọc thời gian • Dữ liệu nội bộ SQLite</div>', unsafe_allow_html=True)
            with f3:
                if st.button("Làm mới", key="v30_refresh", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            ov = get_dashboard_overview(days=days_val)
            kb = get_knowledge_base_stats()
            hl = get_system_health_real()

            def _delta_str(pct, period_val=None, prefix="Trong kỳ: "):
                if pct is not None:
                    sign = "+" if pct >= 0 else ""
                    return f"{sign}{pct:.1f}% so với kỳ trước"
                if period_val is not None:
                    return f"{prefix}{period_val}"
                return "Chưa có dữ liệu kỳ trước"

            # ── KHU VỰC 1: TỔNG QUAN CHỈ SỐ (6 KPI CARDS) ──
            total_u = ov["total_users"]
            total_c = ov["total_conversations"]
            total_q = ov["total_questions"]
            total_a = ov["total_answers"]
            active_u = ov["active_chat_users"]
            unans_cnt = ov["unanswered_count"]

            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);gap:14px;margin-bottom:18px;">'
                f'<div class="v30-mini v30-dash-kpi v30-kpi-crimson"><div class="v30-mini-lbl">{_lucide("users", 15, "#ffe4e6")} Tổng người dùng</div><div class="v30-mini-val">{total_u}</div>'
                f'<div class="v30-mini-foot"><span>{_delta_str(ov.get("delta_users_pct"), ov.get("period_new_users", 0), "Mới kỳ này: ")}</span></div></div>'
                f'<div class="v30-mini v30-dash-kpi"><div class="v30-mini-lbl">{_lucide("message", 15, "#60a5fa")} Tổng hội thoại</div><div class="v30-mini-val">{total_c}</div>'
                f'<div class="v30-mini-foot"><span>{_delta_str(ov.get("delta_convs_pct"), ov.get("period_conversations", 0))}</span></div></div>'
                f'<div class="v30-mini v30-dash-kpi"><div class="v30-mini-lbl">{_lucide("activity", 15, "#34d399")} Tổng câu hỏi</div><div class="v30-mini-val">{total_q}</div>'
                f'<div class="v30-mini-foot"><span>{_delta_str(ov.get("delta_questions_pct"), ov.get("period_questions", 0))}</span></div></div>'
                f'<div class="v30-mini v30-dash-kpi"><div class="v30-mini-lbl">{_lucide("sparkles", 15, "#e6cb75")} Tổng phản hồi</div><div class="v30-mini-val">{total_a}</div>'
                f'<div class="v30-mini-foot"><span>{_delta_str(ov.get("delta_answers_pct"), ov.get("period_answers", 0))}</span></div></div>'
                f'<div class="v30-mini v30-dash-kpi"><div class="v30-mini-lbl">{_lucide("check", 15, "#34d399")} User hoạt động</div><div class="v30-mini-val">{active_u}</div>'
                f'<div class="v30-mini-foot"><span>{_delta_str(ov.get("delta_active_users_pct"), ov.get("active_users", 0), "Đang mở: ")}</span></div></div>'
                f'<div class="v30-mini v30-dash-kpi"><div class="v30-mini-lbl">{_lucide("alert", 15, "#fca5a5")} Chưa giải đáp</div><div class="v30-mini-val">{unans_cnt}</div>'
                f'<div class="v30-mini-foot" style="color:{"#fca5a5" if unans_cnt > 0 else "#6ee7b7"};"><span>{_delta_str(ov.get("delta_unanswered_pct"), ov.get("period_unanswered", 0))}</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            # ── KHU VỰC 2: PHÂN TÍCH HOẠT ĐỘNG HỘI THOẠI (68% LINE / 32% DONUT) ──
            c_left, c_right = st.columns([6.7, 3.3], gap="medium")
            with c_left:
                st.markdown(
                    f'<div class="v30-card">'
                    f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Phân tích hoạt động hội thoại ({html.escape(days_label)})</span>'
                    f'<span class="v30-badge">{ov.get("period_questions", 0)} câu hỏi • {ov.get("period_answers", 0)} phản hồi • {ov.get("period_conversations", 0)} phiên</span></div>'
                    f'{_svg_v30_area_chart(ov.get("daily_series", []))}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            with c_right:
                st.markdown(
                    f'<div class="v30-card">'
                    f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("compass", 15, "#e6cb75")} Chủ đề du lịch quan tâm</span>'
                    f'<span class="v30-badge-gold v30-badge">{html.escape(days_label)}</span></div>'
                    f'{_svg_v30_topic_donut(ov.get("categories", []))}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            # ── KHU VỰC 3 (CHẤT LƯỢNG PHẢN HỒI) & KHU VỰC 4 (GIÁM SÁT TRUY XUẤT TRI THỨC) ──
            q_col, r_col = st.columns([4.6, 5.4], gap="medium")
            succ_cnt = int(ov.get("success_answers", 0))
            nf_cnt = int(ov.get("not_found_answers", 0))
            err_cnt = int(ov.get("error_answers", 0))
            lat_val = ov.get("avg_latency_ms")
            lat_txt = f"{lat_val:.1f} ms" if lat_val is not None else "Chưa có log"
            denom = max(succ_cnt + nf_cnt + err_cnt, 1)
            w_s = int(succ_cnt * 100 / denom) if (succ_cnt + nf_cnt + err_cnt) > 0 else 0
            w_nf = int(nf_cnt * 100 / denom) if (succ_cnt + nf_cnt + err_cnt) > 0 else 0
            w_e = max(0, 100 - w_s - w_nf) if (succ_cnt + nf_cnt + err_cnt) > 0 else 0

            with q_col:
                st.markdown(
                    f'<div class="v30-card">'
                    f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("check", 15, "#34d399")} Chất lượng phản hồi chatbot</span>'
                    f'<span class="v30-badge">{total_a} phản hồi</span></div>'
                    f'<div class="v30-mini-grid" style="margin-bottom:10px;">'
                    f'<div class="v30-mini" style="padding:10px 12px;"><div class="v30-mini-lbl">Xử lý thành công</div><div class="v30-mini-val" style="font-size:1.28rem;color:#34d399;">{succ_cnt}</div></div>'
                    f'<div class="v30-mini" style="padding:10px 12px;"><div class="v30-mini-lbl">Không tìm thấy dữ liệu</div><div class="v30-mini-val" style="font-size:1.28rem;color:#e6cb75;">{nf_cnt}</div></div>'
                    f'<div class="v30-mini" style="padding:10px 12px;"><div class="v30-mini-lbl">Xảy ra lỗi</div><div class="v30-mini-val" style="font-size:1.28rem;color:#fca5a5;">{err_cnt}</div></div>'
                    f'<div class="v30-mini" style="padding:10px 12px;"><div class="v30-mini-lbl">Phản hồi trung bình</div><div class="v30-mini-val" style="font-size:1.28rem;">{lat_txt}</div></div>'
                    f'</div>'
                    f'<div style="font-size:0.73rem;color:rgba(220,235,228,0.72);margin-bottom:5px;">Tỷ trọng trạng thái phản hồi thực tế</div>'
                    f'<div style="display:flex;height:9px;border-radius:999px;overflow:hidden;background:rgba(255,255,255,0.08);">'
                    f'<div style="width:{w_s}%;background:#34d399;"></div>'
                    f'<div style="width:{w_nf}%;background:#e6cb75;"></div>'
                    f'<div style="width:{w_e}%;background:#f87171;"></div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            with r_col:
                ret_ready = bool(hl.get("faiss_ok") and kb.get("train_count", 0) > 0)
                total_kb_records = int(kb.get("train_count", 0)) + int(kb.get("test_count", 0))
                kb_cats = list((kb.get("categories") or {}).items())[:4]
                max_kbc = max([c for _, c in kb_cats] + [1])
                kb_bars_html = "".join(
                    f'<div style="margin-bottom:6px;">'
                    f'<div style="display:flex;justify-content:space-between;font-size:0.73rem;">'
                    f'<span style="color:#F3F8F5;">{html.escape(str(cname))}</span>'
                    f'<span style="color:#e6cb75;font-weight:700;">{ccnt}</span></div>'
                    f'<div class="v30-bar-track"><div class="v30-bar-fill" style="width:{max(10, int(ccnt*100/max_kbc))}%;"></div></div>'
                    f'</div>'
                    for cname, ccnt in kb_cats
                ) or '<div class="v30-kpi-sub">Chưa có phân bố danh mục tri thức.</div>'
                st.markdown(
                    f'<div class="v30-card">'
                    f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Giám sát hệ thống truy xuất tri thức</span>'
                    f'<span class="v30-badge {"" if ret_ready else "v30-badge-red"}">{"Hoạt động ổn định" if ret_ready else "Chưa sẵn sàng"}</span></div>'
                    f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:10px;">'
                    f'<div class="v30-mini" style="padding:8px 10px;"><div class="v30-mini-lbl">Bản ghi tri thức</div><div class="v30-mini-val" style="font-size:1.15rem;">{total_kb_records}</div><div class="v30-kpi-sub" style="font-size:0.66rem;">{kb.get("unique_destinations", 0)} điểm đến</div></div>'
                    f'<div class="v30-mini" style="padding:8px 10px;"><div class="v30-mini-lbl">Truy xuất đạt</div><div class="v30-mini-val" style="font-size:1.15rem;color:#34d399;">{succ_cnt}</div><div class="v30-kpi-sub" style="font-size:0.66rem;">Có kết quả</div></div>'
                    f'<div class="v30-mini" style="padding:8px 10px;"><div class="v30-mini-lbl">Không thấy KQ</div><div class="v30-mini-val" style="font-size:1.15rem;color:#e6cb75;">{nf_cnt}</div><div class="v30-kpi-sub" style="font-size:0.66rem;">Ngoài phạm vi</div></div>'
                    f'<div class="v30-mini" style="padding:8px 10px;"><div class="v30-mini-lbl">Truy xuất TB</div><div class="v30-mini-val" style="font-size:1.15rem;">{lat_txt}</div><div class="v30-kpi-sub" style="font-size:0.66rem;">Thời gian xử lý</div></div>'
                    f'</div>'
                    f'{kb_bars_html}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                l1, l2 = st.columns(2, gap="small")
                with l1:
                    if st.button("Xem Kho tri thức", key="v30_go_kb", use_container_width=True):
                        st.session_state.admin_nav = "knowledge"
                        st.rerun()
                with l2:
                    if st.button("Xem Giám sát AI", key="v30_go_rag", use_container_width=True):
                        st.session_state.admin_nav = "rag"
                        st.rerun()

            # ── KHU VỰC 5: HOẠT ĐỘNG GẦN ĐÂY (ACTIVITY FEED + LIÊN KẾT CHI TIẾT) ──
            feed = []
            for u_ev in ov.get("recent_users", []):
                feed.append((str(u_ev.get("created_at", "")), "Đăng ký mới", f"{u_ev.get('full_name','')} ({u_ev.get('email','')})", "#60a5fa"))
            for c_ev in ov.get("recent_convs", []):
                feed.append((str(c_ev.get("created_at", "")), "Hội thoại mới", f"{c_ev.get('title','')}", "#e6cb75"))
            for m_ev in ov.get("recent_messages", []):
                ts = str(m_ev.get("created_at", ""))
                if m_ev.get("role") == "user":
                    feed.append((ts, "Câu hỏi mới", str(m_ev.get("content", "")), "#34d399"))
                elif m_ev.get("status") != "success":
                    feed.append((ts, "Chưa giải đáp", str(m_ev.get("content", "")), "#fca5a5"))
                else:
                    dest_lbl = f" [{m_ev.get('destination')}]" if m_ev.get("destination") else ""
                    feed.append((ts, "Chatbot phản hồi", f"{str(m_ev.get('content', ''))}{dest_lbl}", "#6ee7b7"))
            feed.sort(key=lambda x: x[0], reverse=True)
            feed_items = feed[:7]

            feed_html = "".join(
                f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                f'<div style="display:flex;align-items:center;gap:10px;min-width:0;flex:1;">'
                f'<span style="width:8px;height:8px;border-radius:50%;background:{col};flex-shrink:0;"></span>'
                f'<span class="v30-badge" style="border-color:{col}55;color:{col};background:rgba(255,255,255,0.05);flex-shrink:0;">{html.escape(kind)}</span>'
                f'<span style="font-size:0.80rem;color:#F3F8F5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{html.escape(txt[:85])}</span>'
                f'</div>'
                f'<span style="font-size:0.71rem;color:rgba(220,235,228,0.62);margin-left:10px;flex-shrink:0;">{html.escape(ts[5:16] if len(ts)>=16 else ts)}</span>'
                f'</div>'
                for ts, kind, txt, col in feed_items
            ) or '<div class="v30-kpi-sub">Chưa có hoạt động nào được ghi nhận.</div>'

            st.markdown(
                f'<div class="v30-card">'
                f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 15, "#e6cb75")} Hoạt động gần đây</span>'
                f'<span class="v30-badge">Cập nhật {html.escape(ov.get("fetched_at",""))}</span></div>'
                f'{feed_html}'
                f'</div>',
                unsafe_allow_html=True,
            )
            j1, j2, j3 = st.columns(3, gap="small")
            with j1:
                if st.button("Chi tiết Người dùng", key="v30_go_users", use_container_width=True):
                    st.session_state.admin_nav = "users"
                    st.rerun()
            with j2:
                if st.button("Chi tiết Hội thoại", key="v30_go_conv", use_container_width=True):
                    st.session_state.admin_nav = "conversations"
                    st.rerun()
            with j3:
                if st.button("Xem Chưa giải đáp", key="v30_go_unans", use_container_width=True):
                    st.session_state.admin_nav = "unanswered"
                    st.rerun()

        # =====================================================================
        # PAGE 2: QUẢN LÝ NGƯỜI DÙNG (HOÀN THIỆN A-E: CRUD, RBAC, HOẠT ĐỘNG, EXPORT, BULK)
        # =====================================================================
        elif nav == "users":
            from datetime import timedelta
            try:
                users = get_users_enriched()
            except Exception as exc:
                st.error(f"Không thể tải danh sách người dùng từ CSDL: {exc}")
                users = []

            total_u = len(users)
            admin_cnt = sum(1 for u in users if u.get("role") == "admin")
            active_cnt = sum(1 for u in users if int(u.get("is_active", 1)) == 1)
            locked_cnt = total_u - active_cnt

            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(4,1fr);">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">Tổng tài khoản</div><div class="v30-mini-val">{total_u}</div><div class="v30-mini-foot"><span>Nguồn SQLite users</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">Quản trị viên</div><div class="v30-mini-val">{admin_cnt}</div><div class="v30-mini-foot"><span>Bảo vệ Admin cuối</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">Đang hoạt động</div><div class="v30-mini-val" style="color:#34d399;">{active_cnt}</div><div class="v30-mini-foot"><span>Trạng thái mở</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">Đang bị khóa</div><div class="v30-mini-val" style="color:{"#fca5a5" if locked_cnt>0 else "#F3F8F5"};">{locked_cnt}</div><div class="v30-mini-foot"><span>Kiểm soát Backend</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            # Action bar: Sub-view switcher + Refresh + Export CSV (zero emoji)
            u_tabs = ["Danh sách & Quản lý", "Hoạt động người dùng", "Tài khoản mới"]
            if st.session_state.get("adm_u_subview") not in u_tabs:
                st.session_state.adm_u_subview = u_tabs[0]
            tb1, tb2, tb3 = st.columns([5.8, 2.1, 2.1], gap="small")
            with tb1:
                u_subview = st.radio(
                    "Phân khu quản lý người dùng",
                    u_tabs,
                    index=u_tabs.index(st.session_state.adm_u_subview),
                    horizontal=True,
                    label_visibility="collapsed",
                )
                st.session_state.adm_u_subview = u_subview
            with tb2:
                if st.button("Làm mới", key="u_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()
            with tb3:
                export_df = pd.DataFrame([
                    {
                        "ID": u.get("id"),
                        "Họ tên": u.get("full_name"),
                        "Email": u.get("email"),
                        "Vai trò": u.get("role"),
                        "Trạng thái": "Hoạt động" if int(u.get("is_active", 1)) == 1 else "Đã khóa",
                        "Xác thực": u.get("auth_provider", "local"),
                        "Số hội thoại": u.get("conv_count", 0),
                        "Số câu hỏi": u.get("question_count", 0),
                        "Ngày đăng ký": u.get("created_at"),
                        "Hoạt động gần nhất": u.get("last_activity"),
                    }
                    for u in users
                ])
                csv_bytes = export_df.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "Xuất CSV",
                    data=csv_bytes,
                    file_name=f"danh_sach_nguoi_dung_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            # ── SUBVIEW 1: DANH SÁCH, LỌC KẾT HỢP, SẮP XẾP, PHÂN TRANG, CRUD, RBAC & BULK ──
            if u_subview == "Danh sách & Quản lý":
                with st.expander("Tạo tài khoản mới"):
                    with st.form("u_create_form", clear_on_submit=True):
                        cf1, cf2 = st.columns(2)
                        with cf1:
                            new_u_name = st.text_input("Họ và tên *", placeholder="VD: Nguyễn Văn A")
                            new_u_email = st.text_input("Email đăng nhập *", placeholder="VD: user@gmail.com")
                        with cf2:
                            new_u_pw = st.text_input("Mật khẩu (>= 6 ký tự) *", type="password")
                            new_u_role = st.selectbox("Vai trò", ["user", "admin"])
                        sub_create = st.form_submit_button("Tạo tài khoản", type="primary")
                        if sub_create:
                            with st.spinner("Đang tạo tài khoản..."):
                                ok_c, msg_c = safe_create_user(verified_user, new_u_email, new_u_name, new_u_pw, new_u_role)
                            if ok_c:
                                st.cache_data.clear()
                                st.success(msg_c)
                                st.rerun()
                            else:
                                st.error(msg_c)

                # Spacious 2-Row Filter Bar (zero truncated labels)
                f1, f2, f3, f4 = st.columns([3.4, 2.1, 2.3, 2.2], gap="small")
                with f1:
                    search_u = st.text_input("Tìm kiếm", placeholder="Tìm tên, email hoặc ID...", label_visibility="collapsed", key="u_search")
                with f2:
                    role_filter = st.selectbox("Vai trò", ["Mọi vai trò", "admin", "user"], label_visibility="collapsed", key="u_role_f")
                with f3:
                    status_filter = st.selectbox("Trạng thái", ["Mọi trạng thái", "Hoạt động", "Đã khóa"], label_visibility="collapsed", key="u_stat_f")
                with f4:
                    reg_days_map = {"Mọi ngày ĐK": 0, "Hôm nay": 1, "7 ngày qua": 7, "30 ngày qua": 30, "90 ngày qua": 90}
                    reg_lbl = st.selectbox("Ngày đăng ký", list(reg_days_map.keys()), label_visibility="collapsed", key="u_reg_f")
                    reg_days = reg_days_map[reg_lbl]

                since_reg = (datetime.now() - timedelta(days=reg_days)).strftime("%Y-%m-%d 00:00:00") if reg_days > 0 else ""
                q_low = (search_u or "").strip().lower()
                filtered = [
                    u for u in users
                    if (
                        not q_low
                        or q_low in str(u.get("email", "")).lower()
                        or q_low in str(u.get("full_name", "")).lower()
                        or q_low == str(u.get("id", ""))
                    )
                    and (role_filter == "Mọi vai trò" or u.get("role") == role_filter)
                    and (
                        status_filter == "Mọi trạng thái"
                        or (status_filter == "Hoạt động" and int(u.get("is_active", 1)) == 1)
                        or (status_filter == "Đã khóa" and int(u.get("is_active", 1)) == 0)
                    )
                    and (not since_reg or str(u.get("created_at", "")) >= since_reg)
                ]

                # Sort + Pagination row
                pg0, pg1, pg2, pg3 = st.columns([3.0, 2.8, 2.2, 2.0], gap="small")
                with pg0:
                    st.markdown(f'<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.75);">Hiển thị <b>{len(filtered)}</b> / {total_u} tài khoản</div>', unsafe_allow_html=True)
                with pg1:
                    sort_opt = st.selectbox(
                        "Sắp xếp",
                        ["Ngày ĐK (mới nhất)", "Ngày ĐK (cũ nhất)", "Hoạt động gần nhất", "Nhiều hội thoại nhất"],
                        label_visibility="collapsed",
                        key="u_sort_f",
                    )
                if sort_opt == "Ngày ĐK (mới nhất)":
                    filtered.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
                elif sort_opt == "Ngày ĐK (cũ nhất)":
                    filtered.sort(key=lambda x: str(x.get("created_at", "")))
                elif sort_opt == "Hoạt động gần nhất":
                    filtered.sort(key=lambda x: str(x.get("last_activity", "")), reverse=True)
                elif sort_opt == "Nhiều hội thoại nhất":
                    filtered.sort(key=lambda x: int(x.get("conv_count", 0)), reverse=True)
                with pg2:
                    u_page_size = st.selectbox("Số dòng", [5, 10, 20], index=1, label_visibility="collapsed", format_func=lambda n: f"{n} dòng", key="u_pg_size")
                u_total_pages = max(1, (len(filtered) + u_page_size - 1) // u_page_size)
                with pg3:
                    u_cur_page = st.number_input("Trang", min_value=1, max_value=u_total_pages, value=1, step=1, label_visibility="collapsed", key="u_pg_num")
                paged_users = filtered[(int(u_cur_page) - 1) * u_page_size : int(u_cur_page) * u_page_size]

                c_list, c_detail = st.columns([5.5, 4.5], gap="medium")
                email_list = [u["email"] for u in paged_users]
                if email_list and st.session_state.get("adm_focus_user_email") not in email_list:
                    st.session_state["adm_focus_user_email"] = email_list[0]
                sel_email = st.session_state.get("adm_focus_user_email") if email_list else None

                with c_list:
                    st.markdown(
                        f'<div class="v30-card" style="padding:12px 16px;margin-bottom:8px;"><div class="v30-card-hd" style="margin:0;">'
                        f'<span class="v30-card-title">{_lucide("users", 15, "#e6cb75")} Danh sách người dùng ({len(filtered)}) • Nhấn vào dòng để xem chi tiết</span>'
                        f'<span class="v30-badge">Trang {int(u_cur_page)}/{u_total_pages}</span></div></div>',
                        unsafe_allow_html=True,
                    )
                    if paged_users:
                        for u in paged_users:
                            is_sel_u = (u["email"] == sel_email)
                            st_txt = "Hoạt động" if int(u.get("is_active", 1)) == 1 else "Đã khóa"
                            row_lbl = f"#{u.get('id','')} • {u.get('full_name','')}  [{str(u.get('role','user')).upper()} • {st_txt}]\n{u.get('email','')} • ĐK: {str(u.get('created_at',''))[:10]} • {u.get('conv_count',0)} phiên / {u.get('question_count',0)} câu hỏi"
                            if st.button(row_lbl, key=f"pick_user_{u['id']}", use_container_width=True, type="primary" if is_sel_u else "secondary"):
                                st.session_state["adm_focus_user_email"] = u["email"]
                                st.rerun()
                    else:
                        st.markdown('<div class="v30-card" style="padding:18px;text-align:center;font-size:0.82rem;color:rgba(220,235,228,0.65);">Không có tài khoản nào khớp điều kiện lọc.</div>', unsafe_allow_html=True)

                    # Safe Bulk Actions (with confirmation, skips self & protects last admin)
                    if paged_users:
                        with st.expander("Thao tác hàng loạt an toàn (Khóa / Mở khóa)"):
                            bulk_opts = {f"#{u['id']} — {u['email']} ({u['role']})": u["id"] for u in paged_users}
                            bulk_sel = st.multiselect("Chọn nhiều tài khoản", list(bulk_opts.keys()), key="u_bulk_sel")
                            bulk_confirm = st.checkbox("Tôi xác nhận thực hiện thao tác trạng thái hàng loạt (hệ thống tự bảo vệ Admin cuối cùng)", key="u_bulk_ok")
                            bc1, bc2 = st.columns(2)
                            with bc1:
                                if st.button("Khóa đã chọn", key="u_bulk_lock", disabled=not (bulk_sel and bulk_confirm), use_container_width=True):
                                    with st.spinner("Đang xử lý hàng loạt..."):
                                        ok_b, msg_b = safe_bulk_toggle_status(verified_user, [bulk_opts[k] for k in bulk_sel], False)
                                    if ok_b:
                                        st.cache_data.clear()
                                        st.success(msg_b)
                                        st.rerun()
                                    else:
                                        st.error(msg_b)
                            with bc2:
                                if st.button("Mở khóa đã chọn", key="u_bulk_unlock", disabled=not (bulk_sel and bulk_confirm), use_container_width=True, type="primary"):
                                    with st.spinner("Đang xử lý hàng loạt..."):
                                        ok_b, msg_b = safe_bulk_toggle_status(verified_user, [bulk_opts[k] for k in bulk_sel], True)
                                    if ok_b:
                                        st.cache_data.clear()
                                        st.success(msg_b)
                                        st.rerun()
                                    else:
                                        st.error(msg_b)

                with c_detail:
                    if paged_users and sel_email:
                        sel_user = next(u for u in paged_users if u["email"] == sel_email)
                        cur_act = int(sel_user.get("is_active", 1)) == 1
                        is_self = int(sel_user["id"]) == int(verified_user["id"])
                        active_admins = sum(1 for u in users if u.get("role") == "admin" and int(u.get("is_active", 1)) == 1)
                        is_last_admin = sel_user.get("role") == "admin" and cur_act and active_admins <= 1
                        u_is_adm = (sel_user.get("role") == "admin")
                        u_initial = (str(sel_user.get("full_name") or sel_user.get("email") or "U").strip()[:1] or "U").upper()
                        flash_cls = " rbac-flash-ok" if st.session_state.pop("adm_last_role_flash", None) == sel_user["id"] else ""

                        _perm_icons = [("Dashboard", "grid"), ("Quản lý người dùng", "users"), ("Quản lý hội thoại", "chat"), ("Câu hỏi chưa giải đáp", "alert"), ("Quản lý kho tri thức", "book"), ("Giám sát Chatbot AI", "cpu"), ("Nhật ký & Bảo mật", "shield")]
                        u_perm_rows = "".join(
                            f'<div class="rbac-perm-row" style="padding:7px 10px;animation-delay:{i*25}ms;">'
                            f'<div style="display:flex;align-items:center;gap:8px;font-size:0.75rem;color:#F3F8F5;">{_lucide(ic, 13, "#34d399" if u_is_adm else "rgba(220,235,228,0.45)")}<span>{lbl}</span></div>'
                            f'<span class="rbac-switch {"on" if u_is_adm else "off"}"><span class="rbac-switch-thumb"></span></span></div>'
                            for i, (lbl, ic) in enumerate(_perm_icons)
                        )

                        st.markdown(
                            f'<div class="v30-card{flash_cls}">'
                            f'<div class="v30-card-hd"><div style="display:flex;align-items:center;gap:10px;">'
                            f'<div class="rbac-avatar-ring"><div class="rbac-avatar-inner">{html.escape(u_initial)}</div></div>'
                            f'<div><div class="v30-card-title" style="margin:0;">{html.escape(str(sel_user.get("full_name","")))}</div>'
                            f'<div style="font-size:0.72rem;color:#e6cb75;">{html.escape(str(sel_user.get("email","")))}</div></div></div>'
                            f'<span class="v30-badge {"v30-badge-red" if not cur_act else ""}">{"Hoạt động" if cur_act else "Đã khóa"}</span></div>'
                            f'<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px;">'
                            f'<span class="rbac-pill {"granted" if u_is_adm else "denied"}">{_lucide("shield" if u_is_adm else "users", 11, "#34d399" if u_is_adm else "#fca5a5")} {html.escape(str(sel_user.get("role","user")).upper())}</span>'
                            f'<span class="v30-badge v30-badge-neutral">ID #{sel_user.get("id","")}</span>'
                            f'<span class="v30-badge v30-badge-neutral">{sel_user.get("conv_count",0)} hội thoại • {sel_user.get("question_count",0)} câu hỏi</span></div>'
                            f'<div class="v30-kpi-sub">Đăng ký: {html.escape(str(sel_user.get("created_at",""))[:16])} • Hoạt động cuối: {html.escape(str(sel_user.get("last_activity",""))[:16])}</div>'
                            f'<details class="rbac-accordion"><summary><span>{_lucide("lock", 13, "#e6cb75")} Quyền hạn hiện hành ({7 if u_is_adm else 0}/7 phân khu Admin)</span><span style="font-size:0.70rem;opacity:0.75;">Mở rộng</span></summary>'
                            f'<div class="rbac-acc-body">{u_perm_rows}</div></details>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                        # Edit allowed profile info (full_name)
                        with st.expander("Chỉnh sửa thông tin tài khoản"):
                            edit_name = st.text_input("Họ tên hiển thị", value=str(sel_user.get("full_name", "")), key=f"u_edit_name_{sel_user['id']}")
                            if st.button("Lưu thông tin", key=f"u_save_name_{sel_user['id']}", type="primary"):
                                with st.spinner("Đang lưu..."):
                                    ok_e, msg_e = safe_update_user_profile(verified_user, sel_user["id"], sel_user["email"], edit_name)
                                if ok_e:
                                    st.cache_data.clear()
                                    st.success(msg_e)
                                    st.rerun()
                                else:
                                    st.error(msg_e)

                        # Role & Status with explicit confirmation (fade+scale glass box)
                        st.markdown(
                            '<div class="rbac-confirm-box"><div style="font-size:0.74rem;font-weight:700;color:#fca5a5;">'
                            f'{_lucide("alert", 13, "#fca5a5")} Thao tác phân quyền & trạng thái (Xác nhận Backend RBAC)</div></div>',
                            unsafe_allow_html=True,
                        )
                        confirm_action = st.checkbox(
                            f"Xác nhận thao tác quyền/trạng thái trên {sel_user['email']}",
                            key=f"u_confirm_{sel_user['id']}",
                        )
                        a1, a2 = st.columns(2)
                        with a1:
                            if st.button(
                                "Khóa tài khoản" if cur_act else "Mở khóa",
                                key="v30_lock",
                                disabled=is_self or (cur_act and is_last_admin) or not confirm_action,
                                use_container_width=True,
                            ):
                                with st.spinner("Đang cập nhật trạng thái..."):
                                    ok, msg = safe_toggle_user_status(verified_user, sel_user["id"], sel_user["email"], not cur_act)
                                if ok:
                                    st.session_state.adm_last_role_flash = sel_user["id"]
                                    st.cache_data.clear()
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        with a2:
                            new_role = "user" if sel_user.get("role") == "admin" else "admin"
                            if st.button(
                                f"Đổi {new_role.upper()}",
                                key="v30_role",
                                disabled=is_self or is_last_admin or not confirm_action,
                                use_container_width=True,
                                type="primary",
                            ):
                                with st.spinner("Đang cập nhật quyền..."):
                                    ok, msg = safe_update_user_role(verified_user, sel_user["id"], sel_user["email"], new_role)
                                if ok:
                                    st.session_state.adm_last_role_flash = sel_user["id"]
                                    st.cache_data.clear()
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        if is_self or is_last_admin:
                            st.caption("Đã kích hoạt bảo vệ Backend: không thể tự khóa hoặc hạ quyền Quản trị viên cuối cùng.")

                        with st.expander("Đặt lại mật khẩu mới"):
                            npw = st.text_input("Mật khẩu mới (>= 6 ký tự)", type="password", key=f"v30_npw_{sel_user['id']}")
                            if st.button("Cập nhật mật khẩu", key=f"v30_save_pw_{sel_user['id']}", type="primary"):
                                with st.spinner("Đang băm PBKDF2 & lưu..."):
                                    ok, msg = safe_reset_user_password(verified_user, sel_user["id"], sel_user["email"], npw)
                                if ok:
                                    st.success(msg)
                                else:
                                    st.error(msg)

            # ── SUBVIEW 2: HOẠT ĐỘNG NGƯỜI DÙNG (LIÊN KẾT user_id & conversation_id) ──
            elif u_subview == "Hoạt động người dùng":
                if not users:
                    st.markdown('<div class="v30-card">Chưa có người dùng nào trong hệ thống.</div>', unsafe_allow_html=True)
                else:
                    ua1, ua2 = st.columns([6.5, 3.5], gap="small")
                    u_emails = [u["email"] for u in users]
                    def_idx = u_emails.index(st.session_state["adm_focus_user_email"]) if st.session_state.get("adm_focus_user_email") in u_emails else 0
                    with ua1:
                        act_email = st.selectbox("Chọn người dùng theo dõi hoạt động", u_emails, index=def_idx, key="u_act_sel")
                    with ua2:
                        act_days_map = {"Tất cả thời gian": 0, "Hôm nay": 1, "7 ngày qua": 7, "30 ngày qua": 30, "90 ngày qua": 90}
                        act_days_lbl = st.selectbox("Lọc thời gian hội thoại", list(act_days_map.keys()), key="u_act_days")
                    act_user = next(u for u in users if u["email"] == act_email)
                    u_convs = get_user_conversations_by_id(act_user["id"], days=act_days_map[act_days_lbl])

                    st.markdown(
                        f'<div class="v30-mini-grid" style="grid-template-columns:repeat(3,1fr);">'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">Tổng hội thoại (user_id #{act_user["id"]})</div><div class="v30-mini-val">{act_user.get("conv_count",0)}</div><div class="v30-mini-foot"><span>Trong bộ lọc: {len(u_convs)}</span></div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">Tổng câu hỏi đã gửi</div><div class="v30-mini-val">{act_user.get("question_count",0)}</div><div class="v30-mini-foot"><span>Chỉ đếm tin User</span></div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">Hoạt động gần nhất</div><div class="v30-mini-val" style="font-size:1.12rem;">{html.escape(str(act_user.get("last_activity","Chưa có"))[:16])}</div><div class="v30-mini-foot"><span>{html.escape(act_email)}</span></div></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    ac_l, ac_r = st.columns([4.2, 5.8], gap="medium")
                    with ac_l:
                        if u_convs:
                            c_opts = {f"{c['title'][:40]} ({c['q_count']} câu hỏi)": c["id"] for c in u_convs}
                            sel_clbl = st.radio(f"Hội thoại của {act_email}", list(c_opts.keys()), label_visibility="collapsed", key="u_act_conv_rad")
                            sel_cid = c_opts[sel_clbl]
                        else:
                            sel_cid = None
                            st.markdown('<div class="v30-card">Người dùng này chưa có hội thoại nào trong khoảng thời gian đã chọn.</div>', unsafe_allow_html=True)
                    with ac_r:
                        if sel_cid:
                            msgs = get_conversation_messages(sel_cid)
                            bubbles = ""
                            for m in msgs:
                                is_u = m.get("role") == "user"
                                bg = "rgba(230, 203, 117, 0.14)" if is_u else "rgba(52, 211, 153, 0.12)"
                                bd = "rgba(230, 203, 117, 0.34)" if is_u else "rgba(52, 211, 153, 0.28)"
                                who = f"User (#{m.get('user_id','')})" if is_u else f"Chatbot ({m.get('engine_time_ms',0):.0f} ms)"
                                bubbles += (
                                    f'<div style="background:{bg};border:1px solid {bd};border-radius:14px;padding:10px 12px;margin-bottom:8px;">'
                                    f'<div style="font-size:0.70rem;font-weight:700;color:#e6cb75;margin-bottom:4px;">{html.escape(who)} • {html.escape(str(m.get("created_at",""))[:16])}</div>'
                                    f'<div style="font-size:0.82rem;color:#F3F8F5;white-space:pre-wrap;">{html.escape(str(m.get("content",""))[:700])}</div>'
                                    f'</div>'
                                )
                            st.markdown(
                                f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("message", 15, "#34d399")} Nội dung hội thoại</span>'
                                f'<span class="v30-badge">conv_id: {html.escape(str(sel_cid)[:18])}</span></div>{bubbles}</div>',
                                unsafe_allow_html=True,
                            )

            # ── SUBVIEW 3: TÀI KHOẢN MỚI ──
            elif u_subview == "Tài khoản mới":
                nf1, nf2 = st.columns([6.0, 4.0], gap="small")
                with nf1:
                    new_q = st.text_input("Tìm tài khoản mới", placeholder="Tìm theo tên hoặc email...", label_visibility="collapsed", key="u_new_q")
                with nf2:
                    new_days_map = {"Hôm nay": 1, "7 ngày qua": 7, "30 ngày qua": 30, "Tất cả": 0}
                    new_dlbl = st.selectbox("Khoảng thời gian đăng ký", list(new_days_map.keys()), index=2, label_visibility="collapsed", key="u_new_days")
                ndays = new_days_map[new_dlbl]
                since_n = (datetime.now() - timedelta(days=ndays)).strftime("%Y-%m-%d 00:00:00") if ndays > 0 else ""
                new_users = [
                    u for u in users
                    if (not since_n or str(u.get("created_at", "")) >= since_n)
                    and (not new_q.strip() or new_q.strip().lower() in str(u.get("email", "")).lower() or new_q.strip().lower() in str(u.get("full_name", "")).lower())
                ]
                new_users.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
                n_rows = "".join(
                    f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                    f'<div><div style="font-size:0.84rem;font-weight:700;color:#fff;">#{u.get("id","")} • {html.escape(str(u.get("full_name","")))}</div>'
                    f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.68);">{html.escape(str(u.get("email","")))} • Đăng ký: {html.escape(str(u.get("created_at",""))[:16])}</div></div>'
                    f'<div style="display:flex;gap:6px;align-items:center;">'
                    f'<span class="v30-badge">{html.escape(str(u.get("auth_provider","local")).upper())}</span>'
                    f'<span class="v30-badge {"v30-badge-gold" if u.get("role")=="admin" else ""}">{html.escape(str(u.get("role","user")).upper())}</span>'
                    f'</div></div>'
                    for u in new_users
                ) or '<div style="padding:18px;text-align:center;font-size:0.82rem;color:rgba(220,235,228,0.65);">Không có tài khoản đăng ký mới trong khoảng thời gian này.</div>'
                st.markdown(
                    f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("users", 15, "#e6cb75")} Tài khoản đăng ký gần đây ({len(new_users)})</span>'
                    f'<span class="v30-badge">{html.escape(new_dlbl)}</span></div>{n_rows}</div>',
                    unsafe_allow_html=True,
                )
                if new_users:
                    nc1, nc2 = st.columns([6.5, 3.5])
                    with nc1:
                        jump_email = st.selectbox("Chọn tài khoản mở quản lý", [u["email"] for u in new_users], label_visibility="collapsed", key="u_new_jump_sel")
                    with nc2:
                        if st.button("Mở quản lý tài khoản", key="u_new_jump_btn", use_container_width=True, type="primary"):
                            st.session_state["adm_focus_user_email"] = jump_email
                            st.session_state["adm_u_subview"] = "Danh sách & Quản lý"
                            st.rerun()

        # =====================================================================
        # PAGE 3: QUẢN LÝ HỘI THOẠI (6 KHU VỰC A-F: KPI, DANH SÁCH, CHI TIẾT, PHÂN TÍCH, CẦN CHÚ Ý, XUẤT & XÓA AN TOÀN)
        # =====================================================================
        elif nav == "conversations":
            # Global Time Filter Bar (updates KPIs & Analytics dynamically)
            ct1, ct2, ct3 = st.columns([2.6, 5.2, 2.2], gap="small")
            with ct1:
                c_time_map = {"Toàn bộ": 0, "Hôm nay": 1, "7 ngày": 7, "30 ngày": 30}
                c_time_lbl = st.selectbox("Khoảng thời gian hội thoại", list(c_time_map.keys()), index=0, label_visibility="collapsed", key="c_global_days")
                c_days = c_time_map[c_time_lbl]
            with ct2:
                st.markdown('<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.68);">Liên kết chặt chẽ user_id → conversation_id → messages • 100% Offline</div>', unsafe_allow_html=True)
            with ct3:
                if st.button("Làm mới", key="c_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            c_stats = get_conversation_module_stats(days=c_days)

            # ── KHU VỰC A: TỔNG QUAN HỘI THOẠI (6 KPI CARDS) ──
            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);margin-bottom:14px;">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("message", 12, "#60a5fa")} Tổng hội thoại</div><div class="v30-mini-val">{c_stats["total_conversations"]}</div><div class="v30-mini-foot"><span>{html.escape(c_time_lbl)}</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("activity", 12, "#34d399")} Câu hỏi User</div><div class="v30-mini-val">{c_stats["total_user_questions"]}</div><div class="v30-mini-foot"><span>Tin người dùng</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("sparkles", 12, "#e6cb75")} Phản hồi Bot</div><div class="v30-mini-val">{c_stats["total_bot_answers"]}</div><div class="v30-mini-foot"><span>Tin chatbot</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("users", 12, "#34d399")} User tham gia</div><div class="v30-mini-val">{c_stats["active_chat_users"]}</div><div class="v30-mini-foot"><span>user_id duy nhất</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("clock", 12, "#e6cb75")} Trong ngày</div><div class="v30-mini-val">{c_stats["today_conversations"]}</div><div class="v30-mini-foot"><span>Hội thoại hôm nay</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("alert", 12, "#fca5a5")} Cần chú ý</div><div class="v30-mini-val" style="color:{"#fca5a5" if c_stats["attention_conversations"]>0 else "#34d399"};">{c_stats["attention_conversations"]}</div><div class="v30-mini-foot"><span>Bất thường / Thiếu KQ</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            # Sub-view navigation
            c_tabs = ["Danh sách & Chi tiết", "Phân tích hội thoại", "Hội thoại cần chú ý"]
            if st.session_state.get("adm_c_subview") not in c_tabs:
                st.session_state.adm_c_subview = c_tabs[0]
            c_sub = st.radio(
                "Phân khu quản lý hội thoại",
                c_tabs,
                index=c_tabs.index(st.session_state.adm_c_subview),
                horizontal=True,
                label_visibility="collapsed",
                key="c_sub_radio",
            )
            st.session_state.adm_c_subview = c_sub

            # ── KHU VỰC B, C & F: DANH SÁCH, CHI TIẾT, XUẤT CSV & XÓA AN TOÀN ──
            if c_sub == "Danh sách & Chi tiết":
                all_u_emails = ["Tất cả"] + sorted({str(u.get("email", "")) for u in get_users_cached() if u.get("email")})
                all_topics = ["Tất cả"] + sorted({t for t, _ in c_stats.get("topic_distribution", [])})

                cf1, cf2, cf3, cf4 = st.columns([3.6, 2.2, 2.2, 2.0], gap="small")
                with cf1:
                    q_conv = st.text_input("Tìm hội thoại", placeholder="Tìm mã phiên, tên, email, ID hoặc nội dung (có/không dấu)...", label_visibility="collapsed", key="c_search_in")
                with cf2:
                    u_filt = st.selectbox("Người dùng", all_u_emails, label_visibility="collapsed", key="c_u_filt")
                with cf3:
                    topic_filt = st.selectbox("Chủ đề", all_topics, label_visibility="collapsed", key="c_topic_filt")
                with cf4:
                    st_filt = st.selectbox("Trạng thái", ["Tất cả", "Bình thường", "Cần chú ý", "Lỗi xử lý", "Gián đoạn"], label_visibility="collapsed", key="c_stat_filt")

                cp0, cp1, cp2, cp3, cp4 = st.columns([2.6, 2.2, 1.6, 1.6, 2.0], gap="small")
                with cp1:
                    sort_lbl = st.selectbox("Sắp xếp", ["Mới nhất trước", "Cũ nhất trước"], label_visibility="collapsed", key="c_sort_sel")
                    sort_ord = "oldest" if sort_lbl == "Cũ nhất trước" else "newest"
                with cp2:
                    c_pg_size = st.selectbox("Số dòng", [5, 10, 20], index=1, label_visibility="collapsed", format_func=lambda n: f"{n} dòng", key="c_pg_sz")

                # Query filtered & paginated conversations
                preview_rows, total_c, all_filtered_c = get_conversations_advanced(
                    page=1, page_size=c_pg_size, search=q_conv, user_filter=u_filt, days=c_days,
                    topic_filter=topic_filt, status_filter=st_filt, sort_order=sort_ord,
                )
                c_total_pages = max(1, (total_c + c_pg_size - 1) // c_pg_size)
                with cp3:
                    c_page = st.number_input("Trang", min_value=1, max_value=c_total_pages, value=1, step=1, label_visibility="collapsed", key="c_pg_num")
                if int(c_page) > 1:
                    convs, total_c, all_filtered_c = get_conversations_advanced(
                        page=int(c_page), page_size=c_pg_size, search=q_conv, user_filter=u_filt, days=c_days,
                        topic_filter=topic_filt, status_filter=st_filt, sort_order=sort_ord,
                    )
                else:
                    convs = preview_rows

                with cp0:
                    st.markdown(f'<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.75);">Hiển thị <b>{len(convs)}</b> / {total_c} hội thoại</div>', unsafe_allow_html=True)
                with cp4:
                    exp_c_df = pd.DataFrame([
                        {
                            "Mã hội thoại": r["id"],
                            "User ID": r["user_id"],
                            "Người dùng": r["full_name"],
                            "Email": r["user_email"],
                            "Chủ đề": r["topic"],
                            "Câu hỏi đầu tiên": r["first_question"],
                            "Tổng tin nhắn": r["msg_count"],
                            "Bắt đầu": r["created_at"],
                            "Hoạt động gần nhất": r["updated_at"],
                            "Trạng thái": r["conv_status"],
                        }
                        for r in all_filtered_c
                    ])
                    st.download_button(
                        "Xuất CSV",
                        data=exp_c_df.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"lich_su_hoi_thoai_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                        key="c_export_csv",
                    )

                left_c, right_c = st.columns([4.6, 5.4], gap="medium")
                c_ids = [c["id"] for c in convs]
                if c_ids and st.session_state.get("adm_focus_conv_id") not in c_ids:
                    st.session_state["adm_focus_conv_id"] = c_ids[0]
                chosen_id = st.session_state.get("adm_focus_conv_id") if c_ids else None

                with left_c:
                    if convs:
                        st.markdown(
                            f'<div class="v30-card" style="padding:12px 16px;margin-bottom:8px;"><div class="v30-card-hd" style="margin:0;">'
                            f'<span class="v30-card-title">{_lucide("message", 15, "#e6cb75")} Danh sách hội thoại ({total_c}) • Nhấn để xem</span>'
                            f'<span class="v30-badge">Trang {int(c_page)}/{c_total_pages}</span></div></div>',
                            unsafe_allow_html=True,
                        )
                        for c in convs:
                            is_sel_c = (c["id"] == chosen_id)
                            c_lbl = f"{str(c['first_question'])[:48]}  [{c['conv_status']}]\n{c['full_name']} ({c['user_email']}) • {c['msg_count']} tin • {c['topic']} • {str(c['updated_at'])[5:16]}"
                            if st.button(c_lbl, key=f"pick_conv_{c['id']}", use_container_width=True, type="primary" if is_sel_c else "secondary"):
                                st.session_state["adm_focus_conv_id"] = c["id"]
                                st.rerun()
                    else:
                        chosen_id = None
                        st.markdown(
                            f'<div class="v30-card" style="text-align:center;padding:30px;">'
                            f'<div style="margin-bottom:8px;">{_lucide("message", 28, "#e6cb75")}</div>'
                            f'<div style="font-size:0.9rem;font-weight:700;color:#fff;">Không có hội thoại phù hợp</div>'
                            f'<div class="v30-kpi-sub">Thử thay đổi từ khóa tìm kiếm hoặc bộ lọc thời gian/chủ đề.</div></div>',
                            unsafe_allow_html=True,
                        )

                with right_c:
                    if chosen_id:
                        ok_d, detail, err_d = get_conversation_detail_safe(verified_user, chosen_id)
                        if not ok_d or not detail:
                            st.error(err_d)
                        else:
                            # Header metadata + quick link to user profile
                            st.markdown(
                                f'<div class="v30-card">'
                                f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("message", 15, "#34d399")} Chi tiết hội thoại</span>'
                                f'<span class="v30-badge">{html.escape(detail["conv_status"])}</span></div>'
                                f'<div class="v30-kpi-sub">Mã hội thoại: <b style="color:#fff;">{html.escape(str(detail["id"]))}</b></div>'
                                f'<div class="v30-kpi-sub">Người dùng: <b style="color:#e6cb75;">{html.escape(str(detail["full_name"]))}</b> ({html.escape(str(detail["user_email"]))} • user_id #{detail["user_id"]})</div>'
                                f'<div class="v30-kpi-sub">Bắt đầu: {html.escape(str(detail["created_at"])[:16])} • Hoạt động cuối: {html.escape(str(detail["updated_at"])[:16])}</div>'
                                f'<div class="v30-kpi-sub">Lượt trao đổi: <b>{detail["q_count"]} câu hỏi / {detail["a_count"]} phản hồi</b> • Chủ đề: <b>{html.escape(detail["topic"])}</b></div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                            da1, da2 = st.columns(2, gap="small")
                            with da1:
                                if st.button("Xem hồ sơ người dùng", key="c_go_user_btn", use_container_width=True):
                                    st.session_state["adm_focus_user_email"] = detail["user_email"]
                                    st.session_state["adm_u_subview"] = "Danh sách & Quản lý"
                                    st.session_state.admin_nav = "users"
                                    st.rerun()
                            with da2:
                                if st.button("Quay lại đầu danh sách", key="c_back_list_btn", use_container_width=True):
                                    st.session_state.pop("adm_focus_conv_id", None)
                                    st.rerun()

                            # Full scrollable thread (NO truncation of long messages)
                            bubbles = ""
                            for m in detail["messages"]:
                                is_u = m.get("role") == "user"
                                align = "margin-left:10%;" if is_u else "margin-right:10%;"
                                bg = "rgba(230, 203, 117, 0.14)" if is_u else "rgba(52, 211, 153, 0.11)"
                                bd = "rgba(230, 203, 117, 0.34)" if is_u else "rgba(52, 211, 153, 0.28)"
                                who = f"Người dùng (#{m.get('user_id','')})" if is_u else f"Chatbot ({float(m.get('engine_time_ms') or 0):.0f} ms • {m.get('status','success')})"
                                src_meta = ""
                                if not is_u and (m.get("destination") or m.get("province")):
                                    parts = [p for p in [m.get("destination"), m.get("province")] if p]
                                    src_meta = f'<div style="font-size:0.69rem;color:#6ee7b7;margin-top:5px;">Tri thức sử dụng: {html.escape(" • ".join(parts))}</div>'
                                bubbles += (
                                    f'<div style="{align}background:{bg};border:1px solid {bd};border-radius:14px;padding:10px 12px;margin-bottom:8px;">'
                                    f'<div style="display:flex;justify-content:space-between;font-size:0.70rem;font-weight:700;color:#e6cb75;margin-bottom:4px;">'
                                    f'<span>{html.escape(who)}</span><span>{html.escape(str(m.get("created_at",""))[:19])}</span></div>'
                                    f'<div style="font-size:0.82rem;color:#F3F8F5;white-space:pre-wrap;word-break:break-word;">{html.escape(str(m.get("content","")))}</div>'
                                    f'{src_meta}</div>'
                                )
                            st.markdown(
                                f'<div class="v30-card" style="margin-top:8px;">'
                                f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 14, "#e6cb75")} Nội dung trao đổi đầy đủ ({len(detail["messages"])} tin)</span></div>'
                                f'<div style="max-height:460px;overflow-y:auto;padding-right:4px;">{bubbles}</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )

                            # Safe Delete with confirmation + Backend RBAC + Audit Log
                            with st.expander("Xóa hội thoại này (Thao tác quản trị)"):
                                del_ok = st.checkbox(f"Tôi xác nhận xóa vĩnh viễn hội thoại {chosen_id} (không ảnh hưởng hội thoại khác)", key=f"c_del_chk_{chosen_id}")
                                if st.button("Xác nhận xóa hội thoại", key="c_del_btn", disabled=not del_ok, use_container_width=True):
                                    with st.spinner("Đang xóa hội thoại & ghi nhật ký..."):
                                        ok_del, msg_del = safe_delete_conversation(verified_user, chosen_id)
                                    if ok_del:
                                        st.session_state.pop("adm_focus_conv_id", None)
                                        st.cache_data.clear()
                                        st.success(msg_del)
                                        st.rerun()
                                    else:
                                        st.error(msg_del)

            # ── KHU VỰC D: PHÂN TÍCH HỘI THOẠI ──
            elif c_sub == "Phân tích hội thoại":
                pa1, pa2 = st.columns([6.5, 3.5], gap="medium")
                with pa1:
                    st.markdown(
                        f'<div class="v30-card">'
                        f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Hội thoại & Câu hỏi theo thời gian ({html.escape(c_time_lbl)})</span>'
                        f'<span class="v30-badge">{c_stats["total_conversations"]} phiên • {c_stats["total_user_questions"]} câu hỏi</span></div>'
                        f'{_svg_v30_area_chart(c_stats.get("daily_series", []))}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with pa2:
                    st.markdown(
                        f'<div class="v30-card">'
                        f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("compass", 15, "#e6cb75")} Phân bố theo chủ đề</span></div>'
                        f'{_svg_v30_topic_donut(c_stats.get("topic_distribution", []))}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                pb1, pb2 = st.columns([4.8, 5.2], gap="medium")
                with pb1:
                    top_t = c_stats.get("topic_distribution", [])[:6]
                    mx_t = max([cnt for _, cnt in top_t] + [1])
                    t_bars = "".join(
                        f'<div style="margin-bottom:8px;">'
                        f'<div style="display:flex;justify-content:space-between;font-size:0.76rem;">'
                        f'<span style="color:#F3F8F5;font-weight:600;">{html.escape(cat)}</span>'
                        f'<span style="color:#e6cb75;font-weight:700;">{cnt} phiên</span></div>'
                        f'<div class="v30-bar-track"><div class="v30-bar-fill" style="width:{max(12, int(cnt*100/mx_t))}%;"></div></div>'
                        f'</div>'
                        for cat, cnt in top_t
                    ) or '<div class="v30-kpi-sub">Chưa có dữ liệu chủ đề trong khoảng thời gian này.</div>'
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Chủ đề được hỏi nhiều nhất</span></div>{t_bars}</div>',
                        unsafe_allow_html=True,
                    )
                with pb2:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 15, "#34d399")} Khung giờ hoạt động (24h)</span><span class="v30-badge">{html.escape(c_time_lbl)}</span></div>'
                        f'{_svg_v30_hourly_bars(c_stats.get("hourly_activity", []))}</div>',
                        unsafe_allow_html=True,
                    )

            # ── KHU VỰC E: HỘI THOẠI CẦN CHÚ Ý ──
            elif c_sub == "Hội thoại cần chú ý":
                attn_list = get_attention_conversations(days=c_days, limit=50)
                if not attn_list:
                    st.markdown(
                        f'<div class="v30-card" style="text-align:center;padding:34px;">'
                        f'<div style="margin-bottom:10px;">{_lucide("check", 34, "#34d399")}</div>'
                        f'<div class="v30-kpi-big" style="font-size:1.3rem;">Không có hội thoại bất thường</div>'
                        f'<div class="v30-kpi-sub">Tất cả phiên trò chuyện trong khoảng thời gian đã chọn đều hoàn tất ổn định.</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    a_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div style="min-width:0;flex:1;">'
                        f'<div style="font-size:0.84rem;font-weight:700;color:#fff;">{html.escape(str(it["first_question"])[:68])}</div>'
                        f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.68);">Mã: {html.escape(str(it["id"])[:20])} • {html.escape(str(it["full_name"]))} ({html.escape(str(it["user_email"]))}) • {html.escape(str(it["updated_at"])[:16])}</div>'
                        f'<div style="font-size:0.71rem;color:#e6cb75;margin-top:2px;">{html.escape(str(it["attention_reason"]))}</div></div>'
                        f'<span class="v30-badge {"v30-badge-red" if it["conv_status"]=="Lỗi xử lý" else "v30-badge-gold"}">{html.escape(it["conv_status"])}</span>'
                        f'</div>'
                        for it in attn_list
                    )
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#fca5a5")} Hội thoại cần chú ý ({len(attn_list)})</span></div>{a_rows}</div>',
                        unsafe_allow_html=True,
                    )
                    ac1, ac2 = st.columns([6.5, 3.5])
                    with ac1:
                        jump_cid = st.selectbox(
                            "Chọn hội thoại mở chi tiết",
                            [it["id"] for it in attn_list],
                            format_func=lambda cid: f"{cid[:18]} — {next(x['first_question'][:38] for x in attn_list if x['id']==cid)}",
                            label_visibility="collapsed",
                            key="c_attn_sel",
                        )
                    with ac2:
                        if st.button("Xem chi tiết hội thoại", key="c_attn_open_btn", use_container_width=True, type="primary"):
                            st.session_state["adm_focus_conv_id"] = jump_cid
                            st.session_state["adm_c_subview"] = "Danh sách & Chi tiết"
                            st.rerun()

        # =====================================================================
        # PAGE 4: CÂU HỎI CHƯA GIẢI ĐÁP (TRUNG TÂM CẢI THIỆN TRI THỨC CHATBOT)
        # =====================================================================
        elif nav == "unanswered":
            ut1, ut2, ut3 = st.columns([2.6, 5.2, 2.2], gap="small")
            with ut1:
                uq_time_map = {"Toàn bộ": 0, "Hôm nay": 1, "7 ngày": 7, "30 ngày": 30}
                uq_time_lbl = st.selectbox("Khoảng thời gian", list(uq_time_map.keys()), index=0, label_visibility="collapsed", key="uq_days_sel")
                uq_days = uq_time_map[uq_time_lbl]
            with ut2:
                st.markdown('<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.68);">Phát hiện câu hỏi chưa giải đáp • Nhóm trùng lặp • Bổ sung tri thức an toàn • Kiểm thử lại</div>', unsafe_allow_html=True)
            with ut3:
                if st.button("Làm mới", key="uq_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            uq_stats = get_unanswered_module_stats(days=uq_days)

            # ── 6 KPI CARDS ──
            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);margin-bottom:14px;">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("alert", 12, "#fca5a5")} Tổng chưa giải đáp</div><div class="v30-mini-val">{uq_stats["total_unanswered"]}</div><div class="v30-mini-foot"><span>Nhóm vấn đề ({html.escape(uq_time_lbl)})</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("clock", 12, "#e6cb75")} Chưa xử lý</div><div class="v30-mini-val" style="color:#e6cb75;">{uq_stats["chua_xu_ly"]}</div><div class="v30-mini-foot"><span>Cần rà soát</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("activity", 12, "#60a5fa")} Đang xử lý</div><div class="v30-mini-val" style="color:#60a5fa;">{uq_stats["dang_xu_ly"]}</div><div class="v30-mini-foot"><span>Đang phân tích</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("check", 12, "#34d399")} Đã giải quyết</div><div class="v30-mini-val" style="color:#34d399;">{uq_stats["da_giai_quyet"]}</div><div class="v30-mini-foot"><span>Sau bổ sung KB: {uq_stats["resolved_after_kb"]}</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("cpu", 12, "#e6cb75")} Cần kiểm tra</div><div class="v30-mini-val">{uq_stats["can_kiem_tra"]}</div><div class="v30-mini-foot"><span>Chờ xác nhận test</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("message", 12, "#fca5a5")} Lặp lại nhiều lần</div><div class="v30-mini-val">{uq_stats["repeated_count"]}</div><div class="v30-mini-foot"><span>Từ 2 lần trở lên</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            uq_tabs = ["Danh sách & Xử lý", "Bổ sung tri thức & Kiểm thử lại", "Thống kê & Phân tích"]
            if st.session_state.get("adm_uq_subview") not in uq_tabs:
                st.session_state.adm_uq_subview = uq_tabs[0]
            uq_sub = st.radio("Phân khu câu hỏi chưa giải đáp", uq_tabs, index=uq_tabs.index(st.session_state.adm_uq_subview), horizontal=True, label_visibility="collapsed", key="uq_sub_rad")
            st.session_state.adm_uq_subview = uq_sub

            # ── TAB 1: DANH SÁCH, BỘ LỌC, PHÂN LOẠI 6 NGUYÊN NHÂN, CHI TIẾT & LỊCH SỬ XỬ LÝ ──
            if uq_sub == "Danh sách & Xử lý":
                all_uq_topics = ["Tất cả"] + sorted({t for t, _ in uq_stats.get("topic_distribution", [])})
                uf1, uf2, uf3, uf4 = st.columns([3.4, 2.0, 2.4, 2.2], gap="small")
                with uf1:
                    uq_search = st.text_input("Tìm câu hỏi", placeholder="Tìm nội dung, mã #ID, email (có/không dấu)...", label_visibility="collapsed", key="uq_search_in")
                with uf2:
                    uq_topic_f = st.selectbox("Chủ đề", all_uq_topics, label_visibility="collapsed", key="uq_topic_f")
                with uf3:
                    uq_cause_f = st.selectbox("Nguyên nhân", ["Tất cả"] + UNANSWERED_CAUSES, label_visibility="collapsed", key="uq_cause_f")
                with uf4:
                    st_code_map = {"Mọi trạng thái": "Tất cả", **{v: k for k, v in UNANSWERED_STATUS_LABELS.items()}}
                    uq_st_lbl = st.selectbox("Trạng thái", list(st_code_map.keys()), label_visibility="collapsed", key="uq_stat_f")
                    uq_st_f = st_code_map[uq_st_lbl]

                up0, up1, up2, up3, up4 = st.columns([2.4, 2.2, 1.8, 1.8, 1.8], gap="small")
                with up1:
                    uq_occ_lbl = st.selectbox("Tần suất", ["Mọi tần suất", "Lặp lại (>= 2)", "Lặp nhiều (>= 3)"], label_visibility="collapsed", key="uq_occ_f")
                    uq_min_occ = 3 if "3" in uq_occ_lbl else (2 if "2" in uq_occ_lbl else 1)
                with up2:
                    uq_sort_lbl = st.selectbox("Sắp xếp", ["Mới nhất", "Cũ nhất", "Lặp nhiều nhất"], label_visibility="collapsed", key="uq_sort_f")
                    uq_sort = "most_frequent" if uq_sort_lbl == "Lặp nhiều nhất" else ("oldest" if uq_sort_lbl == "Cũ nhất" else "newest")
                with up3:
                    uq_pg_sz = st.selectbox("Số dòng", [5, 10, 20], index=1, label_visibility="collapsed", format_func=lambda n: f"{n} dòng", key="uq_pg_sz")

                pre_uq, total_uq, _ = get_unanswered_advanced(
                    days=uq_days, search=uq_search, topic_filter=uq_topic_f, cause_filter=uq_cause_f,
                    status_filter=uq_st_f, min_occurrences=uq_min_occ, sort_by=uq_sort, page=1, page_size=uq_pg_sz,
                )
                uq_total_pages = max(1, (total_uq + uq_pg_sz - 1) // uq_pg_sz)
                with up4:
                    uq_pg = st.number_input("Trang", min_value=1, max_value=uq_total_pages, value=1, step=1, label_visibility="collapsed", key="uq_pg_num")
                if int(uq_pg) > 1:
                    items, total_uq, _ = get_unanswered_advanced(
                        days=uq_days, search=uq_search, topic_filter=uq_topic_f, cause_filter=uq_cause_f,
                        status_filter=uq_st_f, min_occurrences=uq_min_occ, sort_by=uq_sort, page=int(uq_pg), page_size=uq_pg_sz,
                    )
                else:
                    items = pre_uq
                with up0:
                    st.markdown(f'<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.75);">Hiển thị <b>{len(items)}</b> / {total_uq} câu hỏi</div>', unsafe_allow_html=True)

                if not items:
                    st.markdown(
                        f'<div class="v30-card" style="text-align:center;padding:34px;">'
                        f'<div style="margin-bottom:10px;">{_lucide("check", 34, "#34d399")}</div>'
                        f'<div class="v30-kpi-big" style="font-size:1.3rem;">Không có câu hỏi chưa giải đáp</div>'
                        f'<div class="v30-kpi-sub">Toàn bộ câu hỏi thực tế trong phạm vi lọc đã được Chatbot xử lý đạt chuẩn.</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    u_l, u_r = st.columns([5.2, 4.8], gap="medium")
                    mids = [x["id"] for x in items]
                    if mids and st.session_state.get("adm_focus_uq_id") not in mids:
                        st.session_state["adm_focus_uq_id"] = mids[0]
                    sel_mid = st.session_state.get("adm_focus_uq_id") if mids else None

                    with u_l:
                        st.markdown(
                            f'<div class="v30-card" style="padding:12px 16px;margin-bottom:8px;"><div class="v30-card-hd" style="margin:0;">'
                            f'<span class="v30-card-title">{_lucide("alert", 15, "#e6cb75")} Danh sách câu hỏi ({total_uq}) • Nhấn để xem</span>'
                            f'<span class="v30-badge">Trang {int(uq_pg)}/{uq_total_pages}</span></div></div>',
                            unsafe_allow_html=True,
                        )
                        for it in items:
                            is_sel_uq = (it["id"] == sel_mid)
                            uq_lbl = f"#{it['id']} • {str(it['question'])[:52]}  [{it['resolution_label']}]\n{it['user_email']} • {it['topic']} • {it['cause']} • Lặp {it['occurrence_count']} lần"
                            if st.button(uq_lbl, key=f"pick_uq_{it['id']}", use_container_width=True, type="primary" if is_sel_uq else "secondary"):
                                st.session_state["adm_focus_uq_id"] = it["id"]
                                st.rerun()
                        with st.expander("Thao tác hàng loạt an toàn"):
                            b_opts = {f"#{x['id']} — {x['question'][:36]}": x["id"] for x in items}
                            b_sel = st.multiselect("Chọn câu hỏi", list(b_opts.keys()), key="uq_bulk_sel")
                            b_st_lbl = st.selectbox("Chuyển sang trạng thái", list(UNANSWERED_STATUS_LABELS.values()), key="uq_bulk_st")
                            b_st_code = next(k for k, v in UNANSWERED_STATUS_LABELS.items() if v == b_st_lbl)
                            if st.button("Áp dụng hàng loạt", key="uq_bulk_apply", disabled=not b_sel, use_container_width=True):
                                ok_b, msg_b = safe_bulk_update_unanswered(verified_user, [b_opts[k] for k in b_sel], b_st_code)
                                if ok_b:
                                    st.cache_data.clear()
                                    st.success(msg_b)
                                    st.rerun()
                                else:
                                    st.error(msg_b)

                    with u_r:
                        cur_it = next(x for x in items if x["id"] == sel_mid)

                        conf_txt = f"{float(cur_it['confidence'])*100:.1f}%" if cur_it.get("confidence") is not None else "Không có log"
                        sim_html = ""
                        if cur_it.get("similar_questions"):
                            sim_html = "<div style='margin-top:6px;font-size:0.72rem;color:#e6cb75;'><b>Câu hỏi tương tự đã phát hiện:</b> " + "; ".join(html.escape(s["question"][:42]) for s in cur_it["similar_questions"][:3]) + "</div>"
                        st.markdown(
                            f'<div class="v30-card">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#34d399")} Chi tiết câu hỏi #{cur_it["id"]}</span>'
                            f'<span class="v30-badge">{html.escape(cur_it["resolution_label"])}</span></div>'
                            f'<div class="v30-kpi-sub" style="color:#fff;margin-bottom:6px;"><b>Câu hỏi gốc:</b> {html.escape(str(cur_it["question"]))}</div>'
                            f'<div class="v30-kpi-sub">Người gửi: <b>{html.escape(str(cur_it["full_name"]))}</b> ({html.escape(str(cur_it["user_email"]))}) • {html.escape(str(cur_it["created_at"])[:16])}</div>'
                            f'<div class="v30-kpi-sub">Chủ đề: <b>{html.escape(cur_it["topic"])}</b> • Xuất hiện: <b>{cur_it["occurrence_count"]} lần</b> • Log truy xuất: <b>{html.escape(str(cur_it["raw_status"]))}</b> (Độ tin cậy: {conf_txt})</div>'
                            f'<div class="v30-kpi-sub" style="margin-top:5px;"><b>Phản hồi chatbot:</b> {html.escape(str(cur_it["bot_reply"])[:260])}</div>'
                            f'{sim_html}</div>',
                            unsafe_allow_html=True,
                        )

                        nav_b1, nav_b2 = st.columns(2, gap="small")
                        with nav_b1:
                            if st.button("Mở hội thoại gốc", key="uq_open_conv", use_container_width=True):
                                st.session_state["adm_focus_conv_id"] = cur_it["conversation_id"]
                                st.session_state["adm_c_subview"] = "Danh sách & Chi tiết"
                                st.session_state.admin_nav = "conversations"
                                st.rerun()
                        with nav_b2:
                            if st.button("Bổ sung tri thức", key="uq_open_kb", use_container_width=True, type="primary"):
                                st.session_state["adm_focus_uq_id"] = cur_it["id"]
                                st.session_state["adm_uq_subview"] = "Bổ sung tri thức & Kiểm thử lại"
                                st.rerun()

                        # Workflow form (6 causes + 5 statuses + note)
                        wf_cause = st.selectbox("Nhãn nguyên nhân", UNANSWERED_CAUSES, index=UNANSWERED_CAUSES.index(cur_it["cause"]) if cur_it["cause"] in UNANSWERED_CAUSES else 5, key=f"uq_wf_c_{sel_mid}")
                        st_lbl_list = list(UNANSWERED_STATUS_LABELS.values())
                        wf_st_lbl = st.selectbox("Trạng thái xử lý", st_lbl_list, index=st_lbl_list.index(cur_it["resolution_label"]) if cur_it["resolution_label"] in st_lbl_list else 0, key=f"uq_wf_s_{sel_mid}")
                        wf_st_code = next(k for k, v in UNANSWERED_STATUS_LABELS.items() if v == wf_st_lbl)
                        wf_note = st.text_area("Ghi chú xử lý", value=cur_it.get("proposal_note", ""), height=70, key=f"uq_wf_n_{sel_mid}")
                        if st.button("Lưu trạng thái & phân loại", key="v30_mark_res", use_container_width=True, type="primary"):
                            ok_w, msg_w = safe_update_unanswered_workflow(verified_user, sel_mid, wf_st_code, wf_cause, wf_note)
                            if ok_w:
                                st.cache_data.clear()
                                st.success(msg_w)
                                st.rerun()
                            else:
                                st.error(msg_w)

                        # Processing History timeline
                        hist = get_unanswered_history(sel_mid)
                        if hist:
                            h_rows = "".join(
                                f'<div class="v30-row-item" style="flex-direction:column;gap:2px;min-height:42px;padding:7px 10px;">'
                                f'<div style="font-size:0.74rem;font-weight:700;color:#e6cb75;">{html.escape(str(h.get("admin_email","")))} • {html.escape(str(h.get("created_at",""))[:16])}</div>'
                                f'<div style="font-size:0.72rem;color:#F3F8F5;">{html.escape(UNANSWERED_STATUS_LABELS.get(h.get("old_status",""), str(h.get("old_status",""))))} → {html.escape(UNANSWERED_STATUS_LABELS.get(h.get("new_status",""), str(h.get("new_status",""))))} • {html.escape(str(h.get("issue_type","")))}</div>'
                                f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.68);">{html.escape(str(h.get("note") or h.get("kb_ref") or h.get("retest_summary") or ""))}</div>'
                                f'</div>'
                                for h in hist[:6]
                            )
                            st.markdown(f'<div class="v30-card" style="margin-top:8px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 14, "#e6cb75")} Lịch sử xử lý ({len(hist)})</span></div>{h_rows}</div>', unsafe_allow_html=True)

            # ── TAB 2: ĐỀ XUẤT BỔ SUNG TRI THỨC & KIỂM THỬ LẠI CHATBOT ──
            elif uq_sub == "Bổ sung tri thức & Kiểm thử lại":
                _, _, all_uq = get_unanswered_advanced(days=uq_days, page=1, page_size=100)
                if not all_uq:
                    st.markdown('<div class="v30-card" style="text-align:center;padding:30px;">Chưa có câu hỏi chưa giải đáp nào để đề xuất bổ sung tri thức.</div>', unsafe_allow_html=True)
                else:
                    mids2 = [x["id"] for x in all_uq]
                    def_i2 = mids2.index(st.session_state["adm_focus_uq_id"]) if st.session_state.get("adm_focus_uq_id") in mids2 else 0
                    sel_m2 = st.selectbox("Chọn câu hỏi cần bổ sung tri thức", mids2, index=def_i2, format_func=lambda mid: f"#{mid} — {next(x['question'][:56] for x in all_uq if x['id']==mid)}", key="uq_kb_sel_mid")
                    cur_q2 = next(x for x in all_uq if x["id"] == sel_m2)

                    # Search existing JSON KB & check duplicate risk
                    related_kb = search_existing_kb_for_draft(cur_q2["question"], limit=5)
                    dup_warn = any(r["is_duplicate_risk"] for r in related_kb)
                    kb_col1, kb_col2 = st.columns([4.6, 5.4], gap="medium")

                    with kb_col1:
                        rel_html = "".join(
                            f'<div class="v30-row-item" style="flex-direction:column;gap:3px;">'
                            f'<div style="display:flex;justify-content:space-between;width:100%;">'
                            f'<span style="font-size:0.78rem;font-weight:700;color:#fff;">#{r["stt"]} • {html.escape(r["dia_diem"])}</span>'
                            f'<span class="v30-badge {"v30-badge-red" if r["is_duplicate_risk"] else "v30-badge-gold"}">{int(r["similarity"]*100)}% {"(Trùng)" if r["is_duplicate_risk"] else ""}</span></div>'
                            f'<div style="font-size:0.72rem;color:#e6cb75;">{html.escape(r["cau_hoi"][:75])}</div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.68);">{html.escape(r["cau_tra_loi"][:110])}</div>'
                            f'</div>'
                            for r in related_kb
                        ) or '<div class="v30-kpi-sub">Không tìm thấy bản ghi tương tự trong kho JSON hiện tại.</div>'
                        st.markdown(
                            f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Đối chiếu kho JSON hiện có</span>'
                            f'<span class="v30-badge {"v30-badge-red" if dup_warn else ""}">{"Cảnh báo trùng lặp" if dup_warn else "Không trùng lặp"}</span></div>{rel_html}</div>',
                            unsafe_allow_html=True,
                        )

                        # Live Retest Panel
                        st.markdown(
                            f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("cpu", 15, "#34d399")} Kiểm thử lại bằng Chatbot hiện tại</span></div>'
                            f'<div class="v30-kpi-sub" style="margin-bottom:6px;"><b>Trước cập nhật:</b> status={html.escape(str(cur_q2["raw_status"]))} • conf={cur_q2.get("confidence")}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button("Chạy kiểm thử lại câu hỏi", key="uq_retest_btn", use_container_width=True, type="primary"):
                            with st.spinner("Đang gọi DBSCLTourismChatbot kiểm thử lại..."):
                                ok_rt, rt_res, rt_msg = retest_question_with_chatbot(verified_user, sel_m2, cur_q2["question"])
                            if ok_rt and rt_res:
                                st.cache_data.clear()
                                st.success(rt_msg)
                                st.rerun()
                            else:
                                st.error(rt_msg)

                        if cur_q2.get("last_retest_result"):
                            try:
                                rt = json.loads(cur_q2["last_retest_result"])
                                st.markdown(
                                    f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">Kết quả kiểm thử mới nhất</span><span class="v30-badge">{html.escape(str(rt.get("status","")))}</span></div>'
                                    f'<div class="v30-kpi-sub">Điểm đến: <b style="color:#e6cb75;">{html.escape(str(rt.get("destination") or "Chưa rõ"))}</b> • Thời gian: {rt.get("engine_time_ms",0)} ms</div>'
                                    f'<div class="v30-kpi-sub" style="color:#fff;margin-top:5px;">{html.escape(str(rt.get("answer",""))[:320])}</div></div>',
                                    unsafe_allow_html=True,
                                )
                                if st.button("Xác nhận đạt & Đánh dấu Đã giải quyết", key="uq_confirm_solved", use_container_width=True):
                                    ok_s, msg_s = safe_update_unanswered_workflow(verified_user, sel_m2, "da_giai_quyet", cur_q2["cause"], "Đã kiểm thử lại và xác nhận đạt")
                                    if ok_s:
                                        st.cache_data.clear()
                                        st.success(msg_s)
                                        st.rerun()
                            except Exception:
                                pass

                    with kb_col2:
                        saved_d = {}
                        if cur_q2.get("draft_json"):
                            try:
                                saved_d = json.loads(cur_q2["draft_json"])
                            except Exception:
                                saved_d = {}
                        provs_kb = get_knowledge_base_stats().get("provinces") or ["Thành phố Cần Thơ", "Tỉnh An Giang", "Tỉnh Cà Mau", "Tỉnh Đồng Tháp", "Tỉnh Vĩnh Long"]
                        def_prov = saved_d.get("tinh_thanh") or cur_q2.get("province") or provs_kb[0]
                        d_prov = st.selectbox("Cụm Tỉnh/Thành *", provs_kb, index=provs_kb.index(def_prov) if def_prov in provs_kb else 0, key=f"uq_dp_{sel_m2}")
                        d_dest = st.text_input("Địa điểm / Tiêu đề tri thức *", value=saved_d.get("dia_diem") or cur_q2.get("destination") or "", placeholder="VD: Chợ nổi Cái Răng", key=f"uq_dd_{sel_m2}")
                        d_q = st.text_input("Câu hỏi chuẩn hóa *", value=saved_d.get("cau_hoi") or cur_q2["question"], key=f"uq_dq_{sel_m2}")
                        d_a = st.text_area("Nội dung câu trả lời chuẩn xác *", value=saved_d.get("cau_tra_loi") or "", height=110, placeholder="Nhập thông tin du lịch đã xác minh...", key=f"uq_da_{sel_m2}")
                        d_src = st.text_input("Nguồn tham khảo (tùy chọn)", value=saved_d.get("nguon") or "", placeholder="VD: https://canthotourism.vn/", key=f"uq_ds_{sel_m2}")

                        draft_payload = {"tinh_thanh": d_prov, "dia_diem": d_dest, "cau_hoi": d_q, "cau_tra_loi": d_a, "nguon": d_src, "phan_loai": "train"}
                        db1, db2 = st.columns(2, gap="small")
                        with db1:
                            if st.button("Lưu bản nháp", key="v30_mark_prop", use_container_width=True):
                                ok_sv, msg_sv = save_kb_draft(verified_user, sel_m2, draft_payload)
                                if ok_sv:
                                    st.cache_data.clear()
                                    st.success(msg_sv)
                                    st.rerun()
                                else:
                                    st.error(msg_sv)
                        confirm_json = st.checkbox("Tôi xác nhận nội dung đã kiểm chứng và đồng ý sao lưu + bổ sung vào JSON chính thức", key=f"uq_chk_json_{sel_m2}")
                        if st.button("Xác nhận bổ sung vào kho JSON", key="uq_commit_btn", disabled=not confirm_json, use_container_width=True, type="primary"):
                            with st.spinner("Đang sao lưu UTF-8 và cập nhật kho tri thức..."):
                                ok_cm, msg_cm = commit_kb_draft_to_json(verified_user, sel_m2, draft_payload)
                            if ok_cm:
                                st.cache_data.clear()
                                st.success(msg_cm)
                                st.rerun()
                            else:
                                st.error(msg_cm)

            # ── TAB 3: THỐNG KÊ & PHÂN TÍCH ──
            elif uq_sub == "Thống kê & Phân tích":
                sa1, sa2 = st.columns([6.4, 3.6], gap="medium")
                with sa1:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Câu hỏi chưa giải đáp theo thời gian ({html.escape(uq_time_lbl)})</span></div>'
                        f'{_svg_v30_area_chart(uq_stats.get("daily_series", []))}</div>',
                        unsafe_allow_html=True,
                    )
                with sa2:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("compass", 15, "#e6cb75")} Phân bố nguyên nhân</span></div>'
                        f'{_svg_v30_topic_donut(uq_stats.get("cause_distribution", []))}</div>',
                        unsafe_allow_html=True,
                    )
                sb1, sb2 = st.columns(2, gap="medium")
                with sb1:
                    miss_t = uq_stats.get("missing_kb_topics", [])[:6]
                    mx_m = max([c for _, c in miss_t] + [1])
                    m_bars = "".join(
                        f'<div style="margin-bottom:8px;"><div style="display:flex;justify-content:space-between;font-size:0.75rem;">'
                        f'<span style="color:#F3F8F5;">{html.escape(cat)}</span><span style="color:#e6cb75;font-weight:700;">{cnt}</span></div>'
                        f'<div class="v30-bar-track"><div class="v30-bar-fill" style="width:{max(12, int(cnt*100/mx_m))}%;"></div></div></div>'
                        for cat, cnt in miss_t
                    ) or '<div class="v30-kpi-sub">Chưa ghi nhận nhóm tri thức thiếu dữ liệu.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Nhóm tri thức đang thiếu dữ liệu</span></div>{m_bars}</div>', unsafe_allow_html=True)
                with sb2:
                    rep_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<span style="font-size:0.80rem;color:#fff;">{html.escape(str(r["question"])[:55])}</span>'
                        f'<span class="v30-badge v30-badge-gold">{r["occurrence_count"]} lần</span></div>'
                        for r in uq_stats.get("top_repeated", [])
                    ) or '<div class="v30-kpi-sub">Chưa có câu hỏi lặp lại nhiều lần.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#fca5a5")} Câu hỏi xuất hiện nhiều lần</span></div>{rep_rows}</div>', unsafe_allow_html=True)

        # =====================================================================
        # PAGE 5: QUẢN LÝ KHO TRI THỨC (TRUNG TÂM DỮ LIỆU & ĐỒNG BỘ CHATBOT)
        # =====================================================================
        elif nav == "knowledge":
            kb_ov = get_kb_overview_and_quality()
            if kb_ov.get("load_error"):
                st.error(kb_ov["load_error"])

            kt1, kt2, kt3 = st.columns([5.2, 2.6, 2.2], gap="small")
            with kt1:
                st.markdown(
                    f'<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.75);">'
                    f'Nguồn chuẩn JSON UTF-8 • Đồng bộ gần nhất: <b style="color:#e6cb75;">{html.escape(str(kb_ov["last_sync_at"]))}</b> ({html.escape(str(kb_ov["last_sync_status"]))})</div>',
                    unsafe_allow_html=True,
                )
            with kt2:
                if st.button("Đồng bộ Chatbot", key="kb_sync_top_btn", use_container_width=True, type="primary"):
                    with st.spinner("Đang tái lập chỉ mục BM25 + TF-IDF + FAISS..."):
                        ok_s, msg_s = sync_and_rebuild_chatbot_index(verified_user)
                    if ok_s:
                        st.success(msg_s)
                        st.rerun()
                    else:
                        st.error(msg_s)
            with kt3:
                if st.button("Làm mới", key="kb_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            # ── 6 KPI CARDS ──
            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);margin-bottom:14px;">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("book", 12, "#e6cb75")} Tổng tài liệu</div><div class="v30-mini-val">{kb_ov["total_docs"]}</div><div class="v30-mini-foot"><span>JSON cục bộ</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("compass", 12, "#34d399")} Danh mục</div><div class="v30-mini-val">{kb_ov["total_categories"]}</div><div class="v30-mini-foot"><span>Nhóm du lịch</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("check", 12, "#34d399")} Đang sử dụng</div><div class="v30-mini-val" style="color:#34d399;">{kb_ov["active_docs"]}</div><div class="v30-mini-foot"><span>Hợp lệ RAG</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("alert", 12, "#e6cb75")} Cần kiểm tra</div><div class="v30-mini-val" style="color:#e6cb75;">{kb_ov["needs_review_count"]}</div><div class="v30-mini-foot"><span>Phát hiện audit</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("clock", 12, "#fca5a5")} Thiếu thông tin</div><div class="v30-mini-val">{kb_ov["missing_info_count"]}</div><div class="v30-mini-foot"><span>Thiếu trường</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("activity", 12, "#fca5a5")} Trùng lặp</div><div class="v30-mini-val">{kb_ov["duplicate_count"]}</div><div class="v30-mini-foot"><span>Đề xuất rà soát</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            kb_tabs = ["Tổng quan & Danh mục", "Tài liệu & CRUD", "Kiểm tra chất lượng", "Đồng bộ & Sao lưu", "Giám sát truy xuất"]
            if st.session_state.get("adm_kb_subview") not in kb_tabs:
                st.session_state.adm_kb_subview = kb_tabs[0]
            kb_sub = st.radio("Phân khu kho tri thức", kb_tabs, index=kb_tabs.index(st.session_state.adm_kb_subview), horizontal=True, label_visibility="collapsed", key="kb_sub_rad")
            st.session_state.adm_kb_subview = kb_sub

            # ── TAB 1: TỔNG QUAN & 7 DANH MỤC TRI THỨC ──
            if kb_sub == "Tổng quan & Danh mục":
                sq_grads = [
                    "linear-gradient(135deg,#10b981,#047857)",
                    "linear-gradient(135deg,#e6cb75,#b45309)",
                    "linear-gradient(135deg,#06b6d4,#0369a1)",
                    "linear-gradient(135deg,#34d399,#065f46)",
                    "linear-gradient(135deg,#14b8a6,#115e59)",
                    "linear-gradient(135deg,#f59e0b,#92400e)",
                    "linear-gradient(135deg,#0ea5e9,#075985)",
                ]
                cat_cards = ""
                for i, cinfo in enumerate(kb_ov["categories"]):
                    st_lbl = "Ổn định" if cinfo["issues"] == 0 else f"{cinfo['issues']} cần xem"
                    st_cls = "" if cinfo["issues"] == 0 else "v30-badge-gold"
                    cat_cards += (
                        f'<div class="v30-dest-card">'
                        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
                        f'<div class="v30-squircle" style="background:{sq_grads[i % len(sq_grads)]};">{_lucide(cinfo["icon"], 18, "#ffffff")}</div>'
                        f'<span class="v30-badge {st_cls}">{html.escape(st_lbl)}</span></div>'
                        f'<div style="font-size:0.90rem;font-weight:700;color:#fff;margin-bottom:3px;">{html.escape(cinfo["name"])}</div>'
                        f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.72);margin-bottom:6px;min-height:32px;">{html.escape(cinfo["desc"])}</div>'
                        f'<div style="display:flex;justify-content:space-between;font-size:0.72rem;color:#e6cb75;font-weight:700;">'
                        f'<span>{cinfo["count"]} tài liệu</span><span style="color:rgba(220,235,228,0.58);font-weight:500;">{html.escape(cinfo["updated_at"][:10])}</span></div>'
                        f'</div>'
                    )
                st.markdown(
                    f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} 7 Danh mục tri thức ĐBSCL</span></div>'
                    f'<div class="v30-dest-grid">{cat_cards}</div></div>',
                    unsafe_allow_html=True,
                )
                oc1, oc2 = st.columns([6.5, 3.5], gap="small")
                with oc1:
                    open_cat_name = st.selectbox("Chọn danh mục mở danh sách tài liệu", [c[0] for c in KB_CATEGORIES], label_visibility="collapsed", key="kb_open_cat_sel")
                with oc2:
                    if st.button("Mở tài liệu danh mục này", key="kb_open_cat_btn", use_container_width=True, type="primary"):
                        st.session_state["adm_kb_cat_filter"] = open_cat_name
                        st.session_state["adm_kb_subview"] = "Tài liệu & CRUD"
                        st.rerun()

                # Charts: Category distribution + Quality Donut
                ch1, ch2 = st.columns([6.0, 4.0], gap="medium")
                with ch1:
                    mx_c = max([c["count"] for c in kb_ov["categories"]] + [1])
                    bars_c = "".join(
                        f'<div style="margin-bottom:8px;"><div style="display:flex;justify-content:space-between;font-size:0.75rem;">'
                        f'<span style="color:#F3F8F5;">{html.escape(c["name"])}</span><span style="color:#e6cb75;font-weight:700;">{c["count"]}</span></div>'
                        f'<div class="v30-bar-track"><div class="v30-bar-fill" style="width:{max(8, int(c["count"]*100/mx_c))}%;"></div></div></div>'
                        for c in kb_ov["categories"]
                    )
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Phân bố tài liệu theo danh mục</span></div>{bars_c}</div>', unsafe_allow_html=True)
                with ch2:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("shield", 15, "#e6cb75")} Tình trạng chất lượng dữ liệu</span></div>'
                        f'{_svg_v30_topic_donut(kb_ov.get("quality_distribution", []))}</div>',
                        unsafe_allow_html=True,
                    )

            # ── TAB 2: DANH SÁCH TÀI LIỆU, THÊM, CHỈNH SỬA, CHI TIẾT & XÓA ──
            elif kb_sub == "Tài liệu & CRUD":
                provs_all = ["Thành phố Cần Thơ", "Tỉnh An Giang", "Tỉnh Cà Mau", "Tỉnh Đồng Tháp", "Tỉnh Vĩnh Long"]
                with st.expander("Thêm tài liệu tri thức mới (Form động theo danh mục)"):
                    add_cat = st.selectbox("Chọn danh mục tài liệu", [c[0] for c in KB_CATEGORIES], key="kb_add_cat")
                    with st.form("kb_add_doc_form", clear_on_submit=True):
                        af1, af2 = st.columns(2)
                        with af1:
                            a_prov = st.selectbox("Cụm Tỉnh/Thành *", provs_all)
                            a_title = st.text_input("Tiêu đề / Điểm đến *", placeholder="VD: Chợ nổi Cái Răng")
                            a_q = st.text_input("Câu hỏi đại diện *", placeholder="VD: Chợ nổi Cái Răng mở cửa mấy giờ?")
                        with af2:
                            a_src = st.text_input("Nguồn tham khảo", placeholder="VD: Cổng du lịch Cần Thơ")
                            a_url = st.text_input("URL nguồn (tùy chọn)", placeholder="https://canthotourism.vn/")
                            a_addr = st.text_input("Địa chỉ (tùy chọn)", placeholder="Quận Cái Răng, TP. Cần Thơ")
                        # Category-adaptive optional fields
                        a_price, a_hours, a_dish = "", "", ""
                        if add_cat in ("Điểm du lịch", "Lịch trình", "Văn hóa – lịch sử", "Sự kiện"):
                            ef1, ef2 = st.columns(2)
                            with ef1:
                                a_price = st.text_input("Giá vé (tùy chọn)", placeholder="VD: Miễn phí / 50.000 VNĐ")
                            with ef2:
                                a_hours = st.text_input("Giờ mở cửa (tùy chọn)", placeholder="VD: 05:00 - 09:00")
                        elif add_cat == "Ẩm thực":
                            a_dish = st.text_input("Món đặc trưng (tùy chọn)", placeholder="VD: Hủ tiếu, bún riêu, bánh pía")
                        a_content = st.text_area("Nội dung tri thức chi tiết *", height=100, placeholder="Nhập nội dung chính xác để Chatbot truy xuất...")
                        a_confirm = st.checkbox("Tôi xác nhận dữ liệu hợp lệ và đồng ý sao lưu + lưu vào JSON chính thức")
                        sub_add = st.form_submit_button("Lưu tài liệu & Đồng bộ", type="primary")
                        if sub_add:
                            if not a_confirm:
                                st.warning("Vui lòng tích ô xác nhận trước khi lưu.")
                            else:
                                ok_a, msg_a, _ = safe_add_kb_document(verified_user, {
                                    "tinh_thanh": a_prov, "dia_diem": a_title, "cau_hoi": a_q, "cau_tra_loi": a_content,
                                    "nguon": a_src, "url": a_url, "category": add_cat, "dia_chi": a_addr,
                                    "gia_ve": a_price, "gio_mo_cua": a_hours, "mon_dac_trung": a_dish,
                                })
                                if ok_a:
                                    st.success(msg_a)
                                    st.rerun()
                                else:
                                    st.error(msg_a)

                # Filter bar
                cat_opts_f = ["Tất cả"] + [c[0] for c in KB_CATEGORIES]
                def_cat_idx = cat_opts_f.index(st.session_state["adm_kb_cat_filter"]) if st.session_state.get("adm_kb_cat_filter") in cat_opts_f else 0
                kf1, kf2, kf3, kf4 = st.columns([3.4, 2.2, 2.2, 2.2], gap="small")
                with kf1:
                    q_kb = st.text_input("Tìm tài liệu", placeholder="Tìm mã #, tiêu đề, nội dung (có/không dấu)...", label_visibility="collapsed", key="kb_q_in")
                with kf2:
                    sel_cat_f = st.selectbox("Danh mục", cat_opts_f, index=def_cat_idx, label_visibility="collapsed", key="kb_cat_f")
                    st.session_state["adm_kb_cat_filter"] = sel_cat_f
                with kf3:
                    sel_qual_f = st.selectbox("Chất lượng", ["Tất cả", "Đạt chuẩn", "Thiếu thông tin", "Trùng lặp", "Nguồn dữ liệu", "Đã kiểm tra"], label_visibility="collapsed", key="kb_qual_f")
                with kf4:
                    sel_prov_f = st.selectbox("Tỉnh/Thành", ["Tất cả"] + provs_all, label_visibility="collapsed", key="kb_prov_f")

                kp0, kp1, kp2, kp3 = st.columns([3.2, 2.6, 2.2, 2.0], gap="small")
                with kp1:
                    kb_sort_lbl = st.selectbox("Sắp xếp", ["Mã mới nhất", "Theo tên A-Z", "Cập nhật gần nhất"], label_visibility="collapsed", key="kb_sort_f")
                    kb_sort = "name_asc" if kb_sort_lbl == "Theo tên A-Z" else ("updated_desc" if kb_sort_lbl == "Cập nhật gần nhất" else "stt_desc")
                with kp2:
                    kb_pg_sz = st.selectbox("Số dòng", [5, 10, 20], index=1, label_visibility="collapsed", format_func=lambda n: f"{n} dòng", key="kb_pg_sz")
                pre_docs, total_kb = get_kb_documents_paginated(q_kb, sel_cat_f, sel_qual_f, sel_prov_f, kb_sort, 1, kb_pg_sz)
                kb_tot_pg = max(1, (total_kb + kb_pg_sz - 1) // kb_pg_sz)
                with kp3:
                    kb_pg = st.number_input("Trang", min_value=1, max_value=kb_tot_pg, value=1, step=1, label_visibility="collapsed", key="kb_pg_num")
                docs_page = pre_docs if int(kb_pg) == 1 else get_kb_documents_paginated(q_kb, sel_cat_f, sel_qual_f, sel_prov_f, kb_sort, int(kb_pg), kb_pg_sz)[0]
                with kp0:
                    st.markdown(f'<div style="padding-top:8px;font-size:0.78rem;color:rgba(220,235,228,0.75);">Hiển thị <b>{len(docs_page)}</b> / {total_kb} tài liệu</div>', unsafe_allow_html=True)

                dl_col, dr_col = st.columns([5.2, 4.8], gap="medium")
                stts = [d["stt"] for d in docs_page]
                if stts and st.session_state.get("adm_focus_kb_stt") not in stts:
                    st.session_state["adm_focus_kb_stt"] = stts[0]
                sel_stt = st.session_state.get("adm_focus_kb_stt") if stts else None

                with dl_col:
                    if docs_page:
                        st.markdown(
                            f'<div class="v30-card" style="padding:12px 16px;margin-bottom:8px;"><div class="v30-card-hd" style="margin:0;">'
                            f'<span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Danh sách tài liệu ({total_kb}) • Nhấn để xem</span>'
                            f'<span class="v30-badge">Trang {int(kb_pg)}/{kb_tot_pg}</span></div></div>',
                            unsafe_allow_html=True,
                        )
                        for d in docs_page:
                            is_sel_d = (d["stt"] == sel_stt)
                            d_lbl = f"#{d['stt']} • {d['title'][:42]}  [{d['quality_status']}]\n{d['cau_hoi'][:64]}\n{d['category']} • {d['tinh_thanh']} • {d['updated_at'][:10]}"
                            if st.button(d_lbl, key=f"pick_kb_{d['stt']}", use_container_width=True, type="primary" if is_sel_d else "secondary"):
                                st.session_state["adm_focus_kb_stt"] = d["stt"]
                                st.rerun()
                    else:
                        sel_stt = None
                        st.markdown('<div class="v30-card" style="text-align:center;padding:28px;">Không tìm thấy tài liệu nào khớp bộ lọc.</div>', unsafe_allow_html=True)

                with dr_col:
                    if sel_stt is not None:
                        cur_doc = next(d for d in docs_page if d["stt"] == sel_stt)
                        raw_d = cur_doc["raw"]
                        meta_extra = "".join(
                            f'<div class="v30-kpi-sub">{lbl}: <b style="color:#fff;">{html.escape(str(raw_d[k]))}</b></div>'
                            for k, lbl in [("dia_chi", "Địa chỉ"), ("gia_ve", "Giá vé"), ("gio_mo_cua", "Giờ mở cửa"), ("mon_dac_trung", "Món đặc trưng")]
                            if raw_d.get(k)
                        )
                        st.markdown(
                            f'<div class="v30-card">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("compass", 15, "#34d399")} Chi tiết tài liệu #{cur_doc["stt"]}</span>'
                            f'<span class="v30-badge-gold v30-badge">{html.escape(cur_doc["category"])}</span></div>'
                            f'<div class="v30-kpi-sub">Tiêu đề: <b style="color:#fff;">{html.escape(cur_doc["title"])}</b> • {html.escape(cur_doc["tinh_thanh"])}</div>'
                            f'<div class="v30-kpi-sub">Nguồn: <b style="color:#e6cb75;">{html.escape(cur_doc["nguon"])}</b> • Thu thập: {html.escape(cur_doc["collected_at"])} • Cập nhật: {html.escape(cur_doc["updated_at"])}</div>'
                            f'{meta_extra}'
                            f'<div style="margin-top:8px;padding:10px;border-radius:12px;background:rgba(255,255,255,0.05);font-size:0.79rem;color:#F3F8F5;">'
                            f'<div style="color:#e6cb75;font-weight:700;margin-bottom:4px;">Câu hỏi: {html.escape(cur_doc["cau_hoi"])}</div>'
                            f'<div style="white-space:pre-wrap;max-height:200px;overflow-y:auto;">{html.escape(cur_doc["cau_tra_loi"])}</div></div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        with st.expander("Chỉnh sửa tài liệu (bảo toàn metadata)"):
                            with st.form(f"kb_edit_f_{sel_stt}"):
                                e_title = st.text_input("Tiêu đề / Địa điểm *", value=cur_doc["dia_diem"])
                                e_cat = st.selectbox("Danh mục", [c[0] for c in KB_CATEGORIES], index=[c[0] for c in KB_CATEGORIES].index(cur_doc["category"]) if cur_doc["category"] in [c[0] for c in KB_CATEGORIES] else 0)
                                e_q = st.text_input("Câu hỏi *", value=cur_doc["cau_hoi"])
                                e_a = st.text_area("Nội dung trả lời *", value=cur_doc["cau_tra_loi"], height=100)
                                e_src = st.text_input("Nguồn", value=cur_doc["nguon"])
                                e_ok = st.form_submit_button("Lưu chỉnh sửa", type="primary")
                                if e_ok:
                                    ok_e, msg_e = safe_edit_kb_document(verified_user, sel_stt, {
                                        "dia_diem": e_title, "category": e_cat, "cau_hoi": e_q, "cau_tra_loi": e_a, "nguon": e_src,
                                    })
                                    if ok_e:
                                        st.success(msg_e)
                                        st.rerun()
                                    else:
                                        st.error(msg_e)
                        with st.expander("Xóa tài liệu này (Có sao lưu an toàn)"):
                            del_kb_chk = st.checkbox(f"Tôi xác nhận xóa tài liệu #{sel_stt} ({cur_doc['title']})", key=f"kb_del_chk_{sel_stt}")
                            if st.button("Xác nhận xóa tài liệu", key="kb_del_btn", disabled=not del_kb_chk, use_container_width=True):
                                ok_d, msg_d = safe_delete_kb_document(verified_user, sel_stt)
                                if ok_d:
                                    st.session_state.pop("adm_focus_kb_stt", None)
                                    st.success(msg_d)
                                    st.rerun()
                                else:
                                    st.error(msg_d)

            # ── TAB 3: KIỂM TRA CHẤT LƯỢNG DỮ LIỆU ──
            elif kb_sub == "Kiểm tra chất lượng":
                issues = kb_ov.get("audit_issues", [])
                af1, af2 = st.columns([5, 5], gap="small")
                with af1:
                    err_f = st.selectbox("Loại lỗi", ["Tất cả", "Thiếu thông tin", "Trùng lặp", "Nguồn dữ liệu", "Sai định dạng"], label_visibility="collapsed", key="kb_err_f")
                with af2:
                    cat_ef = st.selectbox("Danh mục lỗi", ["Tất cả"] + [c[0] for c in KB_CATEGORIES], label_visibility="collapsed", key="kb_cat_ef")
                f_iss = [x for x in issues if (err_f == "Tất cả" or x["error_type"] == err_f) and (cat_ef == "Tất cả" or x["category"] == cat_ef)]

                if not f_iss:
                    st.markdown(
                        f'<div class="v30-card" style="text-align:center;padding:32px;">'
                        f'<div style="margin-bottom:8px;">{_lucide("check", 32, "#34d399")}</div>'
                        f'<div class="v30-kpi-big" style="font-size:1.25rem;">Kho tri thức đạt chuẩn</div>'
                        f'<div class="v30-kpi-sub">Không phát hiện lỗi nào theo điều kiện lọc hiện tại.</div></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    iss_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div><div style="font-size:0.83rem;font-weight:700;color:#fff;">#{it["stt"]} • {html.escape(str(it["title"])[:52])}</div>'
                        f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.68);">{html.escape(it["category"])} • {html.escape(it["detail"])}</div></div>'
                        f'<span class="v30-badge {"v30-badge-red" if it["error_type"] in ("Thiếu thông tin","Sai định dạng") else "v30-badge-gold"}">{html.escape(it["error_type"])}</span></div>'
                        for it in f_iss[:20]
                    )
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#e6cb75")} Phát hiện chất lượng ({len(f_iss)})</span></div>{iss_html}</div>', unsafe_allow_html=True)
                    ia1, ia2, ia3 = st.columns([5.0, 2.5, 2.5], gap="small")
                    with ia1:
                        sel_iss_stt = st.selectbox("Chọn bản ghi xử lý", sorted({x["stt"] for x in f_iss[:30]}), label_visibility="collapsed", format_func=lambda s: f"Tài liệu #{s}", key="kb_iss_sel")
                    with ia2:
                        if st.button("Mở tài liệu để sửa", key="kb_iss_open", use_container_width=True):
                            st.session_state["adm_focus_kb_stt"] = sel_iss_stt
                            st.session_state["adm_kb_cat_filter"] = "Tất cả"
                            st.session_state["adm_kb_subview"] = "Tài liệu & CRUD"
                            st.rerun()
                    with ia3:
                        if st.button("Đánh dấu Đã kiểm tra", key="kb_iss_rev", use_container_width=True, type="primary"):
                            ok_r, msg_r = mark_kb_record_reviewed(verified_user, sel_iss_stt)
                            if ok_r:
                                st.success(msg_r)
                                st.rerun()

            # ── TAB 4: ĐỒNG BỘ DỮ LIỆU, CHỈ MỤC CHATBOT & SAO LƯU ──
            elif kb_sub == "Đồng bộ & Sao lưu":
                sy1, sy2 = st.columns([5.2, 4.8], gap="medium")
                with sy1:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("cpu", 15, "#34d399")} Đồng bộ chỉ mục truy xuất Chatbot</span>'
                        f'<span class="v30-badge">{html.escape(str(kb_ov["last_sync_status"]))}</span></div>'
                        f'<div class="v30-kpi-sub" style="margin-bottom:8px;">Tái lập trực tiếp <b>BM25Retriever</b>, <b>TF-IDF Vectorizer</b> và <b>FAISS Vector Store</b> từ file JSON chuẩn hiện tại ({kb_ov["total_docs"]} bản ghi) mà không cần khởi động lại máy chủ.</div></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Đồng bộ & Xây dựng lại chỉ mục ngay", key="kb_sync_now_btn", use_container_width=True, type="primary"):
                        with st.spinner("Đang đồng bộ JSON -> BM25 + TF-IDF + FAISS..."):
                            ok_sy, msg_sy = sync_and_rebuild_chatbot_index(verified_user)
                        if ok_sy:
                            st.success(msg_sy)
                            st.rerun()
                        else:
                            st.error(msg_sy)

                    s_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(str(sl["action"]))} • {sl["record_count"]} bản ghi</div>'
                        f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.68);">{html.escape(str(sl.get("detail","")))} • {html.escape(str(sl["created_at"]))}</div></div>'
                        f'<span class="v30-badge {"v30-badge-red" if sl["status"]!="Thành công" else ""}">{html.escape(str(sl["status"]))}</span></div>'
                        for sl in kb_ov.get("sync_logs", [])[:8]
                    ) or '<div class="v30-kpi-sub">Chưa có lịch sử đồng bộ nào.</div>'
                    st.markdown(f'<div class="v30-card" style="margin-top:8px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 14, "#e6cb75")} Lịch sử đồng bộ</span></div>{s_rows}</div>', unsafe_allow_html=True)

                with sy2:
                    bks = list_kb_backups()
                    bk_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div><div style="font-size:0.79rem;font-weight:700;color:#e6cb75;">{html.escape(b["filename"])}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.65);">{b["size_kb"]} KB • {html.escape(b["created_at"])}</div></div></div>'
                        for b in bks[:8]
                    ) or '<div class="v30-kpi-sub">Chưa có bản sao lưu nào (sao lưu tự động tạo trước mỗi lần sửa/xóa).</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("shield", 15, "#e6cb75")} Bản sao lưu an toàn UTF-8 ({len(bks)})</span></div>{bk_rows}</div>', unsafe_allow_html=True)
                    if bks:
                        sel_bk = st.selectbox("Chọn bản sao lưu khôi phục", [b["filename"] for b in bks], key="kb_bk_sel")
                        bk_chk = st.checkbox(f"Xác nhận khôi phục kho tri thức từ {sel_bk}", key="kb_bk_chk")
                        if st.button("Khôi phục bản sao lưu", key="kb_bk_restore_btn", disabled=not bk_chk, use_container_width=True):
                            ok_rs, msg_rs = safe_restore_kb_backup(verified_user, sel_bk)
                            if ok_rs:
                                st.success(msg_rs)
                                st.rerun()
                            else:
                                st.error(msg_rs)

            # ── TAB 5: GIÁM SÁT KHẢ NĂNG TRUY XUẤT & LIÊN KẾT CHƯA GIẢI ĐÁP ──
            elif kb_sub == "Giám sát truy xuất":
                mon = get_kb_retrieval_monitoring()
                lat_m = f"{mon['avg_retrieval_ms']} ms" if mon["avg_retrieval_ms"] is not None else "Chưa có log"
                st.markdown(
                    f'<div class="v30-mini-grid" style="grid-template-columns:repeat(3,1fr);">'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Tổng lượt truy xuất</div><div class="v30-mini-val">{mon["total_retrievals"]}</div><div class="v30-mini-foot"><span>Từ log thực tế</span></div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Thời gian truy xuất TB</div><div class="v30-mini-val">{lat_m}</div><div class="v30-mini-foot"><span>Hybrid RAG Local</span></div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Không tìm thấy tài liệu</div><div class="v30-mini-val" style="color:#e6cb75;">{len(mon["missed_questions"])}</div><div class="v30-mini-foot"><span>Liên kết Chưa giải đáp</span></div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                m_l, m_r = st.columns(2, gap="medium")
                with m_l:
                    td_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<span style="font-size:0.82rem;font-weight:700;color:#fff;">{html.escape(str(td["destination"]))}</span>'
                        f'<span class="v30-badge">{td["hits"]} lượt • {td["avg_ms"]} ms</span></div>'
                        for td in mon["top_destinations"]
                    ) or '<div class="v30-kpi-sub">Chưa có log truy xuất tài liệu.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Tri thức được sử dụng nhiều nhất</span></div>{td_html}</div>', unsafe_allow_html=True)
                with m_r:
                    un_chips = "".join(f'<span class="v30-badge v30-badge-neutral" style="margin:3px;">{html.escape(u)}</span>' for u in mon["unused_destinations"]) or '<span class="v30-kpi-sub">Tất cả điểm đến đã có lượt truy xuất.</span>'
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Điểm đến chưa có lượt truy xuất</span></div>'
                        f'<div style="display:flex;flex-wrap:wrap;gap:4px;">{un_chips}</div></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Chuyển đến Câu hỏi chưa giải đáp", key="kb_jump_uq_btn", use_container_width=True, type="primary"):
                        st.session_state.admin_nav = "unanswered"
                        st.rerun()

        # =====================================================================
        # PAGE 6: GIÁM SÁT CHATBOT AI (7 PHÂN KHU VẬN HÀNH THỰC TẾ 100% OFFLINE)
        # =====================================================================
        elif nav == "rag":
            # ── THANH BỘ LỌC THỜI GIAN & LÀM MỚI ──
            rf1, rf2, rf3, rf4 = st.columns([2.4, 2.4, 2.4, 2.8], gap="small")
            with rf1:
                ai_range = st.selectbox(
                    "Khoảng thời gian giám sát",
                    ["30 ngày", "7 ngày", "Hôm nay", "Tùy chọn"],
                    label_visibility="collapsed",
                    key="ai_mon_range_sel",
                )
            c_start_str, c_end_str = None, None
            if ai_range == "Tùy chọn":
                with rf2:
                    d_from = st.date_input("Từ ngày", value=datetime.now().date(), label_visibility="collapsed", key="ai_mon_dfrom")
                    c_start_str = d_from.strftime("%Y-%m-%d")
                with rf3:
                    d_to = st.date_input("Đến ngày", value=datetime.now().date(), label_visibility="collapsed", key="ai_mon_dto")
                    c_end_str = d_to.strftime("%Y-%m-%d")
            else:
                with rf2:
                    st.markdown('<div style="padding-top:9px;font-size:0.75rem;color:rgba(220,235,228,0.65);">Nguồn: Telemetry trực tiếp + Log SQLite</div>', unsafe_allow_html=True)
                with rf3:
                    st.markdown('<div style="padding-top:9px;font-size:0.75rem;color:#34d399;font-weight:600;">100% Offline • Không khởi tạo lại Engine</div>', unsafe_allow_html=True)
            with rf4:
                if st.button("Làm mới số liệu", key="ai_mon_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            start_dt, end_dt = resolve_date_range(ai_range, c_start_str, c_end_str)
            ai_data = get_ai_monitor_bundle(start_dt, end_dt)
            ov = ai_data["overview"]
            hl = get_system_health_real()

            sr_txt = f"{ov['success_rate']}%" if ov["success_rate"] is not None else "Chưa có dữ liệu"
            lat_txt = f"{ov['avg_latency_ms']} ms" if ov["avg_latency_ms"] is not None else "Chưa có log"

            # ── 6 KPI TỔNG QUAN AI (A) ──
            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);margin-bottom:14px;">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("activity", 12, "#e6cb75")} Tổng lượt xử lý</div><div class="v30-mini-val">{ov["total_runs"]}</div><div class="v30-mini-foot"><span>Telemetry: {ov["telemetry_runs"]}</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("check", 12, "#34d399")} Xử lý thành công</div><div class="v30-mini-val" style="color:#34d399;">{ov["success_runs"]}</div><div class="v30-mini-foot"><span>Kỹ thuật ổn định</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("alert", 12, "#fca5a5")} Thất bại / Cần xem</div><div class="v30-mini-val" style="color:{"#fca5a5" if ov["failed_runs"]>0 else "#F3F8F5"};">{ov["failed_runs"]}</div><div class="v30-mini-foot"><span>Ngoài PV / Lỗi</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("compass", 12, "#34d399")} Tỷ lệ thành công</div><div class="v30-mini-val" style="font-size:1.35rem;">{sr_txt}</div><div class="v30-mini-foot"><span>Không phải Accuracy</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("clock", 12, "#e6cb75")} Phản hồi TB</div><div class="v30-mini-val" style="font-size:1.30rem;">{lat_txt}</div><div class="v30-mini-foot"><span>Đo thực tế</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("shield", 12, "#fca5a5")} Số lỗi AI ghi nhận</div><div class="v30-mini-val" style="color:{"#fca5a5" if ov["error_count"]>0 else "#34d399"};">{ov["error_count"]}</div><div class="v30-mini-foot"><span>ai_error_logs</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            ai_tabs = ["Tổng quan AI", "Pipeline", "Retrieval", "Chất lượng phản hồi", "Hiệu suất", "Nhật ký lỗi", "Kiểm thử AI"]
            if st.session_state.get("adm_ai_subview") not in ai_tabs:
                st.session_state.adm_ai_subview = ai_tabs[0]
            ai_sub = st.radio("Phân khu giám sát AI", ai_tabs, index=ai_tabs.index(st.session_state.adm_ai_subview), horizontal=True, label_visibility="collapsed", key="ai_sub_rad")
            st.session_state.adm_ai_subview = ai_sub

            # ── TAB A: TỔNG QUAN AI ──
            if ai_sub == "Tổng quan AI":
                a1, a2 = st.columns([6.0, 4.0], gap="medium")
                with a1:
                    ts = ov.get("time_series", [])
                    chart_html = _svg_v30_area_chart(ts) if ts else '<div class="v30-kpi-sub" style="padding:28px 0;text-align:center;">Chưa có lượt xử lý nào trong khoảng thời gian đã chọn.</div>'
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Lượt xử lý AI theo thời gian</span>'
                        f'<span class="v30-badge">{html.escape(ai_range)}</span></div>{chart_html}</div>',
                        unsafe_allow_html=True,
                    )
                with a2:
                    sf_items = []
                    if ov["success_runs"] > 0:
                        sf_items.append(("Thành công kỹ thuật", ov["success_runs"]))
                    if ov["failed_runs"] > 0:
                        sf_items.append(("Thất bại / Ngoài PV", ov["failed_runs"]))
                    donut_html = _svg_v30_topic_donut(sf_items) if sf_items else '<div class="v30-kpi-sub" style="padding:20px 0;">Chưa có dữ liệu tỷ lệ thành công/thất bại.</div>'
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("check", 15, "#e6cb75")} Tỷ lệ thành công & thất bại</span></div>{donut_html}</div>',
                        unsafe_allow_html=True,
                    )

                a3, a4 = st.columns(2, gap="medium")
                with a3:
                    ed = ov.get("error_distribution", [])
                    mx_e = max([c for _, c in ed] + [1])
                    ed_html = "".join(
                        f'<div style="margin-bottom:8px;"><div style="display:flex;justify-content:space-between;font-size:0.76rem;">'
                        f'<span style="color:#F3F8F5;">{html.escape(k)}</span><span style="color:#fca5a5;font-weight:700;">{v}</span></div>'
                        f'<div class="v30-bar-track"><div class="v30-bar-fill" style="width:{max(12, int(v*100/mx_e))}%;background:linear-gradient(90deg,#ef4444,#fca5a5);"></div></div></div>'
                        for k, v in ed
                    ) or '<div class="v30-kpi-sub">Không ghi nhận lỗi AI nào trong kỳ này.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#fca5a5")} Phân bố các loại lỗi AI</span></div>{ed_html}</div>', unsafe_allow_html=True)
                with a4:
                    anoms = ov.get("anomalies", [])
                    an_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div style="min-width:0;flex:1;"><div style="font-size:0.79rem;font-weight:700;color:#fff;">{html.escape(str(an["query"]))}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.65);">{html.escape(str(an["created_at"]))} • {html.escape(str(an["status"]))}</div></div>'
                        f'<span class="v30-badge v30-badge-red">{an["total_ms"]} ms</span></div>'
                        for an in anoms[:6]
                    ) or '<div class="v30-kpi-sub">Chưa phát hiện thời điểm có độ trễ bất thường trong kỳ này.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 15, "#e6cb75")} Thời điểm hoạt động bất thường</span></div>{an_html}</div>', unsafe_allow_html=True)

            # ── TAB B: GIÁM SÁT PIPELINE ──
            elif ai_sub == "Pipeline":
                pl = ai_data["pipeline"]
                st.markdown(
                    f'<div class="v30-card" style="margin-bottom:12px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("cpu", 15, "#34d399")} Quy trình xử lý thực tế (LangChain LCEL + AI Guard)</span>'
                    f'<span class="v30-badge">Đo trên {ov["telemetry_runs"]} lượt có telemetry</span></div>'
                    f'<div class="v30-kpi-sub">Phản ánh chính xác 6 giai đoạn trong <code>app.py</code> & <code>chatbot_engine.py</code>. Các bản ghi lịch sử trước khi bật telemetry không bị suy diễn thời gian từng bước.</div></div>',
                    unsafe_allow_html=True,
                )
                st_cards = ""
                for stg in pl["stages"]:
                    avg_s = f"{stg['avg_ms']} ms" if stg["avg_ms"] is not None else "—"
                    fr_s = f"{stg['fail_rate']}%" if stg["fail_rate"] is not None else "—"
                    b_cls = "v30-badge-red" if stg["status"] == "Cảnh báo" else ("v30-badge-neutral" if stg["status"] == "Chưa có telemetry" else "")
                    st_cards += (
                        f'<div class="v30-dest-card">'
                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
                        f'<span class="v30-badge {b_cls}">{html.escape(stg["status"])}</span>'
                        f'<span style="font-size:0.74rem;color:#e6cb75;font-weight:700;">{avg_s}</span></div>'
                        f'<div style="font-size:0.84rem;font-weight:700;color:#fff;margin-bottom:6px;">{html.escape(stg["stage"])}</div>'
                        f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.72);">Lượt: <b>{stg["runs"]}</b> • Lỗi: <b>{stg["errors"]}</b> • Tỷ lệ lỗi: <b>{fr_s}</b></div>'
                        f'</div>'
                    )
                st.markdown(f'<div class="v30-dest-grid" style="margin-bottom:14px;">{st_cards}</div>', unsafe_allow_html=True)

                traces = pl.get("recent_traces", [])
                if traces:
                    tr_opts = {
                        f"#{t['id']} | {t['created_at']} | {t['pipeline_route']} | {t['total_ms']} ms — {str(t['query_text'])[:42]}": t
                        for t in traces
                    }
                    sel_tr_lbl = st.selectbox("Xem chi tiết từng bước của một lượt xử lý", list(tr_opts.keys()), key="ai_pl_trace_sel")
                    tr = tr_opts[sel_tr_lbl]
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">Chi tiết Trace #{tr["id"]} ({html.escape(str(tr["pipeline_route"]))})</span>'
                        f'<span class="v30-badge">{tr["total_ms"]} ms</span></div>'
                        f'<div style="font-size:0.80rem;color:#fff;margin-bottom:8px;"><b>Câu hỏi:</b> {html.escape(str(tr["query_text"]))}</div>'
                        f'<div style="display:grid;grid-template-columns:repeat(6,1fr);gap:8px;font-size:0.74rem;">'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">1. Tiếp nhận</div><div style="font-weight:700;color:#fff;">{tr["receive_ms"]} ms</div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">2. Tiền xử lý</div><div style="font-weight:700;color:#fff;">{tr["preprocess_ms"]} ms</div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">3. Truy xuất</div><div style="font-weight:700;color:#34d399;">{tr["retrieval_ms"]} ms</div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">4. Xếp hạng</div><div style="font-weight:700;color:#fff;">{tr["postprocess_ms"]} ms</div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">5. Tạo trả lời</div><div style="font-weight:700;color:#e6cb75;">{tr["generation_ms"]} ms</div></div>'
                        f'<div class="v30-mini"><div class="v30-mini-lbl">6. Lưu lịch sử</div><div style="font-weight:700;color:#fff;">{tr["save_ms"]} ms</div></div>'
                        f'</div></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.info("Chưa có lượt xử lý mới nào ghi nhận telemetry từng bước. Hãy thử gửi câu hỏi ở Chatbot hoặc chạy thử tại tab Kiểm thử AI.")

            # ── TAB C: GIÁM SÁT RETRIEVAL ──
            elif ai_sub == "Retrieval":
                rt = ai_data["retrieval"]
                st.markdown(
                    f'<div class="v30-card" style="margin-bottom:12px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("search", 15, "#34d399")} Thuật toán Retrieval xác nhận từ mã nguồn</span><span class="v30-badge">Hybrid Retrieval</span></div>'
                    f'<div style="font-size:0.80rem;color:rgba(220,235,228,0.85);">'
                    f'<b>LangChain BM25Retriever</b> (k=10) + <b>FAISS Semantic Vector Store</b> (<code>multilingual-e5-small</code>, k=6) '
                    f'+ <b>Reciprocal Rank Fusion (RRF, k=60)</b> + <b>TF-IDF Cosine Similarity</b> + <b>Entity Boosting (+0.35)</b>. '
                    f'FAISS Index: <b>{"Sẵn sàng" if hl.get("faiss_ok") else "Dự phòng BM25+TF-IDF"}</b> ({hl.get("faiss_size_mb", 0)} MB).</div></div>',
                    unsafe_allow_html=True,
                )
                r_ms_t = f"{rt['avg_retrieval_ms']} ms" if rt["avg_retrieval_ms"] is not None else "Chưa có log"
                r_doc_t = f"{rt['avg_docs_returned']}" if rt["avg_docs_returned"] is not None else "—"
                st.markdown(
                    f'<div class="v30-mini-grid" style="grid-template-columns:repeat(5,1fr);margin-bottom:14px;">'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Tổng lượt truy xuất</div><div class="v30-mini-val">{rt["total_retrievals"]}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Tìm được kết quả</div><div class="v30-mini-val" style="color:#34d399;">{rt["found_count"]}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Không tìm thấy</div><div class="v30-mini-val" style="color:#e6cb75;">{rt["not_found_count"]}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Thời gian TB</div><div class="v30-mini-val" style="font-size:1.3rem;">{r_ms_t}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Tài liệu TB / lượt</div><div class="v30-mini-val">{r_doc_t}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                c1, c2 = st.columns(2, gap="medium")
                with c1:
                    td_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<span style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(d["title"])}</span>'
                        f'<span class="v30-badge">{d["hits"]} lượt' + (f' • điểm {d["avg_score"]}' if d["avg_score"] is not None else '') + '</span></div>'
                        for d in rt.get("top_docs", [])
                    ) or '<div class="v30-kpi-sub">Chưa có log điểm truy xuất tài liệu.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#34d399")} Tài liệu truy xuất thường xuyên</span></div>{td_html}</div>', unsafe_allow_html=True)
                with c2:
                    ms_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div style="min-width:0;flex:1;"><div style="font-size:0.79rem;color:#fff;">{html.escape(str(mq["query"])[:64])}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.62);">{html.escape(str(mq["created_at"]))}</div></div>'
                        f'<span class="v30-badge v30-badge-gold">{html.escape(str(mq["status"]))}</span></div>'
                        for mq in rt.get("missed_questions", [])[:8]
                    ) or '<div class="v30-kpi-sub">Chưa ghi nhận câu hỏi không tìm được tài liệu phù hợp trong kỳ này.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#e6cb75")} Câu hỏi không tìm được tài liệu</span></div>{ms_html}</div>', unsafe_allow_html=True)

                rlogs = rt.get("recent_retrieval_logs", [])
                if rlogs:
                    df_ret = pd.DataFrame([
                        {
                            "Trace": f"#{r['processing_log_id']}",
                            "Hạng": r["doc_rank"],
                            "STT KB": r["doc_stt"],
                            "Điểm đến": r["destination"],
                            "BM25 Rank": r["bm25_rank"],
                            "FAISS Sim": r["faiss_sim"],
                            "TF-IDF Sim": r["tfidf_sim"],
                            "RRF": r["rrf_score"],
                            "Tổng điểm": r["combined_score"],
                            "Thời điểm": r["created_at"],
                        }
                        for r in rlogs[:20]
                    ])
                    st.markdown('<div style="font-size:0.82rem;font-weight:700;color:#e6cb75;margin:10px 0 6px;">Điểm số truy xuất chi tiết từng tài liệu (ai_retrieval_logs)</div>', unsafe_allow_html=True)
                    st.dataframe(df_ret, use_container_width=True, hide_index=True)

            # ── TAB D: GIÁM SÁT CHẤT LƯỢNG PHẢN HỒI ──
            elif ai_sub == "Chất lượng phản hồi":
                ql = ai_data["quality"]
                st.markdown(
                    '<div class="v30-card" style="margin-bottom:12px;border-color:rgba(230,203,117,0.35);">'
                    '<div style="font-size:0.78rem;color:#e6cb75;font-weight:600;">Lưu ý khoa học: Thành công về mặt kỹ thuật không đồng nghĩa với câu trả lời đúng nội dung. Hệ thống không hiển thị chỉ số Accuracy vì chưa có tập đáp án chuẩn gán nhãn cho hội thoại thực tế.</div></div>',
                    unsafe_allow_html=True,
                )
                q1, q2 = st.columns([4.2, 5.8], gap="medium")
                with q1:
                    q_dist = ql.get("distribution", [])
                    qd_html = _svg_v30_topic_donut(q_dist) if q_dist else '<div class="v30-kpi-sub">Chưa có dữ liệu phân loại chất lượng.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("check", 15, "#34d399")} Phân bố 6 nhóm kết quả xử lý</span></div>{qd_html}</div>', unsafe_allow_html=True)
                with q2:
                    cases = ql.get("attention_cases", []) or ql.get("all_turns", [])
                    if cases:
                        c_opts = {
                            f"[{c['quality_class']}] {c['created_at']} — {str(c['query'])[:44]}": c
                            for c in cases[:25]
                        }
                        sel_c_lbl = st.selectbox("Chọn trường hợp để kiểm tra chi tiết", list(c_opts.keys()), key="ai_ql_case_sel")
                        cc = c_opts[sel_c_lbl]
                        err_line_html = f'<div style="margin-top:6px;font-size:0.74rem;color:#fca5a5;"><b>Lỗi:</b> {html.escape(str(cc["error_detail"]))}</div>' if cc.get("error_detail") else ""
                        st.markdown(
                            f'<div class="v30-card">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">Chi tiết phản hồi</span><span class="v30-badge v30-badge-gold">{html.escape(str(cc["quality_class"]))}</span></div>'
                            f'<div style="font-size:0.80rem;color:#fff;margin-bottom:6px;"><b>Câu hỏi gốc:</b> {html.escape(str(cc["query"]))}</div>'
                            f'<div style="font-size:0.78rem;color:rgba(220,235,228,0.85);margin-bottom:8px;"><b>Trả lời Chatbot:</b> {html.escape(str(cc["answer"])[:350])}</div>'
                            f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.68);">Hội thoại: <code>{html.escape(str(cc.get("conversation_id") or "—"))}</code> • Trạng thái: <b>{html.escape(str(cc["status"]))}</b> • Độ trễ: <b>{cc["total_ms"]} ms</b></div>'
                            f'{err_line_html}'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if cc.get("proc_id") and cc["proc_id"] in ql.get("retrieval_by_proc", {}):
                            rdocs = ql["retrieval_by_proc"][cc["proc_id"]]
                            rd_txt = "".join(
                                f'<div class="v30-row-item" style="justify-content:space-between;font-size:0.75rem;">'
                                f'<span>#{rd["doc_rank"]} • {html.escape(str(rd["destination"]))}</span>'
                                f'<span class="v30-badge">Điểm: {rd["combined_score"]}</span></div>'
                                for rd in rdocs[:3]
                            )
                            st.markdown(f'<div class="v30-card" style="margin-top:6px;"><div class="v30-card-hd"><span class="v30-card-title">Tài liệu đã truy xuất</span></div>{rd_txt}</div>', unsafe_allow_html=True)
                        if cc.get("conversation_id") and not str(cc["conversation_id"]).startswith("admin_test_"):
                            if st.button("Mở hội thoại liên quan", key="ai_ql_open_conv_btn", use_container_width=True, type="primary"):
                                st.session_state.adm_sel_conv_id = str(cc["conversation_id"])
                                st.session_state.admin_nav = "conversations"
                                st.rerun()
                    else:
                        st.info("Chưa có lượt phản hồi nào trong khoảng thời gian đã chọn.")

            # ── TAB E: HIỆU SUẤT HỆ THỐNG ──
            elif ai_sub == "Hiệu suất":
                pf = ai_data["performance"]
                res_sys = pf["resources"]
                p50_t = f"{pf['p50_ms']} ms" if pf["p50_ms"] is not None else "Cần >= 5 mẫu"
                p95_t = f"{pf['p95_ms']} ms" if pf["p95_ms"] is not None else "Cần >= 5 mẫu"
                p99_t = f"{pf['p99_ms']} ms" if pf["p99_ms"] is not None else "Cần >= 5 mẫu"
                avg_t = f"{pf['avg_ms']} ms" if pf["avg_ms"] is not None else "Chưa có log"
                ram_p = f"{res_sys['process_ram_mb']} MB" if res_sys["process_ram_mb"] is not None else "Không khả dụng"
                ram_s = f"{res_sys['system_ram_used_pct']}% / {res_sys['system_ram_total_gb']} GB" if res_sys["system_ram_used_pct"] is not None else "—"
                cpu_t = f"{res_sys['cpu_pct']}%" if res_sys["cpu_pct"] is not None else "Không khả dụng"

                st.markdown(
                    f'<div class="v30-mini-grid" style="grid-template-columns:repeat(4,1fr);margin-bottom:12px;">'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">Phản hồi TB ({pf["sample_count"]} mẫu)</div><div class="v30-mini-val" style="font-size:1.3rem;">{avg_t}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">P50 (Trung vị)</div><div class="v30-mini-val" style="font-size:1.3rem;color:#34d399;">{p50_t}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">P95</div><div class="v30-mini-val" style="font-size:1.3rem;color:#e6cb75;">{p95_t}</div></div>'
                    f'<div class="v30-mini"><div class="v30-mini-lbl">P99</div><div class="v30-mini-val" style="font-size:1.3rem;color:#fca5a5;">{p99_t}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                e1, e2 = st.columns(2, gap="medium")
                with e1:
                    pre_ms_s = f"{pf['avg_preprocess_ms']} ms" if pf["avg_preprocess_ms"] is not None else "Chưa có telemetry"
                    ret_ms_s = f"{pf['avg_retrieval_ms']} ms" if pf["avg_retrieval_ms"] is not None else "Chưa có telemetry"
                    gen_ms_s = f"{pf['avg_generation_ms']} ms" if pf["avg_generation_ms"] is not None else "Chưa có telemetry"
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 15, "#e6cb75")} Phân rã thời gian từng bước (ms)</span></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>Tiền xử lý câu hỏi</span><b style="color:#fff;">{pre_ms_s}</b></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>Truy xuất kho tri thức (Hybrid RAG)</span><b style="color:#34d399;">{ret_ms_s}</b></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>Tạo câu trả lời (Template / Ollama)</span><b style="color:#e6cb75;">{gen_ms_s}</b></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with e2:
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("cpu", 15, "#34d399")} Tài nguyên máy chủ cục bộ</span><span class="v30-badge">{html.escape(res_sys["ram_source"])}</span></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>RAM tiến trình Streamlit/Chatbot</span><b style="color:#34d399;">{ram_p}</b></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>RAM hệ thống đang dùng</span><b style="color:#e6cb75;">{ram_s}</b></div>'
                        f'<div class="v30-row-item" style="justify-content:space-between;"><span>CPU</span><b style="color:rgba(220,235,228,0.72);">{cpu_t}</b></div>'
                        f'<div class="v30-kpi-sub" style="margin-top:6px;">{html.escape(res_sys["cpu_note"])}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            # ── TAB F: NHẬT KÝ LỖI AI ──
            elif ai_sub == "Nhật ký lỗi":
                ef1, ef2, ef3, ef4 = st.columns([3.4, 2.2, 2.2, 2.2], gap="small")
                with ef1:
                    err_q = st.text_input("Tìm lỗi", placeholder="Mã lỗi, mô tả, conversation_id...", label_visibility="collapsed", key="ai_err_q")
                with ef2:
                    err_t = st.selectbox("Loại lỗi", ["Tất cả"] + AI_ERROR_TYPES, label_visibility="collapsed", key="ai_err_type")
                with ef3:
                    err_sev = st.selectbox("Mức độ", ["Tất cả", "Cao", "Trung bình", "Thấp"], label_visibility="collapsed", key="ai_err_sev")
                with ef4:
                    err_st = st.selectbox("Trạng thái", ["Tất cả", "chua_xu_ly", "da_xu_ly"], format_func=lambda x: {"Tất cả": "Tất cả trạng thái", "chua_xu_ly": "Chưa xử lý", "da_xu_ly": "Đã xử lý"}[x], label_visibility="collapsed", key="ai_err_st")

                ep1, ep2 = st.columns([2.5, 7.5], gap="small")
                with ep1:
                    err_page = int(st.number_input("Trang lỗi", min_value=1, value=1, step=1, label_visibility="collapsed", key="ai_err_page"))
                err_rows, err_total = get_ai_error_logs_paginated(start_dt, end_dt, search=err_q, error_type=err_t, severity=err_sev, res_status=err_st, page=err_page, page_size=10)
                with ep2:
                    if err_rows:
                        st.download_button(
                            f"Xuất CSV nhật ký lỗi ({len(err_rows)} dòng)",
                            data=export_ai_errors_csv(err_rows),
                            file_name=f"ai_error_logs_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                            mime="text/csv",
                            key="ai_err_csv_btn",
                        )

                if err_rows:
                    el_l, el_r = st.columns([5.6, 4.4], gap="medium")
                    with el_l:
                        e_html = "".join(
                            f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                            f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(e["error_code"])} • {html.escape(e["error_type"])}</div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.68);">{html.escape(str(e["description"])[:88])} • {html.escape(e["created_at"])}</div></div>'
                            f'<span class="v30-badge {"v30-badge-red" if e["resolution_status"]=="chua_xu_ly" else ""}">{"Chưa xử lý" if e["resolution_status"]=="chua_xu_ly" else "Đã xử lý"}</span></div>'
                            for e in err_rows
                        )
                        st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("alert", 15, "#fca5a5")} Nhật ký lỗi AI ({err_total})</span><span class="v30-badge">Ẩn dữ liệu nhạy cảm</span></div>{e_html}</div>', unsafe_allow_html=True)
                    with el_r:
                        e_map = {f"#{e['id']} • {e['error_code']} ({e['error_type']})": e for e in err_rows}
                        sel_e_lbl = st.selectbox("Chọn lỗi xem chi tiết & cập nhật", list(e_map.keys()), key="ai_err_sel")
                        se = e_map[sel_e_lbl]
                        st.markdown(
                            f'<div class="v30-card" style="margin-bottom:8px;">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{html.escape(se["error_code"])}</span><span class="v30-badge v30-badge-gold">Mức: {html.escape(se["severity"])}</span></div>'
                            f'<div style="font-size:0.78rem;color:#fff;margin-bottom:6px;">{html.escape(se["description"])}</div>'
                            f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.68);">Hội thoại: <code>{html.escape(str(se.get("conversation_id") or "—"))}</code> • Thời điểm: {html.escape(se["created_at"])}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if se.get("conversation_id") and not str(se["conversation_id"]).startswith("admin_test_"):
                            if st.button("Mở hội thoại liên quan", key="ai_err_open_conv_btn", use_container_width=True):
                                st.session_state.adm_sel_conv_id = str(se["conversation_id"])
                                st.session_state.admin_nav = "conversations"
                                st.rerun()
                        with st.form(f"ai_err_resolve_form_{se['id']}"):
                            new_st_val = st.selectbox("Trạng thái xử lý", ["chua_xu_ly", "da_xu_ly"], index=0 if se["resolution_status"] == "chua_xu_ly" else 1, format_func=lambda x: "Chưa xử lý" if x == "chua_xu_ly" else "Đã xử lý")
                            note_val = st.text_area("Ghi chú xử lý", value=str(se.get("resolution_note") or ""), height=70)
                            if st.form_submit_button("Lưu trạng thái xử lý", use_container_width=True, type="primary"):
                                ok_r, msg_r = resolve_ai_error_backend(verified_user, se["id"], new_st_val, note_val)
                                if ok_r:
                                    st.success(msg_r)
                                    st.rerun()
                                else:
                                    st.error(msg_r)
                else:
                    st.markdown('<div class="v30-card"><div class="v30-kpi-sub">Không có bản ghi lỗi AI nào phù hợp bộ lọc (hệ thống đang vận hành ổn định).</div></div>', unsafe_allow_html=True)

            # ── TAB G: KIỂM THỬ & ĐÁNH GIÁ AI TRỰC TIẾP (12 NHÓM KỊCH BẢN OFFLINE) ──
            elif ai_sub == "Kiểm thử AI":
                t1, t2 = st.columns([5.0, 5.0], gap="medium")
                with t1:
                    sc_map = {s["group"]: s for s in ADMIN_TEST_SCENARIOS}
                    sel_grp = st.selectbox("Chọn 1 trong 12 nhóm kịch bản kiểm thử chuẩn", list(sc_map.keys()), key="ai_tst_grp")
                    sc = sc_map[sel_grp]
                    q_test = st.text_area("Câu hỏi kiểm thử (có thể tùy chỉnh)", value=sc["query"], height=84, key=f"ai_tst_q_{sel_grp}")
                    exp_kw = st.text_input("Từ khóa kỳ vọng (tùy chọn, để trống nếu không có đáp án chuẩn)", value=sc.get("expected_keyword", ""), key=f"ai_tst_kw_{sel_grp}")
                    if sc["mode"] == "multi_turn":
                        st.caption(f"Chế độ hội thoại nhiều lượt: Lượt 1 = '{sc['turns'][0]}' -> Lượt 2 = '{q_test}'")
                    elif sc["mode"] == "timeout_sim":
                        st.caption("Chế độ kiểm thử Timeout Guard cục bộ (tự ngắt sau 2.0s và ghi nhận vào Nhật ký lỗi AI).")

                    if st.button("Chạy kiểm thử trên Chatbot cục bộ", key="ai_tst_run_btn", use_container_width=True, type="primary"):
                        bot_inst = get_cached_chatbot_for_admin()
                        turns_arg = [sc["turns"][0], q_test] if sc["mode"] == "multi_turn" else None
                        with st.spinner("Đang thực thi kiểm thử 100% offline..."):
                            ok_t, msg_t, t_res = run_admin_ai_test(
                                verified_user,
                                bot_inst,
                                test_group=sel_grp,
                                query=q_test,
                                mode=sc["mode"],
                                turns=turns_arg,
                                expected_keyword=exp_kw,
                            )
                        if ok_t and t_res:
                            st.session_state.adm_last_ai_test = t_res
                            st.success(f"Hoàn tất kiểm thử #{t_res['id']} trong {t_res['total_ms']} ms ({t_res['eval_result']}).")
                        else:
                            st.error(msg_t)

                with t2:
                    last_t = st.session_state.get("adm_last_ai_test")
                    if last_t:
                        lt_err_html = f'<div style="margin-top:6px;font-size:0.73rem;color:#fca5a5;"><b>Lỗi:</b> {html.escape(str(last_t["error_detail"]))}</div>' if last_t.get("error_detail") else ""
                        st.markdown(
                            f'<div class="v30-card">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">Kết quả kiểm thử gần nhất (#{last_t["id"]})</span><span class="v30-badge">{last_t["total_ms"]} ms</span></div>'
                            f'<div style="font-size:0.78rem;color:#fff;margin-bottom:6px;"><b>Đầu vào:</b> {html.escape(str(last_t["input_query"]))}</div>'
                            f'<div style="font-size:0.78rem;color:rgba(220,235,228,0.88);margin-bottom:8px;"><b>Trả lời:</b> {html.escape(str(last_t["bot_answer"])[:420])}</div>'
                            f'<div style="font-size:0.73rem;color:#e6cb75;">Trạng thái: <b>{html.escape(str(last_t["status"]))}</b> • Đánh giá: <b>{html.escape(str(last_t["eval_result"]))}</b> • Tài liệu: <b>{last_t["docs_returned"]}</b></div>'
                            f'{lt_err_html}'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if last_t.get("retrieved_docs"):
                            rd_rows = "".join(
                                f'<div class="v30-row-item" style="justify-content:space-between;font-size:0.74rem;">'
                                f'<span>#{rd.get("doc_rank", 1)} • {html.escape(str(rd.get("destination", "")))} ({html.escape(str(rd.get("province", "")))})</span>'
                                f'<span class="v30-badge">Tổng: {rd.get("combined_score")} • TF-IDF: {rd.get("tfidf_sim")}</span></div>'
                                for rd in last_t["retrieved_docs"][:3]
                            )
                            st.markdown(f'<div class="v30-card" style="margin-top:6px;"><div class="v30-card-hd"><span class="v30-card-title">Tài liệu truy xuất được</span></div>{rd_rows}</div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="v30-card"><div class="v30-kpi-sub">Chọn một kịch bản bên trái và bấm <b>Chạy kiểm thử trên Chatbot cục bộ</b> để xem câu trả lời, tài liệu truy xuất và độ trễ thực tế.</div></div>', unsafe_allow_html=True)

                # Lịch sử kiểm thử đã lưu
                hist_runs = get_ai_test_history(limit=15)
                if hist_runs:
                    st.markdown(f'<div style="font-size:0.82rem;font-weight:700;color:#e6cb75;margin:12px 0 6px;">Lịch sử kiểm thử AI đã lưu ({len(hist_runs)} lần gần nhất)</div>', unsafe_allow_html=True)
                    df_th = pd.DataFrame([
                        {
                            "ID": f"#{h['id']}",
                            "Nhóm kiểm thử": h["test_group"],
                            "Câu hỏi": str(h["input_query"])[:52],
                            "Trạng thái": h["status"],
                            "Độ trễ (ms)": h["total_ms"],
                            "Tài liệu": h["docs_returned"],
                            "Đánh giá": h["eval_result"],
                            "Thời điểm": h["created_at"],
                        }
                        for h in hist_runs
                    ])
                    st.dataframe(df_th, use_container_width=True, hide_index=True)

        # =====================================================================
        # PAGE 7: NHẬT KÝ & BẢO MẬT (6 PHÂN KHU KIỂM SOÁT & SAO LƯU OFFLINE)
        # =====================================================================
        elif nav == "logs":
            sf1, sf2, sf3, sf4 = st.columns([2.4, 2.4, 2.4, 2.8], gap="small")
            with sf1:
                sec_range = st.selectbox(
                    "Khoảng thời gian bảo mật",
                    ["30 ngày", "7 ngày", "Hôm nay", "Tùy chọn"],
                    label_visibility="collapsed",
                    key="sec_mon_range_sel",
                )
            sc_start, sc_end = None, None
            if sec_range == "Tùy chọn":
                with sf2:
                    sd_from = st.date_input("Từ ngày", value=datetime.now().date(), label_visibility="collapsed", key="sec_dfrom")
                    sc_start = sd_from.strftime("%Y-%m-%d")
                with sf3:
                    sd_to = st.date_input("Đến ngày", value=datetime.now().date(), label_visibility="collapsed", key="sec_dto")
                    sc_end = sd_to.strftime("%Y-%m-%d")
            else:
                with sf2:
                    st.markdown('<div style="padding-top:9px;font-size:0.75rem;color:rgba(220,235,228,0.68);">Nhật ký kiểm toán chỉ đọc (Immutable)</div>', unsafe_allow_html=True)
                with sf3:
                    st.markdown('<div style="padding-top:9px;font-size:0.75rem;color:#34d399;font-weight:600;">RBAC Backend • Ẩn mật khẩu & token</div>', unsafe_allow_html=True)
            with sf4:
                if st.button("Làm mới bảo mật", key="sec_refresh_btn", use_container_width=True):
                    st.cache_data.clear()
                    st.rerun()

            sec_start_dt, sec_end_dt = resolve_date_range(sec_range, sc_start, sc_end)
            sec_ov = get_security_overview_bundle(sec_start_dt, sec_end_dt)

            # ── 6 KPI TỔNG QUAN BẢO MẬT (A) ──
            st.markdown(
                f'<div class="v30-mini-grid" style="grid-template-columns:repeat(6,1fr);margin-bottom:14px;">'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("activity", 12, "#e6cb75")} Tổng hoạt động</div><div class="v30-mini-val">{sec_ov["total_activities"]}</div><div class="v30-mini-foot"><span>Đăng nhập + Audit</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("check", 12, "#34d399")} Đăng nhập OK</div><div class="v30-mini-val" style="color:#34d399;">{sec_ov["login_success"]}</div><div class="v30-mini-foot"><span>Xác thực hợp lệ</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("alert", 12, "#fca5a5")} Đăng nhập lỗi</div><div class="v30-mini-val" style="color:{"#fca5a5" if sec_ov["login_failed"]>0 else "#F3F8F5"};">{sec_ov["login_failed"]}</div><div class="v30-mini-foot"><span>Sai MK / Khóa</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("shield", 12, "#e6cb75")} Thao tác Admin</div><div class="v30-mini-val">{sec_ov["admin_actions"]}</div><div class="v30-mini-foot"><span>Audit Log thật</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("lock", 12, "#fca5a5")} Bị từ chối</div><div class="v30-mini-val" style="color:{"#fca5a5" if sec_ov["access_denied"]>0 else "#34d399"};">{sec_ov["access_denied"]}</div><div class="v30-mini-foot"><span>ACCESS_DENIED</span></div></div>'
                f'<div class="v30-mini"><div class="v30-mini-lbl">{_lucide("bell", 12, "#e6cb75")} Cảnh báo mở</div><div class="v30-mini-val" style="color:{"#e6cb75" if sec_ov["unresolved_alerts"]>0 else "#34d399"};">{sec_ov["unresolved_alerts"]}</div><div class="v30-mini-foot"><span>Cần kiểm tra</span></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            sec_tabs = ["Tổng quan bảo mật", "Nhật ký hoạt động", "Nhật ký đăng nhập", "Phân quyền & RBAC", "Cảnh báo bảo mật", "Sao lưu & Khôi phục"]
            if st.session_state.get("adm_sec_subview") not in sec_tabs:
                st.session_state.adm_sec_subview = sec_tabs[0]
            sec_sub = st.radio("Phân khu bảo mật", sec_tabs, index=sec_tabs.index(st.session_state.adm_sec_subview), horizontal=True, label_visibility="collapsed", key="sec_sub_rad")
            st.session_state.adm_sec_subview = sec_sub

            # ── TAB A: TỔNG QUAN BẢO MẬT ──
            if sec_sub == "Tổng quan bảo mật":
                s1, s2 = st.columns([6.0, 4.0], gap="medium")
                with s1:
                    s_ts = sec_ov.get("activity_series", [])
                    s_chart = _svg_v30_area_chart(s_ts) if s_ts else '<div class="v30-kpi-sub" style="padding:24px 0;text-align:center;">Chưa có hoạt động bảo mật nào trong kỳ đã chọn.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("activity", 15, "#34d399")} Hoạt động bảo mật theo thời gian</span><span class="v30-badge">{html.escape(sec_range)}</span></div>{s_chart}</div>', unsafe_allow_html=True)
                with s2:
                    edist = sec_ov.get("event_distribution", [])
                    ed_donut = _svg_v30_topic_donut(edist) if edist else '<div class="v30-kpi-sub" style="padding:20px 0;">Chưa có dữ liệu phân loại sự kiện.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("shield", 15, "#e6cb75")} Phân loại sự kiện bảo mật</span></div>{ed_donut}</div>', unsafe_allow_html=True)

                s3, s4 = st.columns(2, gap="medium")
                with s3:
                    ev_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(str(ev["actor"]))} • {html.escape(str(ev["action"]))}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.66);">{html.escape(str(ev["detail"])[:82])} • {html.escape(str(ev["created_at"]))}</div></div>'
                        f'<span class="v30-badge {"v30-badge-red" if ev["is_warn"] else ""}">{"Cảnh báo" if ev["is_warn"] else "Hợp lệ"}</span></div>'
                        for ev in sec_ov.get("recent_events", [])[:7]
                    ) or '<div class="v30-kpi-sub">Chưa có sự kiện bảo mật gần đây.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("clock", 15, "#34d399")} Sự kiện bảo mật gần đây</span></div>{ev_rows}</div>', unsafe_allow_html=True)
                with s4:
                    al_rows = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(str(al["alert_code"]))} • {html.escape(str(al["alert_type"]))}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.68);">{html.escape(str(al["description"])[:95])}</div></div>'
                        f'<span class="v30-badge {"v30-badge-red" if al["severity"]=="Cao" else "v30-badge-gold"}">{html.escape(str(al["severity"]))}</span></div>'
                        for al in sec_ov.get("attention_alerts", [])[:6]
                    ) or '<div class="v30-kpi-sub">Không có cảnh báo bảo mật nào đang mở trong kỳ này.</div>'
                    st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("bell", 15, "#e6cb75")} Cảnh báo cần chú ý</span></div>{al_rows}</div>', unsafe_allow_html=True)

            # ── TAB B: NHẬT KÝ HOẠT ĐỘNG (AUDIT LOG – CHỈ ĐỌC) ──
            elif sec_sub == "Nhật ký hoạt động":
                _, _, au_meta = get_audit_logs_paginated(sec_start_dt, sec_end_dt, page=1, page_size=1)
                af1, af2, af3, af4, af5 = st.columns([2.8, 1.9, 1.9, 1.7, 1.7], gap="small")
                with af1:
                    au_q = st.text_input("Tìm audit", placeholder="Mã sự kiện, email, hành động, đối tượng...", label_visibility="collapsed", key="sec_au_q")
                with af2:
                    au_actor = st.selectbox("Người thực hiện", ["Tất cả"] + au_meta["actors"], label_visibility="collapsed", key="sec_au_actor")
                with af3:
                    au_act = st.selectbox("Hành động", ["Tất cả"] + au_meta["actions"], label_visibility="collapsed", key="sec_au_act")
                with af4:
                    au_tgt = st.selectbox("Đối tượng", ["Tất cả", "user", "conversation", "knowledge", "chatbot", "system", "security"], label_visibility="collapsed", key="sec_au_tgt")
                with af5:
                    au_res = st.selectbox("Kết quả", ["Tất cả", "Thành công", "Thất bại"], label_visibility="collapsed", key="sec_au_res")

                ap1, ap2 = st.columns([2.2, 7.8], gap="small")
                with ap1:
                    au_page = int(st.number_input("Trang audit", min_value=1, value=1, step=1, label_visibility="collapsed", key="sec_au_page"))
                au_rows, au_total, _ = get_audit_logs_paginated(sec_start_dt, sec_end_dt, search=au_q, actor=au_actor, action=au_act, target_type=au_tgt, result_filter=au_res, page=au_page, page_size=12)
                with ap2:
                    if au_rows:
                        st.download_button(
                            f"Xuất CSV Audit Log ({len(au_rows)} dòng)",
                            data=export_audit_logs_csv(au_rows),
                            file_name=f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                            mime="text/csv",
                            key="sec_au_csv_btn",
                        )

                if au_rows:
                    al_l, al_r = st.columns([5.8, 4.2], gap="medium")
                    with al_l:
                        au_html = "".join(
                            f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                            f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(str(r["event_id"]))} • {html.escape(str(r["action"]))}</div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.68);">{html.escape(str(r["admin_email"]))} ({html.escape(str(r["actor_role"]))}) → {html.escape(str(r.get("target_email") or r["target_type"]))} • {html.escape(str(r["created_at"]))}</div></div>'
                            f'<span class="v30-badge {"v30-badge-red" if r["result"]=="Thất bại" else ""}">{html.escape(str(r["result"]))}</span></div>'
                            for r in au_rows
                        )
                        st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("shield", 15, "#e6cb75")} Nhật ký kiểm toán ({au_total})</span><span class="v30-badge">Không thể sửa / xóa</span></div>{au_html}</div>', unsafe_allow_html=True)
                    with al_r:
                        au_map = {f"{r['event_id']} | {r['action']} ({r['created_at']})": r for r in au_rows}
                        sel_au = au_map[st.selectbox("Xem chi tiết bản ghi kiểm toán", list(au_map.keys()), key="sec_au_sel")]
                        bef_html = f'<div style="font-size:0.73rem;color:rgba(220,235,228,0.75);margin-top:4px;"><b>Trước:</b> <code>{html.escape(str(sel_au["before_value"]))}</code></div>' if sel_au.get("before_value") else ""
                        aft_html = f'<div style="font-size:0.73rem;color:#34d399;margin-top:2px;"><b>Sau:</b> <code>{html.escape(str(sel_au["after_value"]))}</code></div>' if sel_au.get("after_value") else ""
                        st.markdown(
                            f'<div class="v30-card">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{html.escape(str(sel_au["event_id"]))}</span><span class="v30-badge {"v30-badge-red" if sel_au["result"]=="Thất bại" else ""}">{html.escape(str(sel_au["result"]))}</span></div>'
                            f'<div style="font-size:0.78rem;color:#fff;margin-bottom:4px;"><b>Người thực hiện:</b> {html.escape(str(sel_au["admin_email"]))} ({html.escape(str(sel_au["actor_role"]))})</div>'
                            f'<div style="font-size:0.78rem;color:#fff;margin-bottom:4px;"><b>Hành động:</b> {html.escape(str(sel_au["action"]))} • <b>Loại:</b> {html.escape(str(sel_au["target_type"]))}</div>'
                            f'<div style="font-size:0.78rem;color:#e6cb75;margin-bottom:4px;"><b>Đối tượng:</b> {html.escape(str(sel_au.get("target_email") or "—"))}</div>'
                            f'<div style="font-size:0.76rem;color:rgba(220,235,228,0.85);margin-bottom:4px;"><b>Mô tả:</b> {html.escape(str(sel_au.get("detail") or "—"))}</div>'
                            f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.62);"><b>Thời gian:</b> {html.escape(str(sel_au["created_at"]))}</div>'
                            f'{bef_html}{aft_html}</div>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.info("Chưa có bản ghi kiểm toán nào phù hợp bộ lọc.")

            # ── TAB C: NHẬT KÝ ĐĂNG NHẬP ──
            elif sec_sub == "Nhật ký đăng nhập":
                lf1, lf2, lf3 = st.columns([4.5, 3.0, 2.5], gap="small")
                with lf1:
                    lg_q = st.text_input("Tìm tài khoản đăng nhập", placeholder="Tìm theo email, IP hoặc trạng thái...", label_visibility="collapsed", key="sec_lg_q")
                with lf2:
                    lg_st = st.selectbox("Trạng thái đăng nhập", ["Tất cả", "Thành công", "Thất bại", "Đăng xuất", "Truy cập bị từ chối"], label_visibility="collapsed", key="sec_lg_st")
                with lf3:
                    lg_page = int(st.number_input("Trang đăng nhập", min_value=1, value=1, step=1, label_visibility="collapsed", key="sec_lg_page"))

                lg_rows, lg_total = get_login_logs_paginated(sec_start_dt, sec_end_dt, search=lg_q, status_filter=lg_st, page=lg_page, page_size=12)
                if lg_rows:
                    ll_l, ll_r = st.columns([5.8, 4.2], gap="medium")
                    with ll_l:
                        lg_html = "".join(
                            f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                            f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(str(r["email"]))} <span style="font-size:0.70rem;color:#e6cb75;">({html.escape(str(r["user_role"]))})</span></div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.66);">{html.escape(str(r["session_ref"]))} • IP {html.escape(str(r.get("ip_address") or "127.0.0.1"))} • {html.escape(str(r["created_at"]))}</div></div>'
                            f'<span class="v30-badge {"v30-badge-red" if r["status_class"] in ("Thất bại", "Truy cập bị từ chối") else ("" if r["status_class"]=="Thành công" else "v30-badge-gold")}">{html.escape(str(r["status_class"]))}</span></div>'
                            for r in lg_rows
                        )
                        st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("users", 15, "#34d399")} Nhật ký đăng nhập ({lg_total})</span><span class="v30-badge">Không lưu mật khẩu / token</span></div>{lg_html}</div>', unsafe_allow_html=True)
                    with ll_r:
                        lg_map = {f"{r['session_ref']} | {r['email']} ({r['created_at']})": r for r in lg_rows}
                        sel_lg = lg_map[st.selectbox("Chi tiết sự kiện đăng nhập", list(lg_map.keys()), key="sec_lg_sel")]
                        st.markdown(
                            f'<div class="v30-card" style="margin-bottom:8px;">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{html.escape(str(sel_lg["session_ref"]))}</span><span class="v30-badge">{html.escape(str(sel_lg["status_class"]))}</span></div>'
                            f'<div style="font-size:0.79rem;color:#fff;margin-bottom:4px;"><b>Tài khoản:</b> {html.escape(str(sel_lg["email"]))}</div>'
                            f'<div style="font-size:0.77rem;color:#e6cb75;margin-bottom:4px;"><b>Vai trò:</b> {html.escape(str(sel_lg["user_role"]))}</div>'
                            f'<div style="font-size:0.76rem;color:rgba(220,235,228,0.85);margin-bottom:4px;"><b>Chi tiết kết quả:</b> {html.escape(str(sel_lg["status"]))}</div>'
                            f'<div style="font-size:0.73rem;color:rgba(220,235,228,0.68);"><b>IP:</b> {html.escape(str(sel_lg.get("ip_address") or "127.0.0.1"))} • <b>Thiết bị:</b> {html.escape(str(sel_lg.get("user_agent") or "Không ghi nhận"))}</div>'
                            f'<div style="font-size:0.72rem;color:rgba(220,235,228,0.62);margin-top:4px;"><b>Thời gian:</b> {html.escape(str(sel_lg["created_at"]))}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if sel_lg.get("user_id"):
                            if st.button("Mở hồ sơ người dùng", key="sec_lg_open_user_btn", use_container_width=True, type="primary"):
                                st.session_state.admin_nav = "users"
                                st.rerun()
                else:
                    st.info("Chưa có lịch sử đăng nhập nào phù hợp bộ lọc.")

            # ── TAB D: PHÂN QUYỀN & KIỂM SOÁT TRUY CẬP (RBAC – PREMIUM GLASS ANIMATIONS) ──
            elif sec_sub == "Phân quyền & RBAC":
                rbac = get_rbac_matrix_and_history()
                if st.session_state.get("adm_rbac_focus_role") not in ("admin", "user"):
                    st.session_state.adm_rbac_focus_role = "admin"
                sel_rbac_role = st.session_state.adm_rbac_focus_role

                # 1. Thẻ vai trò Admin / User với chuyển đổi mượt + highlight viền Emerald
                rc1, rc2 = st.columns(2, gap="medium")
                for idx_r, (col_r, rinfo) in enumerate(zip([rc1, rc2], rbac["roles"])):
                    is_sel = (rinfo["role"] == sel_rbac_role)
                    r_icon = "shield" if rinfo["role"] == "admin" else "users"
                    r_col = "#34d399" if rinfo["role"] == "admin" else "#e6cb75"
                    with col_r:
                        st.markdown(
                            f'<div class="rbac-role-card{" active" if is_sel else ""}" style="animation-delay:{idx_r * 65}ms;margin-bottom:8px;">'
                            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
                            f'<div style="display:flex;align-items:center;gap:10px;">'
                            f'<div class="rbac-role-icon">{_lucide(r_icon, 18, r_col)}</div>'
                            f'<div><div style="font-size:0.90rem;font-weight:800;color:#fff;">{html.escape(rinfo["label"])}</div>'
                            f'<div style="font-size:0.71rem;color:{r_col};font-weight:600;">{"Đang xem sơ đồ quyền" if is_sel else "Bấm bên dưới để xem sơ đồ"}</div></div></div>'
                            f'<span class="rbac-pill {"granted" if rinfo["role"]=="admin" else "denied"}" style="{"background:rgba(230,203,117,0.16);color:#e6cb75;border-color:rgba(230,203,117,0.42);" if rinfo["role"]!="admin" else ""}">{rinfo["active"]} / {rinfo["total"]} hoạt động</span></div>'
                            f'<div class="v30-kpi-sub">{html.escape(rinfo["scope"])}</div></div>',
                            unsafe_allow_html=True,
                        )
                        btn_lbl = f"Đang hiển thị: {rinfo['label']}" if is_sel else f"Chọn xem quyền {rinfo['label']}"
                        if st.button(btn_lbl, key=f"rbac_sel_role_{rinfo['role']}", use_container_width=True, type="primary" if is_sel else "secondary"):
                            st.session_state.adm_rbac_focus_role = rinfo["role"]
                            st.rerun()

                # 2. Sơ đồ liên kết quyền hạn (SVG Light-Flow) + Danh sách 7 quyền có icon & switch mượt
                mod_icons = {
                    "overview": "grid",
                    "users": "users",
                    "conversations": "chat",
                    "unanswered": "alert",
                    "knowledge": "book",
                    "rag": "cpu",
                    "logs": "shield",
                }
                dg_col, pm_col = st.columns([5.3, 4.7], gap="medium")
                with dg_col:
                    svg_diag = _svg_rbac_permission_diagram(sel_rbac_role, rbac["permissions"])
                    st.markdown(
                        f'<div class="rbac-aurora-zone"><div class="v30-card" style="margin:0;">'
                        f'<div class="v30-card-hd"><span class="v30-card-title">{_lucide("compass", 15, "#34d399")} Sơ đồ liên kết Vai trò → Phân khu</span>'
                        f'<span class="v30-badge">{sel_rbac_role.upper()}</span></div>'
                        f'{svg_diag}'
                        f'<div class="v30-kpi-sub" style="margin-top:6px;">Đường sáng Emerald thể hiện quyền được Backend RBAC cấp thực tế; đường đứt đoạn là bị từ chối.</div>'
                        f'</div></div>',
                        unsafe_allow_html=True,
                    )
                with pm_col:
                    perm_rows_html = ""
                    for idx_p, p in enumerate(rbac["permissions"]):
                        granted = bool(p["admin"] if sel_rbac_role == "admin" else p["user"])
                        ic_name = mod_icons.get(p["key"], "shield")
                        ic_col = "#34d399" if granted else "rgba(220,235,228,0.48)"
                        perm_rows_html += (
                            f'<div class="rbac-perm-row" style="animation-delay:{idx_p * 32}ms;">'
                            f'<div style="display:flex;align-items:center;gap:10px;min-width:0;flex:1;">'
                            f'<div style="width:28px;height:28px;border-radius:8px;background:rgba(255,255,255,0.06);display:flex;align-items:center;justify-content:center;flex-shrink:0;">{_lucide(ic_name, 14, ic_col)}</div>'
                            f'<div style="min-width:0;"><div style="font-size:0.79rem;font-weight:700;color:{"#fff" if granted else "rgba(220,235,228,0.58)"};">{html.escape(p["module"])}</div>'
                            f'<div style="font-size:0.69rem;color:rgba(220,235,228,0.62);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{html.escape(p["scope"])}</div></div></div>'
                            f'<div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">'
                            f'<span class="rbac-pill {"granted" if granted else "denied"}">{"Được cấp" if granted else "Từ chối"}</span>'
                            f'<span class="rbac-switch {"on" if granted else "off"}"><span class="rbac-switch-thumb"></span></span>'
                            f'</div></div>'
                        )
                    st.markdown(
                        f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("lock", 15, "#e6cb75")} Danh sách 7 quyền module ({sel_rbac_role.upper()})</span>'
                        f'<span class="v30-badge">{7 if sel_rbac_role=="admin" else 0}/7 cấp phép</span></div>'
                        f'{perm_rows_html}</div>',
                        unsafe_allow_html=True,
                    )

                # 3. Accordion mượt cho Quy tắc RBAC Backend & Lịch sử thay đổi quyền / ACCESS_DENIED
                g_items = "".join(f'<div class="rbac-perm-row" style="padding:8px 10px;font-size:0.77rem;color:#F3F8F5;"><div style="display:flex;align-items:center;gap:8px;">{_lucide("check", 14, "#34d399")}<span>{html.escape(rule)}</span></div></div>' for rule in rbac["guard_rules"])
                st.markdown(
                    f'<details class="rbac-accordion" open><summary><span>{_lucide("shield", 14, "#34d399")} Quy tắc bảo vệ RBAC đang kích hoạt tại Backend ({len(rbac["guard_rules"])})</span><span style="font-size:0.71rem;opacity:0.75;">Thu gọn / Mở rộng</span></summary>'
                    f'<div class="rbac-acc-body">{g_items}</div></details>',
                    unsafe_allow_html=True,
                )

                rh1, rh2 = st.columns(2, gap="medium")
                with rh1:
                    rh_html = "".join(
                        f'<div class="rbac-perm-row" style="padding:8px 10px;"><div><div style="font-size:0.78rem;font-weight:700;color:#fff;">{html.escape(str(r["action"]))} • {html.escape(str(r.get("target_email") or ""))}</div>'
                        f'<div style="font-size:0.69rem;color:rgba(220,235,228,0.66);">Bởi {html.escape(str(r["admin_email"]))} • {html.escape(str(r["created_at"]))}</div></div></div>'
                        for r in rbac["role_history"][:8]
                    ) or '<div class="v30-kpi-sub">Chưa có lịch sử thay đổi vai trò / trạng thái.</div>'
                    st.markdown(
                        f'<details class="rbac-accordion" open><summary><span>{_lucide("clock", 14, "#e6cb75")} Lịch sử thay đổi quyền hạn ({len(rbac["role_history"])})</span></summary>'
                        f'<div class="rbac-acc-body">{rh_html}</div></details>',
                        unsafe_allow_html=True,
                    )
                with rh2:
                    dn_html = "".join(
                        f'<div class="rbac-perm-row" style="padding:8px 10px;"><div><div style="font-size:0.78rem;font-weight:700;color:#fca5a5;">{html.escape(str(r["admin_email"]))}</div>'
                        f'<div style="font-size:0.69rem;color:rgba(220,235,228,0.68);">{html.escape(str(r.get("detail") or ""))} • {html.escape(str(r["created_at"]))}</div></div><span class="rbac-pill denied">Bị chặn</span></div>'
                        for r in rbac["denied_history"][:8]
                    ) or '<div class="v30-kpi-sub">Chưa ghi nhận lượt truy cập trái quyền nào.</div>'
                    st.markdown(
                        f'<details class="rbac-accordion" open><summary><span>{_lucide("alert", 14, "#fca5a5")} Truy cập trái quyền bị chặn ({len(rbac["denied_history"])})</span></summary>'
                        f'<div class="rbac-acc-body">{dn_html}</div></details>',
                        unsafe_allow_html=True,
                    )

            # ── TAB E: GIÁM SÁT & CẢNH BÁO BẢO MẬT ──
            elif sec_sub == "Cảnh báo bảo mật":
                st.markdown(
                    '<div class="v30-card" style="margin-bottom:10px;border-color:rgba(230,203,117,0.35);">'
                    '<div style="font-size:0.77rem;color:#e6cb75;font-weight:600;">Nguyên tắc giám sát: Tất cả cảnh báo được sinh tự động từ sự kiện thật trong login_logs & admin_audit_logs. Đây là cảnh báo cần kiểm tra, không tự động kết luận tài khoản bị tấn công từ một dấu hiệu đơn lẻ.</div></div>',
                    unsafe_allow_html=True,
                )
                al_f1, al_f2, al_f3, al_f4 = st.columns([3.8, 2.2, 2.2, 1.8], gap="small")
                with al_f1:
                    al_q = st.text_input("Tìm cảnh báo", placeholder="Mã cảnh báo, tài khoản, mô tả...", label_visibility="collapsed", key="sec_al_q")
                with al_f2:
                    al_sev = st.selectbox("Mức độ cảnh báo", ["Tất cả", "Cao", "Trung bình", "Thấp"], label_visibility="collapsed", key="sec_al_sev")
                with al_f3:
                    al_st = st.selectbox("Trạng thái cảnh báo", ["Tất cả", "chua_xu_ly", "dang_xu_ly", "da_xu_ly"], format_func=lambda x: {"Tất cả": "Tất cả trạng thái", "chua_xu_ly": "Chưa xử lý", "dang_xu_ly": "Đang xử lý", "da_xu_ly": "Đã xử lý"}[x], label_visibility="collapsed", key="sec_al_st")
                with al_f4:
                    al_page = int(st.number_input("Trang cảnh báo", min_value=1, value=1, step=1, label_visibility="collapsed", key="sec_al_page"))

                al_rows, al_total = get_security_alerts_paginated(sec_start_dt, sec_end_dt, search=al_q, severity=al_sev, res_status=al_st, page=al_page, page_size=10)
                if al_rows:
                    al_l, al_r = st.columns([5.6, 4.4], gap="medium")
                    with al_l:
                        st_lbl_map = {"chua_xu_ly": "Chưa xử lý", "dang_xu_ly": "Đang xử lý", "da_xu_ly": "Đã xử lý"}
                        al_list_html = "".join(
                            f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                            f'<div style="min-width:0;flex:1;"><div style="font-size:0.80rem;font-weight:700;color:#fff;">{html.escape(a["alert_code"])} • {html.escape(a["alert_type"])}</div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.68);">{html.escape(str(a.get("account_email") or "—"))} • {html.escape(a["created_at"])}</div></div>'
                            f'<span class="v30-badge {"v30-badge-red" if a["resolution_status"]=="chua_xu_ly" else ("v30-badge-gold" if a["resolution_status"]=="dang_xu_ly" else "")}">{st_lbl_map.get(a["resolution_status"], a["resolution_status"])}</span></div>'
                            for a in al_rows
                        )
                        st.markdown(f'<div class="v30-card"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("bell", 15, "#e6cb75")} Danh sách cảnh báo ({al_total})</span></div>{al_list_html}</div>', unsafe_allow_html=True)
                    with al_r:
                        amap = {f"{a['alert_code']} • {a['alert_type']}": a for a in al_rows}
                        sel_a = amap[st.selectbox("Chọn cảnh báo xử lý", list(amap.keys()), key="sec_al_sel")]
                        st.markdown(
                            f'<div class="v30-card" style="margin-bottom:8px;">'
                            f'<div class="v30-card-hd"><span class="v30-card-title">{html.escape(sel_a["alert_code"])}</span><span class="v30-badge v30-badge-gold">Mức: {html.escape(sel_a["severity"])}</span></div>'
                            f'<div style="font-size:0.78rem;color:#fff;margin-bottom:6px;">{html.escape(sel_a["description"])}</div>'
                            f'<div style="font-size:0.71rem;color:rgba(220,235,228,0.66);">Sự kiện gốc: <code>{html.escape(str(sel_a.get("source_event_ref") or "—"))}</code> • Người xử lý: {html.escape(str(sel_a.get("resolved_by") or "Chưa có"))}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        with st.form(f"sec_alert_form_{sel_a['id']}"):
                            nst = st.selectbox("Cập nhật trạng thái", ["chua_xu_ly", "dang_xu_ly", "da_xu_ly"], index=["chua_xu_ly", "dang_xu_ly", "da_xu_ly"].index(sel_a["resolution_status"]) if sel_a["resolution_status"] in ("chua_xu_ly", "dang_xu_ly", "da_xu_ly") else 0, format_func=lambda x: {"chua_xu_ly": "Chưa xử lý", "dang_xu_ly": "Đang xử lý", "da_xu_ly": "Đã xử lý"}[x])
                            nnote = st.text_area("Ghi chú kết quả kiểm tra / xử lý", value=str(sel_a.get("resolution_note") or ""), height=72)
                            if st.form_submit_button("Lưu trạng thái cảnh báo", use_container_width=True, type="primary"):
                                ok_u, msg_u = update_security_alert_backend(verified_user, sel_a["id"], nst, nnote)
                                if ok_u:
                                    st.success(msg_u)
                                    st.rerun()
                                else:
                                    st.error(msg_u)
                else:
                    st.markdown('<div class="v30-card"><div class="v30-kpi-sub">Không có cảnh báo bảo mật nào trong bộ lọc hiện tại.</div></div>', unsafe_allow_html=True)

            # ── TAB F: SAO LƯU & KHÔI PHỤC TOÀN HỆ THỐNG ──
            elif sec_sub == "Sao lưu & Khôi phục":
                b1, b2 = st.columns([4.6, 5.4], gap="medium")
                with b1:
                    st.markdown(
                        f'<div class="v30-card" style="margin-bottom:10px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("shield", 15, "#34d399")} Tạo bản sao lưu toàn hệ thống (ZIP + SHA-256)</span></div>'
                        f'<div class="v30-kpi-sub">Đóng gói an toàn: Kho tri thức JSON (<code>du_lieu_huan_luyen_1600_cau.json</code>), Database SQLite sống (<code>users.db</code> qua API <code>sqlite3.backup</code>), lịch sử hội thoại và tệp xác thực <code>manifest.json</code> (SHA-256).</div></div>',
                        unsafe_allow_html=True,
                    )
                    bk_note = st.text_input("Ghi chú bản sao lưu (tùy chọn)", placeholder="VD: Trước khi cập nhật dữ liệu quý 4...", key="sec_bk_note")
                    if st.button("Tạo bản sao lưu hệ thống ngay", key="sec_create_bk_btn", use_container_width=True, type="primary"):
                        ok_bk, msg_bk, _ = create_system_backup_backend(verified_user, note=bk_note)
                        if ok_bk:
                            st.success(msg_bk)
                            st.rerun()
                        else:
                            st.error(msg_bk)

                with b2:
                    sys_bks = list_system_backups()
                    bk_list_html = "".join(
                        f'<div class="v30-row-item" style="justify-content:space-between;align-items:center;">'
                        f'<div><div style="font-size:0.80rem;font-weight:700;color:#e6cb75;">{html.escape(b["filename"])}</div>'
                        f'<div style="font-size:0.70rem;color:rgba(220,235,228,0.68);">{b["size_kb"]} KB • {b["file_count"]} tệp • KB: {b.get("kb_records") or "—"} • Users: {b.get("users_count") or "—"} • {html.escape(b["created_at"])}</div></div></div>'
                        for b in sys_bks[:8]
                    ) or '<div class="v30-kpi-sub">Chưa có bản sao lưu toàn hệ thống nào trong thư mục <code>system_backups/</code>.</div>'
                    st.markdown(f'<div class="v30-card" style="margin-bottom:8px;"><div class="v30-card-hd"><span class="v30-card-title">{_lucide("book", 15, "#e6cb75")} Danh sách bản sao lưu ({len(sys_bks)})</span></div>{bk_list_html}</div>', unsafe_allow_html=True)

                    if sys_bks:
                        sel_sbk = st.selectbox("Chọn bản sao lưu để kiểm tra hoặc khôi phục", [b["filename"] for b in sys_bks], key="sec_sbk_sel")
                        vc1, vc2 = st.columns(2, gap="small")
                        with vc1:
                            if st.button("Kiểm tra toàn vẹn (SHA-256)", key="sec_verify_bk_btn", use_container_width=True):
                                ok_v, msg_v, _ = verify_system_backup_integrity(sel_sbk)
                                if ok_v:
                                    st.success(msg_v)
                                else:
                                    st.error(msg_v)
                        with vc2:
                            cfm_res = st.checkbox("Tôi xác nhận khôi phục hệ thống", key="sec_restore_chk")
                        if st.button("Khôi phục từ bản sao lưu (Tự sao lưu trước khi ghi đè)", key="sec_restore_bk_btn", disabled=not cfm_res, use_container_width=True):
                            ok_rs, msg_rs = safe_restore_system_backup_backend(verified_user, sel_sbk)
                            if ok_rs:
                                st.success(msg_rs)
                                st.rerun()
                            else:
                                st.error(msg_rs)

    # ── ANIMATION CHẠY SỐ LIỆU KPI (0 -> GIÁ TRỊ THẬT) CHO TOÀN BỘ 7 DANH MỤC (100% OFFLINE) ──
    components.html(
        f"""
        <script>
        (function() {{
            try {{
                if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
                const doc = window.parent.document;
                if (!doc) return;
                const runKey = "{html.escape(str(nav))}_{int(datetime.now().timestamp() * 10)}";
                const animateAll = () => {{
                    const els = doc.querySelectorAll('.v30-mini-val, .v30-kpi-val');
                    els.forEach((el) => {{
                        const raw = (el.textContent || '').trim();
                        if (!raw || el.dataset.v30AnimKey === runKey) return;
                        const m = raw.match(/^([\\d,.]+)(\\s*[%a-zA-Z/]*)$/);
                        if (!m) return;
                        const numStr = m[1].replace(/,/g, '');
                        const target = parseFloat(numStr);
                        if (isNaN(target) || target === 0) return;
                        const suffix = m[2] || '';
                        const dec = numStr.includes('.') ? numStr.split('.')[1].length : 0;
                        const useComma = m[1].includes(',');
                        el.dataset.v30AnimKey = runKey;
                        const dur = 950;
                        const t0 = performance.now();
                        const tick = (now) => {{
                            const p = Math.min(1, (now - t0) / dur);
                            const eased = 1 - Math.pow(1 - p, 4);
                            const cur = target * eased;
                            let txt = dec > 0 ? cur.toFixed(dec) : Math.round(cur).toString();
                            if (useComma && dec === 0) txt = Number(txt).toLocaleString('en-US');
                            el.textContent = txt + suffix;
                            if (p < 1) requestAnimationFrame(tick);
                            else el.textContent = raw;
                        }};
                        requestAnimationFrame(tick);
                    }});
                }};
                setTimeout(animateAll, 60);
            }} catch(e) {{}}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )
