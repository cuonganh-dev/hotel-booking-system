@echo off
chcp 65001 > nul
title He thong Dat phong Khach san
cd /d "%~dp0"

:: Chạy ngầm Redis và Streamlit (không mở thêm cửa sổ mới)
if exist "Redis-x64-5.0.14.1\redis-server.exe" (
    start /b "" "Redis-x64-5.0.14.1\redis-server.exe" > nul 2>&1
)
call venv\Scripts\activate
start /b "" streamlit run dashboard.py > nul 2>&1

echo ============================================================
echo   HE THONG DANG CHAY (Redis + Streamlit dang chay ngam)
echo   Log Flask (CACHE HIT / CACHE MISS) hien thi ngay ben duoi:
echo ============================================================
echo.

python app.py

:: Tự động tắt Redis khi bạn bấm Ctrl + C dừng Flask
taskkill /f /im redis-server.exe > nul 2>&1 