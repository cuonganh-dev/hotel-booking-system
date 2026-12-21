Hướng dẫn Đóng góp & Làm việc nhóm (Contributing Guidelines)

Tài liệu quy định phân công, quy trình quản lý mã nguồn bằng Git/GitHub, quy ước commit và cách phối hợp làm việc nhóm cho đồ án DT07 - Hệ thống Quản lý Đặt phòng Khách sạn (môn Đồ án Cơ sở dữ liệu, University of Transport Technology).

1. Phân công vai trò
Thành viên	Vai trò	Phụ trách chính	Thư mục / file riêng
Nhóm trưởng	Trưởng nhóm / Tích hợp / Ứng dụng	Đặc tả yêu cầu, quản lý tiến độ (GitHub Projects), giữ database.sql và mã ứng dụng, sửa lỗi phân quyền theo đề xuất, tổng hợp báo cáo, demo chính	database.sql, app.py, db.py, dashboard.py, README.md
Minh	Thiết kế CSDL (CLO1, CLO2)	Vẽ ERD, chứng minh chuẩn hóa 3NF, giải thích các thuộc tính dẫn xuất (vd total_price)	docs/ERD.png, docs/3NF.md
Khánh	Lập trình CSDL (CLO3)	View, function, trigger, procedure, truy vấn phức tạp, kịch bản demo trigger tính tiền và hủy đơn	db/demo_queries.sql
Khang	Ứng dụng và kiểm thử (CLO6)	Cài đặt và chạy ứng dụng, chạy test_api.py và concurrency_test.py, viết hướng dẫn cài đặt	docs/SETUP.md
Hiền	Hiệu năng và sao lưu (CLO4, CLO5)	Sinh dữ liệu lớn, index, EXPLAIN ANALYZE trước/sau, thực hiện backup và restore	docs/explain/, docs/backup.md
Minh Trung	Phân quyền và báo cáo (CLO5, CLO7)	Kiểm tra role và GRANT bằng SET ROLE, ghi lại quyền bị từ chối hoặc còn thiếu, làm slide báo cáo từ kết quả của cả nhóm	db/security_test.sql, docs/slide.pptx

Hạn nộp phần việc cá nhân: 20h tối thứ 3 (22/12/2026). Báo cáo tiến trình giữa kỳ: thứ 4 (23/12/2026).

Mỗi người chỉ tạo và chỉnh sửa file trong phần việc của mình. Nếu phát hiện lỗi ở file của người khác, hãy nhắn cho người đó thay vì tự sửa, để tránh xung đột khi gộp code.

Quy tắc chung: vì vấn đáp hỏi từng cá nhân, mọi thành viên phải tự viết được SQL và hiểu toàn bộ lược đồ, kể cả phần của người khác. Cả nhóm tập hỏi đáp chéo trước buổi bảo vệ.

Cấu trúc thư mục của repo
.
├── app.py                 # API Flask (nhóm trưởng)
├── db.py                  # kết nối CSDL, đọc cấu hình từ .env
├── dashboard.py           # dashboard Streamlit
├── database.sql           # lược đồ, ràng buộc, view, function, trigger, procedure, phân quyền, dữ liệu mẫu
├── test_api.py            # kiểm thử API
├── concurrency_test.py    # kiểm thử đặt phòng đồng thời
├── requirements.txt
├── run.bat                # chạy nhanh trên Windows
├── .env.example           # mẫu cấu hình (KHÔNG commit file .env)
├── backup_hotel.backup    # file sao lưu CSDL
├── hotel_demo_backup.dump # file sao lưu CSDL
├── README.md
├── CONTRIBUTING.md
├── db/
│   ├── demo_queries.sql   # Khánh
│   └── security_test.sql  # Minh Trung
└── docs/
    ├── ERD.png            # Minh
    ├── 3NF.md             # Minh
    ├── SETUP.md           # Khang
    ├── explain/           # Hiền (ảnh kết quả EXPLAIN)
    ├── backup.md          # Hiền
    └── slide.pptx         # Minh Trung

Không đưa lên GitHub: .env, venv/, __pycache__/, các file Redis (đã có trong .gitignore).

2. Công nghệ
CSDL: PostgreSQL (extension btree_gist) + Redis (Cache-Aside, tự xóa cache khi dữ liệu thay đổi).
Ứng dụng: Python, Flask, psycopg2, Streamlit (dashboard).
Ràng buộc chống trùng lịch: EXCLUDE USING gist trên (room_id, stay_dates).
3. Cài đặt môi trường cho thành viên mới
Cài GitHub Desktop, đăng nhập và clone repository của nhóm.
Tạo môi trường ảo và cài thư viện: pip install -r requirements.txt.
Tạo file .env bằng cách sao chép .env.example, rồi điền mật khẩu PostgreSQL của máy bạn. File .env chứa mật khẩu nên tuyệt đối không commit (đã có trong .gitignore).
Tạo database và chạy database.sql trên máy mình.
Bật Redis (redis-server.exe) rồi chạy python app.py.
4. Quy trình làm việc với Git (dành cho người mới)

Giai đoạn hiện tại, cả nhóm làm trực tiếp trên nhánh main bằng GitHub Desktop:

Mở GitHub Desktop, bấm Fetch origin / Pull origin để lấy bản mới nhất trước khi làm.
Tạo hoặc sửa file trong phần việc của mình.
Quay lại GitHub Desktop, tick các file cần nộp, gõ lời nhắn theo quy ước ở mục 5, bấm Commit to main.
Bấm Push origin để đẩy lên GitHub.
Nếu báo conflict hoặc lỗi lạ, dừng lại và nhắn nhóm trưởng, không tự xử lý.

Nhánh baseline-giua-ky là bản lưu dự phòng của mốc giữa kỳ, không chỉnh sửa nhánh này.

Sau giữa kỳ, khi cả nhóm đã quen Git, nhóm sẽ chuyển sang quy trình có nhánh riêng: feature/<ten-tinh-nang>, fix/<ten-loi>, docs/<noi-dung>, rồi tạo Pull Request vào main.

5. Quy ước viết Commit Message

Dùng tiền tố rõ ràng theo chuẩn Conventional Commits để dễ theo dõi lịch sử thay đổi:

feat: Thêm tính năng mới (VD: feat: add hotel_admin_role and RBAC grants)
fix: Sửa lỗi chương trình hoặc CSDL (VD: fix: prevent admin from creating direct bookings)
docs: Cập nhật tài liệu, README, CONTRIBUTING (VD: docs: add ERD and 3NF analysis)
test: Thêm hoặc cập nhật kịch bản kiểm thử (VD: test: add concurrency booking test script)
chore: Cập nhật cấu hình, thư viện, .gitignore (VD: chore: move DB config to .env)
6. Checklist trước khi push
[ ] Mã nguồn chạy không lỗi khi khởi động app.py và dashboard.py.
[ ] Mọi thay đổi cấu trúc CSDL đã được cập nhật vào database.sql.
[ ] Không có file nhạy cảm hoặc file rác trong danh sách commit: .env, venv/, __pycache__/, file zip Redis.
[ ] Đã kiểm thử lại tính năng liên quan (đặt phòng, chống trùng lịch, phân quyền).
7. Tiến độ theo chuẩn đầu ra (CLO)
CLO	Nội dung	Trạng thái
CLO1	Phân tích yêu cầu, ERD	Đang thực hiện
CLO2	Chuẩn hóa 3NF, ràng buộc toàn vẹn	Đang thực hiện (đã có exclusion constraint)
CLO3	View, function, trigger, procedure	Đã có bản đầu, đang bổ sung truy vấn phức tạp
CLO4	Index, EXPLAIN	Đang thực hiện
CLO5	Giao dịch, đồng thời, phân quyền, sao lưu	Đã có test đồng thời, role/GRANT, backup và restore; đang kiểm tra và sửa phân quyền
CLO6	Tích hợp ứng dụng (migration, kiểm thử)	Đã có test API, cấu hình DB qua .env, đăng nhập dùng mật khẩu băm; cân nhắc bổ sung migration
CLO7	Làm việc nhóm, Git, báo cáo	Đang thực hiện

		