# Kalenthe - Lịch làm việc & Gantt

Công cụ desktop nhỏ viết bằng Python và tkinter, gồm:

- Lịch tuần để tạo, xem và sửa event làm việc, có nhãn màu theo loại.
- Gantt chart các task lấy từ file CSV xuất của Notion/gantrack, hiển thị ngay phía trên lưới lịch.
- Panel chi tiết bên trái để sửa event và liên kết event với một Gantt item.

## Yêu cầu

- Python 3.8 trở lên, có sẵn tkinter (bản Python chính thức trên Windows đã có).
- Không cần cài thêm thư viện nào.

## Chạy

Mở terminal trong thư mục `kalenthe` rồi chạy:

```bash
python kalenthe.py
```

hoặc

```bash
python -m kalenthe
```

## Thao tác

### Lịch

| Thao tác | Kết quả |
| --- | --- |
| Bấm ô trống trên lưới | Mở event mới tại ngày và giờ đó (làm tròn 30 phút) |
| Bấm một event | Nạp event đó vào panel chi tiết, viền trắng quanh event |
| Kéo chuột trái | Di chuyển lịch theo mọi hướng |
| Cuộn chuột | Cuộn lên/xuống |
| Shift + cuộn chuột | Cuộn sang trái/phải |
| Ctrl + cuộn chuột | Zoom vào/ra |
| ◀ / ▶ | Lùi/tiến 1 tuần |
| Hôm nay | Quay về tuần hiện tại |
| Từ / đến | Chọn khoảng giờ hiển thị, ví dụ 07:00 đến 23:00 hoặc 08:00 đến 19:00 |
| Zoom - / Zoom + | Zoom từ 50% đến 200%, bước 10% |
| Chú thích loại event | Bỏ đánh dấu để ẩn loại đó khỏi lưới |
| ☀ Light / 🌙 Dark | Đổi giao diện sáng/tối |

### Panel chi tiết

- **Lưu:** cập nhật event đang chọn, hoặc tạo event mới nếu chưa có event nào được chọn. Phím Enter trong ô tiêu đề cũng lưu.
- **Xóa:** xóa event đang chọn sau khi xác nhận.
- **Mới:** xóa trắng panel để tạo event mới.
- **Gantt:** chọn một task từ CSV để liên kết với event. Để trống thì chọn "(không)".
- **Từ Gantt:** điền tiêu đề, ngày bắt đầu và loại từ task đang chọn trong ô Gantt. Sau đó bấm Lưu để tạo event.
- **Copy Google Task:** chép tiêu đề và chi tiết event vào clipboard để dán vào Google Tasks.

## Định dạng dữ liệu

### File CSV Gantt

Khi mở app, phần Gantt để trống. Bấm nút **Gantt CSV** để chọn file CSV, ví dụ `gantrack.csv`. Các cột được dùng:

| Cột | Ý nghĩa |
| --- | --- |
| `Name` | Tên task, hiển thị ở cột Task |
| `Date` | `YYYY-MM-DD` cho một ngày, hoặc `YYYY-MM-DD → YYYY-MM-DD` cho khoảng thời gian |
| `Urgency` | Critical, High, Medium, Low hoặc Deprecated |

Quy tắc:

- Task có `Urgency` là `Deprecated` bị bỏ qua.
- Task không có `Date` hợp lệ bị bỏ qua.
- Các cột khác (Blocked by, Blocking, Tags, Note) hiện không được dùng.

Màu thanh Gantt theo Urgency: Critical đỏ, High cam, Medium xanh dương, Low xanh lá. Giá trị khác có màu xám.

### File events.csv

App tự tạo file `events.csv` cạnh `kalenthe.py` khi lưu event đầu tiên. Có thể mở bằng Excel hoặc Notepad để kiểm tra hoặc sửa hàng loạt.

**Import / Export:** nút **Export** ghi toàn bộ event ra một file CSV bạn chọn. Nút **Import** đọc một file CSV cùng định dạng:

- Dòng có `id` trùng event đã có sẽ cập nhật event đó; `id` mới sẽ thêm event mới; `id` trống được tự sinh.
- Dòng thiếu tiêu đề, giờ sai, giờ kết thúc không sau giờ bắt đầu, hoặc ngày sai định dạng `YYYY-MM-DD` bị bỏ qua và được đếm trong thông báo.
- `category` không khớp loại nào sẽ được gán là `Tasks`.

| Cột | Ví dụ | Ghi chú |
| --- | --- | --- |
| `id` | `3f2a...` | Tự sinh, không đổi |
| `title` | `Họp nhóm` | |
| `date` | `2026-12-09` | |
| `start` | `09:00` | |
| `end` | `10:30` | |
| `category` | `Tasks` | Phải khớp một trong các loại trong chú thích |
| `gantt` | `CE224 - Project` | Tên task liên kết, có thể để trống |
| `note` | `Mã Hex: ...` | Ghi chú tự do |

Các loại event hiện có: Personal & Life, Exams & Deadlines, Major Courses & Office Hours, Practice & Revision, Project Engagement, Self-Study & Research, Tasks.

## Hạn chế đã biết

- Dữ liệu từ bản cũ dùng `events.json` không được tự chuyển sang `events.csv`. Cần nhập lại bằng tay.
- Nội dung Google Task copy ra có định dạng riêng, chưa giống hệt đầu ra `build_google_task` của `gantrack.py`.
- Chưa có chức năng nhóm theo Tag, sắp xếp theo Urgency hay sơ đồ phụ thuộc Blocked by / Blocking như `gantrack.py`.
- Thao tác kéo, zoom và đổi giao diện chưa được kiểm thử trên một máy có màn hình thật; nếu thấy lệch bố cục, báo lại để chỉnh.
