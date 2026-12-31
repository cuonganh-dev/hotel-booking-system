# Báo cáo sao lưu và phục hồi CSDL (CLO5)

## 1. Mục tiêu
Sao lưu `hotel_demo_perf` bằng `pg_dump`, phục hồi sang `hotel_restore_test` bằng `pg_restore` và đối chiếu kết quả.

## 2. Chuẩn bị
Thư mục `bin` của PostgreSQL đã có trong PATH. Không ghi mật khẩu vào file này.

```powershell
pg_dump --version
pg_restore --version
```

## 3. Backup
```powershell
pg_dump -U postgres -h localhost -p 5432 -d hotel_demo_perf -F c -f hotel_demo_perf.backup
pg_restore -l hotel_demo_perf.backup
```
`-F c` là định dạng Custom, dùng được với `pg_restore`.

## 4. Restore sang database mới
```powershell
createdb -U postgres -h localhost -p 5432 hotel_restore_test
pg_restore -U postgres -h localhost -p 5432 -d hotel_restore_test --no-owner hotel_demo_perf.backup
```
Không dùng `--no-privileges`, vì tùy chọn này làm mất các quyền GRANT.

`pg_dump` không sao lưu role. Nếu restore sang máy khác, phải tạo các role trước, hoặc xuất chúng từ máy nguồn bằng `pg_dumpall -U postgres --roles-only -f roles.sql` rồi chạy file đó trên máy đích. Không commit `roles.sql` vì có thể chứa mật khẩu đã băm.

## 5. Kiểm tra sau restore
Chạy **từng câu** trên cả `hotel_demo_perf` và `hotel_restore_test`, rồi so sánh.

Số dòng:
```sql
SELECT 'users' AS bang, COUNT(*) FROM users
UNION ALL SELECT 'hotels', COUNT(*) FROM hotels
UNION ALL SELECT 'rooms', COUNT(*) FROM rooms
UNION ALL SELECT 'bookings', COUNT(*) FROM bookings;
```

View, function, procedure:
```sql
SELECT table_name FROM information_schema.views WHERE table_schema = 'public';

SELECT routine_name, routine_type FROM information_schema.routines
WHERE routine_schema = 'public'
  AND routine_name IN ('fn_calculate_booking_price', 'trg_auto_calculate_price', 'sp_cancel_booking');
```

Trigger và index:
```sql
SELECT tgname FROM pg_trigger WHERE tgrelid = 'bookings'::regclass AND NOT tgisinternal;

SELECT indexname FROM pg_indexes WHERE schemaname = 'public' ORDER BY indexname;
```

Phân quyền:
```sql
SELECT grantee, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE grantee LIKE 'hotel\_%'
ORDER BY grantee, table_name, privilege_type;
```

## 6. Kết quả
| Nội dung | Nguồn | Sau restore |
|---|---:|---:|
| users (dự kiến 1003) | | |
| hotels (dự kiến 102) | | |
| rooms (dự kiến 10006) | | |
| bookings (dự kiến 100006) | | |
| View, function, procedure | | |
| Trigger, index | | |
| Số dòng quyền GRANT | | |

- Ngày giờ sao lưu:
- Dung lượng file backup:
- `pg_restore` có báo lỗi không:

## 7. Kết luận
(Chỉ ghi thành công khi restore không lỗi và hai cột ở mục 6 khớp nhau.)
