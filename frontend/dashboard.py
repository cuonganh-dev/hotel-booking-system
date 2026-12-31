# Giao diện chính Streamlit (3 tác nhân: khach_hang, nhan_vien, quan_tri)
from datetime import date, timedelta
import streamlit as st
from frontend.api_client import api_get, init_session
from frontend.sidebar import show_sidebar
from frontend.tab_rooms import show_rooms_tab
from frontend.tab_my_bookings import show_my_bookings_tab
from frontend.tab_manage import show_manage_tab
from frontend.tab_extensions import show_extensions_tab
from frontend.tab_stats import show_stats_tab
from frontend.tab_race_test import show_race_test_tab


def main():
    st.set_page_config(page_title="Grand Hotel Booking", page_icon="🏨", layout="wide")
    st.markdown(
        """
        <style>
            .price-tag {
                color: #ff4b4b;
                font-size: 20px;
                font-weight: bold;
                white-space: nowrap;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    init_session()
    show_sidebar()

    st.title("🏨 Hệ thống Quản lý Đặt phòng Khách sạn")
    st.caption("Đồ án Cơ sở dữ liệu (DT07) — PostgreSQL 19 (11 bảng, GiST + DATERANGE) & Redis Cache")

    flash_box = st.container()
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(flash_box, kind)(message)

    ds_khach_san = api_get("/api/khach-san")
    ten_khach_san = (
        [ks["ten"] for ks in ds_khach_san]
        if isinstance(ds_khach_san, list) and ds_khach_san
        else ["Khach san Hoa Hong", "Khach san Bien Xanh"]
    )

    today = date.today()
    with st.container(border=True):
        c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 1.8, 1.2])
        ngay_nhan = c1.date_input("📅 Ngày nhận phòng", value=today + timedelta(days=1), min_value=today)
        ngay_tra = c2.date_input("📅 Ngày trả phòng", value=today + timedelta(days=4), min_value=today)
        loc_khach_san = c3.selectbox("🏨 Chọn khách sạn", ["Tất cả"] + ten_khach_san)
        loc_loai_phong = c4.selectbox("🛏️ Loại phòng", ["Tất cả", "don", "doi", "cao_cap"])
        so_dem = max((ngay_tra - ngay_nhan).days, 0)
        c5.metric("Số đêm", f"{so_dem} đêm")

    vai_tro = st.session_state.user["vai_tro"] if st.session_state.user else None
    if vai_tro is None:
        st.info("🔐 Vui lòng đăng nhập ở thanh bên trái (`khach_hang`, `nhan_vien`, `quan_tri`) để đặt phòng và sử dụng đầy đủ chức năng.")

    menu = ["🏨 Danh sách Phòng trống"]
    if vai_tro == "khach_hang":
        menu.extend(["🧾 Đơn đặt của tôi", "🧩 Dịch vụ & Thanh toán"])
    elif vai_tro == "nhan_vien":
        menu.extend(["📋 Quản lý Đặt phòng", "🧩 Dịch vụ, Thanh toán & Bảo trì"])
    elif vai_tro == "quan_tri":
        menu.extend([
            "📋 Quản lý Đặt phòng",
            "🧩 Dịch vụ, Thanh toán & Bảo trì",
            "📊 Dashboard Thống kê",
            "⚡ Test Tranh chấp (Concurrency)",
        ])

    tabs = st.tabs(menu)
    tab_map = dict(zip(menu, tabs))

    with tab_map["🏨 Danh sách Phòng trống"]:
        show_rooms_tab(vai_tro, ngay_nhan, ngay_tra, so_dem, loc_khach_san, loc_loai_phong)

    if "🧾 Đơn đặt của tôi" in tab_map:
        with tab_map["🧾 Đơn đặt của tôi"]:
            show_my_bookings_tab()

    if "📋 Quản lý Đặt phòng" in tab_map:
        with tab_map["📋 Quản lý Đặt phòng"]:
            show_manage_tab()

    if "🧩 Dịch vụ & Thanh toán" in tab_map:
        with tab_map["🧩 Dịch vụ & Thanh toán"]:
            show_extensions_tab(vai_tro, today)

    if "🧩 Dịch vụ, Thanh toán & Bảo trì" in tab_map:
        with tab_map["🧩 Dịch vụ, Thanh toán & Bảo trì"]:
            show_extensions_tab(vai_tro, today)

    if "📊 Dashboard Thống kê" in tab_map:
        with tab_map["📊 Dashboard Thống kê"]:
            show_stats_tab()

    if "⚡ Test Tranh chấp (Concurrency)" in tab_map:
        with tab_map["⚡ Test Tranh chấp (Concurrency)"]:
            show_race_test_tab(today)
