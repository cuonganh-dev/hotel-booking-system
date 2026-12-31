-- =====================================================================
-- DT07 - KIEM THU PHAN QUYEN RBAC TANG CSDL (CLO5)
-- Phu trach: Tran Minh Trung
-- Chay tren database da nap db/database.sql:
--   psql -U postgres -d hotel_demo -v ON_ERROR_STOP=1 -f db/security_test.sql
-- Kiem thu 3 role: role_khach_hang, role_nhan_vien, role_quan_tri
-- (Chay trong BEGIN ... ROLLBACK nen KHONG lam thay doi du lieu mau.)
-- =====================================================================

-- 1. KIEM THU role_khach_hang
BEGIN;
SET LOCAL ROLE role_khach_hang;

DO $$
DECLARE
    v_cnt INT;
    v_id  INT;
BEGIN
    -- Cac thao tac DUOC PHEP
    SELECT COUNT(*) INTO v_cnt FROM khach_san;
    SELECT COUNT(*) INTO v_cnt FROM phong;
    SELECT COUNT(*) INTO v_cnt FROM dich_vu;
    INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
    VALUES (3, 1, daterange('2027-12-01', '2027-12-03', '[)'), 1)
    RETURNING id INTO v_id;
    RAISE NOTICE '[PASS] role_khach_hang: duoc SELECT khach_san/phong/dich_vu va INSERT dat_phong (#%)', v_id;

    -- Bi chan: doc bang nguoi_dung
    BEGIN
        PERFORM id FROM nguoi_dung LIMIT 1;
        RAISE EXCEPTION '[FAIL] role_khach_hang khong nen doc duoc nguoi_dung!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_khach_hang: bi chan SELECT nguoi_dung';
    END;

    -- Bi chan: doc view doanh thu
    BEGIN
        PERFORM khach_san_id FROM v_doanh_thu_khach_san LIMIT 1;
        RAISE EXCEPTION '[FAIL] role_khach_hang khong nen doc duoc v_doanh_thu_khach_san!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_khach_hang: bi chan SELECT v_doanh_thu_khach_san';
    END;

    -- Bi chan: tao lich bao tri
    BEGIN
        INSERT INTO bao_tri_phong (phong_id, khoang_bao_tri, ly_do)
        VALUES (2, daterange('2027-12-01', '2027-12-03', '[)'), 'Test quyen');
        RAISE EXCEPTION '[FAIL] role_khach_hang khong nen INSERT duoc bao_tri_phong!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_khach_hang: bi chan INSERT bao_tri_phong';
    END;

    -- Bi chan: xoa don dat phong
    BEGIN
        DELETE FROM dat_phong WHERE id = v_id;
        RAISE EXCEPTION '[FAIL] role_khach_hang khong nen DELETE duoc dat_phong!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_khach_hang: bi chan DELETE dat_phong';
    END;
END $$;

ROLLBACK;

-- 2. KIEM THU role_nhan_vien
BEGIN;
SET LOCAL ROLE role_nhan_vien;

DO $$
DECLARE
    v_cnt INT;
    v_id  INT;
BEGIN
    -- Cac thao tac DUOC PHEP (doc cot khong nhay cam, view doanh thu, bao tri)
    SELECT COUNT(*) INTO v_cnt FROM (SELECT id, email, ho_ten, vai_tro FROM nguoi_dung) t;
    SELECT COUNT(*) INTO v_cnt FROM v_doanh_thu_khach_san;
    INSERT INTO bao_tri_phong (phong_id, khoang_bao_tri, ly_do)
    VALUES (2, daterange('2027-12-10', '2027-12-12', '[)'), 'Bao tri dinh ky')
    RETURNING id INTO v_id;
    RAISE NOTICE '[PASS] role_nhan_vien: duoc doc nguoi_dung (an mat_khau_bam), view doanh thu, INSERT bao_tri_phong (#%)', v_id;

    -- Bi chan: doc cot mat_khau_bam
    BEGIN
        PERFORM mat_khau_bam FROM nguoi_dung LIMIT 1;
        RAISE EXCEPTION '[FAIL] role_nhan_vien khong nen doc duoc mat_khau_bam!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_nhan_vien: bi chan SELECT nguoi_dung.mat_khau_bam';
    END;

    -- Bi chan: xoa don dat phong
    BEGIN
        DELETE FROM dat_phong WHERE id = 1;
        RAISE EXCEPTION '[FAIL] role_nhan_vien khong nen DELETE duoc dat_phong!';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[PASS] role_nhan_vien: bi chan DELETE dat_phong';
    END;
END $$;

ROLLBACK;

-- 3. KIEM THU role_quan_tri
BEGIN;
SET LOCAL ROLE role_quan_tri;

DO $$
DECLARE
    v_cnt INT;
    v_id  INT;
BEGIN
    SELECT COUNT(*) INTO v_cnt FROM nguoi_dung;
    PERFORM mat_khau_bam FROM nguoi_dung LIMIT 1;
    SELECT COUNT(*) INTO v_cnt FROM v_doanh_thu_khach_san;
    INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien)
    VALUES (3, 3, daterange('2027-12-15', '2027-12-17', '[)'), 1)
    RETURNING id INTO v_id;
    DELETE FROM dat_phong WHERE id = v_id;
    RAISE NOTICE '[PASS] role_quan_tri: co toan quyen doc nguoi_dung, mat_khau_bam, view va INSERT/DELETE dat_phong';
END $$;

ROLLBACK;
