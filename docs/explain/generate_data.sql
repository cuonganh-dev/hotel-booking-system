-- =====================================================================
-- DT07 - SINH DU LIEU LON 50.000+ DONG DE BENCHMARK EXPLAIN ANALYZE (CLO4)
-- Phu trach: Nguyen Thu Hien
-- CHI CHAY TREN DATABASE TAM (vd: hotel_demo_bench_tmp), KHONG chay tren
-- hotel_demo neu muon giu du lieu mau sach.
-- =====================================================================

BEGIN;

-- 1. Them 500 nguoi dung gia lap
INSERT INTO nguoi_dung (email, ho_ten, vai_tro, mat_khau_bam)
SELECT
    'bench_khach_' || g || '@test.local',
    'Khach Benchmark ' || g,
    'khach_hang',
    'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f'
FROM generate_series(1, 500) AS g;

-- 2. Them 200 phong gia lap (so_phong 'B1'..'B200' de khong trung phong mau)
INSERT INTO phong (khach_san_id, so_phong, loai_phong, gia_moi_dem)
SELECT
    ((g - 1) % 4) + 1,
    'B' || g,
    CASE (g % 3)
        WHEN 0 THEN 'cao_cap'
        WHEN 1 THEN 'don'
        ELSE 'doi'
    END,
    CASE (g % 3)
        WHEN 0 THEN 1600000
        WHEN 1 THEN 550000
        ELSE 900000
    END
FROM generate_series(1, 200) AS g;

-- 3. Sinh 50.000 don dat phong KHONG trung lich tren 200 phong benchmark
--    (200 phong x 250 slot x 3 ngay/slot = 750 ngay -> 2027-01-01..2029-01-20)
--    Trigger tu dong tinh tong_tien va ghi 50.000 dong vao lich_su_trang_thai.
WITH bench_rooms AS (
    SELECT id AS phong_id, ROW_NUMBER() OVER (ORDER BY id) - 1 AS r_idx
    FROM phong
    WHERE so_phong LIKE 'B%'
),
bench_users AS (
    SELECT id AS nguoi_dung_id, ROW_NUMBER() OVER (ORDER BY id) - 1 AS u_idx
    FROM nguoi_dung
    WHERE email LIKE 'bench_khach_%'
)
INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien, trang_thai, ngay_tao)
SELECT
    bu.nguoi_dung_id,
    br.phong_id,
    daterange(DATE '2027-01-01' + (s * 3), DATE '2027-01-01' + (s * 3 + 2), '[)'),
    1,
    CASE
        WHEN (br.r_idx * 250 + s) % 10 < 7 THEN 'da_xac_nhan'
        WHEN (br.r_idx * 250 + s) % 10 < 9 THEN 'cho_xac_nhan'
        ELSE 'da_huy'
    END,
    TIMESTAMP '2026-12-30 08:00:00' + ((br.r_idx * 250 + s) % 1000) * INTERVAL '1 minute'
FROM bench_rooms br
CROSS JOIN generate_series(0, 249) AS s
JOIN bench_users bu ON bu.u_idx = ((br.r_idx * 250 + s) % 500);

-- 4. Sinh 50.000 dong thanh_toan (moi don toi da 1 giao dich da_thanh_toan)
INSERT INTO thanh_toan (dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra)
SELECT
    dp.id,
    dp.tong_tien,
    CASE (dp.id % 3)
        WHEN 0 THEN 'chuyen_khoan'
        WHEN 1 THEN 'the'
        ELSE 'tien_mat'
    END,
    CASE (dp.id % 20)
        WHEN 0 THEN 'that_bai'
        WHEN 1 THEN 'hoan_tien'
        WHEN 2 THEN 'cho_xu_ly'
        WHEN 3 THEN 'cho_xu_ly'
        ELSE 'da_thanh_toan'
    END,
    CASE WHEN (dp.id % 20) >= 4 THEN NOW() ELSE NULL END
FROM dat_phong dp
WHERE dp.id > 6;

COMMIT;

VACUUM ANALYZE;
