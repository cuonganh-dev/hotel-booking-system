# Hàm hỗ trợ phiên đăng nhập và phân quyền theo 3 vai trò: khach_hang, nhan_vien, quan_tri
from flask import session

VAI_TRO_NOI_BO = ("nhan_vien", "quan_tri")
VAI_TRO_HOP_LE = ("khach_hang", "nhan_vien", "quan_tri")


def current_user():
    """Trả về dict người dùng từ Flask session hoặc None nếu chưa đăng nhập."""
    user_id = session.get("user_id")
    role = session.get("role")
    if not user_id or role not in VAI_TRO_HOP_LE:
        return None
    return {
        "id": user_id,
        "vai_tro": role,
        "email": session.get("email"),
        "ho_ten": session.get("ho_ten"),
    }


def current_role():
    user = current_user()
    return user["vai_tro"] if user else None


def set_db_actor(cur, user):
    """Truyền email người thao tác vào session local của PostgreSQL để trigger ghi lịch sử."""
    actor = user.get("email") or f"nguoi_dung#{user.get('id')}"
    cur.execute("SELECT set_config('app.current_user', %s, true);", (actor,))


def can_access_booking(cur, dat_phong_id, user):
    """Kiểm tra quyền xem/thao tác trên đơn đặt phòng."""
    if not user:
        return False, 401, "Vui lòng đăng nhập"

    cur.execute("SELECT id, nguoi_dung_id FROM dat_phong WHERE id = %s;", (dat_phong_id,))
    row = cur.fetchone()
    if not row:
        return False, 404, f"Không tìm thấy đơn đặt phòng #{dat_phong_id}"

    if user["vai_tro"] in VAI_TRO_NOI_BO:
        return True, 200, ""

    if row[1] == user["id"]:
        return True, 200, ""

    return False, 403, "Bạn không có quyền thao tác trên đơn đặt phòng của người khác"
