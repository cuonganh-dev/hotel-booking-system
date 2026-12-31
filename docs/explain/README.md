# Báo cáo tối ưu hiệu năng truy vấn (CLO4)

## 1. Mục tiêu
Đánh giá ảnh hưởng của B-Tree index `idx_bookings_user_status (user_id, status)` đến truy vấn tìm đơn đặt phòng theo người dùng và trạng thái.

## 2. Môi trường
| Nội dung | Giá trị |
|---|---|
| Database kiểm thử | `hotel_demo_perf` |
| Phiên bản PostgreSQL (`SELECT version();`) | |
| Hệ điều hành, CPU, RAM | |

Dữ liệu sinh thêm: 1.000 users, 100 hotels, 10.000 rooms, 100.000 bookings.

## 3. Cách tiến hành
1. Tạo database `hotel_demo_perf` và chạy `database.sql`.
2. Chạy `generate_data.sql` một lần.
3. Chạy `benchmark_before.sql` 3 lần, lấy lần có thời gian ở giữa, chụp `before.png`.
4. Chạy `benchmark_after.sql` 3 lần, lấy lần có thời gian ở giữa, chụp `after.png`.
5. Điền số liệu vào bảng dưới.

Truy vấn kiểm thử nằm trong hai file benchmark và giống hệt nhau.

## 4. Kết quả
| Chỉ tiêu | Trước index | Sau index |
|---|---:|---:|
| Planning Time (ms) | | |
| Execution Time (ms) | | |
| Loại scan | | |
| Shared hit/read blocks | | |
| Số dòng trả về | | |

Mức cải thiện (%) = (thời gian trước − thời gian sau) / thời gian trước × 100 = 

## 5. Nhận xét
- Seq Scan đọc toàn bộ bảng rồi lọc. Index Scan hoặc Bitmap Index Scan dùng chỉ mục để chỉ tìm các dòng phù hợp.
- Index giúp đọc nhanh hơn nhưng tốn thêm dung lượng và làm INSERT, UPDATE, DELETE tốn chi phí hơn.
- PostgreSQL vẫn có thể chọn Seq Scan nếu bảng nhỏ hoặc điều kiện lọc kém chọn lọc.

## 6. Kết luận
(Viết dựa trên số liệu đo được ở mục 4.)

## 7. Minh chứng
![Trước index](before.png)

![Sau index](after.png)
