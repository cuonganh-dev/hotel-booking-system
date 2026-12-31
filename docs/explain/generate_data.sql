/*
  HIEN - DU LIEU KIEM THU HIEU NANG
  Chay tren DATABASE THU NGHIEM RIENG, khong chay tren database dang demo.
  Script nay tao them:
    - 1.000 users
    - 100 hotels
    - 10.000 rooms
    - 100.000 bookings

  Yeu cau: da chay database.sql truoc do.
  Luu y: chi chay mot lan tren database thu nghiem sach.
*/
BEGIN;

-- Chặn chạy nhầm database hoặc chạy lần hai.
DO $$
BEGIN
    IF current_database() <> 'hotel_demo_perf' THEN
        RAISE EXCEPTION 'Chỉ được chạy trên database hotel_demo_perf';
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE email = 'perf_user_1@example.test') THEN
        RAISE EXCEPTION 'Dữ liệu kiểm thử đã được tạo, không chạy lại';
    END IF;
END $$;

-- 1. Tao 1.000 tai khoan kiem thu va luu mapping ID.
CREATE TEMP TABLE test_users (
    row_no INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL
) ON COMMIT PRESERVE ROWS;

WITH inserted AS (
    INSERT INTO users (email, full_name, role, password_hash)
    SELECT
        'perf_user_' || g || '@example.test',
        'Performance User ' || g,
        'customer',
        'test-only-password-hash'
    FROM generate_series(1, 1000) AS g
    RETURNING id, email
)
INSERT INTO test_users(row_no, user_id)
SELECT
    substring(email from 'perf_user_([0-9]+)')::INTEGER,
    id
FROM inserted;

-- 2. Tao 100 khach san.
CREATE TEMP TABLE test_hotels (
    row_no INTEGER PRIMARY KEY,
    hotel_id INTEGER NOT NULL
) ON COMMIT PRESERVE ROWS;

WITH inserted AS (
    INSERT INTO hotels(name, address)
    SELECT
        'PERF_TEST_HOTEL_' || g,
        'Dia chi kiem thu ' || g
    FROM generate_series(1, 100) AS g
    RETURNING id, name
)
INSERT INTO test_hotels(row_no, hotel_id)
SELECT
    substring(name from 'PERF_TEST_HOTEL_([0-9]+)')::INTEGER,
    id
FROM inserted;

-- 3. Tao 10.000 phong, 100 phong moi khach san.
CREATE TEMP TABLE test_rooms (
    row_no INTEGER PRIMARY KEY,
    room_id INTEGER NOT NULL
) ON COMMIT PRESERVE ROWS;

WITH source_rows AS (
    SELECT
        g AS row_no,
        ((g - 1) / 100 + 1)::INTEGER AS hotel_no,
        ((g - 1) % 100 + 1)::INTEGER AS room_no
    FROM generate_series(1, 10000) AS g
),
inserted AS (
    INSERT INTO rooms(hotel_id, room_number, type, price_per_night)
    SELECT
        h.hotel_id,
        'P' || LPAD(s.room_no::TEXT, 3, '0'),
        CASE s.room_no % 3
            WHEN 0 THEN 'single'
            WHEN 1 THEN 'double'
            ELSE 'suite'
        END,
        CASE s.room_no % 3
            WHEN 0 THEN 500000
            WHEN 1 THEN 800000
            ELSE 1500000
        END
    FROM source_rows s
    JOIN test_hotels h ON h.row_no = s.hotel_no
    RETURNING id, room_number, hotel_id
)
INSERT INTO test_rooms(row_no, room_id)
SELECT
    ((h.row_no - 1) * 100) + substring(i.room_number from '[0-9]+')::INTEGER,
    i.id
FROM inserted i
JOIN test_hotels h ON h.hotel_id = i.hotel_id;

-- 4. Tao 100.000 don dat phong.
-- Moi phong co 10 don, moi don cach don truoc 10 ngay,
-- do dai moi dot luu tru 3 ngay => khong vi pham EXCLUSION CONSTRAINT.
INSERT INTO bookings(user_id, room_id, stay_dates, total_price, status, created_at)
SELECT
    u.user_id,
    r.room_id,
    daterange(
        DATE '2030-01-01' + (((g - 1) % 10) * 10)::INTEGER,
        DATE '2030-01-01' + (((g - 1) % 10) * 10 + 3)::INTEGER,
        '[)'
    ),
    1, -- Trigger before_booking_save se tinh lai gia theo phong va so dem.
    CASE (g % 3)
        WHEN 0 THEN 'confirmed'
        WHEN 1 THEN 'pending'
        ELSE 'cancelled'
    END,
    TIMESTAMP '2029-01-01 00:00:00' + (g * INTERVAL '1 minute')
FROM generate_series(1, 100000) AS g
JOIN test_users u ON u.row_no = ((g - 1) % 1000) + 1
JOIN test_rooms r ON r.row_no = ((g - 1) / 10) + 1;

ANALYZE users;
ANALYZE hotels;
ANALYZE rooms;
ANALYZE bookings;

COMMIT;

-- 5. Kiem tra so luong du lieu vua tao.
SELECT 'users' AS table_name, COUNT(*) AS test_rows
FROM users WHERE email LIKE 'perf_user_%@example.test'
UNION ALL
SELECT 'hotels', COUNT(*) FROM hotels WHERE name LIKE 'PERF_TEST_HOTEL_%'
UNION ALL
SELECT 'rooms', COUNT(*) FROM rooms WHERE room_number LIKE 'P%'
UNION ALL
SELECT 'bookings', COUNT(*)
FROM bookings b
JOIN rooms r ON r.id = b.room_id
JOIN hotels h ON h.id = r.hotel_id
WHERE h.name LIKE 'PERF_TEST_HOTEL_%';
