# Tab danh sách phòng trống (xem dạng thẻ kèm tiện nghi) và đặt phòng
import streamlit as st
from frontend.api_client import call_api, done

ROOM_PHOTO_IDS = {
    ("Khach san Hoa Hong", "101"): "1797328180602-0a54e8500db2",
    ("Khach san Hoa Hong", "102"): "1797673861891-4bf61164265f",
    ("Khach san Hoa Hong", "201"): "1797679767293-42f3280feb4a",
    ("Khach san Hoa Hong", "202"): "1797680408429-1cb815a0a8a7",
    ("Khach san Bien Xanh", "101"): "1709187516056-d4929b67e89f",
    ("Khach san Bien Xanh", "102"): "1796152479329-a67bfb9752af",
    ("Khach san Thong Xanh", "101"): "1749137598854-0593dd8675c4",
    ("Khach san Thong Xanh", "102"): "1582719478250-c89cae4dc85b",
    ("Khach san Thong Xanh", "201"): "1611892440504-42a792e24d32",
    ("Khach san Pho Co", "101"): "1618773928121-c32242e63f39",
    ("Khach san Pho Co", "102"): "1566665797739-1674de7a421a",
    ("Khach san Pho Co", "201"): "1590490360182-c33d57733427",
}
DEFAULT_PHOTO_ID = "1631049307264-da0ec9d70304"

NHAN_LOAI_PHONG = {
    "don": "Phòng đơn",
    "doi": "Phòng đôi",
    "cao_cap": "Phòng cao cấp",
}


def room_image(phong):
    photo_id = ROOM_PHOTO_IDS.get((phong["ten_khach_san"], phong["so_phong"]), DEFAULT_PHOTO_ID)
    return f"https://images.unsplash.com/photo-{photo_id}?w=500&h=333&fit=crop"


def show_rooms_tab(vai_tro, ngay_nhan, ngay_tra, so_dem, loc_khach_san, loc_loai_phong):
    if ngay_nhan >= ngay_tra:
        st.error("⚠️ Ngày trả phòng phải sau ngày nhận phòng ít nhất 1 ngày!")
        return

    code, data = call_api(
        "GET",
        "/api/phong/trong",
        params={"ngay_nhan": str(ngay_nhan), "ngay_tra": str(ngay_tra)},
    )
    if code != 200:
        st.error(data.get("error", "Không tải được danh sách phòng trống."))
        return

    st.caption(f"Nguồn dữ liệu: **{data.get('nguon', 'N/A')}** ({data.get('thoi_gian_phan_hoi_ms', 0)} ms)")

    danh_sach = data["data"]
    if loc_khach_san != "Tất cả":
        danh_sach = [p for p in danh_sach if p["ten_khach_san"] == loc_khach_san]
    if loc_loai_phong != "Tất cả":
        danh_sach = [p for p in danh_sach if p["loai_phong"] == loc_loai_phong]

    st.subheader(f"Tìm thấy {len(danh_sach)} phòng trống từ {ngay_nhan} đến {ngay_tra}")

    nguoi_dung_id_dat_ho = None
    if vai_tro == "nhan_vien":
        nguoi_dung_id_dat_ho = st.number_input(
            "🧑‍💼 Nhập ID Khách hàng (nguoi_dung_id) để đặt phòng hộ:",
            min_value=1,
            value=3,
            step=1,
        )

    if not danh_sach:
        st.info("Không có phòng trống phù hợp bộ lọc trong khoảng ngày đã chọn.")
        return

    cols = st.columns(3)
    for idx, phong in enumerate(danh_sach):
        with cols[idx % 3]:
            with st.container(border=True):
                st.image(room_image(phong), width="stretch")
                st.caption(f"📍 {phong['ten_khach_san']} (ID Phòng: #{phong['id']})")
                nhan_loai = NHAN_LOAI_PHONG.get(phong["loai_phong"], phong["loai_phong"])
                st.markdown(f"##### Phòng {phong['so_phong']} — {nhan_loai}")
                tien_nghi = phong.get("tien_nghi") or []
                if tien_nghi:
                    st.caption("✨ " + " · ".join(tien_nghi))

                tong = phong["gia_moi_dem"] * so_dem
                st.markdown(
                    f"Giá: **{phong['gia_moi_dem']:,.0f} đ/đêm**<br>"
                    f"Tổng ({so_dem} đêm): <span class='price-tag'>{tong:,.0f} đ</span>",
                    unsafe_allow_html=True,
                )

                if vai_tro is None:
                    st.button("🔒 Đăng nhập để đặt", key=f"btn_{phong['id']}", disabled=True, width="stretch")
                elif vai_tro == "quan_tri":
                    st.button("👁️ Chế độ xem (Quản trị)", key=f"btn_{phong['id']}", disabled=True, width="stretch")
                elif st.button("✅ Đặt phòng này ngay", key=f"btn_{phong['id']}", type="primary", width="stretch"):
                    payload = {
                        "phong_id": int(phong["id"]),
                        "ngay_nhan": str(ngay_nhan),
                        "ngay_tra": str(ngay_tra),
                    }
                    if vai_tro == "nhan_vien":
                        payload["nguoi_dung_id"] = int(nguoi_dung_id_dat_ho)
                    code_bk, res_bk = call_api("POST", "/api/dat-phong", json=payload)
                    if code_bk == 201:
                        done(f"🎉 Đã đặt Phòng {phong['so_phong']} (Mã đơn #{res_bk['dat_phong_id']})")
                    else:
                        st.error(res_bk.get("error", "Đặt phòng thất bại."))
