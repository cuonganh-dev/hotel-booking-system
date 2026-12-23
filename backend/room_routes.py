# API tìm phòng trống (có dùng cache Redis)
import json
import time
from flask import Blueprint, request, jsonify
from backend.cache import redis_client
from db import get_db_connection

room_bp = Blueprint('rooms', __name__)


# 4. Tìm phòng trống (Cache-Aside, TTL 60s) - công khai
@room_bp.route('/api/rooms/available', methods=['GET'])
def get_available_rooms():
    check_in = request.args.get('check_in')
    check_out = request.args.get('check_out')
    if not check_in or not check_out:
        return jsonify({"error": "Thiếu tham số check_in hoặc check_out"}), 400

    start_time = time.perf_counter()
    cache_key = f"available_rooms:{check_in}:{check_out}"

    if redis_client:
        try:
            cached_data = redis_client.get(cache_key)
            if cached_data:
                elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
                return jsonify({
                    "source": "Redis Cache (CACHE HIT)",
                    "response_time_ms": elapsed_ms,
                    "data": json.loads(cached_data)
                }), 200
        except Exception as e:
            print(f"⚠️ [REDIS] Lỗi đọc cache: {e}")

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT r.id, h.name, r.room_number, r.type, r.price_per_night
            FROM rooms r
            JOIN hotels h ON r.hotel_id = h.id
            WHERE r.id NOT IN (
                SELECT b.room_id FROM bookings b
                WHERE b.status <> 'cancelled'
                  AND b.stay_dates && daterange(%s, %s, '[)')
            )
            ORDER BY r.id;
        """, (check_in, check_out))
        rows = cur.fetchall()
        cur.close()

        rooms = [{"id": r[0], "hotel_name": r[1], "room_number": r[2],
                  "type": r[3], "price_per_night": float(r[4])} for r in rows]

        if redis_client:
            try:
                redis_client.setex(cache_key, 60, json.dumps(rooms))
            except Exception as e:
                print(f"⚠️ [REDIS] Lỗi ghi cache: {e}")

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return jsonify({
            "source": "PostgreSQL (CACHE MISS)",
            "response_time_ms": elapsed_ms,
            "data": rooms
        }), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {str(e)}"}), 500
    finally:
        if conn:
            conn.close()
