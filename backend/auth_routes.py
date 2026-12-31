# API đăng nhập, đăng xuất và xem thông tin phiên hiện tại
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash
from backend.auth_helpers import current_user
from backend.db import get_pg_conn

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/api/dang-nhap")
def dang_nhap():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    mat_khau = data.get("mat_khau")
    if not email or not mat_khau:
        return jsonify({"error": "Vui lòng nhập đủ email và mật khẩu"}), 400

    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, email, ho_ten, vai_tro, mat_khau_bam
                FROM nguoi_dung
                WHERE email = %s;
                """,
                (email,),
            )
            user = cur.fetchone()

        if not user or not check_password_hash(user[4], mat_khau):
            return jsonify({"error": "Sai email hoặc mật khẩu!"}), 401

        session.clear()  # chống session fixation
        session["user_id"] = user[0]
        session["email"] = user[1]
        session["ho_ten"] = user[2]
        session["role"] = user[3]

        return jsonify(
            {
                "message": "Đăng nhập thành công",
                "user": {
                    "id": user[0],
                    "email": user[1],
                    "ho_ten": user[2],
                    "vai_tro": user[3],
                },
            }
        ), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500


@auth_bp.post("/api/dang-xuat")
def dang_xuat():
    session.clear()
    return jsonify({"message": "Đã đăng xuất"}), 200


@auth_bp.get("/api/toi")
def thong_tin_toi():
    user = current_user()
    if not user:
        return jsonify({"error": "Chưa đăng nhập"}), 401
    return jsonify({"user": user}), 200
