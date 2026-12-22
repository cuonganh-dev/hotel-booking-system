/*
  Chay SAU benchmark_before.sql tren cung database.
  Tao lai dung index da duoc khai bao trong database.sql.
*/
DO $$
BEGIN
    IF current_database() <> 'hotel_demo_perf' THEN
        RAISE EXCEPTION 'Chỉ được chạy trên database hotel_demo_perf';
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_bookings_user_status
ON bookings(user_id, status);

ANALYZE bookings;

-- Phai giu nguyen truy van de so sanh cong bang.
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT id, user_id, status, created_at
FROM bookings
WHERE user_id = (
    SELECT id FROM users
    WHERE email = 'perf_user_500@example.test'
)
AND status = 'confirmed';
