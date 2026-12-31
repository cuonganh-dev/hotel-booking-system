# Tab "Đơn đặt của tôi" (dành cho vai trò khach_hang)
import streamlit as st
from frontend.api_client import call_api, done
from frontend.queries import read_df


def show_my_bookings_tab():
    st.subheader("🧾 Lịch sử đặt phòng của bạn")
    df_my = read_df(
        """
        SELECT
            dp.id AS "Mã đơn",
            ks.ten AS "Khách sạn",
            p.so_phong AS "Số phòng",
            p.loai_phong AS "Loại phòng",
            dp.khoang_thoi_gian::text AS "Khoảng ngày",
            dp.tong_tien AS "Tổng tiền (VNĐ)",
            dp.trang_thai AS "Trạng thái"
        FROM dat_phong dp
        JOIN phong p ON dp.phong_id = p.id
        JOIN khach_san ks ON p.khach_san_id = ks.id
        WHERE dp.nguoi_dung_id = %s
        ORDER BY dp.id DESC;
        """,
        params=(st.session_state.user["id"],),
    )
    st.dataframe(df_my, width="stretch", hide_index=True)

    c1, c2 = st.columns([1, 3])
    ma_don_huy = c1.number_input("Mã đơn muốn hủy", min_value=1, value=1, step=1)
    if c2.button("❌ Hủy đơn đặt phòng"):
        code, result = call_api("POST", f"/api/dat-phong/{int(ma_don_huy)}/huy")
        if code == 200:
            done(result["message"])
        else:
            st.error(result.get("error", "Hủy đơn thất bại."))
