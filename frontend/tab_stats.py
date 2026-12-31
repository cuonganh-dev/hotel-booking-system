# Tab "Dashboard Thống kê" (chỉ vai trò quan_tri thấy)
import altair as alt
import streamlit as st
from frontend.queries import read_df


def show_revenue_chart(df, column, title):
    """Vẽ biểu đồ cột doanh thu (triệu đồng), ghi số tiền trên từng cột."""
    data = df[[column]].assign(trieu=df["doanh_thu"].astype(float) / 1_000_000)
    base = alt.Chart(data).encode(
        x=alt.X(f"{column}:N", title=title, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("trieu:Q", title="Doanh thu (triệu đồng)", scale=alt.Scale(zero=True, nice=True)),
        tooltip=[
            alt.Tooltip(f"{column}:N", title=title),
            alt.Tooltip("trieu:Q", title="Doanh thu (triệu đồng)", format=",.2f"),
        ],
    )
    bars = base.mark_bar(size=28, cornerRadiusEnd=4)
    labels = base.mark_text(dy=-10, fontSize=13, color="#808495").encode(text=alt.Text("trieu:Q", format=",.1f"))
    st.altair_chart((bars + labels).properties(height=350), width="stretch")


def show_stats_tab():
    df_kpi = read_df(
        """
        SELECT
            COALESCE(SUM(tong_tien) FILTER (WHERE trang_thai = 'da_xac_nhan'), 0) AS doanh_thu,
            COUNT(*) FILTER (WHERE trang_thai = 'da_xac_nhan') AS so_da_xac_nhan,
            COUNT(*) FILTER (WHERE trang_thai = 'cho_xac_nhan') AS so_cho_xac_nhan,
            COUNT(*) FILTER (WHERE trang_thai = 'da_huy') AS so_da_huy
        FROM dat_phong;
        """
    )
    df_rev = read_df(
        """
        SELECT TO_CHAR(lower(khoang_thoi_gian), 'YYYY-MM') AS thang, SUM(tong_tien) AS doanh_thu
        FROM dat_phong
        WHERE trang_thai = 'da_xac_nhan'
        GROUP BY thang
        ORDER BY thang;
        """
    )
    df_type = read_df(
        """
        SELECT p.loai_phong AS loai_phong, SUM(dp.tong_tien) AS doanh_thu
        FROM dat_phong dp
        JOIN phong p ON dp.phong_id = p.id
        WHERE dp.trang_thai = 'da_xac_nhan'
        GROUP BY p.loai_phong
        ORDER BY p.loai_phong;
        """
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("💰 Doanh thu thực tế", f"{df_kpi['doanh_thu'][0]:,.0f} đ")
    k2.metric("✅ Đơn đã xác nhận", f"{df_kpi['so_da_xac_nhan'][0]} đơn")
    k3.metric("⏳ Đơn chờ xác nhận", f"{df_kpi['so_cho_xac_nhan'][0]} đơn")
    k4.metric("❌ Đơn đã hủy", f"{df_kpi['so_da_huy'][0]} đơn")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("📈 Biểu đồ Doanh thu theo tháng")
        if not df_rev.empty:
            show_revenue_chart(df_rev, "thang", "Tháng nhận phòng")
        else:
            st.info("Chưa có dữ liệu doanh thu.")
    with c2:
        st.subheader("🏨 Doanh thu theo loại phòng")
        if not df_type.empty:
            show_revenue_chart(df_type, "loai_phong", "Loại phòng")
        else:
            st.info("Chưa có dữ liệu doanh thu.")

    st.divider()
    st.subheader("🏨 Doanh thu theo từng khách sạn (`v_doanh_thu_khach_san`)")
    df_hotel = read_df(
        """
        SELECT
            khach_san_id AS "ID",
            ten_khach_san AS "Khách sạn",
            so_don_xac_nhan AS "Đơn xác nhận",
            so_don_da_huy AS "Đơn đã hủy",
            tong_doanh_thu AS "Tổng doanh thu (VNĐ)"
        FROM v_doanh_thu_khach_san;
        """
    )
    st.dataframe(df_hotel, width="stretch", hide_index=True)
