**Sinh viên thực hiện:** Phạm Mạnh Cường - Lớp 75DCHT21

# Hệ Thống Quản Lý Đặt Phòng Khách Sạn (DT07)

Đồ án môn học **Cơ sở dữ liệu (DT07)**, xây dựng trên **PostgreSQL 19** (**11 bảng tiếng Việt không dấu**, `btree_gist`, Exclusion Constraint, Partial Unique Index, Trigger, Stored Procedure, View, RBAC), Backend **Flask REST API**, bộ nhớ đệm **Redis** và giao diện **Streamlit**.

## Công nghệ sử dụng

- **Cơ sở dữ liệu (`db/`):** PostgreSQL 19 (`btree_gist`, `DATERANGE`, Exclusion Constraint, Partial Unique Index, Function, Trigger, Stored Procedure, View, B-Tree Index, RBAC).
- **Backend (`backend/`):** Python Flask REST API (`psycopg2-binary`, 5 Blueprints, Flask Session Auth, mật khẩu băm `pbkdf2:sha256`, Redis Cache-Aside).
- **Frontend (`frontend/`):** Streamlit (`dashboard.py`, biểu đồ Altair).
- **Kiểm thử (`tests/`):** `test_api.py`, `concurrency_test.py`.

## Cấu trúc thư mục

```text
.
├── app.py                     # Điểm khởi động Flask API (gọi backend/app.py)
├── dashboard.py               # Điểm khởi động giao diện Streamlit (gọi frontend/dashboard.py)
├── run.bat                    # Chạy nhanh Redis + Streamlit + Flask trên Windows
├── requirements.txt
├── .env.example               # Mẫu cấu hình kết nối PostgreSQL (không commit .env)
├── db/
│   ├── database.sql           # Script đầy đủ: 11 bảng, ràng buộc, trigger, procedure, view, index, role, dữ liệu mẫu
│   ├── demo_queries.sql       # Kịch bản demo 6 truy vấn phức tạp + kiểm chứng function/trigger/procedure (CLO3)
│   ├── security_test.sql      # Kiểm thử phân quyền RBAC 3 role bằng SET LOCAL ROLE (CLO5)
│   └── backups/               # File sao lưu chuẩn (hotel_demo_11bang.backup)
├── backend/
│   ├── app.py                 # Khởi tạo Flask app & gắn 5 blueprints
│   ├── db.py                  # Kết nối PostgreSQL đọc từ .env
│   ├── cache.py               # Redis Cache-Aside & xóa cache (phong_trong:*, dat_phong:*)
│   ├── auth_helpers.py        # Quản lý session & kiểm tra phân quyền 3 vai trò
│   ├── auth_routes.py         # /api/dang-nhap, /api/dang-xuat, /api/toi
│   ├── room_routes.py         # /api/phong/trong (loại trừ dat_phong & bao_tri_phong)
│   ├── booking_routes.py      # /api/dat-phong, /huy, /trang-thai
│   ├── catalog_routes.py      # /api/khach-san, /tien-nghi, /dich-vu, /bao-tri
│   └── billing_routes.py      # /chi-tiet, /dich-vu, /thanh-toan
├── frontend/
│   ├── dashboard.py           # Khung giao diện chính & điều hướng theo vai trò
│   ├── api_client.py          # Dùng chung st.session_state.http giữ cookie đăng nhập
│   ├── queries.py             # Đọc dữ liệu PostgreSQL thành DataFrame pandas
│   ├── sidebar.py             # Đăng nhập / đăng xuất
│   ├── tab_rooms.py           # Danh sách phòng trống (kèm tiện nghi) & đặt phòng
│   ├── tab_my_bookings.py     # Đơn đặt của tôi (khach_hang)
│   ├── tab_manage.py          # Quản lý đặt phòng (nhan_vien, quan_tri)
│   ├── tab_extensions.py      # Dịch vụ, thanh toán, lịch sử trạng thái & bảo trì phòng
│   ├── tab_stats.py           # Dashboard thống kê Altair (quan_tri)
│   └── tab_race_test.py       # Mô phỏng 10 luồng đặt trùng phòng (quan_tri)
├── tests/
│   ├── test_api.py            # Kiểm thử API đầy đủ (đặt trùng, nối tiếp, thanh toán, bảo trì)
│   └── concurrency_test.py    # Kiểm thử 10 luồng đồng thời
└── docs/
    ├── ERD_mo_rong.png        # Sơ đồ ERD 11 bảng tiếng Việt (CLO1)
    ├── DAC_TA_YEU_CAU.md      # Đặc tả yêu cầu & Use Cases (CLO1)
    ├── 3NF.md                 # Chứng minh chuẩn hóa 3NF & chính sách snapshot (CLO2)
    ├── backup.md              # Hướng dẫn & kết quả test pg_restore thật (CLO5)
    ├── SETUP.md               # Hướng dẫn cài đặt Windows & kết quả test API (CLO6)
    ├── BAO_CAO.md             # Báo cáo kỹ thuật tổng hợp CLO1–CLO7
    └── explain/               # Script sinh 50.000 dòng, EXPLAIN before/after thật & README (CLO4)
```

## 11 bảng dữ liệu (tiếng Việt không dấu)

`nguoi_dung`, `khach_san`, `phong`, `dat_phong`, `tien_nghi`, `phong_tien_nghi`, `dich_vu`, `chi_tiet_dich_vu`, `thanh_toan`, `bao_tri_phong`, `lich_su_trang_thai`.

## Điểm nhấn kỹ thuật CSDL

- **Chống đặt trùng lịch:** `CONSTRAINT khong_trung_lich_dat_phong EXCLUDE USING gist (phong_id WITH =, khoang_thoi_gian WITH &&) WHERE (trang_thai <> 'da_huy')`.
- **Chống trùng lịch bảo trì & đặt phòng:** `CONSTRAINT khong_trung_lich_bao_tri` trên `bao_tri_phong` cùng trigger 2 chiều `trg_bao_tri_vs_dat_phong` và `trg_dat_phong_vs_bao_tri` (`ERRCODE '23P01'`).
- **Chống thanh toán trùng:** Partial unique index `uq_thanh_toan_mot_lan_da_tra` trên `thanh_toan (dat_phong_id) WHERE (trang_thai = 'da_thanh_toan')`.
- **Tự động ghi lịch sử & tính tiền:** Trigger `before_dat_phong_tinh_tien`, `before_dat_phong_kiem_tra_ngay`, `before_dat_phong_chan_huy_muon`, `after_dat_phong_ghi_lich_su`.
- **Stored Procedure & View:** `sp_huy_dat_phong`, `sp_khach_huy_dat_phong` (`FOR UPDATE`), `fn_tinh_tien_dat_phong`, `v_doanh_thu_khach_san`.
- **Phân quyền 3 role PostgreSQL:** `role_khach_hang`, `role_nhan_vien` (ẩn cột `mat_khau_bam`), `role_quan_tri`.

## Cài đặt & chạy hệ thống

### 1. Nạp CSDL (chỉ cần chạy 1 file duy nhất)

```powershell
psql -U postgres -d hotel_demo -f db/database.sql
```

*(Hoặc mở `db/database.sql` trong pgAdmin 4 Query Tool của database `hotel_demo` rồi nhấn **F5**.)*

### 2. Cấu hình `.env`

Chép `.env.example` thành `.env` và điền mật khẩu PostgreSQL của máy bạn:

```env
DB_HOST=localhost
DB_NAME=hotel_demo
DB_USER=postgres
DB_PASSWORD=mat_khau_postgres_cua_ban
```

### 3. Khởi động

```powershell
# Cửa sổ 1 (tùy chọn): Redis
.\Redis-x64-5.0.14.1\redis-server.exe

# Cửa sổ 2: Flask API (cổng 5000)
.\venv\Scripts\Activate.ps1
python app.py

# Cửa sổ 3: Streamlit UI (cổng 8501)
.\venv\Scripts\Activate.ps1
streamlit run dashboard.py
```

Hoặc chạy nhanh cả 3 dịch vụ bằng `run.bat`.

### 4. Chạy kiểm thử (khi `app.py` đang bật)

```powershell
python tests/test_api.py
python tests/concurrency_test.py
```

## Tài khoản mẫu (3 tác nhân, mật khẩu chung: `123`)

| Vai trò | Email | Quyền chính |
|---|---|---|
| `quan_tri` | `admin@hotel.com` | Quản lý đơn, dịch vụ, thanh toán, bảo trì, thống kê, test tranh chấp |
| `nhan_vien` | `staff@hotel.com` | Đặt hộ khách, duyệt/hủy đơn, xác nhận thanh toán, tạo lịch bảo trì |
| `khach_hang` | `khach@gmail.com` | Đặt phòng, tự hủy đơn mình, thêm dịch vụ, tạo yêu cầu thanh toán `cho_xu_ly` |
