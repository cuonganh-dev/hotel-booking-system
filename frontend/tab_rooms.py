# Tab "Danh sách Phòng trống": xem phòng dạng thẻ và đặt phòng
import streamlit as st
from frontend.api_client import call_api, done

# Mỗi phòng một ảnh riêng, các phòng cùng khách sạn có cùng phong cách
# Khóa là (tên khách sạn, số phòng), phải trùng với dữ liệu trong CSDL
ROOM_PHOTO_IDS = {
    # Hoa Hồng (Quận 1): phòng hiện đại, tường sáng
    ("Khách sạn Hoa Hồng", "101"): "1797328180602-0a54e8500db2",
    ("Khách sạn Hoa Hồng", "102"): "1797673861891-4bf61164265f",
    ("Khách sạn Hoa Hồng", "201"): "1797679767293-42f3280feb4a",
    ("Khách sạn Hoa Hồng", "202"): "1797680408429-1cb815a0a8a7",
    # Biển Xanh (Nha Trang): phòng nhìn ra biển
    ("Khách sạn Biển Xanh", "101"): "1709187516056-d4929b67e89f",
    ("Khách sạn Biển Xanh", "102"): "1796152479329-a67bfb9752af",
    # Thông Xanh (Đà Lạt): phòng gỗ, nhiều cây xanh
    ("Khách sạn Thông Xanh", "101"): "1749137598854-0593dd8675c4",
    ("Khách sạn Thông Xanh", "102"): "1582719478250-c89cae4dc85b",
    ("Khách sạn Thông Xanh", "201"): "1611892440504-42a792e24d32",
    # Phố Cổ (Hà Nội): phòng cổ điển, đèn vàng
    ("Khách sạn Phố Cổ", "101"): "1618773928121-c32242e63f39",
    ("Khách sạn Phố Cổ", "102"): "1566665797739-1674de7a421a",
    ("Khách sạn Phố Cổ", "201"): "1590490360182-c33d57733427",
}
# Ảnh dùng cho phòng mới thêm mà chưa có ảnh riêng
DEFAULT_PHOTO_ID = "1631049307264-da0ec9d70304"


def room_image(room):
    photo_id = ROOM_PHOTO_IDS.get((room["hotel_name"], room["room_number"]), DEFAULT_PHOTO_ID)
    return f"https://images.unsplash.com/photo-{photo_id}?w=500&h=333&fit=crop"


def show_rooms_tab(role, check_in, check_out, nights, hotel_filter, room_filter):
    if check_in >= check_out:
        st.error("⚠️ Ngày trả phòng phải sau ngày nhận phòng ít nhất 1 ngày!")
    else:
        code, data = call_api("GET", "/api/rooms/available",
                              params={"check_in": str(check_in), "check_out": str(check_out)})
        if code != 200:
            st.error(data.get("error", "Không tải được danh sách phòng."))
        else:
            rooms = data["data"]
            if hotel_filter != "Tất cả":
                rooms = [r for r in rooms if r["hotel_name"] == hotel_filter]
            if room_filter != "Tất cả":
                rooms = [r for r in rooms if r["type"] == room_filter]

            st.subheader(f"Tìm thấy {len(rooms)} phòng trống từ {check_in} đến {check_out}")

            # 1. Chỉ lễ tân mới nhập ID khách để đặt hộ. Khách tự đặt: server lấy ID từ phiên đăng nhập.
            target_user_id = None
            if role == "staff":
                target_user_id = st.number_input("🧑‍💼 Nhập ID Khách hàng để đặt phòng hộ:", min_value=1, value=2, step=1)

            cols = st.columns(3)
            for idx, room in enumerate(rooms):
                with cols[idx % 3]:
                    with st.container(border=True):
                        st.image(room_image(room), width='stretch')
                        st.caption(f"📍 {room['hotel_name']} (ID Phòng: #{room['id']})")
                        st.markdown(f"##### Phòng {room['room_number']} — {room['type'].upper()}")
                        total = room["price_per_night"] * nights
                        st.markdown(f"Giá: **{room['price_per_night']:,.0f} đ/đêm**<br>Tổng ({nights} đêm): <span class='price-tag'>{total:,.0f} đ</span>", unsafe_allow_html=True)

                        # 2. Cụm nút bấm phân quyền: Guest & Admin bị khóa nút đặt
                        if role == "guest":
                            st.button("🔒 Đăng nhập để đặt", key=f"btn_{room['id']}", disabled=True, width='stretch')
                        elif role == "admin":
                            st.button("👁️ Chế độ xem (Admin)", key=f"btn_{room['id']}", disabled=True, width='stretch')
                        elif st.button("✅ Đặt phòng này ngay", key=f"btn_{room['id']}", type="primary", width='stretch'):
                            payload = {"room_id": int(room["id"]), "check_in": str(check_in), "check_out": str(check_out)}
                            if role == "staff":
                                payload["user_id"] = int(target_user_id)
                            code, result = call_api("POST", "/api/bookings", json=payload)
                            if code == 201:
                                done(f"🎉 Đã đặt Phòng {room['room_number']} (Mã đơn #{result['booking_id']})")
                            else:
                                st.error(result.get("error", "Đặt phòng thất bại."))
