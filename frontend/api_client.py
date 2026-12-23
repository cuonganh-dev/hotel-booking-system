# Gọi API Flask và giữ trạng thái đăng nhập của người dùng web
import requests
import streamlit as st

API = "http://127.0.0.1:5000"


def init_session():
    """Tạo sẵn các biến phiên khi người dùng mở trang lần đầu."""
    if "user" not in st.session_state:
        st.session_state.user = None
    # Một Session HTTP cho mỗi người dùng web: giữ cookie đăng nhập giữa các lần gọi API
    if "http" not in st.session_state:
        st.session_state.http = requests.Session()


def logout_local():
    st.session_state.user = None
    st.session_state.http = requests.Session()


def call_api(method, path, **kwargs):
    """Gọi API bằng Session đã đăng nhập. Trả về (mã HTTP, dữ liệu JSON)."""
    try:
        res = st.session_state.http.request(method, API + path, timeout=10, **kwargs)
    except requests.RequestException:
        return 0, {"error": "Không kết nối được API. Hãy kiểm tra python app.py có đang chạy không."}
    try:
        data = res.json()
    except ValueError:
        data = {"error": f"API trả về lỗi {res.status_code}. Xem cửa sổ python app.py để biết chi tiết."}
    # Server khởi động lại hoặc hết phiên: đăng xuất để đăng nhập lại
    if res.status_code == 401 and path != "/api/login" and st.session_state.user:
        logout_local()
        st.session_state.flash = ("error", "Phiên đăng nhập đã hết, vui lòng đăng nhập lại.")
        st.rerun()
    return res.status_code, data


def done(message):
    """Lưu thông báo rồi tải lại trang (thông báo không bị mất khi rerun)."""
    st.session_state.flash = ("success", message)
    st.rerun()
