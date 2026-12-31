# Tab "Test Tranh chấp": bắn đồng thời 10 request đặt cùng 1 phòng (chỉ quan_tri thấy)
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import pandas as pd
import requests
import streamlit as st
from frontend.api_client import API
from frontend.queries import read_df


def show_race_test_tab(today):
    st.subheader("⚡ Mô phỏng 10 khách hàng đặt trùng 1 phòng tại cùng một thời điểm")
    st.info(
        "Chức năng này gửi đồng thời 10 luồng HTTP POST vào cùng một `phong_id` và cùng khoảng ngày "
        "để kiểm chứng `EXCLUDE USING gist` trên bảng `dat_phong` trong PostgreSQL."
    )

    col1, col2, col3 = st.columns(3)
    t_phong = col1.number_input("ID Phòng đem ra test", min_value=1, value=3, step=1)
    t_nhan = col2.date_input("Ngày nhận test", value=today + timedelta(days=120), min_value=today)
    t_tra = col3.date_input("Ngày trả test", value=today + timedelta(days=123), min_value=today)

    if st.button("🚀 Bắn 10 request đặt phòng cùng lúc", type="primary"):
        cookies = st.session_state.http.cookies.get_dict()
        payload = {
            "nguoi_dung_id": 3,
            "phong_id": int(t_phong),
            "ngay_nhan": str(t_nhan),
            "ngay_tra": str(t_tra),
        }

        def race_book(i):
            dat_phong_id = None
            try:
                with requests.Session() as s:
                    s.cookies.update(cookies)
                    r = s.post(f"{API}/api/dat-phong", json=payload, timeout=30)
                body = r.json()
                status, text = r.status_code, body.get("message") or body.get("error")
                dat_phong_id = body.get("dat_phong_id")
            except (requests.RequestException, ValueError) as e:
                status, text = 0, str(e)
            return {
                "Khách hàng": f"Khách #{i:02d}",
                "HTTP Code": status,
                "Kết quả từ PostgreSQL": text,
                "dat_phong_id": dat_phong_id,
            }

        with ThreadPoolExecutor(max_workers=10) as ex:
            results = list(ex.map(race_book, range(1, 11)))

        new_ids = [f"#{row['dat_phong_id']}" for row in results if row["HTTP Code"] == 201]
        df_res = pd.DataFrame(results).drop(columns="dat_phong_id")
        win = len(df_res[df_res["HTTP Code"] == 201])
        lose = len(df_res[df_res["HTTP Code"] == 409])
        summary = f"**{win} người đặt thành công (201)** — **{lose} người bị chặn trùng lịch (409)**"
        if win + lose == len(df_res):
            st.success(f"Kết quả kiểm thử: {summary}")
        else:
            st.warning(f"Kết quả kiểm thử: {summary} — còn {len(df_res) - win - lose} request lỗi khác.")
        st.dataframe(df_res, width="stretch", hide_index=True)

        df_count = read_df(
            """
            SELECT COUNT(*) AS so_don
            FROM dat_phong
            WHERE phong_id = %s
              AND trang_thai <> 'da_huy'
              AND khoang_thoi_gian && daterange(%s::date, %s::date, '[)');
            """,
            params=(int(t_phong), str(t_nhan), str(t_tra)),
        )
        k1, k2 = st.columns(2)
        k1.metric("🧾 Mã đơn vừa tạo", ", ".join(new_ids) or "Không có")
        k2.metric("🔎 Số đơn đang giữ phòng trong CSDL", f"{df_count['so_don'][0]} đơn")
