# Đặc Tả Yêu Cầu Hệ Thống (CLO1)

**Đề tài:** DT07 — Hệ Thống Quản Lý Đặt Phòng Khách Sạn  
**Môn học:** Đồ án Cơ sở dữ liệu — Trường Đại học Công nghệ Giao thông Vận tải (UTT)  
**Người phụ trách chính:** Nguyễn Văn Minh (CLO1, CLO2) phối hợp nhóm trưởng Phạm Mạnh Cường

---

## 1. Bối cảnh và Bài toán thực tế

Trong nghiệp vụ đặt phòng khách sạn trực tuyến, các lỗi nghiêm trọng thường xảy ra khi xử lý đồng thời (concurrency) chỉ được kiểm tra ở tầng ứng dụng:

- **Đặt trùng phòng (Overbooking / Race Condition):** Hai khách hàng cùng bấm đặt một phòng trong cùng khoảng ngày ở cùng một thời điểm.
- **Xung đột lịch bảo trì và lịch đặt phòng:** Nhân viên tạo lịch bảo trì đè lên đơn đang hoạt động, hoặc khách đặt vào phòng đang sửa chữa.
- **Thanh toán trùng:** Một đơn đặt phòng vô tình phát sinh hai giao dịch ở trạng thái `da_thanh_toan`.
- **Sai lệch giá tiền và thiếu vết kiểm soát:** Client gửi giá tùy ý, không lưu lịch sử thay đổi trạng thái đơn, hoặc khách hủy hộ đơn của người khác.

**Mục tiêu cốt lõi:** Đưa toàn bộ luật bất biến xuống tầng **PostgreSQL 19** (`EXCLUDE USING gist`, Trigger 2 chiều, Partial Unique Index, Stored Procedure `FOR UPDATE`, RBAC 3 role), kết hợp **Flask REST API**, **Redis Cache-Aside** và giao diện **Streamlit**.

---

## 2. Phạm vi & 3 Tác nhân chính

| Tác nhân | Mã vai trò (App) | PostgreSQL Role | Mô tả |
|---|---|---|---|
| **Khách hàng** | `khach_hang` | `role_khach_hang` | Người dùng đặt phòng trực tuyến, quản lý đơn cá nhân, thêm dịch vụ, tạo yêu cầu thanh toán chờ xử lý. |
| **Nhân viên** | `nhan_vien` | `role_nhan_vien` | Lễ tân đặt phòng hộ khách, duyệt/hủy đơn, xác nhận thanh toán, quản lý lịch bảo trì phòng (bị ẩn cột `mat_khau_bam`). |
| **Quản trị** | `quan_tri` | `role_quan_tri` | Toàn quyền trên CSDL, theo dõi Dashboard doanh thu & View `v_doanh_thu_khach_san`, chạy kiểm thử đồng thời. |

*(Người chưa đăng nhập chỉ được xem danh sách phòng trống ở chế độ chỉ đọc và phải đăng nhập ở thanh bên để thao tác.)*

---

## 3. Yêu cầu chức năng (Use Cases)

| Mã UC | Chức năng | Tác nhân | Endpoint / Thành phần |
|---|---|---|---|
| UC01 | Đăng nhập, đăng xuất, xem phiên hiện tại | Cả 3 | `POST /api/dang-nhap`, `POST /api/dang-xuat`, `GET /api/toi` |
| UC02 | Tìm phòng trống (loại trừ `dat_phong` và `bao_tri_phong`, kèm tiện nghi) | Công khai / Cả 3 | `GET /api/phong/trong` (Redis Cache-Aside, TTL 60s) |
| UC03 | Xem danh mục khách sạn, tiện nghi phòng, dịch vụ đi kèm | Cả 3 | `GET /api/khach-san`, `GET /api/phong/<id>/tien-nghi`, `GET /api/dich-vu` |
| UC04 | Đặt phòng trực tuyến (tự tính tổng tiền, chặn trùng lịch & ngày quá khứ) | `khach_hang`, `nhan_vien` (đặt hộ) | `POST /api/dat-phong` |
| UC05 | Khách hàng tự hủy đơn của chính mình | `khach_hang` | `POST /api/dat-phong/<id>/huy` (`sp_khach_huy_dat_phong`) |
| UC06 | Duyệt (`da_xac_nhan`) hoặc hủy (`da_huy`) đơn đặt phòng | `nhan_vien`, `quan_tri` | `PATCH /api/dat-phong/<id>/trang-thai` |
| UC07 | Thêm dịch vụ đi kèm vào đơn (cộng dồn `UPSERT`, lưu snapshot `don_gia`) | Cả 3 (đúng chủ đơn / nội bộ) | `POST /api/dat-phong/<id>/dich-vu` |
| UC08 | Ghi nhận giao dịch thanh toán (khách chỉ tạo `cho_xu_ly`; nội bộ xác nhận `da_thanh_toan`) | Cả 3 (phân quyền trạng thái) | `POST /api/dat-phong/<id>/thanh-toan` |
| UC09 | Xem chi tiết đơn (dịch vụ, thanh toán, lịch sử trạng thái) | Cả 3 (đúng chủ đơn / nội bộ) | `GET /api/dat-phong/<id>/chi-tiet` |
| UC10 | Xem & tạo lịch bảo trì phòng (chặn trùng đơn & trùng lịch bảo trì) | Xem: Cả 3 · Tạo: `nhan_vien`, `quan_tri` | `GET /api/bao-tri`, `POST /api/bao-tri` |
| UC11 | Dashboard thống kê KPI, biểu đồ Altair & `v_doanh_thu_khach_san` | `quan_tri` | `frontend/tab_stats.py` |
| UC12 | Mô phỏng 10 luồng đặt phòng đồng thời | `quan_tri` | `frontend/tab_race_test.py` |

---

## 4. Yêu cầu phi chức năng

- **Tính toàn vẹn & đồng thời:** Chống đặt trùng phòng ở mức CSDL (`ERRCODE 23P01`), không phụ thuộc kiểm tra phía Python; đảm bảo khi 10 luồng gửi cùng lúc chỉ duy nhất 1 đơn được tạo (`HTTP 201`), 9 đơn bị từ chối (`HTTP 409`), 0 lỗi `5xx`.
- **Bảo mật:** Mật khẩu băm `pbkdf2:sha256` (không lưu plain text); gọi `session.clear()` chống session fixation; tách cấu hình kết nối sang `.env` (không commit lên Git); phân quyền RBAC ở cả tầng CSDL và tầng API.
- **Hiệu năng:** Sử dụng chỉ mục GiST (cho khoảng ngày `DATERANGE`), 4 chỉ mục B-Tree (cho tra cứu theo khóa ngoại/trạng thái) và Redis Cache-Aside (TTL 60s, tự động xóa cache khi dữ liệu đổi).
- **Khả năng bảo trì & sao lưu:** Chia tách rõ `db/`, `backend/`, `frontend/`, `tests/`, `docs/`; hỗ trợ sao lưu định dạng Custom (`pg_dump -F c`) và phục hồi (`pg_restore`).

---

## 5. Danh mục 11 thực thể dữ liệu

1. `nguoi_dung` — tài khoản người dùng (3 vai trò).
2. `khach_san` — thông tin khách sạn.
3. `phong` — thông tin phòng thuộc khách sạn.
4. `dat_phong` — đơn đặt phòng (`khoang_thoi_gian` kiểu `DATERANGE` nửa mở `[)`).
5. `tien_nghi` — danh mục tiện nghi phòng.
6. `phong_tien_nghi` — bảng nối N–N giữa `phong` và `tien_nghi`.
7. `dich_vu` — danh mục dịch vụ đi kèm.
8. `chi_tiet_dich_vu` — bảng nối N–N giữa `dat_phong` và `dich_vu` (có snapshot `don_gia`).
9. `thanh_toan` — giao dịch thanh toán của đơn đặt phòng.
10. `bao_tri_phong` — lịch bảo trì phòng (`khoang_bao_tri` kiểu `DATERANGE` nửa mở `[)`).
11. `lich_su_trang_thai` — nhật ký tự động ghi mỗi lần tạo/đổi trạng thái đơn đặt phòng.

Sơ đồ quan hệ thực thể đầy đủ xem tại [ERD_mo_rong.png](ERD_mo_rong.png).
