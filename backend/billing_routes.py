# API chi tiết đơn đặt phòng: dịch vụ đi kèm, thanh toán và lịch sử trạng thái
from flask import Blueprint, jsonify, request
from psycopg2 import errors
from backend.auth_helpers import VAI_TRO_NOI_BO, can_access_booking, current_user
from backend.cache import clear_booking_cache
from backend.db import get_pg_conn

billing_bp = Blueprint("thanh_toan", __name__)


@billing_bp.get("/api/dat-phong/<int:dat_phong_id>/chi-tiet")
def chi_tiet_dat_phong(dat_phong_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            ok, status_code, err = can_access_booking(cur, dat_phong_id, user)
            if not ok:
                return jsonify({"error": err}), status_code

            cur.execute(
                """
                SELECT
                    ct.dich_vu_id,
                    dv.ten,
                    ct.so_luong,
                    ct.don_gia,
                    (ct.so_luong * ct.don_gia) AS thanh_tien
                FROM chi_tiet_dich_vu ct
                JOIN dich_vu dv ON dv.id = ct.dich_vu_id
                WHERE ct.dat_phong_id = %s
                ORDER BY dv.ten;
                """,
                (dat_phong_id,),
            )
            dich_vu = [
                {
                    "dich_vu_id": r[0],
                    "ten": r[1],
                    "so_luong": r[2],
                    "don_gia": float(r[3]),
                    "thanh_tien": float(r[4]),
                }
                for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra
                FROM thanh_toan
                WHERE dat_phong_id = %s
                ORDER BY id DESC;
                """,
                (dat_phong_id,),
            )
            thanh_toan = [
                {
                    "id": r[0],
                    "so_tien": float(r[1]),
                    "phuong_thuc": r[2],
                    "trang_thai": r[3],
                    "thoi_gian_tra": r[4].isoformat() if r[4] else None,
                }
                for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT id, trang_thai_cu, trang_thai_moi, nguoi_thay_doi, thoi_gian_doi
                FROM lich_su_trang_thai
                WHERE dat_phong_id = %s
                ORDER BY id DESC;
                """,
                (dat_phong_id,),
            )
            lich_su = [
                {
                    "id": r[0],
                    "trang_thai_cu": r[1],
                    "trang_thai_moi": r[2],
                    "nguoi_thay_doi": r[3],
                    "thoi_gian_doi": r[4].isoformat() if r[4] else None,
                }
                for r in cur.fetchall()
            ]

        return jsonify({"dich_vu": dich_vu, "thanh_toan": thanh_toan, "lich_su": lich_su}), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@billing_bp.post("/api/dat-phong/<int:dat_phong_id>/dich-vu")
def them_dich_vu_dat_phong(dat_phong_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401

    data = request.get_json(silent=True) or {}
    try:
        dich_vu_id = int(data["dich_vu_id"])
        so_luong = int(data.get("so_luong", 1))
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "dich_vu_id hoặc so_luong không hợp lệ"}), 400

    if so_luong <= 0:
        return jsonify({"error": "Số lượng phải lớn hơn 0"}), 400

    sql = """
        INSERT INTO chi_tiet_dich_vu (dat_phong_id, dich_vu_id, so_luong, don_gia)
        SELECT %s, dv.id, %s, dv.don_gia
        FROM dich_vu dv
        WHERE dv.id = %s
        ON CONFLICT (dat_phong_id, dich_vu_id)
        DO UPDATE SET so_luong = chi_tiet_dich_vu.so_luong + EXCLUDED.so_luong
        RETURNING dat_phong_id, dich_vu_id, so_luong, don_gia;
    """
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            ok, status_code, err = can_access_booking(cur, dat_phong_id, user)
            if not ok:
                return jsonify({"error": err}), status_code

            cur.execute(sql, (dat_phong_id, so_luong, dich_vu_id))
            row = cur.fetchone()
            if not row:
                conn.rollback()
                return jsonify({"error": "Không tìm thấy dịch vụ"}), 404
            conn.commit()

        clear_booking_cache(dat_phong_id)
        return jsonify(
            {
                "message": "Đã thêm dịch vụ vào đơn đặt phòng",
                "dat_phong_id": row[0],
                "dich_vu_id": row[1],
                "so_luong": row[2],
                "don_gia": float(row[3]),
            }
        ), 201
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@billing_bp.post("/api/dat-phong/<int:dat_phong_id>/thanh-toan")
def tao_thanh_toan(dat_phong_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401

    data = request.get_json(silent=True) or {}
    try:
        so_tien = float(data["so_tien"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "so_tien không hợp lệ"}), 400

    phuong_thuc = data.get("phuong_thuc", "chuyen_khoan")
    if user["vai_tro"] in VAI_TRO_NOI_BO:
        trang_thai = data.get("trang_thai", "da_thanh_toan")
    else:
        # Khách hàng chỉ được tạo yêu cầu chờ xử lý; nhân viên/quản trị mới xác nhận da_thanh_toan
        requested = data.get("trang_thai", "cho_xu_ly")
        if requested != "cho_xu_ly":
            return jsonify({"error": "Chỉ nhân viên hoặc quản trị mới được xác nhận trạng thái thanh toán khác 'cho_xu_ly'"}), 403
        trang_thai = "cho_xu_ly"

    if so_tien <= 0:
        return jsonify({"error": "Số tiền phải lớn hơn 0"}), 400
    if phuong_thuc not in ("tien_mat", "the", "chuyen_khoan"):
        return jsonify({"error": "Phương thức thanh toán không hợp lệ"}), 400
    if trang_thai not in ("cho_xu_ly", "da_thanh_toan", "hoan_tien", "that_bai"):
        return jsonify({"error": "Trạng thái thanh toán không hợp lệ"}), 400

    sql = """
        INSERT INTO thanh_toan (dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra)
        VALUES (%s, %s, %s, %s, CASE WHEN %s = 'da_thanh_toan' THEN NOW() ELSE NULL END)
        RETURNING id, trang_thai, thoi_gian_tra;
    """
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            ok, status_code, err = can_access_booking(cur, dat_phong_id, user)
            if not ok:
                return jsonify({"error": err}), status_code

            cur.execute(sql, (dat_phong_id, so_tien, phuong_thuc, trang_thai, trang_thai))
            row = cur.fetchone()
            conn.commit()

        clear_booking_cache(dat_phong_id)
        return jsonify(
            {
                "message": "Đã ghi nhận giao dịch thanh toán",
                "id": row[0],
                "trang_thai": row[1],
                "thoi_gian_tra": row[2].isoformat() if row[2] else None,
            }
        ), 201
    except errors.UniqueViolation:
        return jsonify({"error": "Đơn này đã có giao dịch 'da_thanh_toan' (không được thanh toán trùng)!"}), 409
    except (errors.ForeignKeyViolation, errors.CheckViolation, errors.DataException):
        return jsonify({"error": "Dữ liệu thanh toán không hợp lệ"}), 400
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500
