# Thanh bên trái: đăng nhập và đăng xuất
import streamlit as st
from frontend.api_client import call_api, logout_local


def show_sidebar():
    with st.sidebar:
        st.title("🏨 Grand Hotel")
        if st.session_state.user is None:
            st.subheader("🔐 Đăng nhập hệ thống")
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="Nhập email của bạn...")
                password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu...")
                submitted = st.form_submit_button("Đăng nhập", type="primary", width='stretch')
                if submitted:
                    code, data = call_api("POST", "/api/login", json={"email": email, "password": password})
                    if code == 200:
                        st.session_state.user = data["user"]
                        st.rerun()
                    else:
                        st.error(data.get("error", "Sai email hoặc mật khẩu!"))
        else:
            u = st.session_state.user
            st.success(f"👤 **{u['full_name']}**")
            st.caption(f"Email: {u['email']}")
            st.info(f"Quyền hạn: **{u['role'].upper()}**")
            if st.button("🚪 Đăng xuất", width='stretch'):
                call_api("POST", "/api/logout")
                logout_local()
                st.rerun()
