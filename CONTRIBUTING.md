# Hướng dẫn Đóng góp & Làm việc nhóm (Contributing Guidelines)

Tài liệu quy định phân công, quy trình quản lý mã nguồn bằng Git/GitHub, quy ước commit
và cách phối hợp làm việc nhóm cho đồ án **DT07 - Hệ thống Quản lý Đặt phòng Khách sạn**
(môn Đồ án Cơ sở dữ liệu, University of Transport Technology).

## 1. Phân công vai trò

| Thành viên | Vai trò | Phụ trách chính | Thư mục / file riêng |
| --- | --- | --- | --- |
| Nhóm trưởng | Trưởng nhóm / Tích hợp / Ứng dụng | Đặc tả yêu cầu, quản lý tiến độ (GitHub Projects), giữ `database.sql` và mã ứng dụng, sửa lỗi phân quyền theo đề xuất, tổng hợp báo cáo, demo chính | `database.sql`, `bo_sung_session_auth.sql`, `db/them_khach_san.sql`, `app.py`, `db.py`, `dashboard.py`, `backend/`, `frontend/`, `README.md` |
| Minh | Thiết kế CSDL (CLO1, CLO2) | Vẽ ERD, chứng minh chuẩn hóa 3NF, giải thích các thuộc tính dẫn xuất (vd `total_price`) | `docs/ERD.png`, `docs/3NF.md` |
| Khánh | Lập trình CSDL (CLO3) | View, function, trigger, procedure, truy vấn phức tạp, kịch bản demo trigger tính tiền và hủy đơn | `db/demo_queries.sql` |
| Khang | Ứng dụng và kiểm thử (CLO6) | Cài đặt và chạy ứng dụng, chạy `test_api.py` và `concurrency_test.py`, viết hướng dẫn cài đặt | `docs/SETUP.md` |
| Hiền | Hiệu năng và sao lưu (CLO4, CLO5) | Sinh dữ liệu lớn, index, `EXPLAIN ANALYZE` trước/sau, thực hiện backup và restore | `docs/explain/`, `docs/backup.md` |
| Minh Trung | Phân quyền và báo cáo (CLO5, CLO7) | Kiểm tra role và GRANT bằng `SET ROLE`, ghi lại quyền bị từ chối hoặc còn thiếu, làm slide báo cáo từ kết quả của cả nhóm | `db/security_test.sql`, `docs/slide.pptx` |

**Hạn nộp phần việc cá nhân:** 20h tối thứ 3 (22/12/2026). Báo cáo tiến trình giữa kỳ: thứ 4 (23/12/2026).

Mỗi người chỉ tạo và chỉnh sửa file trong phần việc của mình. Nếu phát hiện lỗi ở file của người khác, hãy nhắn cho người đó thay vì tự sửa, để tránh xung đột khi gộp code.

**Quy tắc chung:** vì vấn đáp hỏi từng cá nhân, mọi thành viên phải tự viết được SQL và hiểu toàn bộ lược đồ, kể cả phần của người khác. Cả nhóm tập hỏi đáp chéo trước buổi bảo vệ.

### Cấu trúc thư mục của repo

```text
.
├── app.py                    # điểm khởi động API Flask, gắn các nhóm API trong backend/
├── dashboard.py              # điểm khởi động giao diện Streamlit, gọi các phần trong frontend/
├── db.py                     # kết nối CSDL, đọc cấu hình từ .env
├── backend/                  # code API
│   ├── auth_routes.py        # đăng nhập, đăng xuất (session)
│   ├── room_routes.py        # tìm phòng trống (có cache Redis)
│   ├── booking_routes.py     # đặt phòng, khách hủy đơn, lễ tân/admin đổi trạng thái
│   └── cache.py              # kết nối Redis, xóa cache
├── frontend/                 # code giao diện
│   ├── api_client.py         # gọi API, giữ trạng thái đăng nhập
│   ├── queries.py            # đọc dữ liệu từ CSDL
│   ├── sidebar.py            # thanh bên: đăng nhập, đăng xuất
│   ├── tab_rooms.py          # danh sách phòng trống, đặt phòng
│   ├── tab_my_bookings.py    # đơn của tôi (khách hàng)
│   ├── tab_manage.py         # quản lý đơn (lễ tân, admin)
│   ├── tab_stats.py          # thống kê (admin)
│   └── tab_race_test.py      # test tranh chấp (admin)
├── database.sql              # lược đồ, ràng buộc, view, function, trigger, procedure, phân quyền, dữ liệu mẫu
├── bo_sung_session_auth.sql  # chạy SAU database.sql: chặn ngày quá khứ, chặn hủy muộn, khách tự hủy đơn
├── db/
│   ├── them_khach_san.sql    # thêm 2 khách sạn mẫu (không bắt buộc)
│   ├── demo_queries.sql      # Khánh
│   └── security_test.sql     # Minh Trung
├── docs/
│   ├── ERD.png               # Minh
│   ├── 3NF.md                # Minh
│   ├── SETUP.md              # Khang (chưa có)
│   ├── explain/              # Hiền
│   ├── backup.md             # Hiền
│   └── slide.pptx            # Minh Trung
├── test_api.py               # kiểm thử API (chưa hỗ trợ đăng nhập)
├── concurrency_test.py       # kiểm thử đặt phòng đồng thời (chưa hỗ trợ đăng nhập)
├── backup_hotel.backup       # file sao lưu CSDL
├── hotel_demo_backup.dump    # file sao lưu CSDL
├── requirements.txt
├── run.bat                   # chạy nhanh trên Windows
└── .env.example              # mẫu cấu hình (KHÔNG commit file .env)
```

Code mới (đăng nhập session, `backend/`, `frontend/`) đang nằm trên nhánh `feat/session-auth`,
chưa gộp vào `main`. Một số file trong `db/` và `docs/` của các thành viên hiện mới có trên `main`.

## 2. Công nghệ

- CSDL: PostgreSQL (extension `btree_gist`) + Redis (Cache-Aside, tự xóa cache khi dữ liệu thay đổi).
- Ứng dụng: Python, Flask (API, đăng nhập bằng session), psycopg2, Streamlit (giao diện).
- Ràng buộc chống trùng lịch: `EXCLUDE USING gist` trên (`room_id`, `stay_dates`).

## 3. Cài đặt môi trường cho thành viên mới

1. Cài GitHub Desktop, đăng nhập và clone repository của nhóm.
2. Tạo môi trường ảo và cài thư viện: `pip install -r requirements.txt`.
3. Tạo file `.env` bằng cách sao chép `.env.example`, rồi điền mật khẩu PostgreSQL **của máy bạn**.
   File `.env` chứa mật khẩu nên **tuyệt đối không commit** (đã có trong `.gitignore`).
4. Tạo database trống, chạy `database.sql`, rồi chạy tiếp `bo_sung_session_auth.sql`.
   Muốn có thêm khách sạn mẫu thì chạy `db/them_khach_san.sql`.
5. Bật Redis (`redis-server.exe`). Thiếu Redis thì app vẫn chạy, chỉ không có cache.
6. Mở terminal thứ nhất, chạy `python app.py`.
7. Mở terminal thứ hai, chạy `streamlit run dashboard.py`.

Nên đặt biến môi trường `FLASK_SECRET_KEY` trước khi chạy `app.py` (xem `README.md`).
Nếu không đặt, mỗi lần khởi động lại API thì người dùng phải đăng nhập lại.

## 4. Quy trình làm việc với Git (dành cho người mới)

Giai đoạn hiện tại, cả nhóm làm trực tiếp trên nhánh `main` bằng GitHub Desktop:

1. Mở GitHub Desktop, bấm **Fetch origin / Pull origin** để lấy bản mới nhất **trước khi làm**.
2. Tạo hoặc sửa file trong phần việc của mình.
3. Quay lại GitHub Desktop, tick các file cần nộp, gõ lời nhắn theo quy ước ở mục 5, bấm **Commit to main**.
4. Bấm **Push origin** để đẩy lên GitHub.
5. Nếu báo conflict hoặc lỗi lạ, **dừng lại và nhắn nhóm trưởng**, không tự xử lý.

Nhánh `feat/session-auth` chứa code ứng dụng mới, do nhóm trưởng giữ và gộp vào `main`. Các thành viên khác không tự gộp.

Nhánh `baseline-giua-ky` là bản lưu dự phòng của mốc giữa kỳ, không chỉnh sửa nhánh này.

Sau giữa kỳ, khi cả nhóm đã quen Git, nhóm sẽ chuyển sang quy trình có nhánh riêng:
`feature/<ten-tinh-nang>`, `fix/<ten-loi>`, `docs/<noi-dung>`, rồi tạo Pull Request vào `main`.

## 5. Quy ước viết Commit Message

Dùng tiền tố rõ ràng theo chuẩn Conventional Commits để dễ theo dõi lịch sử thay đổi:

- `feat:` Thêm tính năng mới (VD: `feat: add hotel_admin_role and RBAC grants`)
- `fix:` Sửa lỗi chương trình hoặc CSDL (VD: `fix: prevent admin from creating direct bookings`)
- `docs:` Cập nhật tài liệu, README, CONTRIBUTING (VD: `docs: add ERD and 3NF analysis`)
- `test:` Thêm hoặc cập nhật kịch bản kiểm thử (VD: `test: add concurrency booking test script`)
- `chore:` Cập nhật cấu hình, thư viện, `.gitignore` (VD: `chore: move DB config to .env`)

## 6. Checklist trước khi push

- [ ] Mã nguồn chạy không lỗi khi khởi động `app.py` và `dashboard.py`.
- [ ] Mọi thay đổi cấu trúc CSDL đã được cập nhật vào `database.sql` (hoặc `bo_sung_session_auth.sql`).
- [ ] Không có file nhạy cảm hoặc file rác trong danh sách commit: `.env`, `venv/`, `__pycache__/`, file zip Redis.
- [ ] Đã kiểm thử lại tính năng liên quan (đăng nhập, đặt phòng, hủy đơn, chống trùng lịch, phân quyền).

## 7. Tiến độ theo chuẩn đầu ra (CLO)

| CLO | Nội dung | Trạng thái |
| --- | --- | --- |
| CLO1 | Phân tích yêu cầu, ERD | Đã có ERD; cần đưa bản đặc tả yêu cầu lên repo |
| CLO2 | Chuẩn hóa 3NF, ràng buộc toàn vẹn | Đã có phân tích 3NF, khóa, CHECK và exclusion constraint; cần chốt chính sách `total_price` khi giá phòng thay đổi |
| CLO3 | View, function, trigger, procedure | Đã có view, function, trigger, procedure và 5 truy vấn phức tạp; cần đổi ngày trong kịch bản demo sang ngày tương lai để chạy được với `bo_sung_session_auth.sql` |
| CLO4 | Index, EXPLAIN | Đã có index, script sinh dữ liệu và benchmark; cần điền số đo và ảnh EXPLAIN |
| CLO5 | Giao dịch, đồng thời, phân quyền, sao lưu | Đã có test đồng thời, role/GRANT, file backup và hướng dẫn restore; cần sửa tên role trong `security_test.sql` và điền kết quả restore |
| CLO6 | Tích hợp ứng dụng (migration, kiểm thử) | Đã có đăng nhập session, mật khẩu băm, tách `backend/` và `frontend/`, cấu hình DB qua `.env`; cần thêm đăng nhập vào `test_api.py` và `concurrency_test.py`, viết `docs/SETUP.md`, cân nhắc bổ sung migration |
| CLO7 | Làm việc nhóm, Git, báo cáo | Đã có phân công, quy trình Git và slide bản đầu; cần chèn ảnh minh chứng và rà lại nội dung slide |
