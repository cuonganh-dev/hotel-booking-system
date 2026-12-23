# Kết nối Redis và xóa cache danh sách phòng trống
import redis

try:
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    redis_client.ping()
    print("✅ [REDIS] Kết nối Redis Cache thành công (localhost:6379)")
except Exception as e:
    redis_client = None
    print(f"⚠️ [REDIS] Không thể kết nối Redis, hệ thống sẽ chạy trực tiếp qua PostgreSQL: {e}")


def clear_rooms_cache():
    if not redis_client:
        return
    try:
        keys = redis_client.keys("available_rooms:*")
        if keys:
            redis_client.delete(*keys)
    except Exception as e:
        print(f"⚠️ [REDIS] Lỗi xóa cache: {e}")
