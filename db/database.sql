-- =====================================================================
-- DT07 - HE THONG QUAN LY DAT PHONG KHACH SAN (PostgreSQL 19)
-- Phien ban 11 bang tieng Viet khong dau, 3 tac nhan:
--   khach_hang | nhan_vien | quan_tri
-- Cach dung: tao database trong `hotel_demo` roi chay file nay:
--   psql -U postgres -d hotel_demo -f db/database.sql
-- Tai khoan mau (mat khau: 123, luu dang bam pbkdf2:sha256):
--   admin@hotel.com (quan_tri)
--   staff@hotel.com (nhan_vien)
--   khach@gmail.com (khach_hang)
-- =====================================================================

-- =====================================================================
-- 1. EXTENSION & DON DEP NEU CHAY LAI
-- =====================================================================
CREATE EXTENSION IF NOT EXISTS btree_gist;

DROP VIEW IF EXISTS v_doanh_thu_khach_san CASCADE;
DROP TABLE IF EXISTS
    lich_su_trang_thai,
    bao_tri_phong,
    phong_tien_nghi,
    tien_nghi,
    chi_tiet_dich_vu,
    dich_vu,
    thanh_toan,
    dat_phong,
    phong,
    khach_san,
    nguoi_dung
CASCADE;

-- =====================================================================
-- 2. HE THONG 11 BANG DU LIEU (CHUAN HOA 3NF)
-- =====================================================================

-- 2.1 Nguoi dung (3 vai tro: khach_hang, nhan_vien, quan_tri)
CREATE TABLE nguoi_dung (
    id           SERIAL PRIMARY KEY,
    email        VARCHAR(255) UNIQUE NOT NULL,
    ho_ten       VARCHAR(255) NOT NULL,
    vai_tro      VARCHAR(30)  NOT NULL DEFAULT 'khach_hang',
    mat_khau_bam VARCHAR(255) NOT NULL,
    CONSTRAINT nguoi_dung_vai_tro_check
        CHECK (vai_tro IN ('khach_hang', 'nhan_vien', 'quan_tri'))
);

-- 2.2 Khach san
CREATE TABLE khach_san (
    id      SERIAL PRIMARY KEY,
    ten     VARCHAR(255) NOT NULL,
    dia_chi TEXT NOT NULL
);

-- 2.3 Phong
CREATE TABLE phong (
    id           SERIAL PRIMARY KEY,
    khach_san_id INT NOT NULL REFERENCES khach_san(id) ON DELETE CASCADE,
    so_phong     VARCHAR(50) NOT NULL,
    loai_phong   VARCHAR(30) NOT NULL CHECK (loai_phong IN ('don', 'doi', 'cao_cap')),
    gia_moi_dem  DECIMAL(12, 2) NOT NULL CHECK (gia_moi_dem > 0),
    CONSTRAINT uq_phong_moi_khach_san UNIQUE (khach_san_id, so_phong)
);

-- 2.4 Dat phong
CREATE TABLE dat_phong (
    id               SERIAL PRIMARY KEY,
    nguoi_dung_id    INT NOT NULL REFERENCES nguoi_dung(id),
    phong_id         INT NOT NULL REFERENCES phong(id),
    khoang_thoi_gian DATERANGE NOT NULL, -- vd: [2027-05-20, 2027-05-23) = 3 dem
    tong_tien        DECIMAL(12, 2) NOT NULL,
    trang_thai       VARCHAR(30) NOT NULL DEFAULT 'cho_xac_nhan'
                     CHECK (trang_thai IN ('cho_xac_nhan', 'da_xac_nhan', 'da_huy')),
    ngay_tao         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_khoang_thoi_gian_hop_le
        CHECK (NOT isempty(khoang_thoi_gian) AND upper(khoang_thoi_gian) > lower(khoang_thoi_gian)),
    CONSTRAINT ck_tong_tien_duong
        CHECK (tong_tien > 0),

    -- Chong trung lich dat phong bang GiST + DATERANGE (bo qua don da huy)
    CONSTRAINT khong_trung_lich_dat_phong
        EXCLUDE USING gist (phong_id WITH =, khoang_thoi_gian WITH &&)
        WHERE (trang_thai <> 'da_huy')
);

-- 2.5 Tien nghi phong
CREATE TABLE tien_nghi (
    id  SERIAL PRIMARY KEY,
    ten VARCHAR(120) UNIQUE NOT NULL
);

-- 2.6 Bang noi Phong - Tien nghi (N-N)
CREATE TABLE phong_tien_nghi (
    phong_id     INT NOT NULL REFERENCES phong(id) ON DELETE CASCADE,
    tien_nghi_id INT NOT NULL REFERENCES tien_nghi(id) ON DELETE CASCADE,
    PRIMARY KEY (phong_id, tien_nghi_id)
);

-- 2.7 Dich vu di kem
CREATE TABLE dich_vu (
    id      SERIAL PRIMARY KEY,
    ten     VARCHAR(150) UNIQUE NOT NULL,
    don_gia DECIMAL(12, 2) NOT NULL CHECK (don_gia >= 0)
);

-- 2.8 Chi tiet dich vu gan voi don dat phong (N-N, luu snapshot don_gia)
CREATE TABLE chi_tiet_dich_vu (
    dat_phong_id INT NOT NULL REFERENCES dat_phong(id) ON DELETE CASCADE,
    dich_vu_id   INT NOT NULL REFERENCES dich_vu(id),
    so_luong     INT NOT NULL CHECK (so_luong > 0),
    don_gia      DECIMAL(12, 2) NOT NULL CHECK (don_gia >= 0),
    PRIMARY KEY (dat_phong_id, dich_vu_id)
);

-- 2.9 Thanh toan
CREATE TABLE thanh_toan (
    id            SERIAL PRIMARY KEY,
    dat_phong_id  INT NOT NULL REFERENCES dat_phong(id) ON DELETE CASCADE,
    so_tien       DECIMAL(12, 2) NOT NULL CHECK (so_tien > 0),
    phuong_thuc   VARCHAR(30) NOT NULL CHECK (phuong_thuc IN ('tien_mat', 'the', 'chuyen_khoan')),
    trang_thai    VARCHAR(30) NOT NULL DEFAULT 'cho_xu_ly'
                  CHECK (trang_thai IN ('cho_xu_ly', 'da_thanh_toan', 'hoan_tien', 'that_bai')),
    thoi_gian_tra TIMESTAMP
);

-- Partial unique index: moi don chi co toi da 1 giao dich da_thanh_toan
CREATE UNIQUE INDEX uq_thanh_toan_mot_lan_da_tra
    ON thanh_toan (dat_phong_id)
    WHERE (trang_thai = 'da_thanh_toan');

-- 2.10 Bao tri phong
CREATE TABLE bao_tri_phong (
    id             SERIAL PRIMARY KEY,
    phong_id       INT NOT NULL REFERENCES phong(id) ON DELETE CASCADE,
    khoang_bao_tri DATERANGE NOT NULL,
    ly_do          TEXT NOT NULL DEFAULT 'Bao tri dinh ky',

    CONSTRAINT ck_khoang_bao_tri_hop_le
        CHECK (NOT isempty(khoang_bao_tri) AND upper(khoang_bao_tri) > lower(khoang_bao_tri)),

    -- Chong 2 lich bao tri chong lan tren cung mot phong
    CONSTRAINT khong_trung_lich_bao_tri
        EXCLUDE USING gist (phong_id WITH =, khoang_bao_tri WITH &&)
);

-- 2.11 Lich su thay doi trang thai don dat phong
CREATE TABLE lich_su_trang_thai (
    id             SERIAL PRIMARY KEY,
    dat_phong_id   INT NOT NULL REFERENCES dat_phong(id) ON DELETE CASCADE,
    trang_thai_cu  VARCHAR(30),
    trang_thai_moi VARCHAR(30) NOT NULL,
    nguoi_thay_doi VARCHAR(255) NOT NULL DEFAULT CURRENT_USER,
    thoi_gian_doi  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================================
-- 3. LAP TRINH CSDL: FUNCTION, TRIGGER, STORED PROCEDURE, VIEW
-- =====================================================================

-- 3.1 Function tinh tong tien dat phong theo gia phong * so dem
CREATE OR REPLACE FUNCTION fn_tinh_tien_dat_phong(p_phong_id INT, p_khoang DATERANGE)
RETURNS DECIMAL(12, 2) AS $$
DECLARE
    v_gia    DECIMAL(12, 2);
    v_so_dem INT;
BEGIN
    SELECT gia_moi_dem INTO v_gia FROM phong WHERE id = p_phong_id;
    IF v_gia IS NULL THEN
        RAISE EXCEPTION 'Phong #% khong ton tai!', p_phong_id;
    END IF;
    v_so_dem := upper(p_khoang) - lower(p_khoang);
    IF v_so_dem <= 0 THEN
        RAISE EXCEPTION 'Khoang ngay luu tru phai it nhat 1 dem!';
    END IF;
    RETURN v_gia * v_so_dem;
END;
$$ LANGUAGE plpgsql;

-- 3.2 Trigger tu dong tinh tong_tien moi khi INSERT hoac doi phong/ngay
CREATE OR REPLACE FUNCTION fn_trg_tu_dong_tinh_tien()
RETURNS TRIGGER AS $$
BEGIN
    NEW.tong_tien := fn_tinh_tien_dat_phong(NEW.phong_id, NEW.khoang_thoi_gian);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER before_dat_phong_tinh_tien
BEFORE INSERT OR UPDATE OF phong_id, khoang_thoi_gian ON dat_phong
FOR EACH ROW
EXECUTE FUNCTION fn_trg_tu_dong_tinh_tien();

-- 3.3 Trigger chan dat phong cho ngay trong qua khu
CREATE OR REPLACE FUNCTION fn_trg_kiem_tra_ngay_qua_khu()
RETURNS TRIGGER AS $$
BEGIN
    IF lower(NEW.khoang_thoi_gian) < CURRENT_DATE THEN
        RAISE EXCEPTION 'Khong the dat phong cho ngay trong qua khu (nhan phong: %)', lower(NEW.khoang_thoi_gian);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER before_dat_phong_kiem_tra_ngay
BEFORE INSERT OR UPDATE OF khoang_thoi_gian ON dat_phong
FOR EACH ROW
EXECUTE FUNCTION fn_trg_kiem_tra_ngay_qua_khu();

-- 3.4 Trigger chan huy don khi da den hoac qua ngay nhan phong
CREATE OR REPLACE FUNCTION fn_trg_chan_huy_muon()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.trang_thai = 'da_huy' AND OLD.trang_thai <> 'da_huy'
       AND lower(NEW.khoang_thoi_gian) <= CURRENT_DATE THEN
        RAISE EXCEPTION 'Khong the huy don #% vi da den hoac qua ngay nhan phong (%)',
            NEW.id, lower(NEW.khoang_thoi_gian);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER before_dat_phong_chan_huy_muon
BEFORE UPDATE OF trang_thai ON dat_phong
FOR EACH ROW
EXECUTE FUNCTION fn_trg_chan_huy_muon();

-- 3.5 Trigger 2 chieu chan trung lich bao tri voi don dat phong (ERRCODE 23P01)
CREATE OR REPLACE FUNCTION fn_kiem_tra_bao_tri_vs_dat_phong()
RETURNS TRIGGER AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM dat_phong dp
        WHERE dp.phong_id = NEW.phong_id
          AND dp.trang_thai <> 'da_huy'
          AND dp.khoang_thoi_gian && NEW.khoang_bao_tri
    ) THEN
        RAISE EXCEPTION 'Khong the tao lich bao tri: phong #% dang co don dat trung khoang ngay %',
            NEW.phong_id, NEW.khoang_bao_tri
            USING ERRCODE = '23P01';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_bao_tri_vs_dat_phong
BEFORE INSERT OR UPDATE ON bao_tri_phong
FOR EACH ROW
EXECUTE FUNCTION fn_kiem_tra_bao_tri_vs_dat_phong();

CREATE OR REPLACE FUNCTION fn_kiem_tra_dat_phong_vs_bao_tri()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.trang_thai <> 'da_huy' AND EXISTS (
        SELECT 1 FROM bao_tri_phong bt
        WHERE bt.phong_id = NEW.phong_id
          AND bt.khoang_bao_tri && NEW.khoang_thoi_gian
    ) THEN
        RAISE EXCEPTION 'Khong the dat phong #% vi dang co lich bao tri trong khoang ngay %',
            NEW.phong_id, NEW.khoang_thoi_gian
            USING ERRCODE = '23P01';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_dat_phong_vs_bao_tri
BEFORE INSERT OR UPDATE OF phong_id, khoang_thoi_gian, trang_thai ON dat_phong
FOR EACH ROW
EXECUTE FUNCTION fn_kiem_tra_dat_phong_vs_bao_tri();

-- 3.6 Trigger tu dong ghi log vao lich_su_trang_thai khi tao/doi trang thai don
CREATE OR REPLACE FUNCTION fn_trg_ghi_lich_su_trang_thai()
RETURNS TRIGGER AS $$
DECLARE
    v_actor VARCHAR(255);
BEGIN
    v_actor := COALESCE(NULLIF(current_setting('app.current_user', true), ''), CURRENT_USER);
    IF TG_OP = 'INSERT' THEN
        INSERT INTO lich_su_trang_thai (dat_phong_id, trang_thai_cu, trang_thai_moi, nguoi_thay_doi)
        VALUES (NEW.id, NULL, NEW.trang_thai, v_actor);
    ELSIF TG_OP = 'UPDATE' AND NEW.trang_thai IS DISTINCT FROM OLD.trang_thai THEN
        INSERT INTO lich_su_trang_thai (dat_phong_id, trang_thai_cu, trang_thai_moi, nguoi_thay_doi)
        VALUES (NEW.id, OLD.trang_thai, NEW.trang_thai, v_actor);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER after_dat_phong_ghi_lich_su
AFTER INSERT OR UPDATE OF trang_thai ON dat_phong
FOR EACH ROW
EXECUTE FUNCTION fn_trg_ghi_lich_su_trang_thai();

-- 3.7 Stored Procedure: Nhan vien / Quan tri huy don an toan
CREATE OR REPLACE PROCEDURE sp_huy_dat_phong(p_dat_phong_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE dat_phong
    SET trang_thai = 'da_huy'
    WHERE id = p_dat_phong_id AND trang_thai <> 'da_huy';

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Don dat phong #% khong ton tai hoac da bi huy truoc do!', p_dat_phong_id;
    END IF;
END;
$$;

-- 3.8 Stored Procedure: Khach hang chi duoc huy don cua chinh minh (FOR UPDATE)
CREATE OR REPLACE PROCEDURE sp_khach_huy_dat_phong(p_dat_phong_id INT, p_nguoi_dung_id INT)
LANGUAGE plpgsql AS $$
DECLARE
    v_chu_don    INT;
    v_trang_thai VARCHAR(30);
BEGIN
    SELECT nguoi_dung_id, trang_thai
    INTO v_chu_don, v_trang_thai
    FROM dat_phong
    WHERE id = p_dat_phong_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Khong tim thay don dat phong #%', p_dat_phong_id;
    END IF;
    IF v_chu_don <> p_nguoi_dung_id THEN
        RAISE EXCEPTION 'Ban khong co quyen huy don dat phong cua nguoi khac!';
    END IF;
    IF v_trang_thai = 'da_huy' THEN
        RAISE EXCEPTION 'Don #% da duoc huy truoc do', p_dat_phong_id;
    END IF;

    UPDATE dat_phong SET trang_thai = 'da_huy' WHERE id = p_dat_phong_id;
END;
$$;

-- 3.9 View thong ke doanh thu theo tung khach san
CREATE OR REPLACE VIEW v_doanh_thu_khach_san AS
SELECT
    ks.id  AS khach_san_id,
    ks.ten AS ten_khach_san,
    COUNT(dp.id) FILTER (WHERE dp.trang_thai = 'da_xac_nhan') AS so_don_xac_nhan,
    COUNT(dp.id) FILTER (WHERE dp.trang_thai = 'da_huy')      AS so_don_da_huy,
    COALESCE(SUM(dp.tong_tien) FILTER (WHERE dp.trang_thai = 'da_xac_nhan'), 0) AS tong_doanh_thu
FROM khach_san ks
LEFT JOIN phong p      ON ks.id = p.khach_san_id
LEFT JOIN dat_phong dp ON p.id = dp.phong_id
GROUP BY ks.id, ks.ten
ORDER BY ks.id;

-- =====================================================================
-- 4. CHI MUC (INDEX)
-- (GiST index tren dat_phong va bao_tri_phong duoc tao tu dong boi EXCLUDE)
-- =====================================================================
CREATE INDEX idx_dat_phong_nguoi_dung_trang_thai ON dat_phong (nguoi_dung_id, trang_thai);
CREATE INDEX idx_phong_khach_san_loai            ON phong (khach_san_id, loai_phong);
CREATE INDEX idx_thanh_toan_dat_phong            ON thanh_toan (dat_phong_id);
CREATE INDEX idx_lich_su_dat_phong               ON lich_su_trang_thai (dat_phong_id, thoi_gian_doi DESC);

-- =====================================================================
-- 5. PHAN QUYEN TANG CSDL (3 ROLE: role_khach_hang, role_nhan_vien, role_quan_tri)
-- =====================================================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'role_khach_hang') THEN
        CREATE ROLE role_khach_hang;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'role_nhan_vien') THEN
        CREATE ROLE role_nhan_vien;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'role_quan_tri') THEN
        CREATE ROLE role_quan_tri;
    END IF;
END $$;

-- Quyen cho role_khach_hang
GRANT SELECT ON khach_san, phong, tien_nghi, phong_tien_nghi, dich_vu, bao_tri_phong TO role_khach_hang;
GRANT SELECT, INSERT ON dat_phong, thanh_toan, lich_su_trang_thai TO role_khach_hang;
GRANT UPDATE (trang_thai) ON dat_phong TO role_khach_hang;
GRANT SELECT, INSERT, UPDATE ON chi_tiet_dich_vu TO role_khach_hang;
GRANT USAGE, SELECT ON SEQUENCE dat_phong_id_seq, thanh_toan_id_seq, lich_su_trang_thai_id_seq TO role_khach_hang;
GRANT EXECUTE ON FUNCTION fn_tinh_tien_dat_phong(INT, DATERANGE) TO role_khach_hang;
GRANT EXECUTE ON PROCEDURE sp_khach_huy_dat_phong(INT, INT) TO role_khach_hang;

-- Quyen cho role_nhan_vien (an cot mat_khau_bam cua nguoi_dung)
GRANT SELECT (id, email, ho_ten, vai_tro) ON nguoi_dung TO role_nhan_vien;
GRANT SELECT ON khach_san, phong, tien_nghi, phong_tien_nghi, dich_vu, v_doanh_thu_khach_san, lich_su_trang_thai TO role_nhan_vien;
GRANT SELECT, INSERT, UPDATE ON dat_phong, chi_tiet_dich_vu, thanh_toan, bao_tri_phong TO role_nhan_vien;
GRANT INSERT ON lich_su_trang_thai TO role_nhan_vien;
GRANT USAGE, SELECT ON SEQUENCE dat_phong_id_seq, thanh_toan_id_seq, bao_tri_phong_id_seq, lich_su_trang_thai_id_seq TO role_nhan_vien;
GRANT EXECUTE ON FUNCTION fn_tinh_tien_dat_phong(INT, DATERANGE) TO role_nhan_vien;
GRANT EXECUTE ON PROCEDURE sp_huy_dat_phong(INT) TO role_nhan_vien;

-- Quyen cho role_quan_tri (toan quyen)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO role_quan_tri;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO role_quan_tri;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO role_quan_tri;
GRANT ALL PRIVILEGES ON ALL PROCEDURES IN SCHEMA public TO role_quan_tri;

-- =====================================================================
-- 6. DU LIEU MAU (SEED DATA CHO CA 11 BANG)
-- Mat khau mau cho ca 3 tai khoan la: 123 (da bam pbkdf2:sha256)
-- =====================================================================

-- 6.1 nguoi_dung (id: 1=quan_tri, 2=nhan_vien, 3=khach_hang)
INSERT INTO nguoi_dung (email, ho_ten, vai_tro, mat_khau_bam) VALUES
('admin@hotel.com', 'Quan ly Pham Manh Cuong', 'quan_tri',   'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f'),
('staff@hotel.com', 'Le tan Tran Van B',       'nhan_vien',  'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f'),
('khach@gmail.com', 'Khach hang Nguyen Van A', 'khach_hang', 'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f');

-- 6.2 khach_san
INSERT INTO khach_san (ten, dia_chi) VALUES
('Khach san Hoa Hong',   '123 Duong Le Loi, Q1, TP.HCM'),
('Khach san Bien Xanh',  '45 Tran Phu, Nha Trang'),
('Khach san Thong Xanh', '12 Tran Hung Dao, Da Lat'),
('Khach san Pho Co',     '36 Hang Bac, Ha Noi');

-- 6.3 phong (12 phong)
INSERT INTO phong (khach_san_id, so_phong, loai_phong, gia_moi_dem) VALUES
(1, '101', 'don',      500000),
(1, '102', 'doi',      800000),
(1, '201', 'cao_cap', 1500000),
(1, '202', 'doi',      800000),
(2, '101', 'don',      600000),
(2, '102', 'cao_cap', 1800000),
(3, '101', 'don',      550000),
(3, '102', 'doi',      850000),
(3, '201', 'cao_cap', 1600000),
(4, '101', 'don',      650000),
(4, '102', 'doi',      950000),
(4, '201', 'cao_cap', 1700000);

-- 6.4 tien_nghi
INSERT INTO tien_nghi (ten) VALUES
('Wi-Fi toc do cao'),
('Dieu hoa hai chieu'),
('TV thong minh'),
('Tu lanh mini'),
('Ban cong view dep'),
('Bon tam nam');

-- 6.5 phong_tien_nghi
INSERT INTO phong_tien_nghi (phong_id, tien_nghi_id) VALUES
(1, 1), (1, 2), (1, 3),
(2, 1), (2, 2), (2, 3), (2, 4),
(3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 6),
(4, 1), (4, 2), (4, 3), (4, 4),
(5, 1), (5, 2), (5, 5),
(6, 1), (6, 2), (6, 3), (6, 4), (6, 5), (6, 6),
(7, 1), (7, 2),
(8, 1), (8, 2), (8, 3), (8, 4),
(9, 1), (9, 2), (9, 3), (9, 5), (9, 6),
(10, 1), (10, 2),
(11, 1), (11, 2), (11, 3),
(12, 1), (12, 2), (12, 3), (12, 4), (12, 5);

-- 6.6 dich_vu
INSERT INTO dich_vu (ten, don_gia) VALUES
('An sang buffet',       150000),
('Dua don san bay',      350000),
('Giat ui nhanh',         80000),
('Spa thu gian 60 phut', 450000),
('Thue xe may theo ngay',180000);

-- 6.7 dat_phong (nam 2027 de thoa trigger chan ngay qua khu; tu dong ghi 6 dong lich_su_trang_thai)
INSERT INTO dat_phong (nguoi_dung_id, phong_id, khoang_thoi_gian, tong_tien, trang_thai, ngay_tao) VALUES
(3, 1, '[2027-01-10, 2027-01-13)', 1, 'da_xac_nhan', '2026-12-30 09:00:00'),
(3, 2, '[2027-02-14, 2027-02-17)', 1, 'da_xac_nhan', '2026-12-30 10:15:00'),
(3, 3, '[2027-03-08, 2027-03-10)', 1, 'da_xac_nhan', '2026-12-30 11:30:00'),
(3, 4, '[2027-04-30, 2027-05-03)', 1, 'da_xac_nhan', '2026-12-30 14:00:00'),
(3, 5, '[2027-06-15, 2027-06-20)', 1, 'da_xac_nhan', '2026-12-30 15:20:00'),
(3, 6, '[2027-08-10, 2027-08-14)', 1, 'da_xac_nhan', '2026-12-30 16:45:00');

-- 6.8 chi_tiet_dich_vu
INSERT INTO chi_tiet_dich_vu (dat_phong_id, dich_vu_id, so_luong, don_gia) VALUES
(1, 1, 2, 150000),
(2, 2, 1, 350000),
(3, 4, 2, 450000),
(5, 5, 3, 180000);

-- 6.9 thanh_toan (moi don toi da 1 giao dich da_thanh_toan)
INSERT INTO thanh_toan (dat_phong_id, so_tien, phuong_thuc, trang_thai, thoi_gian_tra) VALUES
(1, 1500000, 'chuyen_khoan', 'da_thanh_toan', '2026-12-30 09:05:00'),
(2, 2400000, 'the',          'da_thanh_toan', '2026-12-30 10:20:00'),
(3, 3000000, 'tien_mat',     'da_thanh_toan', '2026-12-30 11:35:00'),
(4, 2400000, 'chuyen_khoan', 'cho_xu_ly',     NULL);

-- 6.10 bao_tri_phong (khong trung don dat_phong o tren)
INSERT INTO bao_tri_phong (phong_id, khoang_bao_tri, ly_do) VALUES
(1, '[2027-03-01, 2027-03-05)', 'Bao tri dieu hoa dinh ky'),
(4, '[2027-07-01, 2027-07-04)', 'Son sua lai phong');

-- (6.11 lich_su_trang_thai da duoc tu dong ghi boi trigger after_dat_phong_ghi_lich_su)
