-- =====================================================================
-- DT07 - KICH BAN DEMO & KIEM CHUNG LAP TRINH CSDL (CLO3)
-- Phu trach: Dao Cong Khanh
-- Chay tren database da nap db/database.sql:
--   psql -U postgres -d hotel_demo -v ON_ERROR_STOP=1 -f db/demo_queries.sql
-- (Phan B dung BEGIN ... ROLLBACK nen KHONG lam ban du lieu mau.)
-- =====================================================================

-- =====================================================================
-- PHAN A: 6 TRUY VAN PHUC TAP & VIEW (CHI DOC)
-- =====================================================================

-- Q1. View bao cao doanh thu theo tung khach san
SELECT * FROM v_doanh_thu_khach_san;

-- Q2. CTE tong hop hoa don tung don: tien phong + tien dich vu + tien da thanh toan
WITH tong_dich_vu AS (
    SELECT
        dat_phong_id,
        SUM(so_luong * don_gia) AS tien_dich_vu
    FROM chi_tiet_dich_vu
    GROUP BY dat_phong_id
),
tong_thanh_toan AS (
    SELECT
        dat_phong_id,
        SUM(so_tien) FILTER (WHERE trang_thai = 'da_thanh_toan') AS da_tra
    FROM thanh_toan
    GROUP BY dat_phong_id
)
SELECT
    dp.id AS ma_don,
    nd.ho_ten AS khach_hang,
    ks.ten AS khach_san,
    p.so_phong,
    dp.khoang_thoi_gian::text AS khoang_ngay,
    dp.tong_tien AS tien_phong,
    COALESCE(dv.tien_dich_vu, 0) AS tien_dich_vu,
    dp.tong_tien + COALESCE(dv.tien_dich_vu, 0) AS tong_hoa_don,
    COALESCE(tt.da_tra, 0) AS da_thanh_toan,
    dp.trang_thai
FROM dat_phong dp
JOIN nguoi_dung nd ON nd.id = dp.nguoi_dung_id
JOIN phong p ON p.id = dp.phong_id
JOIN khach_san ks ON ks.id = p.khach_san_id
LEFT JOIN tong_dich_vu dv ON dv.dat_phong_id = dp.id
LEFT JOIN tong_thanh_toan tt ON tt.dat_phong_id = dp.id
ORDER BY dp.id;

-- Q3. Window Function (DENSE_RANK): xep hang doanh thu phong trong tung khach san
SELECT
    ks.ten AS khach_san,
    p.so_phong,
    p.loai_phong,
    COALESCE(SUM(dp.tong_tien) FILTER (WHERE dp.trang_thai = 'da_xac_nhan'), 0) AS doanh_thu_phong,
    DENSE_RANK() OVER (
        PARTITION BY ks.id
        ORDER BY COALESCE(SUM(dp.tong_tien) FILTER (WHERE dp.trang_thai = 'da_xac_nhan'), 0) DESC
    ) AS hang_trong_khach_san
FROM khach_san ks
JOIN phong p ON p.khach_san_id = ks.id
LEFT JOIN dat_phong dp ON dp.phong_id = p.id
GROUP BY ks.id, ks.ten, p.id, p.so_phong, p.loai_phong
ORDER BY ks.id, hang_trong_khach_san, p.so_phong;

-- Q4. Tim phong trong giai doan 2027-03-01..2027-03-05
--     (loai tru ca dat_phong lan bao_tri_phong, kem danh sach tien nghi)
SELECT
    p.id,
    ks.ten AS khach_san,
    p.so_phong,
    p.loai_phong,
    p.gia_moi_dem,
    COALESCE(string_agg(tn.ten, ', ' ORDER BY tn.ten), 'Khong co') AS tien_nghi
FROM phong p
JOIN khach_san ks ON ks.id = p.khach_san_id
LEFT JOIN phong_tien_nghi ptn ON ptn.phong_id = p.id
LEFT JOIN tien_nghi tn ON tn.id = ptn.tien_nghi_id
WHERE p.id NOT IN (
    SELECT dp.phong_id FROM dat_phong dp
    WHERE dp.trang_thai <> 'da_huy'
      AND dp.khoang_thoi_gian && daterange('2027-03-01', '2027-03-05', '[)')
)
  AND p.id NOT IN (
    SELECT bt.phong_id FROM bao_tri_phong bt
    WHERE bt.khoang_bao_tri && daterange('2027-03-01', '2027-03-05', '[)')
)
GROUP BY p.id, ks.ten, p.so_phong, p.loai_phong, p.gia_moi_dem
ORDER BY p.id;

-- Q5. GROUP BY + HAVING: dich vu co doanh thu > 200.000 VND
SELECT
    dv.id,
    dv.ten AS ten_dich_vu,
    COALESCE(SUM(ct.so_luong), 0) AS tong_luot_dung,
    COALESCE(SUM(ct.so_luong * ct.don_gia), 0) AS tong_doanh_thu
FROM dich_vu dv
LEFT JOIN chi_tiet_dich_vu ct ON ct.dich_vu_id = dv.id
GROUP BY dv.id, dv.ten
HAVING COALESCE(SUM(ct.so_luong * ct.don_gia), 0) > 200000
ORDER BY tong_doanh_thu DESC;

-- Q6. Truy vet nhat ky lich su trang thai don dat phong
SELECT
    ls.id,
    ls.dat_phong_id,
    COALESCE(ls.trang_thai_cu, '(moi tao)') AS tu_trang_thai,
    ls.trang_thai_moi AS sang_trang_thai,
    ls.nguoi_thay_doi,
    ls.thoi_gian_doi
FROM lich_su_trang_thai ls
ORDER BY ls.id DESC
LIMIT 20;

-- =====================================================================
-- PHAN B: KIEM CHUNG TU DONG FUNCTION, 6 TRIGGERS, 2 PROCEDURES & RANG BUOC
-- (Chay trong BEGIN ... ROLLBACK de khong anh huong du lieu mau)
-- =====================================================================
BEGIN;

DO $$
DECLARE
    v_id      INT;
    v_id2     INT;
    v_tien    DECIMAL(12, 2);
    v_log_cnt INT;
BEGIN
    PERFORM set_config('app.current_user', 'demo@hotel.com', true);

    -- 1. Function fn_tinh_tien_dat_phong
    v_tien := fn_tinh_tien_dat_phong(1, daterange('2027-09-01', '2027-09-04', '[)'));
    IF v_tien <> 1500000 THEN
        RAISE EXCEPTION '[FAIL] fn_tinh_tien_dat_phong tra %, mong doi 1500000', v_tien;
    END IF;
    RAISE NOTICE '[PASS] 1. fn_tinh_tien_dat_phong: 3 dem x 500k = %', v_tien;

    -- 2. Trigger before_dat_phong_tinh_tien & after_dat_phong_ghi_lich_su
    INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien, trang_thai)
    VALUES (3, 1, daterange('2027-09-01', '2027-09-04', '[)'), 1, 'cho_xac_nhan')
    RETURNING id, tong_tien INTO v_id, v_tien;
    IF v_tien <> 1500000 THEN
        RAISE EXCEPTION '[FAIL] Trigger tinh tien sai: %', v_tien;
    END IF;
    SELECT COUNT(*) INTO v_log_cnt FROM lich_su_trang_thai
    WHERE dat_phong_id = v_id AND trang_thai_moi = 'cho_xac_nhan' AND nguoi_thay_doi = 'demo@hotel.com';
    IF v_log_cnt <> 1 THEN
        RAISE EXCEPTION '[FAIL] Trigger ghi lich su INSERT khong hoat dong';
    END IF;
    RAISE NOTICE '[PASS] 2. before_dat_phong_tinh_tien + after_dat_phong_ghi_lich_su (don #%, tien=%)', v_id, v_tien;

    -- 3. Exclusion constraint khong_trung_lich_dat_phong (23P01)
    BEGIN
        INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
        VALUES (3, 1, daterange('2027-09-02', '2027-09-05', '[)'), 1);
        RAISE EXCEPTION '[FAIL] Khong chan dat trung lich!';
    EXCEPTION WHEN exclusion_violation THEN
        RAISE NOTICE '[PASS] 3. khong_trung_lich_dat_phong chan dat trung lich (SQLSTATE 23P01)';
    END;

    -- 4. Khoang nua mo [): dat noi tiep ngay tra phong phai thanh cong
    INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
    VALUES (3, 1, daterange('2027-09-04', '2027-09-06', '[)'), 1)
    RETURNING id INTO v_id2;
    RAISE NOTICE '[PASS] 4. Dat noi tiep ngay tra phong [) thanh cong (don #%)', v_id2;

    -- 5. Trigger before_dat_phong_kiem_tra_ngay (chan ngay qua khu)
    BEGIN
        INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
        VALUES (3, 1, daterange(CURRENT_DATE - 5, CURRENT_DATE - 2, '[)'), 1);
        RAISE EXCEPTION '[FAIL] Khong chan ngay qua khu!';
    EXCEPTION WHEN raise_exception THEN
        RAISE NOTICE '[PASS] 5. before_dat_phong_kiem_tra_ngay chan dat ngay qua khu';
    END;

    -- 6. Trigger trg_bao_tri_vs_dat_phong (chan tao bao tri de len don)
    BEGIN
        INSERT INTO bao_tri_phong (phong_id, khoang_bao_tri, ly_do)
        VALUES (1, daterange('2027-09-02', '2027-09-03', '[)'), 'Test trung don');
        RAISE EXCEPTION '[FAIL] Khong chan bao tri de len don!';
    EXCEPTION WHEN exclusion_violation THEN
        RAISE NOTICE '[PASS] 6. trg_bao_tri_vs_dat_phong chan bao tri trung don (SQLSTATE 23P01)';
    END;

    -- 7. Trigger trg_dat_phong_vs_bao_tri (chan dat phong de len bao tri mau 2027-03-01..05)
    BEGIN
        INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
        VALUES (3, 1, daterange('2027-03-02', '2027-03-04', '[)'), 1);
        RAISE EXCEPTION '[FAIL] Khong chan dat phong de len bao tri!';
    EXCEPTION WHEN exclusion_violation THEN
        RAISE NOTICE '[PASS] 7. trg_dat_phong_vs_bao_tri chan dat de len lich bao tri (SQLSTATE 23P01)';
    END;

    -- 8. Partial unique index uq_thanh_toan_mot_lan_da_tra (23505)
    INSERT INTO thanh_toan (dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra)
    VALUES (v_id, 1500000, 'chuyen_khoan', 'da_thanh_toan', NOW());
    BEGIN
        INSERT INTO thanh_toan (dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra)
        VALUES (v_id, 1500000, 'tien_mat', 'da_thanh_toan', NOW());
        RAISE EXCEPTION '[FAIL] Khong chan thanh toan trung!';
    EXCEPTION WHEN unique_violation THEN
        RAISE NOTICE '[PASS] 8. uq_thanh_toan_mot_lan_da_tra chan 2 lan da_thanh_toan (SQLSTATE 23505)';
    END;

    -- 9. Procedure sp_khach_huy_dat_phong: chan huy ho nguoi khac, cho phep chinh chu
    BEGIN
        CALL sp_khach_huy_dat_phong(v_id, 2);
        RAISE EXCEPTION '[FAIL] Khong chan khach huy don nguoi khac!';
    EXCEPTION WHEN raise_exception THEN
        RAISE NOTICE '[PASS] 9a. sp_khach_huy_dat_phong chan huy don cua nguoi khac';
    END;
    CALL sp_khach_huy_dat_phong(v_id, 3);
    RAISE NOTICE '[PASS] 9b. sp_khach_huy_dat_phong huy dung chinh chu thanh cong';

    -- 10. Procedure sp_huy_dat_phong (nhan vien / quan tri)
    CALL sp_huy_dat_phong(v_id2);
    SELECT COUNT(*) INTO v_log_cnt FROM lich_su_trang_thai
    WHERE dat_phong_id = v_id2 AND trang_thai_cu = 'cho_xac_nhan' AND trang_thai_moi = 'da_huy';
    IF v_log_cnt <> 1 THEN
        RAISE EXCEPTION '[FAIL] Thieu log chuyen trang thai da_huy cho don #%', v_id2;
    END IF;
    RAISE NOTICE '[PASS] 10. sp_huy_dat_phong + ghi log chuyen trang thai thanh cong';
END $$;

ROLLBACK;
