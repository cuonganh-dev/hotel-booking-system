# Tab "Dashboard Thống kê" (chỉ admin thấy)
import streamlit as st
from frontend.queries import read_df


def show_stats_tab():
    df_kpi = read_df("""
        SELECT
            COALESCE(SUM(total_price) FILTER (WHERE status = 'confirmed'), 0) AS revenue,
            COUNT(*) FILTER (WHERE status = 'confirmed') AS confirmed_cnt,
            COUNT(*) FILTER (WHERE status = 'pending') AS pending_cnt,
            COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled_cnt
        FROM bookings;
    """)
    df_rev = read_df("""
        SELECT TO_CHAR(lower(stay_dates), 'YYYY-MM') AS thang, SUM(total_price) AS doanh_thu
        FROM bookings WHERE status = 'confirmed' GROUP BY thang ORDER BY thang;
    """)
    df_type = read_df("""
        SELECT r.type AS loai_phong, SUM(b.total_price) AS doanh_thu
        FROM bookings b JOIN rooms r ON b.room_id = r.id
        WHERE b.status = 'confirmed' GROUP BY r.type;
    """)

    # 4 Thẻ chỉ số KPI
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("💰 Doanh thu thực tế", f"{df_kpi['revenue'][0]:,.0f} đ")
    k2.metric("✅ Đơn đã xác nhận", f"{df_kpi['confirmed_cnt'][0]} đơn")
    k3.metric("⏳ Đơn chờ duyệt", f"{df_kpi['pending_cnt'][0]} đơn")
    k4.metric("❌ Đơn đã hủy", f"{df_kpi['cancelled_cnt'][0]} đơn")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("📈 Biểu đồ Doanh thu theo tháng")
        if not df_rev.empty:
            st.bar_chart(df_rev.set_index("thang")["doanh_thu"])
    with c2:
        st.subheader("🏨 Doanh thu theo hạng phòng")
        if not df_type.empty:
            st.bar_chart(df_type.set_index("loai_phong")["doanh_thu"])
