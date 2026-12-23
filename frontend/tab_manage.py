# Tab "Quản lý Đặt phòng" (lễ tân và admin thấy)
import streamlit as st
from frontend.api_client import call_api, done
from frontend.queries import read_df


def show_manage_tab():
    st.subheader("📋 Danh sách toàn bộ đơn đặt phòng")
    df_all = read_df("""
        SELECT b.id AS "Mã đơn", u.full_name AS "Khách hàng", h.name AS "Khách sạn",
               r.room_number AS "Số phòng", b.stay_dates::text AS "Khoảng ngày",
               b.total_price AS "Tổng tiền", b.status AS "Trạng thái"
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN rooms r ON b.room_id = r.id
        JOIN hotels h ON r.hotel_id = h.id
        ORDER BY b.id DESC;
    """)
    st.dataframe(df_all, width='stretch', hide_index=True)

    with st.container(border=True):
        st.write("**Thao tác duyệt / hủy đơn (Tự động nhả phòng khi chuyển sang `cancelled`)**")
        c1, c2, c3 = st.columns([1, 2, 1])
        b_id = c1.number_input("Nhập Mã đơn", min_value=1, value=1, step=1)
        new_st = c2.selectbox("Trạng thái mới", ["confirmed", "cancelled"])
        if c3.button("Lưu trạng thái", type="primary", width='stretch'):
            code, result = call_api("PATCH", f"/api/bookings/{int(b_id)}/status", json={"status": new_st})
            if code == 200:
                done(result["message"])
            else:
                st.error(result.get("error", "Cập nhật thất bại."))
