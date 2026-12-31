# Benchmark Hiệu Năng `EXPLAIN (ANALYZE, BUFFERS)` — 50.000+ Dòng (CLO4)

**Phụ trách:** Nguyễn Thu Hiền (CLO4, CLO5)  
**Môi trường đo thật:** PostgreSQL 19 trên Windows, thực hiện ngày **31/12/2026** trên database tạm `hotel_demo_bench_tmp` (sau khi đo đã xóa sạch DB tạm, giữ nguyên `hotel_demo`).

## 1. Quy mô dữ liệu sau khi chạy `generate_data.sql`

Thời gian sinh dữ liệu (kể cả kích hoạt đầy đủ trigger tính tiền, trigger kiểm tra ngày, trigger chống trùng bảo trì, trigger ghi lịch sử và Exclusion Constraint GiST): **`12.96 giây`**.

| Bảng | Số dòng sau khi sinh |
|---|---:|
| `nguoi_dung` | 503 |
| `khach_san` | 4 |
| `phong` | 212 |
| `dat_phong` | **50.006** |
| `thanh_toan` | **50.004** |
| `lich_su_trang_thai` | **50.006** |
| `tien_nghi` / `phong_tien_nghi` | 6 / 47 |
| `dich_vu` / `chi_tiet_dich_vu` | 5 / 4 |
| `bao_tri_phong` | 2 |

## 2. Kết quả đo Trước / Sau khi tạo 4 B-Tree Index

Số liệu trích nguyên bản từ [before.txt](before.txt) và [after.txt](after.txt):

| Truy vấn | Kế hoạch trước | Thời gian trước | Buffers trước | Kế hoạch sau | Thời gian sau | Buffers sau | Cải thiện |
|---|---|---:|---:|---|---:|---:|---:|
| **Q1** · `dat_phong` (`nguoi_dung_id = 42 AND trang_thai = 'da_xac_nhan'`) | `Seq Scan` | 1.666 ms | 511 hit | `Bitmap Index Scan` (`idx_dat_phong_nguoi_dung_trang_thai`) | **0.054 ms** | 2 read | **~30,9× nhanh hơn** |
| **Q2** · `phong` (`khach_san_id = 1 AND loai_phong = 'cao_cap'`) | `Seq Scan` | 0.057 ms | 2 hit | `Seq Scan` *(xem nhận xét)* | **0.022 ms** | 2 hit | Bảng rất nhỏ (2 trang) |
| **Q3** · `thanh_toan` (`dat_phong_id = 25000`) | `Seq Scan` | 2.414 ms | 439 hit | `Index Scan` (`idx_thanh_toan_dat_phong`) | **0.038 ms** | 1 hit + 2 read | **~63,5× nhanh hơn** |
| **Q4** · `lich_su_trang_thai` (`dat_phong_id = 25000 ORDER BY thoi_gian_doi DESC`) | `Seq Scan` + `Sort` (quicksort 25kB) | 1.282 ms | 412 hit | `Index Scan` (`idx_lich_su_dat_phong`, bỏ hẳn `Sort`) | **0.032 ms** | 1 hit + 2 read | **~40,1× nhanh hơn** |

## 3. Nhận xét kỹ thuật

- Trên các bảng lớn (**50.000+ dòng**: `dat_phong`, `thanh_toan`, `lich_su_trang_thai`), 3 B-Tree Index giảm thời gian thực thi **30× – 63×** và giảm số trang bộ nhớ (shared buffers) từ **412–511 trang xuống chỉ còn 2–3 trang**.
- Riêng **Q4** (`idx_lich_su_dat_phong` trên `(dat_phong_id, thoi_gian_doi DESC)`) có thứ tự khớp đúng `ORDER BY thoi_gian_doi DESC`, giúp PostgreSQL **loại bỏ hoàn toàn bước `Sort`**.
- Riêng **Q2** (`phong` chỉ có 212 dòng = 2 trang dữ liệu 8KB), trình tối ưu chi phí (Query Planner) chủ động giữ **`Seq Scan`** vì đọc thẳng 2 trang liên tiếp nhanh hơn tra cây B-Tree rồi quay lại heap — đây là hành vi đúng và tối ưu của PostgreSQL.
- Ngoài ra, kiểm thử **Redis Cache-Aside** trên API `GET /api/phong/trong` cho kết quả thực tế: **`119.28 ms` (CACHE MISS từ PostgreSQL)** xuống còn **`0.50 ms` (CACHE HIT từ Redis)** (**~238× nhanh hơn**).

## 4. Cách chạy lại benchmark (trên database tạm)

```powershell
createdb -U postgres hotel_demo_bench_tmp
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d hotel_demo_bench_tmp -v ON_ERROR_STOP=1 -f db/database.sql
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d hotel_demo_bench_tmp -v ON_ERROR_STOP=1 -f docs/explain/generate_data.sql
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d hotel_demo_bench_tmp -v ON_ERROR_STOP=1 -f docs/explain/benchmark_before.sql > docs/explain/before.txt
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d hotel_demo_bench_tmp -v ON_ERROR_STOP=1 -f docs/explain/benchmark_after.sql > docs/explain/after.txt
dropdb -U postgres hotel_demo_bench_tmp
```
