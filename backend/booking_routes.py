# API đặt phòng, hủy đơn và đổi trạng thái đơn
from flask import Blueprint, request, jsonify, session
from psycopg2 import errors
from backend.cache import clear_rooms_cache
from db import get_db_connection

booking_bp = Blueprint('bookings', __name__)

STAFF_ROLES = ('staff', 'admin')


# 3. Đặt phòng: khách lấy user_id từ session; lễ tân/admin được truyền user_id để đặt hộ
@booking_bp.route('/api/bookings', methods=['POST'])
def create_booking():
    if not session.get('user_id'):
        return jsonify({"error": "Chưa đăng nhập"}), 401

    data = request.get_json() or {}
    if session.get('role') in STAFF_ROLES:
        user_id = data.get('user_id')
    else:
        user_id = session['user_id']
    room_id = data.get('room_id')
    check_in = data.get('check_in')
    check_out = data.get('check_out')

    if not all([user_id, room_id, check_in, check_out]):
        return jsonify({"error": "Vui lòng nhập đủ user_id, room_id, check_in, check_out!"}), 400
    if check_in >= check_out:
        return jsonify({"error": "Ngày trả phòng phải sau ngày nhận phòng!"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bookings (user_id, room_id, stay_dates, total_price, status)
            SELECT %s, r.id, daterange(%s, %s, '[)'),
                   r.price_per_night * (%s::date - %s::date), 'pending'
            FROM rooms r WHERE r.id = %s
            RETURNING id, total_price;
        """, (user_id, check_in, check_out, check_out, check_in, room_id))
        result = cur.fetchone()
        if not result:
            conn.rollback()
            cur.close()
            return jsonify({"error": "Phòng không tồn tại!"}), 404

        new_id, calculated_price = result[0], float(result[1])
        conn.commit()
        cur.close()
        clear_rooms_cache()
        return jsonify({
            "message": "Đặt phòng thành công!",
            "booking_id": new_id,
            "total_price": calculated_price
        }), 201

    except errors.ExclusionViolation:
        if conn: conn.rollback()
        return jsonify({"error": "Trùng lịch! Phòng này đã được đặt trong khoảng thời gian trên."}), 409
    except errors.RaiseException as e:
        if conn: conn.rollback()
        return jsonify({"error": str(e).splitlines()[0]}), 400
    except (errors.ForeignKeyViolation, errors.CheckViolation, errors.DataException):
        if conn: conn.rollback()
        return jsonify({"error": "Dữ liệu không hợp lệ (Kiểm tra lại user_id hoặc ngày check_in < check_out)."}), 400
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"error": f"Lỗi hệ thống: {str(e)}"}), 500
    finally:
        if conn:
            conn.close()


# 5. Khách tự hủy đơn của mình (qua procedure sp_customer_cancel_booking, user_id lấy từ session)
@booking_bp.route('/api/bookings/<int:booking_id>/cancel', methods=['POST'])
def customer_cancel_booking(booking_id):
    uid = session.get('user_id')
    if not uid:
        return jsonify({"error": "Chưa đăng nhập"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("CALL sp_customer_cancel_booking(%s, %s);", (booking_id, uid))
        conn.commit()
        cur.close()
        clear_rooms_cache()
        return jsonify({"message": f"Đã hủy đơn #{booking_id}"}), 200
    except errors.RaiseException as e:
        if conn: conn.rollback()
        return jsonify({"error": str(e).splitlines()[0]}), 403
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"error": f"Lỗi hệ thống: {str(e)}"}), 500
    finally:
        if conn:
            conn.close()


# 6. Lễ tân/admin đổi trạng thái đơn (confirmed hoặc cancelled)
@booking_bp.route('/api/bookings/<int:booking_id>/status', methods=['PATCH'])
def update_booking_status(booking_id):
    if session.get('role') not in STAFF_ROLES:
        return jsonify({"error": "Chỉ lễ tân hoặc quản trị được đổi trạng thái đơn"}), 403

    data = request.get_json() or {}
    new_status = data.get('status')
    if new_status not in ('confirmed', 'cancelled'):
        return jsonify({"error": "Trạng thái chỉ nhận 'confirmed' hoặc 'cancelled'"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE bookings SET status = %s WHERE id = %s RETURNING id;", (new_status, booking_id))
        updated = cur.fetchone()
        if not updated:
            conn.rollback()
            cur.close()
            return jsonify({"error": "Không tìm thấy đơn đặt phòng!"}), 404
        conn.commit()
        cur.close()
        clear_rooms_cache()
        return jsonify({"message": f"Đã cập nhật đơn #{booking_id} sang {new_status}"}), 200
    except errors.ExclusionViolation:
        if conn: conn.rollback()
        return jsonify({"error": "Không thể khôi phục đơn vì khoảng ngày này đã có người khác đặt!"}), 409
    except errors.RaiseException as e:
        if conn: conn.rollback()
        return jsonify({"error": str(e).splitlines()[0]}), 400
    finally:
        if conn:
            conn.close()
