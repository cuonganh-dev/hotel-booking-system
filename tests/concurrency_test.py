# Kiểm thử đồng thời: 10 khách hàng đặt cùng 1 phòng tại cùng một thời điểm
# Chạy khi Flask API đang chạy: python tests/concurrency_test.py
import sys
from concurrent.futures import ThreadPoolExecutor
import requests

BASE = "http://127.0.0.1:5000"


def main():
    login = requests.post(
        f"{BASE}/api/dang-nhap",
        json={"email": "khach@gmail.com", "mat_khau": "123"},
        timeout=10,
    )
    if login.status_code != 200:
        print(f"Đăng nhập thất bại: HTTP {login.status_code} -> {login.text}")
        sys.exit(1)

    cookies = login.cookies.get_dict()

    def dat_phong(person_id):
        payload = {
            "phong_id": 2,
            "ngay_nhan": "2027-12-24",
            "ngay_tra": "2027-12-27",
        }
        with requests.Session() as s:
            s.cookies.update(cookies)
            res = s.post(f"{BASE}/api/dat-phong", json=payload, timeout=30)
        return res.status_code, f"Khách #{person_id:02d} -> HTTP {res.status_code}: {res.json()}"

    print("=== TEST 10 NGƯỜI ĐẶT TRÙNG 1 PHÒNG CÙNG 1 THỜI ĐIỂM ===")
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(dat_phong, range(1, 11)))

    codes = []
    for code, line in results:
        codes.append(code)
        print(line)

    win = codes.count(201)
    blocked = codes.count(409)
    print(f"\nTổng kết: {win} thành công (201) | {blocked} bị chặn trùng lịch (409)")
    sys.exit(0 if (win == 1 and blocked == 9) else 1)


if __name__ == "__main__":
    main()
