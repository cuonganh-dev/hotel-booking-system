# Kịch bản kiểm thử đầy đủ API (11 bảng tiếng Việt không dấu, 3 vai trò)
# Chạy khi Flask API đang chạy: python tests/test_api.py
import sys
import requests

BASE = "http://127.0.0.1:5000"


def check(name, res, expected_status):
    ok = res.status_code == expected_status
    icon = "PASS" if ok else "FAIL"
    try:
        body = res.json()
    except ValueError:
        body = res.text
    print(f"[{icon}] {name}: HTTP {res.status_code} (mong đợi {expected_status}) -> {body}")
    return ok, body


def main():
    all_ok = True
    s_khach = requests.Session()
    s_nv = requests.Session()

    # 1. Đăng nhập khách hàng
    ok, _ = check(
        "1. Đăng nhập khach_hang",
        s_khach.post(f"{BASE}/api/dang-nhap", json={"email": "khach@gmail.com", "mat_khau": "123"}),
        200,
    )
    all_ok &= ok

    # 2. Xem danh mục khách sạn, dịch vụ & tìm phòng trống (lần 1 MISS, lần 2 HIT nếu có Redis)
    ok, _ = check("2a. Danh sách khách sạn", s_khach.get(f"{BASE}/api/khach-san"), 200)
    all_ok &= ok
    ok, _ = check("2b. Danh sách dịch vụ", s_khach.get(f"{BASE}/api/dich-vu"), 200)
    all_ok &= ok
    ok, _ = check(
        "2c. Tìm phòng trống (lần 1)",
        s_khach.get(f"{BASE}/api/phong/trong", params={"ngay_nhan": "2027-10-01", "ngay_tra": "2027-10-05"}),
        200,
    )
    all_ok &= ok
    ok, _ = check(
        "2d. Tìm phòng trống (lần 2 - kiểm tra cache)",
        s_khach.get(f"{BASE}/api/phong/trong", params={"ngay_nhan": "2027-10-01", "ngay_tra": "2027-10-05"}),
        200,
    )
    all_ok &= ok

    # 3. Đặt phòng hợp lệ (4 đêm x 500k = 2.000.000)
    ok, body1 = check(
        "3. Đặt phòng hợp lệ (2027-10-01 -> 2027-10-05)",
        s_khach.post(f"{BASE}/api/dat-phong", json={"phong_id": 1, "ngay_nhan": "2027-10-01", "ngay_tra": "2027-10-05"}),
        201,
    )
    all_ok &= ok
    dp_id = body1.get("dat_phong_id") if isinstance(body1, dict) else None

    # 4. Đặt trùng ngày -> phải bị chặn 409 (ExclusionViolation)
    ok, _ = check(
        "4. Đặt trùng ngày (2027-10-03 -> 2027-10-07)",
        s_khach.post(f"{BASE}/api/dat-phong", json={"phong_id": 1, "ngay_nhan": "2027-10-03", "ngay_tra": "2027-10-07"}),
        409,
    )
    all_ok &= ok

    # 5. Đặt nối tiếp ngày trả phòng [) -> phải thành công 201
    ok, _ = check(
        "5. Đặt nối tiếp ngày trả phòng [) (2027-10-05 -> 2027-10-08)",
        s_khach.post(f"{BASE}/api/dat-phong", json={"phong_id": 1, "ngay_nhan": "2027-10-05", "ngay_tra": "2027-10-08"}),
        201,
    )
    all_ok &= ok

    if dp_id:
        # 6. Khách tự thêm dịch vụ và xem chi tiết + lịch sử trạng thái
        ok, _ = check(
            "6a. Thêm dịch vụ vào đơn",
            s_khach.post(f"{BASE}/api/dat-phong/{dp_id}/dich-vu", json={"dich_vu_id": 1, "so_luong": 2}),
            201,
        )
        all_ok &= ok
        ok, _ = check(
            "6b. Khách tự gửi da_thanh_toan (phải bị chặn 403)",
            s_khach.post(
                f"{BASE}/api/dat-phong/{dp_id}/thanh-toan",
                json={"so_tien": 2000000, "phuong_thuc": "chuyen_khoan", "trang_thai": "da_thanh_toan"},
            ),
            403,
        )
        all_ok &= ok
        ok, _ = check(
            "6c. Xem chi tiết đơn + dịch vụ + lịch sử",
            s_khach.get(f"{BASE}/api/dat-phong/{dp_id}/chi-tiet"),
            200,
        )
        all_ok &= ok

    # 7. Đăng nhập nhân viên -> duyệt đơn, thanh toán lần 1 (201) và lần 2 (409)
    ok, _ = check(
        "7a. Đăng nhập nhan_vien",
        s_nv.post(f"{BASE}/api/dang-nhap", json={"email": "staff@hotel.com", "mat_khau": "123"}),
        200,
    )
    all_ok &= ok

    if dp_id:
        ok, _ = check(
            "7b. Nhân viên duyệt đơn sang da_xac_nhan",
            s_nv.patch(f"{BASE}/api/dat-phong/{dp_id}/trang-thai", json={"trang_thai": "da_xac_nhan"}),
            200,
        )
        all_ok &= ok
        ok, _ = check(
            "7c. Thanh toán da_thanh_toan lần 1",
            s_nv.post(
                f"{BASE}/api/dat-phong/{dp_id}/thanh-toan",
                json={"so_tien": 2000000, "phuong_thuc": "chuyen_khoan", "trang_thai": "da_thanh_toan"},
            ),
            201,
        )
        all_ok &= ok
        ok, _ = check(
            "7d. Thanh toán da_thanh_toan lần 2 (phải bị chặn 409)",
            s_nv.post(
                f"{BASE}/api/dat-phong/{dp_id}/thanh-toan",
                json={"so_tien": 2000000, "phuong_thuc": "tien_mat", "trang_thai": "da_thanh_toan"},
            ),
            409,
        )
        all_ok &= ok

    # 8. Bảo trì phòng vs đặt phòng (trigger 2 chiều)
    ok, _ = check(
        "8a. Tạo lịch bảo trì trùng đơn đặt phòng (phải bị chặn 409)",
        s_nv.post(
            f"{BASE}/api/bao-tri",
            json={"phong_id": 1, "ngay_bat_dau": "2027-10-02", "ngay_ket_thuc": "2027-10-04", "ly_do": "Test trung don"},
        ),
        409,
    )
    all_ok &= ok
    ok, _ = check(
        "8b. Tạo lịch bảo trì vào ngày trống (2027-11-01 -> 2027-11-05)",
        s_nv.post(
            f"{BASE}/api/bao-tri",
            json={"phong_id": 1, "ngay_bat_dau": "2027-11-01", "ngay_ket_thuc": "2027-11-05", "ly_do": "Bao tri test"},
        ),
        201,
    )
    all_ok &= ok
    ok, _ = check(
        "8c. Đặt phòng đè lên lịch bảo trì (phải bị chặn 409)",
        s_khach.post(f"{BASE}/api/dat-phong", json={"phong_id": 1, "ngay_nhan": "2027-11-02", "ngay_tra": "2027-11-04"}),
        409,
    )
    all_ok &= ok

    print("\n=== KẾT LUẬN:", "TẤT CẢ PASS" if all_ok else "CÓ TEST FAIL", "===")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
