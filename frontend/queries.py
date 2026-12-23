# Đọc dữ liệu từ PostgreSQL thành bảng pandas để hiển thị
import pandas as pd
import streamlit as st
from db import get_db_connection


def read_df(sql, params=None):
    conn = get_db_connection()
    if conn is None:
        st.error("Không kết nối được CSDL. Hãy kiểm tra file .env và PostgreSQL.")
        st.stop()
    try:
        return pd.read_sql(sql, conn, params=params)
    finally:
        conn.close()
