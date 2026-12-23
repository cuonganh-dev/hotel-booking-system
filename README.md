**Sinh viên thực hiện:** Phạm Mạnh Cường - Lớp 75DCHT21

# Hệ Thống Quản Lý Đặt Phòng Khách Sạn (Hotel Booking Management System)

Đồ án môn học **Cơ sở dữ liệu** (DT07), xây dựng trên **PostgreSQL 19**, Backend **Flask**, giao diện **Streamlit**, **Redis** làm cache.

## Công nghệ sử dụng

- **Cơ sở dữ liệu:** PostgreSQL 19 (`btree_gist`, Exclusion Constraint, View, Function, Trigger, Stored Procedure, B-Tree Index, RBAC).
- **Backend:** Python (Flask REST API, `psycopg2-binary`), đăng nhập bằng session.
- **Frontend:** Streamlit (`dashboard.py`).

## Cấu trúc thư mục

- `database.sql`: tạo bảng, ràng buộc, View, Function, Trigger, Procedure, Index, phân quyền và dữ liệu mẫu.
- `bo_sung_session_auth.sql`: trigger chặn ngày quá khứ, chặn hủy muộn và thủ tục khách hủy đơn.
- `backup_hotel.backup`: file sao lưu định dạng Custom (`pg_dump`).
- `db.py`: kết nối PostgreSQL.
- `app.py`: điểm khởi động REST API, code nằm trong `backend/`.
- `dashboard.py`: điểm khởi động giao diện theo vai trò `admin`, `staff`, `customer`, code nằm trong `frontend/`.
- `db/them_khach_san.sql`: thêm 2 khách sạn mẫu (không bắt buộc).
- `concurrency_test.py`, `test_api.py`: script kiểm thử, cần chạy `app.py` trước.
- `requirements.txt`: thư viện Python.

## Tính năng và chuẩn đầu ra (CLO1 - CLO7)

- **Chống đặt trùng phòng:** Exclusion Constraint kết hợp `btree_gist`, kể cả khi nhiều người đặt đồng thời.
- **Thành phần CSDL nâng cao:**
  - View `v_hotel_revenue`: báo cáo doanh thu theo khách sạn.
  - Function `fn_calculate_booking_price` và Trigger `before_booking_save`: tự tính tổng tiền.
  - Stored Procedure `sp_cancel_booking`, `sp_customer_cancel_booking`: hủy đơn an toàn.
  - Trigger `before_booking_check_dates`, `before_booking_cancel_check`: chặn ngày quá khứ và hủy muộn.
  - B-Tree Index `idx_bookings_user_status`, `idx_rooms_hotel_type`.
- **Phân quyền trong CSDL (RBAC):** `hotel_admin_role`, `hotel_staff_role`, `hotel_customer_role`.
- **Phân quyền trong ứng dụng:** API kiểm tra vai trò theo session đăng nhập.
- **Sao lưu và phục hồi:** `pg_dump`, `pg_restore`.

## 1. Cần cài trước

- Python 3
- PostgreSQL và pgAdmin 4
- Redis cho Windows (không bắt buộc, thiếu Redis app vẫn chạy nhưng không có cache)

## 2. Tạo database (chỉ làm một lần)

1. Trong pgAdmin, chuột phải **Databases** > **Create** > **Database**, đặt tên `hotel_demo`.
2. Chuột phải `hotel_demo` > **Query Tool**.
3. Mở `database.sql` rồi bấm **F5**.
4. Mở `bo_sung_session_auth.sql` rồi bấm **F5**.

Không chạy lại `database.sql` trên database đã có dữ liệu, sẽ báo lỗi trùng.

Cách khác: phục hồi từ file sao lưu vào database trống, rồi vẫn chạy `bo_sung_session_auth.sql` (bước 4):

```
pg_restore -U postgres -d hotel_demo backup_hotel.backup
```

## 3. Tạo file cấu hình `.env`

Chép `.env.example` thành `.env` trong thư mục dự án, rồi điền:

```
DB_HOST=localhost
DB_NAME=hotel_demo
DB_USER=postgres
DB_PASSWORD=mat_khau_postgres_cua_ban
```

Không commit file `.env` lên GitHub.

## 4. Cài thư viện (chỉ làm một lần)

Mở PowerShell tại thư mục dự án:

```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 5. Chạy hệ thống

Mở 3 terminal tại thư mục dự án, giữ cả 3 cửa sổ mở. Terminal 2 và 3 cần có chữ `(venv)`.

Terminal 1, Redis:

```
.\Redis-x64-5.0.14.1\redis-server.exe
```

Thấy `Ready to accept connections` là được.

Terminal 2, API:

```
$env:FLASK_SECRET_KEY="doi-thanh-chuoi-bi-mat-cua-ban"
python app.py
```

Thấy `Running on http://127.0.0.1:5000` là được.

Terminal 3, giao diện:

```
streamlit run dashboard.py
```

Trình duyệt mở `http://localhost:8501`.

## 6. Phân quyền

| Vai trò | Tài khoản mẫu | Được làm |
|---|---|---|
| Khách chưa đăng nhập | | Xem phòng trống |
| `customer` | `khach@gmail.com` | Đặt phòng, xem và hủy đơn của mình |
| `staff` | `staff@hotel.com` | Đặt hộ khách, xác nhận hoặc hủy đơn |
| `admin` | xem bảng `users` | Quản lý đơn, thống kê, test tranh chấp |

Đơn đã đến hoặc qua ngày nhận phòng thì không hủy được.

## 7. Dừng hệ thống

Bấm `Ctrl+C` ở từng terminal.

## Giới hạn đã biết

- Ứng dụng kết nối CSDL bằng một tài khoản trong `.env`, nên quyền của người dùng web do API kiểm tra, không phải do các role CSDL.
- `test_api.py` và `concurrency_test.py` tạo đơn thật trong CSDL. Muốn chạy lại thì hủy các đơn đó hoặc đổi ngày trong script.
- Đổi vai trò của một tài khoản chỉ có hiệu lực sau khi người đó đăng nhập lại.
- Không đặt `FLASK_SECRET_KEY` thì mỗi lần khởi động lại API sẽ phải đăng nhập lại.
