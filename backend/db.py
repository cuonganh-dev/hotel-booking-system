# Kết nối PostgreSQL đọc cấu hình từ file .env ở thư mục gốc dự án
import os
from contextlib import contextmanager
from pathlib import Path
import psycopg2
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "hotel_demo"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
}


def get_db_connection():
    """Tạo kết nối PostgreSQL. Trả về connection nếu thành công, ngược lại None."""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Lỗi kết nối CSDL: {e}")
        return None


@contextmanager
def get_pg_conn():
    """Context manager dùng với câu lệnh `with get_pg_conn() as conn:`."""
    conn = get_db_connection()
    if conn is None:
        raise RuntimeError("Không thể kết nối tới PostgreSQL. Hãy kiểm tra file .env và dịch vụ PostgreSQL.")
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
