# Đọc dữ liệu trực tiếp từ PostgreSQL thành DataFrame pandas để hiển thị bảng/biểu đồ
import pandas as pd
import streamlit as st
from backend.db import get_db_connection


def read_df(sql, params=None):
    conn = get_db_connection()
    if conn is None:
        st.error("Không kết nối được CSDL. Hãy kiểm tra file .env và dịch vụ PostgreSQL.")
        st.stop()
    try:
        return pd.read_sql(sql, conn, params=params)
    finally:
        conn.close()
