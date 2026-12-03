# -*- coding: utf-8 -*-
"""Mekong AI login: local HTML animation + the project's existing UserManager.

Frontend assets are served by Streamlit itself. No CDN, API key or extra server.
Only successful authentication sets logged_in/current_user; chat code is unchanged.
"""
from pathlib import Path
import logging

import streamlit as st
import streamlit.components.v1 as components

from user_manager import UserManager
from login_view_legacy import render_logout_card

FRONTEND_DIR = Path(__file__).resolve().parent / "mekong_login" / "frontend"
_mekong_auth = components.declare_component("mekong_auth_living_v4", path=str(FRONTEND_DIR))


def _login_shell():
    st.markdown('''<style>
html, body { overflow:hidden !important; }
header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stSidebar"], footer {display:none !important;}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
 background:#0c2e27 !important; min-height:100vh; padding:0 !important;
}
.main .block-container, [data-testid="stAppViewBlockContainer"],
[data-testid="stMainBlockContainer"] {
 max-width:100% !important; padding:0 !important; margin:0 !important;
}
[data-testid="stMain"] {height:100dvh!important;overflow:hidden!important;}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap:0!important;}
.stApp iframe[title*="mekong_auth"], iframe[title*="mekong_auth"] {position:fixed!important;inset:0!important;display:block!important;visibility:visible!important;border:0!important;width:100vw!important;height:100dvh!important;max-width:none!important;z-index:20;}

</style>''', unsafe_allow_html=True)


def _process_auth_event(event, manager=UserManager):
    """Validate the component request; the manager remains the authority."""
    if not isinstance(event, dict):
        return None
    request_id = event.get("request_id")
    action = event.get("action")
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100:
        return None
    if action not in {"login", "register", "legacy", "forgot"}:
        return None
    if request_id == st.session_state.get("mk_last_auth_request"):
        return None
    st.session_state.mk_last_auth_request = request_id
    if action in {"legacy", "forgot"}:
        st.session_state.mk_use_legacy_login = True
        if action == "forgot":
            st.session_state.auth_mode = "forgot"
        return "legacy"
    email = event.get("email", "")
    password = event.get("password", "")
    name = event.get("full_name", "")
    if not all(isinstance(item, str) for item in (email, password, name)):
        status, message = "error", "Thông tin đăng nhập không hợp lệ."
    elif not email.strip() or not password:
        status, message = "error", "Vui lòng nhập đầy đủ email và mật khẩu."
    elif len(email) > 254 or len(password) > 4096 or len(name) > 200:
        status, message = "error", "Thông tin nhập vượt quá độ dài cho phép."
    else:
        try:
            if action == "login":
                ok, message, user = manager.authenticate(email.strip(), password)
                if ok and isinstance(user, dict):
                    st.session_state.logged_in = True
                    st.session_state.current_user = user
                    st.session_state.pop("mk_auth_feedback", None)
                    return "authenticated"
                status = "error"
            else:
                ok, message = manager.register(email.strip(), password, name.strip())
                status = "success" if ok else "error"
        except Exception as exc:
            # Never log a submitted payload or password.
            logging.getLogger(__name__).warning("Mekong auth failed: %s", type(exc).__name__)
            status, message = "error", "Chưa xử lý được yêu cầu. Vui lòng kiểm tra cơ sở dữ liệu và thử lại."
    response = {"request_id": request_id, "status": status, "message": str(message)}
    if action == "register" and status == "success":
        response.update(mode="login", email=email.strip())
    st.session_state.mk_auth_feedback = response
    return "feedback"


def render_nature_login_page():
    if st.session_state.get("mk_use_legacy_login"):
        from login_view_legacy import render_nature_login_page as render_legacy
        if st.button("← Trở về giao diện Mekong AI", key="mk_back_to_modern_login"):
            st.session_state.mk_use_legacy_login = False
            st.rerun()
        render_legacy()
        return
    if not (FRONTEND_DIR / "index.html").is_file():
        st.error("Thiếu giao diện Mekong. Hãy chép thư mục mekong_login cạnh app.py rồi tải lại trang.")
        st.code(str(FRONTEND_DIR))
        return
    _login_shell()
    event = _mekong_auth(
        feedback=st.session_state.get("mk_auth_feedback"),
        protocol_version=1,
        key="mekong_auth_ui",
        default=None,
    )
    outcome = _process_auth_event(event)
    if outcome is not None:
        st.rerun()
