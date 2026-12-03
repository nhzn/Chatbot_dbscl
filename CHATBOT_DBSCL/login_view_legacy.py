# -*- coding: utf-8 -*-
"""
Giao diện Đăng nhập & Đăng xuất 3D Mekong ĐBSCL:
  - Nền ảnh 3D Mekong (bản thu nhỏ mới) phủ kín màn hình, KHÔNG CUỘN, KHÔNG LỘ VIỀN.
  - Khung đăng nhập màu BE (#F7F2EA) bo tròn mềm 32px, chữ nhỏ gọn tinh tế.
  - Đăng nhập Google hiển thị NGAY TRONG KHUNG (không dùng popover nên không bị đè khung).
  - Giữ nguyên cấu trúc xác thực: Gmail thật, Google Quick Login, Đăng ký, Quên mật khẩu.
"""

import os
import base64
import streamlit as st
from user_manager import UserManager

CURRENT_DIR = os.path.dirname(__file__)


def _load_bg():
    """
    Nạp ảnh nền login. Trả về (base64, mime).
    Thứ tự ưu tiên:
      1. File bg_login.png trong thư mục dự án.
      2. File bg_login.jpg dự phòng.
    """
    candidates = [
        os.path.join(CURRENT_DIR, "bg_login.png"),
        os.path.join(CURRENT_DIR, "bg_login.jpg"),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    data = f.read()
                if len(data) > 20000:
                    mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
                    return base64.b64encode(data).decode("utf-8"), mime
            except Exception:
                pass
    return "", ""


BG_B64, BG_MIME = _load_bg()


# ──────────────────────────────────────────────────────────────────────────────
# WIDGET ĐĂNG XUẤT (Sidebar sau khi đăng nhập)
# ──────────────────────────────────────────────────────────────────────────────
def render_logout_card(current_user: dict, show_logout_button: bool = True):
    """Ô thông tin tài khoản nhỏ gọn ở sidebar."""
    user_email = current_user.get("email", "") if current_user else ""
    user_name = current_user.get("full_name", "") if current_user else ""
    if not user_email:
        user_email = "Chưa đăng nhập"
    label = user_name if user_name else "Tài khoản"

    st.markdown(
        f'<div style="background:rgba(128,128,128,0.08);border:1px solid rgba(128,128,128,0.22);'
        f'border-radius:10px;padding:10px 12px 8px;margin-bottom:8px;">'
        f'<div style="display:flex;align-items:center;gap:8px;overflow:hidden;">'
        f'<div style="width:26px;height:26px;border-radius:50%;background:rgba(56,189,248,0.16);'
        f'display:flex;align-items:center;justify-content:center;font-size:0.82rem;flex-shrink:0;">👤</div>'
        f'<div style="display:flex;flex-direction:column;overflow:hidden;min-width:0;">'
        f'<span style="font-size:0.72rem;opacity:0.75;line-height:1.1;">{label}</span>'
        f'<span style="font-size:0.86rem;font-weight:700;color:#38BDF8;overflow:hidden;'
        f'text-overflow:ellipsis;white-space:nowrap;" title="{user_email}">{user_email}</span>'
        f'</div></div></div>',
        unsafe_allow_html=True)

    if show_logout_button:
        if st.button("Đăng xuất  ➔", key="btn_do_logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.rerun()

    st.markdown(
        '<div style="font-size:0.75rem;opacity:0.8;text-align:center;margin-top:4px;margin-bottom:12px;">'
        '<a href="#" style="color:#38BDF8;text-decoration:underline;" '
        'onclick="alert(\'ĐIỀU KHOẢN & CHÍNH SÁCH\\n\\n1. Thông tin du lịch chính thống 13 tỉnh miền Tây.'
        '\\n2. Bảo mật dữ liệu cá nhân.\\n3. Cấm spam.\');return false;">Điều khoản & Chính sách</a></div>',
        unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
# CSS TRANG ĐĂNG NHẬP
# ──────────────────────────────────────────────────────────────────────────────
def _inject_login_css():
    if BG_B64:
        bg_css = (
            f"background-image: url('data:{BG_MIME};base64,{BG_B64}') !important;"
            "background-repeat: no-repeat !important;"
            "background-position: center center !important;"
            "background-size: cover !important;"
            "background-color: #17703F !important;"
        )
    else:
        bg_css = "background: linear-gradient(135deg, #0D4E31, #176540, #1A7A4C) !important;"

    # CARD = khối dọc trong cùng chứa anchor → cột giữa chứa form
    card = ('div[data-testid="stVerticalBlock"]:has(.mk-card-anchor)'
            ':not(:has(div[data-testid="stVerticalBlock"] .mk-card-anchor))')
    row = 'div[data-testid="stHorizontalBlock"]:has(.mk-card-anchor)'

    css = """
<style>
/* ─── KHÔNG CUỘN – VỪA KHÍT MÀN HÌNH ─── */
html, body { height:100vh !important; overflow:hidden !important; margin:0 !important; }
::-webkit-scrollbar { display:none !important; width:0 !important; height:0 !important; }

header[data-testid="stHeader"], [data-testid="stHeader"],
[data-testid="stSidebar"], section[data-testid="stSidebar"],
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {
    display:none !important;
}

.stApp, [data-testid="stApp"] {
    __BG__
    position:fixed !important; inset:0 !important;
    width:100vw !important; height:100vh !important;
    overflow:hidden !important;
}
[data-testid="stAppViewContainer"], section.main, [data-testid="stMain"] {
    background:transparent !important;
    height:100vh !important; overflow:hidden !important;
    padding:0 !important; margin:0 !important;
}
.main .block-container, [data-testid="stAppViewBlockContainer"],
[data-testid="stMainBlockContainer"] {
    padding:0 3vw !important; margin:0 !important;
    max-width:100vw !important; height:100vh !important;
    overflow:hidden !important;
}
__ROW__ { height:100vh !important; align-items:center !important; }

/* ─── KHUNG LOGIN MÀU BE – BO TRÒN MỀM, NHẸ NHÀNG ─── */
__CARD__ {
    background:rgba(250,246,239,0.97) !important;
    border:1px solid rgba(255,255,255,0.65) !important;
    border-radius:32px !important;
    padding:24px 28px 16px 28px !important;
    box-shadow:0 18px 45px rgba(4,40,22,.28), 0 2px 8px rgba(4,40,22,.10) !important;
    max-width:370px !important;
    margin:0 auto !important;
    gap:0.4rem !important;
    max-height:92vh !important;
    overflow:hidden !important;
}
__CARD__ p, __CARD__ span, __CARD__ label { color:#1A3A27; }

.mk-brand { font-size:.62rem; font-weight:700; letter-spacing:3px; color:#3B7A55 !important;
            text-transform:uppercase; text-align:center; margin:0; }
.mk-title { font-size:1.42rem !important; font-weight:700 !important; color:#0F2E1F !important;
            line-height:1.2 !important; margin:2px 0 0 !important; padding:0 !important; text-align:center; }
.mk-sub   { font-size:.78rem; color:#6A7D71 !important; margin:0 0 4px !important; text-align:center; }
.mk-lbl   { font-size:.76rem; font-weight:600; color:#2A4A37 !important; display:block; margin:2px 0 -6px 2px; }

/* Ô nhập liệu – bo tròn mềm */
__CARD__ [data-baseweb="input"], __CARD__ [data-baseweb="base-input"] {
    background:#FFFFFF !important; border:1px solid #E2DACB !important; border-radius:14px !important;
}
__CARD__ [data-baseweb="input"]:focus-within { border-color:#2F7A52 !important;
    box-shadow:0 0 0 3px rgba(47,122,82,.12) !important; }
__CARD__ input {
    background:#FFFFFF !important; color:#12281B !important; font-size:.82rem !important;
    -webkit-text-fill-color:#12281B !important; padding:8px 12px !important;
}
__CARD__ input::placeholder { color:#9AA79E !important; -webkit-text-fill-color:#9AA79E !important; }

/* Nút chính – xanh rêu, bo tròn dạng viên thuốc */
__CARD__ button[kind="primary"], __CARD__ [data-testid="stBaseButton-primary"],
__CARD__ [data-testid="baseButton-primary"] {
    background:#0E4D37 !important; border:none !important; border-radius:999px !important;
    box-shadow:0 6px 14px rgba(14,77,55,.28) !important; min-height:2.3rem !important;
}
__CARD__ button[kind="primary"]:hover { background:#0A3B2A !important; }
__CARD__ button[kind="primary"] p { color:#FFFFFF !important; font-weight:600 !important; font-size:.86rem !important; }

/* Nút phụ (Google) – trắng, bo tròn viên thuốc */
__CARD__ button[kind="secondary"], __CARD__ [data-testid="stBaseButton-secondary"] {
    background:#FFFFFF !important; border:1px solid #E2DACB !important; border-radius:999px !important;
    min-height:2.3rem !important; box-shadow:0 2px 6px rgba(0,0,0,.04) !important;
}
__CARD__ button[kind="secondary"]:hover { border-color:#2F7A52 !important; }
__CARD__ button[kind="secondary"] p { color:#1B2B21 !important; font-weight:600 !important; font-size:.84rem !important; }

/* Link chữ (Quên mật khẩu, Đăng ký, Quay lại) */
__CARD__ button[kind="tertiary"], __CARD__ [data-testid="stBaseButton-tertiary"] {
    background:transparent !important; border:none !important; padding:0 !important;
    min-height:unset !important; box-shadow:none !important;
}
__CARD__ button[kind="tertiary"] p { color:#0E4D37 !important; font-weight:600 !important;
    font-size:.76rem !important; text-decoration:underline; }

.mk-or { display:flex; align-items:center; color:#9AA79E !important; font-size:.72rem;
          line-height:1 !important; height:18px; margin:8px 0 6px !important; position:relative; z-index:1; }
__CARD__ div[data-testid="stMarkdownContainer"]:has(.mk-or),
__CARD__ div[data-testid="stMarkdown"]:has(.mk-or) { overflow:visible !important; margin:0 !important; }
.mk-or::before, .mk-or::after { content:''; flex:1; border-bottom:1px solid #E2DACB; }
.mk-or::before { margin-right:10px; } .mk-or::after { margin-left:10px; }

.mk-hint { text-align:right; padding-top:2px; font-size:.76rem; color:#6A7D71 !important; }
.mk-note { font-size:.74rem; color:#4F6A5A !important; background:#EFE8DC; border-radius:12px;
           padding:8px 12px; line-height:1.4; }

__CARD__ [data-testid="stAlert"] { padding:2px 10px !important; border-radius:12px !important; }
__CARD__ [data-testid="stAlert"] p { font-size:.76rem !important; }
</style>
"""
    css = css.replace("__BG__", bg_css).replace("__CARD__", card).replace("__ROW__", row)
    st.markdown(css.strip(), unsafe_allow_html=True)


def _header(title: str, sub: str):
    st.markdown(
        '<div class="mk-brand">M E K O N G</div>'
        f'<h1 class="mk-title">{title}</h1>'
        f'<p class="mk-sub">{sub}</p>',
        unsafe_allow_html=True)


def _go(mode: str):
    st.session_state.auth_mode = mode
    st.rerun()


# ──────────────────────────────────────────────────────────────────────────────
# TRANG ĐĂNG NHẬP 3D MEKONG
# ──────────────────────────────────────────────────────────────────────────────
def render_nature_login_page():
    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "login"
    if "show_forgot" not in st.session_state:
        st.session_state.show_forgot = False

    _inject_login_css()

    # Cột 1: lộ robot + chữ MIỀN TÂY | Cột 2: khung login | Cột 3: khăn rằn + xoài
    _, col_card, _ = st.columns([1.15, 0.9, 0.7], gap="small")

    with col_card:
        st.markdown('<div class="mk-card-anchor"></div>', unsafe_allow_html=True)
        mode = st.session_state.auth_mode

        # ==============================================================
        # 1. ĐĂNG NHẬP
        # ==============================================================
        if mode == "login":
            _header("Chào bạn trở lại!", "Đăng nhập, rồi mình cùng khám phá.")

            st.markdown('<span class="mk-lbl">Email</span>', unsafe_allow_html=True)
            email_in = st.text_input("Email", placeholder="Nhập email của bạn",
                                     label_visibility="collapsed", key="mk_email_input")

            st.markdown('<span class="mk-lbl">Mật khẩu</span>', unsafe_allow_html=True)
            pass_in = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu",
                                    label_visibility="collapsed", key="mk_pass_input")

            _, col_fgt = st.columns([1.3, 0.7])
            with col_fgt:
                if st.button("Quên mật khẩu?", key="btn_forgot", type="tertiary"):
                    _go("forgot")

            if st.button("Đăng nhập  →", key="btn_do_login", use_container_width=True, type="primary"):
                if not email_in or not pass_in:
                    st.error("Vui lòng nhập đầy đủ Email và Mật khẩu.")
                else:
                    ok, msg, udata = UserManager.authenticate(email_in, pass_in)
                    if ok:
                        st.session_state.logged_in = True
                        st.session_state.current_user = udata
                        st.rerun()
                    else:
                        st.error(msg)

            st.markdown('<div class="mk-or">hoặc</div>', unsafe_allow_html=True)

            # Chuyển sang màn Google NGAY TRONG KHUNG (không popover → không đè khung)
            if st.button("G  Tiếp tục với Google", key="btn_go_google", use_container_width=True, type="secondary"):
                st.session_state.show_forgot = False
                _go("google")

            c_hint, c_reg = st.columns([1.15, 0.85])
            with c_hint:
                st.markdown('<div class="mk-hint">Lần đầu ghé?</div>', unsafe_allow_html=True)
            with c_reg:
                if st.button("Đăng ký ngay", key="btn_go_reg", type="tertiary"):
                    _go("register")

        # ==============================================================
        # 2. ĐĂNG NHẬP GOOGLE (hiển thị trong cùng khung)
        # ==============================================================
        elif mode == "google":
            _header("Đăng nhập Google", "Nhập Gmail thật để vào thẳng Chatbot.")

            st.markdown('<span class="mk-lbl">Địa chỉ Gmail</span>', unsafe_allow_html=True)
            gg_email = st.text_input("Gmail", placeholder="tenban@gmail.com",
                                     label_visibility="collapsed", key="gg_email_in")

            st.markdown('<span class="mk-lbl">Tên hiển thị (tùy chọn)</span>', unsafe_allow_html=True)
            gg_name = st.text_input("Tên", placeholder="VD: Thiện Nhân",
                                    label_visibility="collapsed", key="gg_name_in")

            if st.button("Tiếp tục  →", key="btn_confirm_gg", use_container_width=True, type="primary"):
                if not gg_email:
                    st.error("Vui lòng nhập địa chỉ Gmail.")
                elif "@" not in gg_email or not gg_email.strip().lower().endswith("@gmail.com"):
                    st.error("Vui lòng nhập đúng Gmail kết thúc bằng @gmail.com.")
                else:
                    ok2, gm, gu = UserManager.google_quick_login(gg_email, gg_name)
                    if ok2:
                        st.session_state.logged_in = True
                        st.session_state.current_user = gu
                        st.rerun()
                    else:
                        st.error(gm)

            if st.button("← Quay lại đăng nhập", key="btn_gg_back", type="tertiary"):
                _go("login")

        # ==============================================================
        # 3. ĐĂNG KÝ
        # ==============================================================
        elif mode == "register":
            _header("Tạo tài khoản", "Đăng ký bằng Gmail để lưu lịch sử chuyến đi.")

            st.markdown('<span class="mk-lbl">Họ và tên</span>', unsafe_allow_html=True)
            rn = st.text_input("Tên", placeholder="VD: Nguyễn Thiện Nhân",
                               label_visibility="collapsed", key="rn_input")

            st.markdown('<span class="mk-lbl">Địa chỉ Gmail</span>', unsafe_allow_html=True)
            re_ = st.text_input("Gmail", placeholder="yourname@gmail.com",
                                label_visibility="collapsed", key="re_input")

            st.markdown('<span class="mk-lbl">Mật khẩu (từ 6 ký tự)</span>', unsafe_allow_html=True)
            rp = st.text_input("MK", type="password", placeholder="Nhập mật khẩu",
                               label_visibility="collapsed", key="rp_input")

            st.markdown('<span class="mk-lbl">Xác nhận mật khẩu</span>', unsafe_allow_html=True)
            rp2 = st.text_input("XN", type="password", placeholder="Nhập lại mật khẩu",
                                label_visibility="collapsed", key="rp2_input")

            if st.button("Đăng ký tài khoản  →", key="btn_do_reg_action", use_container_width=True, type="primary"):
                if not re_ or not rp:
                    st.error("Vui lòng điền đầy đủ Gmail và Mật khẩu.")
                elif "@" not in re_:
                    st.error("Địa chỉ email không hợp lệ.")
                elif rp != rp2:
                    st.error("Mật khẩu xác nhận không trùng khớp.")
                else:
                    ok3, rm = UserManager.register(re_, rp, rn)
                    if ok3:
                        st.success(rm)
                        _go("login")
                    else:
                        st.error(rm)

            if st.button("← Đã có tài khoản? Đăng nhập", key="btn_back_to_login", type="tertiary"):
                _go("login")

        # ==============================================================
        # 4. QUÊN MẬT KHẨU (XÁC MINH QUYỀN SỞ HỮU EMAIL QUA MÃ OTP)
        # ==============================================================
        elif mode == "forgot":
            _header("Đặt lại mật khẩu", "Bảo mật: Bắt buộc xác minh quyền sở hữu email qua OTP.")

            st.markdown('<span class="mk-lbl">Địa chỉ Email đã đăng ký</span>', unsafe_allow_html=True)
            fgt_email = st.text_input("Email", placeholder="yourname@gmail.com",
                                      label_visibility="collapsed", key="fgt_email_input")

            c_btn_otp, _ = st.columns([1.3, 0.7])
            with c_btn_otp:
                if st.button("📩 Gửi mã OTP xác minh", key="btn_send_fgt_otp", use_container_width=True):
                    if not fgt_email:
                        st.error("Vui lòng nhập địa chỉ Email trước.")
                    elif "@" not in fgt_email:
                        st.error("Địa chỉ Email không đúng định dạng.")
                    else:
                        ok_otp, msg_otp, _ = UserManager.request_password_reset_otp(fgt_email)
                        if ok_otp:
                            st.success(msg_otp)
                        else:
                            st.error(msg_otp)

            st.markdown('<span class="mk-lbl">Mã xác thực OTP (6 chữ số)</span>', unsafe_allow_html=True)
            fgt_otp = st.text_input("Mã OTP", placeholder="Nhập 6 chữ số gửi về email",
                                    max_chars=6, label_visibility="collapsed", key="fgt_otp_input")

            st.markdown('<span class="mk-lbl">Mật khẩu mới (từ 6 ký tự)</span>', unsafe_allow_html=True)
            fgt_p1 = st.text_input("MK Mới", type="password", placeholder="Nhập mật khẩu mới",
                                   label_visibility="collapsed", key="fgt_p1_input")

            st.markdown('<span class="mk-lbl">Xác nhận mật khẩu mới</span>', unsafe_allow_html=True)
            fgt_p2 = st.text_input("XN MK Mới", type="password", placeholder="Nhập lại mật khẩu mới",
                                   label_visibility="collapsed", key="fgt_p2_input")

            if st.button("🔐 Xác minh OTP & Đổi mật khẩu", key="btn_do_reset_pw", use_container_width=True, type="primary"):
                target_email = fgt_email.strip()
                if not target_email or not fgt_otp or not fgt_p1:
                    st.error("Vui lòng điền đầy đủ Email, Mã OTP và Mật khẩu mới.")
                elif len(fgt_p1) < 6:
                    st.error("Mật khẩu mới phải từ 6 ký tự trở lên.")
                elif fgt_p1 != fgt_p2:
                    st.error("Mật khẩu xác nhận không trùng khớp.")
                else:
                    ok_rst, msg_rst = UserManager.reset_password_by_email(target_email, fgt_p1, otp_code=fgt_otp)
                    if ok_rst:
                        st.success(msg_rst)
                        st.info("Đổi mật khẩu thành công! Bạn có thể chuyển sang đăng nhập.")
                        _go("login")
                    else:
                        st.error(msg_rst)

            if st.button("← Quay lại đăng nhập", key="btn_fgt_back_login", type="tertiary"):
                _go("login")
