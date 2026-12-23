-- Them 2 khach san mau va 6 phong. Chay SAU database.sql.
-- Chay nhieu lan van an toan: khach san/phong da co thi bo qua, khong sua hay xoa du lieu cu.
BEGIN;

INSERT INTO hotels (name, address)
SELECT v.name, v.address
FROM (VALUES
    ('Khách sạn Thông Xanh', '12 Trần Hưng Đạo, Đà Lạt'),
    ('Khách sạn Phố Cổ',     '36 Hàng Bạc, Hà Nội')
) AS v(name, address)
WHERE NOT EXISTS (SELECT 1 FROM hotels h WHERE h.name = v.name);

INSERT INTO rooms (hotel_id, room_number, type, price_per_night)
SELECT h.id, v.room_number, v.type, v.price
FROM (VALUES
    ('Khách sạn Thông Xanh', '101', 'single',  550000),
    ('Khách sạn Thông Xanh', '102', 'double',  850000),
    ('Khách sạn Thông Xanh', '201', 'suite',  1600000),
    ('Khách sạn Phố Cổ',     '101', 'single',  650000),
    ('Khách sạn Phố Cổ',     '102', 'double',  950000),
    ('Khách sạn Phố Cổ',     '201', 'suite',  1700000)
) AS v(hotel_name, room_number, type, price)
JOIN hotels h ON h.name = v.hotel_name
ON CONFLICT (hotel_id, room_number) DO NOTHING;

COMMIT;

-- Kiem tra: moi khach san co bao nhieu phong
SELECT h.id, h.name, COUNT(r.id) AS so_phong
FROM hotels h LEFT JOIN rooms r ON r.hotel_id = h.id
GROUP BY h.id, h.name ORDER BY h.id;
