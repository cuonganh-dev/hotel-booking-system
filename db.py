import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()  # đọc file .env ở thư mục dự án

# CẤU HÌNH KẾT NỐI DATABASE (đọc từ file .env, không ghi cứng mật khẩu)
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "hotel_demo"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
}

def get_db_connection():
    """
    Hàm tạo kết nối đến PostgreSQL.
    Trả về đối tượng connection nếu thành công, ngược lại trả về None.
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Lỗi kết nối CSDL: {e}")
        return None
    