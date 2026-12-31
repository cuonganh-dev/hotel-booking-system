# Sao Lưu & Phục Hồi Cơ Sở Dữ Liệu (CLO5)

**Phụ trách:** Nguyễn Thu Hiền (CLO4, CLO5)  
**File sao lưu chuẩn hiện hành:** `db/backups/hotel_demo_11bang.backup` (`110,551 bytes`, định dạng Custom `-F c`)

---

## 1. Lệnh sao lưu (`pg_dump`)

```powershell
& "C:\Program Files\PostgreSQL\19\bin\pg_dump.exe" -h localhost -U postgres -F c -f db/backups/hotel_demo_11bang.backup hotel_demo
```

- `-F c`: định dạng Custom (nén sẵn, cho phép phục hồi chọn lọc từng bảng và kiểm tra mục lục bằng `pg_restore --list`).

## 2. Lệnh kiểm tra mục lục & phục hồi (`pg_restore`)

Kiểm tra danh sách đối tượng trong file backup:

```powershell
& "C:\Program Files\PostgreSQL\19\bin\pg_restore.exe" --list db/backups/hotel_demo_11bang.backup
```

Phục hồi vào một database trống (ví dụ `hotel_demo_restore_tmp`):

```powershell
& "C:\Program Files\PostgreSQL\19\bin\createdb.exe" -h localhost -U postgres hotel_demo_restore_tmp
& "C:\Program Files\PostgreSQL\19\bin\pg_restore.exe" -h localhost -U postgres -d hotel_demo_restore_tmp --no-owner db/backups/hotel_demo_11bang.backup
```

---

## 3. Kết quả kiểm thử phục hồi thật (31/12/2026)

Đã kiểm thử phục hồi trực tiếp file `db/backups/hotel_demo_11bang.backup` vào database tạm `hotel_demo_restore_tmp` (sau đó xóa sạch DB tạm):

- **Trạng thái lệnh:** `PG_RESTORE_EXIT: 0`
- **Thời gian phục hồi:** **`567.4 ms`**
- **Số bảng phục hồi:** **11 / 11 bảng** (`bao_tri_phong`, `chi_tiet_dich_vu`, `dat_phong`, `dich_vu`, `khach_san`, `lich_su_trang_thai`, `nguoi_dung`, `phong`, `phong_tien_nghi`, `thanh_toan`, `tien_nghi`)
- **View phục hồi:** **1 / 1 view** (`v_doanh_thu_khach_san`)
- **Đối chiếu số dòng sau khi phục hồi (khớp 100% dữ liệu mẫu sạch trong `db/database.sql`):**

| Bảng | Số dòng sau `pg_restore` |
|---|---:|
| `nguoi_dung` | 3 |
| `khach_san` | 4 |
| `phong` | 12 |
| `tien_nghi` | 6 |
| `phong_tien_nghi` | 47 |
| `dich_vu` | 5 |
| `dat_phong` | 6 |
| `chi_tiet_dich_vu` | 4 |
| `thanh_toan` | 4 |
| `bao_tri_phong` | 2 |
| `lich_su_trang_thai` | 6 |

> **Lưu ý:** Không commit file backup chứa dữ liệu nhạy cảm của môi trường thật; file `hotel_demo_11bang.backup` chỉ chứa dữ liệu mẫu với mật khẩu đã băm `pbkdf2:sha256`.
