# Gọi API Flask bằng chung một requests.Session trong st.session_state (giữ cookie đăng nhập)
import requests
import streamlit as st

API = "http://127.0.0.1:5000"


def init_session():
    """Khởi tạo biến phiên khi người dùng mở trang lần đầu."""
    if "user" not in st.session_state:
        st.session_state.user = None
    if "http" not in st.session_state:
        st.session_state.http = requests.Session()


def logout_local():
    st.session_state.user = None
    st.session_state.http = requests.Session()


def call_api(method, path, **kwargs):
    """Gọi API bằng Session đã đăng nhập. Trả về (mã HTTP, dữ liệu JSON)."""
    init_session()
    url = path if path.startswith("http") else API + path
    try:
        res = st.session_state.http.request(method, url, timeout=10, **kwargs)
    except requests.RequestException:
        return 0, {"error": "Không kết nối được API. Hãy kiểm tra python app.py có đang chạy không."}

    try:
        data = res.json() if res.content else {}
    except ValueError:
        data = {"error": f"API trả về lỗi {res.status_code}. Xem cửa sổ python app.py để biết chi tiết."}

    if res.status_code == 401 and path != "/api/dang-nhap" and st.session_state.user:
        logout_local()
        st.session_state.flash = ("error", "Phiên đăng nhập đã hết, vui lòng đăng nhập lại.")
        st.rerun()

    return res.status_code, data


def api_get(path, params=None):
    code, data = call_api("GET", path, params=params)
    if code >= 400 and isinstance(data, dict):
        data.setdefault("error", f"HTTP {code}")
    return data


def api_post(path, payload=None):
    code, data = call_api("POST", path, json=payload or {})
    if code >= 400 and isinstance(data, dict):
        data.setdefault("error", f"HTTP {code}")
        data.setdefault("status_code", code)
    return data


def api_patch(path, payload=None):
    code, data = call_api("PATCH", path, json=payload or {})
    if code >= 400 and isinstance(data, dict):
        data.setdefault("error", f"HTTP {code}")
        data.setdefault("status_code", code)
    return data


def done(message):
    """Lưu thông báo rồi tải lại trang để không bị mất sau rerun."""
    st.session_state.flash = ("success", message)
    st.rerun()
