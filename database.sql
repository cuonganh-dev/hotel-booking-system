-- =====================================================================
-- DT07 - HE THONG DAT PHONG KHACH SAN (PostgreSQL)
-- Cach dung: tao mot database TRONG roi chay toan bo file nay.
--   createdb hotel_demo   (hoac tao bang pgAdmin)
--   psql -U postgres -d hotel_demo -f database.sql
-- Tai khoan mau: admin@hotel.com / khach@gmail.com / staff@hotel.com
-- Mat khau mau: 123 (luu dang BAM pbkdf2, khong luu mat khau tho)
-- =====================================================================


-- =====================================================================
-- 1. EXTENSION
-- btree_gist cho phep dung toan tu "=" trong rang buoc EXCLUDE (GiST)
-- =====================================================================
CREATE EXTENSION IF NOT EXISTS btree_gist;


-- =====================================================================
-- 2. BANG DU LIEU (CLO1, CLO2)
-- =====================================================================

-- 2.1 Nguoi dung
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    full_name     VARCHAR(255) NOT NULL,
    role          VARCHAR(50)  NOT NULL DEFAULT 'customer',
    password_hash VARCHAR(255) NOT NULL,
    CONSTRAINT users_role_check CHECK (role IN ('customer', 'staff', 'admin'))
);

-- 2.2 Khach san
CREATE TABLE IF NOT EXISTS hotels (
    id      SERIAL PRIMARY KEY,
    name    VARCHAR(255) NOT NULL,
    address TEXT NOT NULL
);

-- 2.3 Phong
CREATE TABLE IF NOT EXISTS rooms (
    id              SERIAL PRIMARY KEY,
    hotel_id        INT NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    room_number     VARCHAR(50) NOT NULL,
    type            VARCHAR(50) NOT NULL CHECK (type IN ('single', 'double', 'suite')),
    price_per_night DECIMAL(10, 2) NOT NULL CHECK (price_per_night > 0),
    -- Mot khach san khong the co 2 phong cung so (vd: khong the co 2 phong 101)
    CONSTRAINT unique_room_per_hotel UNIQUE (hotel_id, room_number)
);

-- 2.4 Don dat phong
CREATE TABLE IF NOT EXISTS bookings (
    id          SERIAL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES users(id),
    room_id     INT NOT NULL REFERENCES rooms(id),
    stay_dates  DATERANGE NOT NULL,   -- vd: [2026-05-20, 2026-05-23) = 3 dem
    total_price DECIMAL(10, 2) NOT NULL,
    status      VARCHAR(50) NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Chan dat phong 0 dem (khoang ngay rong) va tong tien <= 0
    CONSTRAINT valid_stay_dates     CHECK (NOT isempty(stay_dates)),
    CONSTRAINT positive_total_price CHECK (total_price > 0),

    -- RANG BUOC CHONG TRUNG NGAY: cung 1 phong khong the co 2 don co khoang
    -- ngay chong lan nhau. Don da huy (cancelled) duoc bo qua.
    CONSTRAINT no_overlapping_bookings
        EXCLUDE USING gist (room_id WITH =, stay_dates WITH &&)
        WHERE (status <> 'cancelled')
);


-- =====================================================================
-- 3. LAP TRINH CSDL (CLO3): FUNCTION, TRIGGER, PROCEDURE, VIEW
-- =====================================================================

-- 3.1 FUNCTION: tinh tong tien theo gia phong va so dem
CREATE OR REPLACE FUNCTION fn_calculate_booking_price(p_room_id INT, p_dates DATERANGE)
RETURNS DECIMAL(10, 2) AS $$
DECLARE
    v_price  DECIMAL(10, 2);
    v_nights INT;
BEGIN
    SELECT price_per_night INTO v_price FROM rooms WHERE id = p_room_id;
    IF v_price IS NULL THEN
        RAISE EXCEPTION 'Phong #% khong ton tai!', p_room_id;
    END IF;
    v_nights := upper(p_dates) - lower(p_dates);
    RETURN v_price * v_nights;
END;
$$ LANGUAGE plpgsql;

-- 3.2 TRIGGER: tu dong tinh lai total_price o tang CSDL moi khi INSERT/UPDATE
-- (dam bao du chen truc tiep vao DB khong qua Python thi tien van dung)
CREATE OR REPLACE FUNCTION trg_auto_calculate_price()
RETURNS TRIGGER AS $$
BEGIN
    NEW.total_price := fn_calculate_booking_price(NEW.room_id, NEW.stay_dates);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS before_booking_save ON bookings;
CREATE TRIGGER before_booking_save
BEFORE INSERT OR UPDATE OF room_id, stay_dates ON bookings
FOR EACH ROW
EXECUTE FUNCTION trg_auto_calculate_price();

-- 3.3 STORED PROCEDURE: huy don dat phong an toan (kiem tra ton tai truoc khi huy)
CREATE OR REPLACE PROCEDURE sp_cancel_booking(p_booking_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE bookings SET status = 'cancelled'
    WHERE id = p_booking_id AND status <> 'cancelled';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Don dat phong #% khong ton tai hoac da bi huy truoc do!', p_booking_id;
    END IF;
END;
$$;

-- 3.4 VIEW: thong ke doanh thu tong hop theo tung khach san
CREATE OR REPLACE VIEW v_hotel_revenue AS
SELECT
    h.id   AS hotel_id,
    h.name AS hotel_name,
    COUNT(b.id) FILTER (WHERE b.status = 'confirmed') AS confirmed_bookings,
    COUNT(b.id) FILTER (WHERE b.status = 'cancelled') AS cancelled_bookings,
    COALESCE(SUM(b.total_price) FILTER (WHERE b.status = 'confirmed'), 0) AS total_revenue
FROM hotels h
LEFT JOIN rooms r    ON h.id = r.hotel_id
LEFT JOIN bookings b ON r.id = b.room_id
GROUP BY h.id, h.name;


-- =====================================================================
-- 4. CHI MUC (CLO4)
-- Luu y: rang buoc EXCLUDE o tren da tu tao san mot chi muc GiST tren
-- (room_id, stay_dates) nen khong can tao them cho truy van theo phong.
-- =====================================================================
CREATE INDEX IF NOT EXISTS idx_bookings_user_status ON bookings (user_id, status);
CREATE INDEX IF NOT EXISTS idx_rooms_hotel_type     ON rooms (hotel_id, type);


-- =====================================================================
-- 5. PHAN QUYEN TANG CSDL (CLO5): ROLE & GRANT
-- (Role la doi tuong cua ca may chu PostgreSQL nen tao 1 lan la dung chung)
-- =====================================================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'hotel_customer_role') THEN
        CREATE ROLE hotel_customer_role;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'hotel_staff_role') THEN
        CREATE ROLE hotel_staff_role;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'hotel_admin_role') THEN
        CREATE ROLE hotel_admin_role;
    END IF;
END $$;

-- Khach hang: xem khach san/phong, tao va xem don dat phong
GRANT SELECT ON hotels, rooms TO hotel_customer_role;
GRANT SELECT, INSERT ON bookings TO hotel_customer_role;
-- INSERT vao bang co SERIAL can them quyen tren sequence
GRANT USAGE, SELECT ON SEQUENCE bookings_id_seq TO hotel_customer_role;

-- Le tan: thao tac don dat phong, xem bao cao. Chi duoc doc cac cot KHONG
-- nhay cam cua users (khong doc duoc password_hash)
GRANT SELECT, INSERT, UPDATE ON bookings TO hotel_staff_role;
GRANT SELECT ON hotels, rooms, v_hotel_revenue TO hotel_staff_role;
GRANT SELECT (id, email, full_name, role) ON users TO hotel_staff_role;
GRANT USAGE, SELECT ON SEQUENCE bookings_id_seq TO hotel_staff_role;

-- Quan tri: toan quyen tren moi bang, view va sequence
GRANT ALL PRIVILEGES ON ALL TABLES    IN SCHEMA public TO hotel_admin_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO hotel_admin_role;


-- =====================================================================
-- 6. DU LIEU MAU (chay tren database trong)
-- Mat khau mau '123' da duoc bam bang pbkdf2:sha256 (khong luu mat khau tho)
-- =====================================================================
INSERT INTO users (email, full_name, role, password_hash) VALUES
('admin@hotel.com', 'Quản lý',           'admin',    'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f'),
('khach@gmail.com', 'Nguyen Van A',      'customer', 'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f'),
('staff@hotel.com', 'Lễ tân Trần Văn B', 'staff',    'pbkdf2:sha256:1000000$koM0HNlHFOG9mnaf$77fb7e81610f8b37ed6b87cf82190c1df8672541c730aa44ac5a0e9e0c278f2f')
ON CONFLICT (email) DO NOTHING;

INSERT INTO hotels (name, address) VALUES
('Khách sạn Hoa Hồng', '123 Đường Lê Lợi, Q1'),
('Khách sạn Biển Xanh', '45 Trần Phú, Nha Trang');

INSERT INTO rooms (hotel_id, room_number, type, price_per_night) VALUES
(1, '101', 'single', 500000),
(1, '102', 'double', 800000),
(1, '201', 'suite',  1500000),
(1, '202', 'double', 800000),
(2, '101', 'single', 600000),
(2, '102', 'suite',  1800000);

-- total_price se duoc trigger tinh lai theo gia phong x so dem
INSERT INTO bookings (user_id, room_id, stay_dates, total_price, status, created_at) VALUES
(2, 1, '[2026-01-10, 2026-01-13)', 1500000, 'confirmed', '2026-01-05 10:00:00'),
(2, 2, '[2026-02-14, 2026-02-17)', 2400000, 'confirmed', '2026-02-10 14:30:00'),
(2, 3, '[2026-03-08, 2026-03-10)', 3000000, 'confirmed', '2026-03-01 09:15:00'),
(2, 4, '[2026-04-30, 2026-05-03)', 2400000, 'confirmed', '2026-04-20 16:00:00'),
(2, 5, '[2026-06-15, 2026-06-20)', 3000000, 'confirmed', '2026-06-01 11:20:00'),
(2, 6, '[2026-08-10, 2026-08-14)', 7200000, 'confirmed', '2026-08-02 08:45:00');