# Thanh bên trái: đăng nhập, đăng xuất và hiển thị vai trò
import streamlit as st
from frontend.api_client import call_api, logout_local

NHAN_VAI_TRO = {
    "khach_hang": "Khách hàng (khach_hang)",
    "nhan_vien": "Nhân viên (nhan_vien)",
    "quan_tri": "Quản trị (quan_tri)",
}


def show_sidebar():
    with st.sidebar:
        st.title("🏨 Grand Hotel")
        if st.session_state.user is None:
            st.subheader("🔐 Đăng nhập hệ thống")
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="Nhập email...")
                mat_khau = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu...")
                submitted = st.form_submit_button("Đăng nhập", type="primary", width="stretch")
                if submitted:
                    code, data = call_api(
                        "POST",
                        "/api/dang-nhap",
                        json={"email": email.strip(), "mat_khau": mat_khau},
                    )
                    if code == 200:
                        st.session_state.user = data["user"]
                        st.rerun()
                    else:
                        st.error(data.get("error", "Sai email hoặc mật khẩu!"))

            with st.expander("Tài khoản mẫu (mật khẩu: 123)"):
                st.markdown(
                    "- **Quản trị:** `admin@hotel.com`\n"
                    "- **Nhân viên:** `staff@hotel.com`\n"
                    "- **Khách hàng:** `khach@gmail.com`"
                )
        else:
            u = st.session_state.user
            st.success(f"👤 **{u['ho_ten']}**")
            st.caption(f"Email: {u['email']}")
            st.info(f"Vai trò: **{NHAN_VAI_TRO.get(u['vai_tro'], u['vai_tro'])}**")
            if st.button("🚪 Đăng xuất", width="stretch"):
                call_api("POST", "/api/dang-xuat")
                logout_local()
                st.rerun()
