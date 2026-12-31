# Phân Tích Chuẩn Hóa 3NF & Ràng Buộc Toàn Vẹn (CLO2)

**Đề tài:** DT07 — Hệ Thống Quản Lý Đặt Phòng Khách Sạn (11 bảng tiếng Việt không dấu)  
**Người phụ trách chính:** Nguyễn Văn Minh (CLO1, CLO2)

---

## 1. Kiểm chứng chuẩn hóa 1NF → 2NF → 3NF cho cả 11 bảng

Tất cả 11 bảng trong [db/database.sql](../db/database.sql) đều thỏa:
- **1NF (Dạng chuẩn 1):** Mọi thuộc tính đều nguyên tử (không lưu mảng/danh sách phẩy trong 1 ô; tiện nghi phòng và dịch vụ đặt kèm được tách thành bảng nối `phong_tien_nghi` và `chi_tiet_dich_vu`). Kiểu `DATERANGE` là kiểu giá trị miền chuẩn của PostgreSQL biểu diễn một khoảng thời gian đơn nhất `[ngay_nhan, ngay_tra)`.
- **2NF (Dạng chuẩn 2):** Không có phụ thuộc hàm từng phần vào một phần khóa chính (các bảng khóa chính đơn `id` đương nhiên đạt 2NF; 2 bảng khóa chính kép được phân tích kỹ bên dưới).
- **3NF (Dạng chuẩn 3):** Không có phụ thuộc hàm bắc cầu giữa các thuộc tính không khóa (mọi thuộc tính không khóa chỉ phụ thuộc trực tiếp vào khóa chính).

| Bảng | Khóa chính (PK) | Phụ thuộc hàm chính | Đạt chuẩn |
|---|---|---|---|
| `nguoi_dung` | `id` (CK: `email`) | `id → email, ho_ten, vai_tro, mat_khau_bam` · `email → id, ...` | **3NF** |
| `khach_san` | `id` | `id → ten, dia_chi` | **3NF** |
| `phong` | `id` (CK: `khach_san_id, so_phong`) | `id → khach_san_id, so_phong, loai_phong, gia_moi_dem` | **3NF** |
| `dat_phong` | `id` | `id → nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien, trang_thai, ngay_tao` | **3NF** *(giải thích snapshot bên dưới)* |
| `tien_nghi` | `id` (CK: `ten`) | `id → ten` · `ten → id` | **3NF** |
| `phong_tien_nghi` | `(phong_id, tien_nghi_id)` | Không có thuộc tính không khóa | **3NF / BCNF** |
| `dich_vu` | `id` (CK: `ten`) | `id → ten, don_gia` · `ten → id, don_gia` | **3NF** |
| `chi_tiet_dich_vu` | `(dat_phong_id, dich_vu_id)` | `(dat_phong_id, dich_vu_id) → so_luong, don_gia` | **3NF** *(giải thích snapshot bên dưới)* |
| `thanh_toan` | `id` | `id → dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra` | **3NF** |
| `bao_tri_phong` | `id` | `id → phong_id, khoang_bao_tri, ly_do` | **3NF** |
| `lich_su_trang_thai` | `id` | `id → dat_phong_id, trang_thai_cu, trang_thai_moi, nguoi_thay_doi, thoi_gian_doi` | **3NF** |

---

## 2. Chính sách thiết kế đối với 2 thuộc tính Snapshot lịch sử

Hai cột `dat_phong.tong_tien` và `chi_tiet_dich_vu.don_gia` **không phải dư thừa do lỗi thiết kế**, mà là **snapshot lịch sử tài chính có chủ đích (controlled denormalization)** nhằm bảo toàn tính chính xác của hóa đơn:

1. **`chi_tiet_dich_vu.don_gia`:**
   - Khi khách hàng thêm dịch vụ vào đơn, hệ thống sao chép `dich_vu.don_gia` **tại thời điểm đặt**.
   - Nếu sau này khách sạn tăng giá dịch vụ *Ăn sáng buffet* từ `150.000 đ` lên `200.000 đ`, hóa đơn cũ của khách đã đặt vẫn giữ nguyên `150.000 đ`.
   - Vì vậy phụ thuộc thực tế là `(dat_phong_id, dich_vu_id) → don_gia_tai_thoi_diem_dat`, **không** suy ra lại được từ `dich_vu.don_gia` hiện hành.
2. **`dat_phong.tong_tien`:**
   - Được tính tự động tại tầng CSDL bởi hàm `fn_tinh_tien_dat_phong(phong_id, khoang_thoi_gian)` và trigger `before_dat_phong_tinh_tien` mỗi khi `INSERT` hoặc `UPDATE OF phong_id, khoang_thoi_gian`.
   - **Chính sách khi đổi giá phòng (`phong.gia_moi_dem`):** các đơn đặt phòng đã tạo **giữ nguyên `tong_tien` đã chốt** tại thời điểm đặt (không bị trigger `phong` cập nhật ngược); chỉ những đơn mới hoặc đơn đổi phòng/đổi ngày mới tính lại theo giá mới.

---

## 3. Tổng hợp ràng buộc toàn vẹn (CLO2)

| Loại ràng buộc | Tên ràng buộc / Index | Bảng | Ý nghĩa |
|---|---|---|---|
| **PK / FK** | `ON DELETE CASCADE` | `phong`, `phong_tien_nghi`, `chi_tiet_dich_vu`, `thanh_toan`, `bao_tri_phong`, `lich_su_trang_thai` | Đảm bảo toàn vẹn tham chiếu giữa thực thể cha và con. |
| **FK (bảo vệ lịch sử)** | `REFERENCES nguoi_dung(id)`, `REFERENCES phong(id)`, `REFERENCES dich_vu(id)` | `dat_phong`, `chi_tiet_dich_vu` | Chặn xóa nhầm người dùng/phòng/dịch vụ đã phát sinh giao dịch. |
| **UNIQUE** | `uq_phong_moi_khach_san` | `phong` | Một khách sạn không có 2 phòng trùng số. |
| **UNIQUE** | `email`, `ten` | `nguoi_dung`, `tien_nghi`, `dich_vu` | Chống trùng email và tên danh mục. |
| **Partial UNIQUE Index** | `uq_thanh_toan_mot_lan_da_tra` | `thanh_toan` | Mỗi đơn đặt phòng có tối đa 1 giao dịch `da_thanh_toan`. |
| **CHECK** | `nguoi_dung_vai_tro_check` | `nguoi_dung` | Chỉ nhận `khach_hang`, `nhan_vien`, `quan_tri`. |
| **CHECK** | `loai_phong`, `gia_moi_dem > 0` | `phong` | Chỉ nhận `don`, `doi`, `cao_cap` và giá dương. |
| **CHECK** | `ck_khoang_thoi_gian_hop_le`, `ck_tong_tien_duong`, `trang_thai` | `dat_phong` | Khoảng ngày không rỗng (`upper > lower`), tổng tiền dương, 3 trạng thái hợp lệ. |
| **CHECK** | `so_luong > 0`, `don_gia >= 0` | `chi_tiet_dich_vu`, `dich_vu` | Số lượng dương, đơn giá không âm. |
| **CHECK** | `so_tien > 0`, `phuong_thuc`, `trang_thai` | `thanh_toan` | Số tiền dương, 3 phương thức & 4 trạng thái hợp lệ. |
| **EXCLUDE (GiST)** | `khong_trung_lich_dat_phong` | `dat_phong` | Chặn trùng khoảng ngày `[)` trên cùng `phong_id` (bỏ qua đơn `da_huy`). |
| **EXCLUDE (GiST)** | `khong_trung_lich_bao_tri` | `bao_tri_phong` | Chặn 2 lịch bảo trì chồng lấn trên cùng `phong_id`. |
| **Trigger 2 chiều** | `trg_bao_tri_vs_dat_phong`, `trg_dat_phong_vs_bao_tri` | `bao_tri_phong` ↔ `dat_phong` | Chặn tuyệt đối chồng lấn giữa lịch bảo trì và đơn đặt phòng (`ERRCODE 23P01`). |
