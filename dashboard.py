# File chạy giao diện: streamlit run dashboard.py
# Code của từng phần màn hình nằm trong thư mục frontend/
import streamlit as st
from datetime import date, timedelta
from frontend.api_client import init_session
from frontend.sidebar import show_sidebar
from frontend.tab_rooms import show_rooms_tab
from frontend.tab_my_bookings import show_my_bookings_tab
from frontend.tab_manage import show_manage_tab
from frontend.tab_stats import show_stats_tab
from frontend.tab_race_test import show_race_test_tab

st.set_page_config(page_title="Grand Hotel Booking", page_icon="🏨", layout="wide")

# CSS tùy chỉnh nhẹ cho giao diện thẻ phòng đẹp hơn
st.markdown("""
<style>
    .price-tag {
        color: #ff4b4b;
        font-size: 20px;
        font-weight: bold;
        white-space: nowrap;
    }
</style>
""", unsafe_allow_html=True)

init_session()
show_sidebar()

# --- HEADER ---
st.title("🏨 Hệ thống Đặt phòng Khách sạn Trực tuyến")
st.caption("Đồ án Cơ sở dữ liệu — Xử lý tranh chấp đặt phòng bằng PostgreSQL Exclusion Constraint (GiST + DATERANGE)")

# Chừa sẵn chỗ cho thông báo để các tab không bị đẩy đi (nếu không, trang sẽ nhảy về tab đầu)
flash_box = st.container()
if "flash" in st.session_state:
    kind, message = st.session_state.pop("flash")
    getattr(flash_box, kind)(message)

# --- KHUNG TÌM KIẾM PHÒNG TRỐNG (AI CŨNG XEM ĐƯỢC) ---
today = date.today()
with st.container(border=True):
    c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 1.8, 1.2])
    check_in = c1.date_input("📅 Ngày nhận phòng", value=today, min_value=today)
    check_out = c2.date_input("📅 Ngày trả phòng", value=today + timedelta(days=3), min_value=today)
    hotel_filter = c3.selectbox("🏨 Chọn khách sạn", ["Tất cả", "Khách sạn Hoa Hồng", "Khách sạn Biển Xanh", "Khách sạn Thông Xanh", "Khách sạn Phố Cổ"])
    room_filter = c4.selectbox("🛏️ Hạng phòng", ["Tất cả", "single", "double", "suite"])
    nights = max((check_out - check_in).days, 0)
    c5.metric("Số đêm", f"{nights} đêm")

# Tạo Menu theo Role
role = st.session_state.user["role"] if st.session_state.user else "guest"
menu = ["🏨 Danh sách Phòng trống"]
if role == "customer":
    menu.append("🧾 Đơn đặt của tôi")
if role in ("staff", "admin"):
    menu.append("📋 Quản lý Đặt phòng")
if role == "admin":
    menu.extend(["📊 Dashboard Thống kê", "⚡ Test Tranh chấp (Concurrency)"])

tabs = st.tabs(menu)

# Mỗi tab gọi một hàm trong thư mục frontend/
with tabs[0]:
    show_rooms_tab(role, check_in, check_out, nights, hotel_filter, room_filter)

if role == "customer":
    with tabs[1]:
        show_my_bookings_tab()

if role in ("staff", "admin"):
    with tabs[1]:
        show_manage_tab()

if role == "admin":
    with tabs[2]:
        show_stats_tab()
    with tabs[3]:
        show_race_test_tab(today)
