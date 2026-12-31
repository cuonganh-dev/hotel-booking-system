# API đặt phòng, khách tự hủy đơn và nhân viên/quản trị đổi trạng thái đơn
from datetime import date
from flask import Blueprint, jsonify, request
from psycopg2 import errors
from backend.auth_helpers import VAI_TRO_NOI_BO, current_user, set_db_actor
from backend.cache import clear_booking_cache
from backend.db import get_pg_conn

booking_bp = Blueprint("dat_phong", __name__)


@booking_bp.post("/api/dat-phong")
def tao_dat_phong():
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập để đặt phòng"}), 401

    data = request.get_json(silent=True) or {}
    if user["vai_tro"] in VAI_TRO_NOI_BO:
        nguoi_dung_id = data.get("nguoi_dung_id")
    else:
        nguoi_dung_id = user["id"]

    phong_id = data.get("phong_id")
    ngay_nhan_str = data.get("ngay_nhan")
    ngay_tra_str = data.get("ngay_tra")

    if not all([nguoi_dung_id, phong_id, ngay_nhan_str, ngay_tra_str]):
        return jsonify({"error": "Vui lòng nhập đủ nguoi_dung_id, phong_id, ngay_nhan, ngay_tra!"}), 400

    try:
        nguoi_dung_id = int(nguoi_dung_id)
        phong_id = int(phong_id)
        ngay_nhan = date.fromisoformat(str(ngay_nhan_str))
        ngay_tra = date.fromisoformat(str(ngay_tra_str))
    except (TypeError, ValueError):
        return jsonify({"error": "Dữ liệu ID hoặc định dạng ngày (YYYY-MM-DD) không hợp lệ!"}), 400

    if ngay_nhan >= ngay_tra:
        return jsonify({"error": "Ngày trả phòng phải sau ngày nhận phòng!"}), 400

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            set_db_actor(cur, user)
            cur.execute(
                """
                INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien, trang_thai)
                SELECT %s, p.id, daterange(%s::date, %s::date, '[)'), 1, 'cho_xac_nhan'
                FROM phong p
                WHERE p.id = %s
                RETURNING id, tong_tien;
                """,
                (nguoi_dung_id, ngay_nhan_str, ngay_tra_str, phong_id),
            )
            result = cur.fetchone()
            if not result:
                conn.rollback()
                return jsonify({"error": "Phòng không tồn tại!"}), 404
            conn.commit()

        new_id, tong_tien = result[0], float(result[1])
        clear_booking_cache(new_id)
        return jsonify(
            {
                "message": "Đặt phòng thành công!",
                "dat_phong_id": new_id,
                "tong_tien": tong_tien,
            }
        ), 201
    except errors.ExclusionViolation as e:
        msg = str(e).splitlines()[0]
        if "bao tri" in msg.lower():
            return jsonify({"error": f"Phòng đang có lịch bảo trì trong khoảng ngày đã chọn! ({msg})"}), 409
        return jsonify({"error": "Trùng lịch! Phòng này đã được đặt trong khoảng thời gian trên."}), 409
    except errors.RaiseException as e:
        return jsonify({"error": str(e).splitlines()[0]}), 400
    except (errors.ForeignKeyViolation, errors.CheckViolation, errors.DataException):
        return jsonify({"error": "Dữ liệu không hợp lệ (kiểm tra lại nguoi_dung_id, phong_id hoặc ngày nhận/trả)."}), 400
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@booking_bp.post("/api/dat-phong/<int:dat_phong_id>/huy")
def khach_huy_dat_phong(dat_phong_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            set_db_actor(cur, user)
            cur.execute("CALL sp_khach_huy_dat_phong(%s, %s);", (dat_phong_id, user["id"]))
            conn.commit()

        clear_booking_cache(dat_phong_id)
        return jsonify({"message": f"Đã hủy đơn đặt phòng #{dat_phong_id}"}), 200
    except errors.RaiseException as e:
        msg = str(e).splitlines()[0]
        code = 403 if "khong co quyen" in msg.lower() else 400
        return jsonify({"error": msg}), code
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@booking_bp.patch("/api/dat-phong/<int:dat_phong_id>/trang-thai")
def cap_nhat_trang_thai(dat_phong_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["vai_tro"] not in VAI_TRO_NOI_BO:
        return jsonify({"error": "Chỉ nhân viên hoặc quản trị mới được đổi trạng thái đơn"}), 403

    data = request.get_json(silent=True) or {}
    trang_thai_moi = data.get("trang_thai")
    if trang_thai_moi not in ("da_xac_nhan", "da_huy"):
        return jsonify({"error": "Trạng thái chỉ nhận 'da_xac_nhan' hoặc 'da_huy'"}), 400

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            set_db_actor(cur, user)
            cur.execute(
                """
                UPDATE dat_phong
                SET trang_thai = %s
                WHERE id = %s
                RETURNING id;
                """,
                (trang_thai_moi, dat_phong_id),
            )
            updated = cur.fetchone()
            if not updated:
                conn.rollback()
                return jsonify({"error": "Không tìm thấy đơn đặt phòng!"}), 404
            conn.commit()

        clear_booking_cache(dat_phong_id)
        return jsonify({"message": f"Đã cập nhật đơn #{dat_phong_id} sang {trang_thai_moi}"}), 200
    except errors.ExclusionViolation as e:
        msg = str(e).splitlines()[0]
        if "bao tri" in msg.lower():
            return jsonify({"error": "Không thể khôi phục đơn vì khoảng ngày này phòng đang có lịch bảo trì!"}), 409
        return jsonify({"error": "Không thể khôi phục đơn vì khoảng ngày này đã có người khác đặt!"}), 409
    except errors.RaiseException as e:
        return jsonify({"error": str(e).splitlines()[0]}), 400
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500
