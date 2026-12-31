# API tìm phòng trống (loại trừ cả đơn đặt phòng lẫn lịch bảo trì, có Redis Cache-Aside)
import json
import time
from datetime import date
from flask import Blueprint, jsonify, request
from backend.cache import redis_client
from backend.db import get_pg_conn

room_bp = Blueprint("phong", __name__)


@room_bp.get("/api/phong/trong")
def tim_phong_trong():
    ngay_nhan_str = request.args.get("ngay_nhan")
    ngay_tra_str = request.args.get("ngay_tra")
    if not ngay_nhan_str or not ngay_tra_str:
        return jsonify({"error": "Thiếu tham số ngay_nhan hoặc ngay_tra"}), 400

    try:
        ngay_nhan = date.fromisoformat(ngay_nhan_str)
        ngay_tra = date.fromisoformat(ngay_tra_str)
    except ValueError:
        return jsonify({"error": "Định dạng ngày phải là YYYY-MM-DD"}), 400

    if ngay_nhan >= ngay_tra:
        return jsonify({"error": "Ngày trả phòng phải sau ngày nhận phòng ít nhất 1 ngày!"}), 400

    start_time = time.perf_counter()
    cache_key = f"phong_trong:{ngay_nhan_str}:{ngay_tra_str}"

    if redis_client:
        try:
            cached_data = redis_client.get(cache_key)
            if cached_data:
                elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
                return jsonify(
                    {
                        "nguon": "Redis Cache (CACHE HIT)",
                        "thoi_gian_phan_hoi_ms": elapsed_ms,
                        "data": json.loads(cached_data),
                    }
                ), 200
        except Exception as e:
            print(f"⚠️ [REDIS] Lỗi đọc cache: {e}")

    sql = """
        SELECT
            p.id,
            ks.ten AS ten_khach_san,
            p.so_phong,
            p.loai_phong,
            p.gia_moi_dem,
            COALESCE(
                array_agg(tn.ten ORDER BY tn.ten) FILTER (WHERE tn.ten IS NOT NULL),
                '{}'
            ) AS tien_nghi
        FROM phong p
        JOIN khach_san ks ON p.khach_san_id = ks.id
        LEFT JOIN phong_tien_nghi ptn ON p.id = ptn.phong_id
        LEFT JOIN tien_nghi tn ON ptn.tien_nghi_id = tn.id
        WHERE p.id NOT IN (
            SELECT dp.phong_id
            FROM dat_phong dp
            WHERE dp.trang_thai <> 'da_huy'
              AND dp.khoang_thoi_gian && daterange(%s::date, %s::date, '[)')
        )
          AND p.id NOT IN (
            SELECT bt.phong_id
            FROM bao_tri_phong bt
            WHERE bt.khoang_bao_tri && daterange(%s::date, %s::date, '[)')
        )
        GROUP BY p.id, ks.ten, p.so_phong, p.loai_phong, p.gia_moi_dem
        ORDER BY p.id;
    """
    try:
        with get_pg_conn() as conn, conn.cursor() as cur:
            cur.execute(sql, (ngay_nhan_str, ngay_tra_str, ngay_nhan_str, ngay_tra_str))
            rows = cur.fetchall()

        danh_sach_phong = [
            {
                "id": r[0],
                "ten_khach_san": r[1],
                "so_phong": r[2],
                "loai_phong": r[3],
                "gia_moi_dem": float(r[4]),
                "tien_nghi": list(r[5]) if r[5] else [],
            }
            for r in rows
        ]

        if redis_client:
            try:
                redis_client.setex(cache_key, 60, json.dumps(danh_sach_phong))
            except Exception as e:
                print(f"⚠️ [REDIS] Lỗi ghi cache: {e}")

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return jsonify(
            {
                "nguon": "PostgreSQL (CACHE MISS)",
                "thoi_gian_phan_hoi_ms": elapsed_ms,
                "data": danh_sach_phong,
            }
        ), 200
    except Exception as e:
        return jsonify({"error": f"Lỗi hệ thống: {e}"}), 500
