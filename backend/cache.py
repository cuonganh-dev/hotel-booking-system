# Kết nối Redis Cache-Aside và các hàm xóa cache an toàn
import redis


def setup_connection(conn):
    """Tắt tự ghi file RDB để tránh lỗi MISCONF trên Redis Windows khi chỉ dùng làm cache."""
    conn.on_connect()
    conn.send_command("CONFIG", "SET", "save", "")
    conn.read_response()


try:
    redis_client = redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True,
        protocol=2,
        socket_connect_timeout=1,
        socket_timeout=1,
        redis_connect_func=setup_connection,
    )
    redis_client.ping()
    print("✅ [REDIS] Kết nối Redis Cache thành công (localhost:6379)")
except Exception as e:
    redis_client = None
    print(f"⚠️ [REDIS] Không kết nối được Redis, hệ thống chạy trực tiếp PostgreSQL: {e}")


def get_redis_client():
    return redis_client


def _delete_by_patterns(*patterns):
    if not redis_client:
        return
    try:
        for pattern in patterns:
            keys = list(redis_client.scan_iter(match=pattern))
            if keys:
                redis_client.delete(*keys)
    except Exception as e:
        print(f"⚠️ [REDIS] Lỗi xóa cache: {e}")


def clear_rooms_cache():
    """Xóa cache danh sách phòng trống."""
    _delete_by_patterns("phong_trong:*")


def clear_booking_cache(dat_phong_id=None):
    """Xóa cache phòng trống và cache chi tiết đơn đặt phòng."""
    _delete_by_patterns("phong_trong:*", "dat_phong:*")
    if redis_client and dat_phong_id is not None:
        try:
            redis_client.delete(f"dat_phong:{dat_phong_id}:chi_tiet")
        except Exception as e:
            print(f"⚠️ [REDIS] Lỗi xóa cache đơn #{dat_phong_id}: {e}")
