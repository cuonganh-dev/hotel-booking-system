-- =====================================================================
-- DT07 - BENCHMARK SAU KHI TAO 4 B-TREE INDEX (CLO4)
-- Tao lai 4 B-Tree index giong db/database.sql va do lai EXPLAIN ANALYZE.
-- =====================================================================

CREATE INDEX IF NOT EXISTS idx_dat_phong_nguoi_dung_trang_thai ON dat_phong (nguoi_dung_id, trang_thai);
CREATE INDEX IF NOT EXISTS idx_phong_khach_san_loai            ON phong (khach_san_id, loai_phong);
CREATE INDEX IF NOT EXISTS idx_thanh_toan_dat_phong            ON thanh_toan (dat_phong_id);
CREATE INDEX IF NOT EXISTS idx_lich_su_dat_phong               ON lich_su_trang_thai (dat_phong_id, thoi_gian_doi DESC);

ANALYZE;

\echo '=== [AFTER Q1] Lich su don theo nguoi_dung_id va trang_thai ==='
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, phong_id, khoang_thoi_gian, tong_tien, trang_thai
FROM dat_phong
WHERE nguoi_dung_id = 42 AND trang_thai = 'da_xac_nhan';

\echo '=== [AFTER Q2] Loc phong theo khach_san_id va loai_phong ==='
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, so_phong, gia_moi_dem
FROM phong
WHERE khach_san_id = 1 AND loai_phong = 'cao_cap';

\echo '=== [AFTER Q3] Tra cuu thanh toan theo dat_phong_id ==='
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra
FROM thanh_toan
WHERE dat_phong_id = 25000;

\echo '=== [AFTER Q4] Tra cuu lich su trang thai theo dat_phong_id ==='
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, trang_thai_cu, trang_thai_moi, nguoi_thay_doi, thoi_gian_doi
FROM lich_su_trang_thai
WHERE dat_phong_id = 25000
ORDER BY thoi_gian_doi DESC;
