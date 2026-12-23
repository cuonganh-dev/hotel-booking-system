# API đăng nhập và đăng xuất
from flask import Blueprint, request, jsonify, session
from werkzeug.security import check_password_hash
from db import get_db_connection

# Blueprint = một nhóm đường dẫn API, được gắn vào ứng dụng trong app.py
auth_bp = Blueprint('auth', __name__)


# 1. Đăng nhập: lưu người dùng vào session
@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({"error": "Vui lòng nhập đủ email và mật khẩu"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, email, full_name, role, password_hash FROM users WHERE email = %s;", (email,))
        user = cur.fetchone()
        cur.close()
        if not user or not check_password_hash(user[4], password):
            return jsonify({"error": "Sai email hoặc mật khẩu!"}), 401

        session.clear()  # chống session fixation
        session['user_id'] = user[0]
        session['role'] = user[3]
        return jsonify({
            "message": "Đăng nhập thành công",
            "user": {"id": user[0], "email": user[1], "full_name": user[2], "role": user[3]}
        }), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {str(e)}"}), 500
    finally:
        if conn:
            conn.close()


# 2. Đăng xuất
@auth_bp.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "Đã đăng xuất"}), 200
