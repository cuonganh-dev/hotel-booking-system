# Phân tích chuẩn hóa cơ sở dữ liệu

Tài liệu này phân tích lược đồ hiện tại trong `database.sql`.

## 1. Các quan hệ và khóa

| Bảng | Khóa chính | Khóa ứng viên / ràng buộc duy nhất |
| --- | --- | --- |
| `users` | `id` | `email` |
| `hotels` | `id` | — |
| `rooms` | `id` | (`hotel_id`, `room_number`) |
| `bookings` | `id` | — |

Các khóa ngoại chính:

- `rooms.hotel_id` tham chiếu `hotels.id`.
- `bookings.user_id` tham chiếu `users.id`.
- `bookings.room_id` tham chiếu `rooms.id`.

## 2. Dạng chuẩn thứ nhất (1NF)

Mỗi bảng có khóa chính để nhận diện từng dòng. Các cột lưu một giá trị cho mỗi dòng; danh sách phòng, khách sạn hoặc đơn đặt phòng không được gộp vào một cột.

Ví dụ, thông tin khách sạn được lưu trong `hotels`, còn mỗi phòng được lưu thành một dòng riêng trong `rooms`.

## 3. Dạng chuẩn thứ hai (2NF)

Các bảng dùng khóa chính đơn (`id`), nên các thuộc tính không khóa phụ thuộc đầy đủ vào khóa chính, không phụ thuộc vào một phần của khóa ghép.

Riêng phòng còn có khóa ứng viên ghép (`hotel_id`, `room_number`): loại phòng và giá mỗi đêm mô tả phòng cụ thể trong khách sạn đó. Ràng buộc `UNIQUE (hotel_id, room_number)` ngăn trùng số phòng trong cùng khách sạn.

## 4. Dạng chuẩn thứ ba (3NF)

Các thuộc tính không khóa trong mỗi bảng phụ thuộc vào khóa của bảng đó, không phụ thuộc bắc cầu vào một thuộc tính không khóa khác:

- `users`: `id` xác định email, họ tên, vai trò và mã băm mật khẩu.
- `hotels`: `id` xác định tên và địa chỉ khách sạn.
- `rooms`: `id` xác định khách sạn, số phòng, loại phòng và giá mỗi đêm.
- `bookings`: `id` xác định người đặt, phòng, khoảng ngày lưu trú, trạng thái và thời điểm tạo.

Thông tin khách sạn không lặp lại trong `rooms`; thông tin người dùng và phòng cũng không sao chép vào `bookings`. Các bảng liên kết với nhau bằng khóa ngoại, giúp hạn chế dư thừa và bất thường khi thêm, sửa hoặc xóa dữ liệu.

## 5. Thuộc tính dẫn xuất `total_price`

`total_price` được tính từ giá phòng mỗi đêm và số đêm lưu trú. Hàm `fn_calculate_booking_price` tính giá; trigger `before_booking_save` cập nhật giá khi tạo đơn hoặc khi `room_id` hay `stay_dates` thay đổi.

Vì đây là dữ liệu có thể tính lại, lưu `total_price` có thể tạo dư thừa và nguy cơ không nhất quán nếu giá phòng thay đổi. Trong lược đồ hiện tại, trigger không chạy khi `rooms.price_per_night` thay đổi. Nhóm cần thống nhất chính sách giá: nếu đơn phải giữ giá tại thời điểm đặt, nên lưu riêng giá mỗi đêm đã chốt trong đơn; nếu luôn dùng giá hiện tại, có thể tính tổng tiền khi truy vấn thay vì lưu cố định.

## 6. Kết luận

Các bảng được tách theo thực thể, có khóa chính, khóa ngoại và ràng buộc duy nhất phù hợp. Cấu trúc hạn chế việc lặp lại thông tin giữa người dùng, khách sạn, phòng và đơn đặt phòng. `total_price` là trường cần lưu ý vì có nguồn gốc dẫn xuất; chính sách thay đổi giá cần được xác định rõ để tránh sai lệch dữ liệu.