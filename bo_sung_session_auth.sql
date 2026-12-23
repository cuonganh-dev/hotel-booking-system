-- Chạy SAU database.sql. Chạy nhiều lần vẫn an toàn.

-- 1. Chặn đặt phòng cho ngày trong quá khứ
CREATE OR REPLACE FUNCTION trg_check_past_dates() RETURNS TRIGGER AS $$
BEGIN
    IF lower(NEW.stay_dates) < CURRENT_DATE THEN
        RAISE EXCEPTION 'Không thể đặt phòng cho ngày trong quá khứ (nhận phòng: %)', lower(NEW.stay_dates);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS before_booking_check_dates ON bookings;
CREATE TRIGGER before_booking_check_dates
BEFORE INSERT OR UPDATE OF stay_dates ON bookings
FOR EACH ROW EXECUTE FUNCTION trg_check_past_dates();

-- 2. Chặn hủy đơn khi đã đến hoặc qua ngày nhận phòng
CREATE OR REPLACE FUNCTION trg_block_late_cancel() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled'
       AND lower(NEW.stay_dates) <= CURRENT_DATE THEN
        RAISE EXCEPTION 'Không thể hủy đơn #% vì đã đến/quá ngày nhận phòng (%)', NEW.id, lower(NEW.stay_dates);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS before_booking_cancel_check ON bookings;
CREATE TRIGGER before_booking_cancel_check
BEFORE UPDATE OF status ON bookings
FOR EACH ROW EXECUTE FUNCTION trg_block_late_cancel();

-- 3. Khách chỉ hủy được đơn của chính mình
CREATE OR REPLACE PROCEDURE sp_customer_cancel_booking(p_booking_id INT, p_user_id INT)
LANGUAGE plpgsql AS $$
DECLARE
    v_owner INT;
    v_status VARCHAR(50);
BEGIN
    SELECT user_id, status INTO v_owner, v_status
    FROM bookings WHERE id = p_booking_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Không tìm thấy đơn #%', p_booking_id;
    END IF;
    IF v_owner <> p_user_id THEN
        RAISE EXCEPTION 'Không có quyền hủy đơn của người khác!';
    END IF;
    IF v_status = 'cancelled' THEN
        RAISE EXCEPTION 'Đơn #% đã được hủy trước đó', p_booking_id;
    END IF;
    UPDATE bookings SET status = 'cancelled' WHERE id = p_booking_id;
END;
$$;
