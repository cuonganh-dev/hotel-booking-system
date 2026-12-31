# Báo Cáo Kỹ Thuật Tổng Hợp — Đồ Án Cơ Sở Dữ Liệu (DT07)

- **Đề tài:** Hệ Thống Quản Lý Đặt Phòng Khách Sạn (*Hotel Booking Management System*)
- **Trường:** Trường Đại học Công nghệ Giao thông Vận tải (UTT)
- **Lớp:** 75DCHT21
- **Giảng viên hướng dẫn:** `Trần Đức Thắng`
- **Ngày hoàn thiện kiểm chứng:** 31/12/2026

## 1. Phân công nhóm (6 thành viên)

| Thành viên | Vai trò / CLO | Sản phẩm chính |
|---|---|---|
| **Phạm Mạnh Cường** | Nhóm trưởng / Tích hợp / Ứng dụng | `db/database.sql`, `backend/`, `frontend/`, `tests/`, `README.md` |
| **Nguyễn Văn Minh** | Thiết kế CSDL (CLO1, CLO2) | `docs/ERD_mo_rong.png`, `docs/DAC_TA_YEU_CAU.md`, `docs/3NF.md` |
| **Đào Công Khánh** | Lập trình CSDL (CLO3) | `db/demo_queries.sql` |
| **Nguyễn Thế Khang** | Ứng dụng & kiểm thử (CLO6) | `docs/SETUP.md`, kết quả `tests/test_api.py` & `tests/concurrency_test.py` |
| **Nguyễn Thu Hiền** | Hiệu năng & sao lưu (CLO4, CLO5) | `docs/explain/*`, `docs/backup.md`, `db/backups/hotel_demo_11bang.backup` |
| **Trần Minh Trung** | Phân quyền & báo cáo (CLO5, CLO7) | `db/security_test.sql`, `docs/BAO_CAO.md` |

---

## 2. Thiết kế CSDL & Chuẩn hóa 3NF (CLO1 – CLO2)

Hệ thống gồm **11 bảng tiếng Việt không dấu** đạt chuẩn **3NF** (tài liệu chi tiết: [DAC_TA_YEU_CAU.md](DAC_TA_YEU_CAU.md), [3NF.md](3NF.md)):

- **4 bảng lõi:** `nguoi_dung`, `khach_san`, `phong`, `dat_phong`
- **7 bảng mở rộng:** `tien_nghi`, `phong_tien_nghi`, `dich_vu`, `chi_tiet_dich_vu`, `thanh_toan`, `bao_tri_phong`, `lich_su_trang_thai`

![Sơ đồ ERD 11 bảng tiếng Việt](ERD_mo_rong.png)

Các ràng buộc cốt lõi:
- **`khong_trung_lich_dat_phong`** (`EXCLUDE USING gist` trên `phong_id WITH =, khoang_thoi_gian WITH && WHERE trang_thai <> 'da_huy'`)
- **`khong_trung_lich_bao_tri`** (`EXCLUDE USING gist` trên `phong_id WITH =, khoang_bao_tri WITH &&`)
- **`uq_thanh_toan_mot_lan_da_tra`** (Partial UNIQUE index đảm bảo tối đa 1 giao dịch `da_thanh_toan` mỗi đơn)
- Chính sách **snapshot lịch sử** cho `dat_phong.tong_tien` và `chi_tiet_dich_vu.don_gia`.

---

## 3. Lập trình CSDL nâng cao (CLO3)

Toàn bộ logic nghiệp vụ bất biến nằm trong [db/database.sql](../db/database.sql) và được kiểm chứng tự động bằng [db/demo_queries.sql](../db/demo_queries.sql):

- **1 Function:** `fn_tinh_tien_dat_phong(p_phong_id, p_khoang)`
- **6 Triggers:** `before_dat_phong_tinh_tien`, `before_dat_phong_kiem_tra_ngay`, `before_dat_phong_chan_huy_muon`, `trg_bao_tri_vs_dat_phong`, `trg_dat_phong_vs_bao_tri`, `after_dat_phong_ghi_lich_su`
- **2 Stored Procedures:** `sp_huy_dat_phong`, `sp_khach_huy_dat_phong` (khóa dòng `FOR UPDATE`, kiểm tra chính chủ)
- **1 View:** `v_doanh_thu_khach_san` (đã hiển thị trực tiếp ở tab *Dashboard Thống kê* trên Web)

Kết quả chạy `psql -v ON_ERROR_STOP=1 -f db/demo_queries.sql`: **10 / 10 kiểm chứng `[PASS]`** (và chạy 6 truy vấn phức tạp CTE, Window Function `DENSE_RANK`, `string_agg`, `GROUP BY / HAVING`).

---

## 4. Tối ưu truy vấn & Redis Cache-Aside (CLO4)

Đo thật bằng `EXPLAIN (ANALYZE, BUFFERS)` trên **50.006 dòng `dat_phong`**, **50.004 dòng `thanh_toan`**, **50.006 dòng `lich_su_trang_thai`** (chi tiết: [explain/README.md](explain/README.md)):

| Truy vấn | Trước Index | Sau Index | Cải thiện |
|---|---:|---:|---:|
| Q1 (`dat_phong`: `nguoi_dung_id, trang_thai`) | 1.666 ms (`Seq Scan`, 511 hit) | **0.054 ms** (`Bitmap Index Scan`, 2 read) | **~30,9×** |
| Q2 (`phong`: 212 dòng) | 0.057 ms (`Seq Scan`) | **0.022 ms** (`Seq Scan`) | Bảng nhỏ 2 trang |
| Q3 (`thanh_toan`: `dat_phong_id`) | 2.414 ms (`Seq Scan`, 439 hit) | **0.038 ms** (`Index Scan`, 3 buffers) | **~63,5×** |
| Q4 (`lich_su_trang_thai`: `dat_phong_id, thoi_gian_doi DESC`) | 1.282 ms (`Seq Scan` + `Sort`, 412 hit) | **0.032 ms** (`Index Scan`, bỏ `Sort`, 3 buffers) | **~40,1×** |

- **Redis Cache-Aside** (`GET /api/phong/trong`, TTL 60s): giảm từ **`119.28 ms` (CACHE MISS)** xuống **`0.50 ms` (CACHE HIT)** (**~238× nhanh hơn**).

---

## 5. Phân quyền RBAC, Đồng thời & Sao lưu (CLO5)

- **Kiểm thử RBAC ([db/security_test.sql](../db/security_test.sql)):** **9 / 9 kiểm chứng `[PASS]`** trên 3 role:
  - `role_khach_hang`: được `SELECT` danh mục & `INSERT dat_phong`; bị chặn `SELECT nguoi_dung`, `SELECT v_doanh_thu_khach_san`, `INSERT bao_tri_phong`, `DELETE dat_phong`.
  - `role_nhan_vien`: được đọc `nguoi_dung` (ẩn `mat_khau_bam`), đọc view doanh thu, tạo bảo trì; bị chặn `SELECT nguoi_dung.mat_khau_bam` và `DELETE dat_phong`.
  - `role_quan_tri`: toàn quyền.
- **Kiểm thử đồng thời (`tests/concurrency_test.py`):** 10 luồng song song đặt cùng phòng `#2` → **`1` HTTP `201` (`2,400,000 đ`) | `9` HTTP `409` | `0` lỗi `5xx`**.
- **Sao lưu & phục hồi ([backup.md](backup.md)):** File `db/backups/hotel_demo_11bang.backup` (`110,551 bytes`), `pg_restore` vào DB tạm thành công (`EXIT 0`) trong **`567.4 ms`**, khớp đủ **11 bảng + 1 view + đúng số dòng dữ liệu mẫu**.

---

## 6. Tích hợp ứng dụng & Kiểm thử API (CLO6)

- Kiến trúc tách sạch thành **`db/`**, **`backend/`** (Flask 5 Blueprints, 15 routes, Session Auth + `pbkdf2:sha256`, Redis Cache), **`frontend/`** (Streamlit theo 3 tác nhân, biểu đồ Altair xoay ngang trục X + bảng `v_doanh_thu_khach_san`), **`tests/`**, **`docs/`**.
- Toàn bộ kịch bản `tests/test_api.py` (đăng nhập, cache MISS/HIT, đặt hợp lệ, trùng lịch, nối tiếp `[)`, thêm dịch vụ, chặn khách tự xác nhận `da_thanh_toan`, chặn thanh toán trùng, chặn bảo trì ↔ đặt phòng 2 chiều) đều **`PASS` (`EXIT 0`)**.
- Chi tiết cài đặt: [SETUP.md](SETUP.md).

---

## 7. Quản lý mã nguồn & Giới hạn đã biết (CLO7)

- Repository GitHub đã được dọn gọn còn duy nhất nhánh `main` sạch với đầy đủ lịch sử commit của các thành viên.
- **Giới hạn đã biết:**
  - Ứng dụng web kết nối CSDL bằng 1 tài khoản trong `.env` nên phân quyền người dùng web được kiểm tra ở tầng Flask API (song song với 3 role PostgreSQL đã kiểm chứng qua `SET LOCAL ROLE`).
  - Nên đặt `FLASK_SECRET_KEY` cố định trong môi trường triển khai thật để không mất phiên khi khởi động lại server.
  - Khi đổi vai trò tài khoản trong CSDL, người dùng cần đăng nhập lại để cập nhật phiên.
