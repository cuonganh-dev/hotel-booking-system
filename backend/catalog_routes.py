# API danh mục khách sạn, tiện nghi, dịch vụ đi kèm và lịch bảo trì phòng
from datetime import date
from flask import Blueprint, jsonify, request
from psycopg2 import errors
from backend.auth_helpers import VAI_TRO_NOI_BO, current_user
from backend.cache import clear_rooms_cache
from backend.db import get_pg_conn

catalog_bp = Blueprint("danh_muc", __name__)


@catalog_bp.get("/api/khach-san")
def danh_sach_khach_san():
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, ten, dia_chi FROM khach_san ORDER BY id;")
            rows = [{"id": r[0], "ten": r[1], "dia_chi": r[2]} for r in cur.fetchall()]
        return jsonify(rows), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@catalog_bp.get("/api/phong/<int:phong_id>/tien-nghi")
def tien_nghi_phong(phong_id):
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT tn.id, tn.ten
                FROM phong_tien_nghi ptn
                JOIN tien_nghi tn ON tn.id = ptn.tien_nghi_id
                WHERE ptn.phong_id = %s
                ORDER BY tn.ten;
                """,
                (phong_id,),
            )
            rows = [{"id": r[0], "ten": r[1]} for r in cur.fetchall()]
        return jsonify(rows), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@catalog_bp.get("/api/dich-vu")
def danh_sach_dich_vu():
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, ten, don_gia FROM dich_vu ORDER BY id;")
            rows = [{"id": r[0], "ten": r[1], "don_gia": float(r[2])} for r in cur.fetchall()]
        return jsonify(rows), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@catalog_bp.get("/api/bao-tri")
def danh_sach_bao_tri():
    phong_id = request.args.get("phong_id", type=int)
    sql = """
        SELECT
            bt.id,
            bt.phong_id,
            p.so_phong,
            ks.ten AS ten_khach_san,
            lower(bt.khoang_bao_tri)::text AS ngay_bat_dau,
            upper(bt.khoang_bao_tri)::text AS ngay_ket_thuc,
            bt.ly_do
        FROM bao_tri_phong bt
        JOIN phong p ON p.id = bt.phong_id
        JOIN khach_san ks ON ks.id = p.khach_san_id
        WHERE (%s IS NULL OR bt.phong_id = %s)
        ORDER BY bt.id DESC;
    """
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute(sql, (phong_id, phong_id))
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        return jsonify(rows), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@catalog_bp.post("/api/bao-tri")
def tao_lich_bao_tri():
    user = current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["vai_tro"] not in VAI_TRO_NOI_BO:
        return jsonify({"error": "Chỉ nhân viên hoặc quản trị mới được tạo lịch bảo trì"}), 403

    data = request.get_json(silent=True) or {}
    try:
        phong_id = int(data["phong_id"])
        ngay_bat_dau_str = str(data["ngay_bat_dau"])
        ngay_ket_thuc_str = str(data["ngay_ket_thuc"])
        ngay_bat_dau = date.fromisoformat(ngay_bat_dau_str)
        ngay_ket_thuc = date.fromisoformat(ngay_ket_thuc_str)
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Thiếu hoặc sai định dạng phong_id, ngay_bat_dau, ngay_ket_thuc (YYYY-MM-DD)"}), 400

    if ngay_bat_dau >= ngay_ket_thuc:
        return jsonify({"error": "Ngày kết thúc bảo trì phải sau ngày bắt đầu ít nhất 1 ngày!"}), 400

    ly_do = (data.get("ly_do") or "Bảo trì định kỳ").strip()

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO bao_tri_phong (phong_id, khoang_bao_tri, ly_do)
                VALUES (%s, daterange(%s::date, %s::date, '[)'), %s)
                RETURNING id;
                """,
                (phong_id, ngay_bat_dau_str, ngay_ket_thuc_str, ly_do),
            )
            new_id = cur.fetchone()[0]
            conn.commit()

        clear_rooms_cache()
        return jsonify({"id": new_id, "message": "Đã tạo lịch bảo trì thành công"}), 201
    except errors.ExclusionViolation as e:
        msg = str(e).splitlines()[0]
        return jsonify({"error": f"Xung đột lịch bảo trì hoặc đơn đặt phòng đang hoạt động: {msg}"}), 409
    except (errors.ForeignKeyViolation, errors.CheckViolation, errors.DataException):
        return jsonify({"error": "Dữ liệu bảo trì không hợp lệ (kiểm tra lại phong_id hoặc khoảng ngày)"}), 400
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500
