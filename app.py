# File chạy API Flask: python app.py
# Code của từng nhóm API nằm trong thư mục backend/
import os
from flask import Flask
from backend.auth_routes import auth_bp
from backend.room_routes import room_bp
from backend.booking_routes import booking_bp

app = Flask(__name__)
# Khóa lấy từ biến môi trường FLASK_SECRET_KEY; không có thì tạo ngẫu nhiên (khởi động lại server sẽ mất đăng nhập)
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or os.urandom(32)

# Gắn các nhóm API vào ứng dụng
app.register_blueprint(auth_bp)      # đăng nhập, đăng xuất
app.register_blueprint(room_bp)      # tìm phòng trống
app.register_blueprint(booking_bp)   # đặt phòng, hủy đơn, đổi trạng thái


if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True)
