# Hướng dẫn Đóng góp & Làm việc nhóm (Contributing Guidelines)

Tài liệu quy định phân công, quy trình quản lý mã nguồn bằng Git/GitHub và cấu trúc thư mục cho đồ án **DT07 - Hệ thống Quản lý Đặt phòng Khách sạn** (môn Đồ án Cơ sở dữ liệu, University of Transport Technology).

## 1. Phân công vai trò (6 thành viên)

| Thành viên | Vai trò | Phụ trách chính | Thư mục / file riêng |
| --- | --- | --- | --- |
| Phạm Mạnh Cường | Nhóm trưởng / Tích hợp / Ứng dụng | Quản lý tiến độ, giữ `db/database.sql` và mã nguồn `backend/`, `frontend/`, `tests/`, tổng hợp báo cáo | `db/database.sql`, `app.py`, `dashboard.py`, `backend/`, `frontend/`, `tests/`, `README.md` |
| Nguyễn Văn Minh | Thiết kế CSDL (CLO1, CLO2) | Vẽ ERD 11 bảng, chứng minh chuẩn hóa 3NF | `docs/ERD_mo_rong.png`, `docs/3NF.md` |
| Đào Công Khánh | Lập trình CSDL (CLO3) | View, function, trigger, procedure, kịch bản demo SQL | `db/demo_queries.sql` |
| Nguyễn Thế Khang | Ứng dụng & kiểm thử (CLO6) | Chạy `tests/test_api.py` và `tests/concurrency_test.py`, viết hướng dẫn cài đặt | `docs/SETUP.md` |
| Nguyễn Thu Hiền | Hiệu năng & sao lưu (CLO4, CLO5) | Sinh dữ liệu lớn, index, `EXPLAIN ANALYZE` trước/sau, backup và restore | `docs/explain/`, `docs/backup.md`, `db/backups/` |
| Trần Minh Trung | Phân quyền & báo cáo (CLO5, CLO7) | Kiểm tra 3 role PostgreSQL (`role_khach_hang`, `role_nhan_vien`, `role_quan_tri`), làm slide báo cáo | `db/security_test.sql`, `docs/slide.pptx` |

## 2. Cấu trúc thư mục chuẩn (sau refactor 11 bảng tiếng Việt không dấu)

- `db/`: `database.sql` (đầy đủ 11 bảng + function + trigger + procedure + view + index + 3 role + dữ liệu mẫu), `demo_queries.sql`, `security_test.sql`, `backups/hotel_demo_11bang.backup`.
- `backend/`: `app.py`, `db.py`, `cache.py`, `auth_helpers.py`, `auth_routes.py`, `room_routes.py`, `booking_routes.py`, `catalog_routes.py`, `billing_routes.py`.
- `frontend/`: `dashboard.py`, `api_client.py`, `queries.py`, `sidebar.py`, `tab_rooms.py`, `tab_my_bookings.py`, `tab_manage.py`, `tab_extensions.py`, `tab_stats.py`, `tab_race_test.py`.
- `tests/`: `test_api.py`, `concurrency_test.py`.
- `docs/`: `ERD_mo_rong.png`, `DAC_TA_YEU_CAU.md`, `3NF.md`, `backup.md`, `SETUP.md`, `BAO_CAO.md`, `explain/` (`generate_data.sql`, `benchmark_before.sql`, `benchmark_after.sql`, `before.txt`, `after.txt`, `README.md`).
- Thư mục gốc giữ gọn: `app.py`, `dashboard.py`, `run.bat`, `requirements.txt`, `.env.example`, `README.md`, `CONTRIBUTING.md`.

## 3. Ánh xạ 11 bảng & 3 tác nhân

- **11 bảng:** `nguoi_dung`, `khach_san`, `phong`, `dat_phong`, `tien_nghi`, `phong_tien_nghi`, `dich_vu`, `chi_tiet_dich_vu`, `thanh_toan`, `bao_tri_phong`, `lich_su_trang_thai`.
- **3 vai trò ứng dụng:** `khach_hang`, `nhan_vien`, `quan_tri`.
- **3 vai trò PostgreSQL:** `role_khach_hang`, `role_nhan_vien`, `role_quan_tri`.

## 4. Quy ước Commit Message (Conventional Commits)

- `feat:` Thêm tính năng mới
- `fix:` Sửa lỗi chương trình hoặc CSDL
- `docs:` Cập nhật tài liệu, README, CONTRIBUTING
- `test:` Thêm hoặc cập nhật kịch bản kiểm thử
- `chore:` Cập nhật cấu hình, thư viện, `.gitignore`

## 5. Checklist trước khi push

- [ ] `python -m py_compile` pass toàn bộ file trong `app.py`, `dashboard.py`, `backend/`, `frontend/`, `tests/`.
- [ ] Mọi thay đổi CSDL đã cập nhật vào `db/database.sql`.
- [ ] Không commit `.env`, `venv/`, `__pycache__/`, `dump.rdb`, `Redis-x64-5.0.14.1/`.
- [ ] Đã kiểm thử lại bằng `python tests/test_api.py` và `python tests/concurrency_test.py`.
