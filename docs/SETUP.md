# Hướng Dẫn Cài Đặt & Kiểm Thử Hệ Thống (CLO6)

**Phụ trách:** Nguyễn Thế Khang (CLO6)  
**Hệ điều hành hướng dẫn:** Windows 10/11 với PowerShell

---

## 1. Yêu cầu môi trường

- **Python 3.10+** (dự án đang chạy ổn định trong `venv/`).
- **PostgreSQL 19** và **pgAdmin 4** (mặc định tại `C:\Program Files\PostgreSQL\19\bin\`).
- **Redis cho Windows** (đã kèm sẵn `Redis-x64-5.0.14.1\redis-server.exe`; không bắt buộc — thiếu Redis hệ thống vẫn chạy trực tiếp qua PostgreSQL).

---

## 2. Cài đặt lần đầu

### Bước 1: Tạo môi trường ảo & cài thư viện Python

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Bước 2: Tạo file `.env`

Chép `.env.example` thành `.env` ở thư mục gốc và điền đúng mật khẩu PostgreSQL trên máy bạn (**không commit `.env`**):

```env
DB_HOST=localhost
DB_NAME=hotel_demo
DB_USER=postgres
DB_PASSWORD=mat_khau_postgres_cua_ban
```

### Bước 3: Tạo database `hotel_demo` và nạp `db/database.sql`

```powershell
& "C:\Program Files\PostgreSQL\19\bin\createdb.exe" -U postgres hotel_demo
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d hotel_demo -v ON_ERROR_STOP=1 -f db/database.sql
```

*(Hoặc tạo database trống `hotel_demo` trong pgAdmin 4, mở `db/database.sql` trong Query Tool rồi nhấn **F5**.)*

---

## 3. Khởi động hệ thống

- **Cách nhanh (1 lệnh):** chạy `.\run.bat` tại thư mục gốc rồi mở **`http://localhost:8501`**.
- **Cách thủ công (3 cửa sổ PowerShell riêng để xem log):**
  1. Redis: `.\Redis-x64-5.0.14.1\redis-server.exe`
  2. Flask API (cổng `5000`): `.\venv\Scripts\python.exe app.py`
  3. Streamlit UI (cổng `8501`): `.\venv\Scripts\streamlit.exe run dashboard.py`

### Tài khoản mẫu (mật khẩu chung: `123`)

| Vai trò | Email |
|---|---|
| `quan_tri` | `admin@hotel.com` |
| `nhan_vien` | `staff@hotel.com` |
| `khach_hang` | `khach@gmail.com` |

---

## 4. Kết quả kiểm thử tự động thật (31/12/2026)

Đã chạy trên database tạm `hotel_demo_test_tmp` (sử dụng cùng logic [tests/test_api.py](../tests/test_api.py) và [tests/concurrency_test.py](../tests/concurrency_test.py)):

```powershell
.\venv\Scripts\python.exe tests/test_api.py
.\venv\Scripts\python.exe tests/concurrency_test.py
```

- **`tests/test_api.py` (`TEST_API_EXIT: 0` — TẤT CẢ PASS):**
  - `POST /api/dang-nhap` (`khach_hang` & `nhan_vien`): `HTTP 200`
  - `GET /api/khach-san`, `GET /api/dich-vu`: `HTTP 200`
  - `GET /api/phong/trong` lần 1 (`PostgreSQL CACHE MISS`): **`119.28 ms`**
  - `GET /api/phong/trong` lần 2 (`Redis Cache CACHE HIT`): **`0.50 ms`**
  - Đặt phòng hợp lệ (`2027-10-01 → 2027-10-05`): `HTTP 201` (`tong_tien = 2,000,000 đ`)
  - Đặt trùng ngày (`2027-10-03 → 2027-10-07`): `HTTP 409`
  - Đặt nối tiếp ngày trả phòng `[)` (`2027-10-05 → 2027-10-08`): `HTTP 201` (`tong_tien = 1,500,000 đ`)
  - Thêm dịch vụ (`chi_tiet_dich_vu`): `HTTP 201`
  - Khách tự gửi `da_thanh_toan`: bị chặn `HTTP 403`
  - Xem chi tiết đơn + dịch vụ + `lich_su_trang_thai` (`nguoi_thay_doi = khach@gmail.com`): `HTTP 200`
  - Nhân viên duyệt `da_xac_nhan`: `HTTP 200`
  - Thanh toán `da_thanh_toan` lần 1: `HTTP 201` (ghi `thoi_gian_tra = NOW()`)
  - Thanh toán `da_thanh_toan` lần 2: bị chặn `HTTP 409` (`uq_thanh_toan_mot_lan_da_tra`)
  - Tạo lịch bảo trì trùng đơn đặt phòng: bị chặn `HTTP 409` (`trg_bao_tri_vs_dat_phong`)
  - Tạo lịch bảo trì ngày trống (`2027-11-01 → 2027-11-05`): `HTTP 201`
  - Đặt phòng đè lên lịch bảo trì (`2027-11-02 → 2027-11-04`): bị chặn `HTTP 409` (`trg_dat_phong_vs_bao_tri`)
- **`tests/concurrency_test.py` (`CONCURRENCY_EXIT: 0`):**
  - 10 luồng song song đặt phòng `#2` (`2027-12-24 → 2027-12-27`): **`1` thành công (`HTTP 201`, `dat_phong_id = 18`, `2,400,000 đ`) | `9` bị chặn trùng lịch (`HTTP 409`) | `0` lỗi `5xx`**.

---

## 5. Xử lý lỗi thường gặp

| Hiện tượng | Nguyên nhân & Cách khắc phục |
|---|---|
| `FATAL: password authentication failed for user "postgres"` | Sai `DB_PASSWORD` trong `.env` → kiểm tra lại mật khẩu máy bạn. |
| `psql: error: ... No such file or directory` khi đường dẫn có tiếng Việt | Chạy `psql` từ chính thư mục dự án và truyền đường dẫn tương đối (`-f db/database.sql`). |
| Streamlit tự nhảy sang cổng `8502` và không thấy code mới | Có tiến trình Streamlit cũ chạy ngầm → chạy `taskkill /f /im streamlit.exe` rồi bật lại `.\run.bat`. |
| API chậm/timeout khi không bật Redis | `backend/cache.py` đã đặt `socket_connect_timeout=1`, hệ thống tự chuyển sang đọc trực tiếp PostgreSQL. |
| Lỗi `MISCONF` của Redis trên Windows | `backend/cache.py` đã gửi `CONFIG SET save ""` khi kết nối để tắt tự ghi đĩa. |
