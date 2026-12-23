# Tab "Test Tranh chấp": bắn 10 request đặt cùng một phòng (chỉ admin thấy)
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import pandas as pd
import requests
import streamlit as st
from frontend.api_client import API


def show_race_test_tab(today):
    st.subheader("⚡ Mô phỏng 10 khách hàng đặt trùng 1 phòng tại cùng một mili-giây")
    st.info("Chức năng này bắn đồng thời 10 luồng HTTP POST vào cùng một `room_id` và cùng khoảng ngày để kiểm chứng sức mạnh của `Exclusion Constraint` trong PostgreSQL.")

    col1, col2, col3 = st.columns(3)
    t_room = col1.number_input("ID Phòng đem ra test", min_value=1, value=3, step=1)
    t_in = col2.date_input("Ngày nhận test", value=today + timedelta(days=60), min_value=today)
    t_out = col3.date_input("Ngày trả test", value=today + timedelta(days=63), min_value=today)

    if st.button("🚀 Bắn 10 request đặt phòng cùng lúc", type="primary"):
        # Đọc cookie ở luồng chính; mỗi luồng con dùng Session riêng (Session không an toàn khi dùng chung)
        cookies = st.session_state.http.cookies.get_dict()
        payload = {"user_id": 2, "room_id": int(t_room), "check_in": str(t_in), "check_out": str(t_out)}

        def race_book(i):
            try:
                with requests.Session() as s:
                    s.cookies.update(cookies)
                    r = s.post(f"{API}/api/bookings", json=payload, timeout=30)
                body = r.json()
                status, text = r.status_code, body.get("message") or body.get("error")
            except (requests.RequestException, ValueError) as e:
                status, text = 0, str(e)
            return {"Khách hàng": f"Khách #{i:02d}", "HTTP Code": status, "Kết quả từ PostgreSQL": text}

        with ThreadPoolExecutor(max_workers=10) as ex:
            results = list(ex.map(race_book, range(1, 11)))

        df_res = pd.DataFrame(results)
        win = len(df_res[df_res["HTTP Code"] == 201])
        lose = len(df_res[df_res["HTTP Code"] == 409])
        summary = f"**{win} người đặt thành công (201)** — **{lose} người bị chặn trùng lịch (409)**"
        if win + lose == len(df_res):
            st.success(f"Kết quả kiểm thử: {summary}")
        else:
            st.warning(f"Kết quả kiểm thử: {summary} — còn {len(df_res) - win - lose} request lỗi khác, xem bảng.")
        st.dataframe(df_res, width='stretch', hide_index=True)
