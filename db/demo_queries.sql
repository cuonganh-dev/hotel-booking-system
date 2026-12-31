-- =====================================================================
-- DT07 - HE THONG DAT PHONG KHACH SAN (PostgreSQL)
-- File: db/demo_queries.sql
-- Phu trach: Khanh (CLO3 - Lap trinh CSDL)
-- Noi dung: Demo Function, Trigger, Procedure, View & Truy van phuc tap
-- =====================================================================

-- =====================================================================
-- PHAN 1: DEMO VIEW (v_hotel_revenue)
-- =====================================================================
-- 1.1 Xem bao cao doanh thu tong hop theo tung khach san
SELECT * FROM v_hotel_revenue
ORDER BY total_revenue DESC;


-- =====================================================================
-- PHAN 2: DEMO FUNCTION (fn_calculate_booking_price)
-- =====================================================================
-- 2.1 Tinh thu gia phong so 1 (500.000/dem) trong 4 dem [10/11 -> 14/11)
SELECT fn_calculate_booking_price(1, '[2026-11-10, 2026-11-14)'::DATERANGE) AS gia_du_kien;

-- 2.2 Test truong hop loi: truyen phong khong ton tai (bo comment de test)
-- SELECT fn_calculate_booking_price(999, '[2026-11-10, 2026-11-12)'::DATERANGE);


-- =====================================================================
-- PHAN 3: KICH BAN DEMO TRIGGER TINH TIEN (before_booking_save)
-- =====================================================================
-- Muc tieu: Chung minh du nguoi dung co tinh nhap sai total_price (vd: 1 VND)
-- thi Trigger o tang CSDL van tu dong tinh lai dung theo: gia_phong * so_dem.

-- Buoc 1: INSERT don moi voi total_price CO TINH NHAP SAI = 1
-- (Phong 2 co gia 800.000/dem, o 3 dem tu 2026-12-01 den 2026-12-04 => dung phai la 2.400.000)
INSERT INTO bookings (user_id, room_id, stay_dates, total_price, status)
VALUES (2, 2, '[2026-12-01, 2026-12-04)', 1, 'confirmed')
RETURNING id, room_id, stay_dates, total_price, status;
-- -> Ky vong: total_price tu dong bi ghi de thanh 2400000.00

-- Buoc 2: UPDATE doi ngay o tu 3 dem thanh 5 dem (2026-12-01 -> 2026-12-06)
-- (Dung: 800.000 * 5 = 4.000.000)
UPDATE bookings
SET stay_dates = '[2026-12-01, 2026-12-06)'
WHERE user_id = 2 AND room_id = 2 AND stay_dates = '[2026-12-01, 2026-12-04)'
RETURNING id, room_id, stay_dates, total_price, status;
-- -> Ky vong: Trigger tu dong cap nhat total_price thanh 4000000.00


-- =====================================================================
-- PHAN 4: KICH BAN DEMO HUY DON (sp_cancel_booking) & CHONG TRUNG NGAY
-- =====================================================================
-- Muc tieu:
--   1. Rang buoc EXCLUDE chan dat trung ngay khi don chua bi huy.
--   2. Sau khi goi sp_cancel_booking, don chuyen sang 'cancelled' -> phong duoc giai phong.

-- Buoc 1: Thu dat trung ngay voi don vua tao o Phan 3 (bo comment de thay bao loi EXCLUDE)
-- INSERT INTO bookings (user_id, room_id, stay_dates, total_price, status)
-- VALUES (2, 2, '[2026-12-02, 2026-12-05)', 100, 'confirmed');
-- -> Ky vong loi: conflicting key value violates exclusion constraint "no_overlapping_bookings"

-- Buoc 2: Xem ID don vua tao de chuan bi huy
SELECT id, room_id, stay_dates, total_price, status
FROM bookings
WHERE room_id = 2 AND stay_dates = '[2026-12-01, 2026-12-06)';

-- Buoc 3: Goi Stored Procedure de huy don (thay <id_don_vua_tao> bang ID thuc te, thuong la 7)
CALL sp_cancel_booking(7);

-- Buoc 4: Kiem tra lai trang thai don sau khi huy
SELECT id, room_id, stay_dates, total_price, status
FROM bookings
WHERE id = 7;
-- -> Ky vong: status = 'cancelled'

-- Buoc 5: Test huy lai don da huy (bo comment de thay RAISE EXCEPTION bao loi)
-- CALL sp_cancel_booking(7);

-- Buoc 6: Kiem tra lai doanh thu qua View (don da huy se khong cong vao total_revenue)
SELECT * FROM v_hotel_revenue;

-- Don dep du lieu test (neu muon DB sach nhu ban dau sau khi demo xong)
-- DELETE FROM bookings WHERE id = 7;


-- =====================================================================
-- PHAN 5: CAC TRUY VAN PHUC TAP (CLO3 - Complex Queries)
-- =====================================================================

-- 5.1 Tim cac phong DANG TRONG trong khoang ngay [2026-06-16, 2026-06-19)
-- (Su dung Subquery NOT EXISTS + toan tu chong lan DATERANGE "&&")
SELECT
    h.name AS ten_khach_san,
    r.id AS room_id,
    r.room_number AS so_phong,
    r.type AS loai_phong,
    r.price_per_night AS gia_mot_dem
FROM rooms r
JOIN hotels h ON h.id = r.hotel_id
WHERE NOT EXISTS (
    SELECT 1
    FROM bookings b
    WHERE b.room_id = r.id
      AND b.status <> 'cancelled'
      AND b.stay_dates && '[2026-06-16, 2026-06-19)'::DATERANGE
)
ORDER BY h.id, r.room_number;

-- 5.2 Thong ke doanh thu theo tung thang trong nam 2026 (JOIN + GROUP BY + DATE_TRUNC)
SELECT
    TO_CHAR(DATE_TRUNC('month', lower(b.stay_dates)), 'YYYY-MM') AS thang,
    COUNT(b.id) AS so_don_confirmed,
    SUM(upper(b.stay_dates) - lower(b.stay_dates)) AS tong_so_dem,
    SUM(b.total_price) AS doanh_thu_thang
FROM bookings b
WHERE b.status = 'confirmed'
GROUP BY DATE_TRUNC('month', lower(b.stay_dates))
ORDER BY thang;

-- 5.3 Xep hang cac phong co doanh thu cao nhat trong tung khach san
-- (Su dung Window Function: DENSE_RANK() OVER PARTITION BY)
SELECT
    h.name AS ten_khach_san,
    r.room_number AS so_phong,
    r.type AS loai_phong,
    COALESCE(SUM(b.total_price) FILTER (WHERE b.status = 'confirmed'), 0) AS doanh_thu_phong,
    DENSE_RANK() OVER (
        PARTITION BY h.id
        ORDER BY COALESCE(SUM(b.total_price) FILTER (WHERE b.status = 'confirmed'), 0) DESC
    ) AS hang_doanh_thu
FROM hotels h
JOIN rooms r ON r.hotel_id = h.id
LEFT JOIN bookings b ON b.room_id = r.id
GROUP BY h.id, h.name, r.room_number, r.type
ORDER BY h.id, hang_doanh_thu;

-- 5.4 Thong ke doanh thu trung binh theo loai phong (GROUP BY + HAVING)
SELECT
    r.type AS loai_phong,
    COUNT(b.id) AS so_luot_dat,
    ROUND(AVG(b.total_price), 2) AS gia_tri_don_trung_binh,
    SUM(b.total_price) AS tong_doanh_thu
FROM rooms r
JOIN bookings b ON b.room_id = r.id
WHERE b.status = 'confirmed'
GROUP BY r.type
HAVING SUM(b.total_price) > 3000000
ORDER BY tong_doanh_thu DESC;

-- 5.5 Liet ke chi tiet tat ca don dat phong kem thong tin khach hang, phong va so dem
SELECT
    b.id AS ma_don,
    u.full_name AS khach_hang,
    h.name AS khach_san,
    r.room_number AS so_phong,
    lower(b.stay_dates) AS ngay_nhan,
    upper(b.stay_dates) AS ngay_tra,
    (upper(b.stay_dates) - lower(b.stay_dates)) AS so_dem,
    b.total_price AS tong_tien,
    b.status AS trang_thai
FROM bookings b
JOIN users u  ON u.id = b.user_id
JOIN rooms r  ON r.id = b.room_id
JOIN hotels h ON h.id = r.hotel_id
ORDER BY b.created_at DESC;
