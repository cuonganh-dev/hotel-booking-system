/*
  Chay tren database kiem thu sau generate_data.sql.
  File nay go bo index phuc vu truy van benchmark de do duong co so.
*/
DO $$
BEGIN
    IF current_database() <> 'hotel_demo_perf' THEN
        RAISE EXCEPTION 'Chỉ được chạy trên database hotel_demo_perf';
    END IF;
END $$;

DROP INDEX IF EXISTS idx_bookings_user_status;
ANALYZE bookings;

-- Chon user kiem thu co nhieu don.
-- Ghi lai Execution Time, Planning Time, scan type va buffers.
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT id, user_id, status, created_at
FROM bookings
WHERE user_id = (
    SELECT id FROM users
    WHERE email = 'perf_user_500@example.test'
)
AND status = 'confirmed';
