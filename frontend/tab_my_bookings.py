# Tab "Đơn đặt của tôi" (chỉ khách hàng thấy)
import streamlit as st
from frontend.api_client import call_api, done
from frontend.queries import read_df


def show_my_bookings_tab():
    st.subheader("🧾 Lịch sử đặt phòng của bạn")
    df_my = read_df("""
        SELECT b.id AS "Mã đơn", h.name AS "Khách sạn", r.room_number AS "Số phòng",
               r.type AS "Hạng phòng", b.stay_dates::text AS "Khoảng ngày",
               b.total_price AS "Tổng tiền (VNĐ)", b.status AS "Trạng thái"
        FROM bookings b
        JOIN rooms r ON b.room_id = r.id
        JOIN hotels h ON r.hotel_id = h.id
        WHERE b.user_id = %s ORDER BY b.id DESC;
    """, params=(st.session_state.user["id"],))
    st.dataframe(df_my, width='stretch', hide_index=True)

    c1, c2 = st.columns([1, 3])
    cancel_id = c1.number_input("Mã đơn muốn hủy", min_value=1, value=1, step=1)
    if c2.button("❌ Hủy đơn đặt phòng"):
        code, result = call_api("POST", f"/api/bookings/{int(cancel_id)}/cancel")
        if code == 200:
            done(result["message"])
        else:
            st.error(result.get("error", "Hủy đơn thất bại."))
