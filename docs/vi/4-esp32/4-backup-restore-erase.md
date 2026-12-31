# Sao lưu, khôi phục hoặc xóa trắng bo

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 4 trên 6 · [English](../../en/4-esp32/4-backup-restore-erase.md)

## Sao lưu firmware

Ở tab **5**, bấm **Sao lưu firmware**. Bo khởi động lại, RSED chép toàn bộ flash về máy tính rồi đối chiếu bản sao với bo. Với bo 16 MB, việc này mất khoảng 90 giây.

Các bản sao nằm trong `RSED/firmware-backups` ở thư mục người dùng. Nếu đã có bản sao giống hệt, RSED dùng lại bản đó.

> **Cảnh báo**
> Bản sao có thể chứa dữ liệu riêng tư của firmware cũ, ví dụ mật khẩu Wi-Fi và mật khẩu của server MQTT. Đừng đưa bản sao vào Git và đừng chia sẻ.

## Khôi phục firmware cũ

Ở tab **5**, bấm **Bản sao và khôi phục**.

![Danh sách bản sao firmware trên máy tính](../../images/vi/esp32-backups.png)

1. Chọn bản sao theo tên và thời gian. **Bo này** nghĩa là bản sao thuộc về bo đang cắm.
2. Nhấn **Enter** để khôi phục.
3. **Delete** xóa bản sao trên máy tính. Bo không thay đổi.

![Hộp xác nhận khôi phục firmware](../../images/vi/esp32-restore.png)

1. Kiểm tra tên mô hình, thời gian và cổng.
2. Bấm **Khôi phục firmware**.

Một bản sao chỉ khôi phục được lên đúng bo đã tạo ra nó. Nếu bạn dùng bộ chuyển USB, danh sách không đánh dấu bo của bạn, nên hãy đối chiếu địa chỉ MAC.

RSED kiểm tra bản sao đúng là của bo này và chỉ ghi phần ứng dụng. Nếu bộ khởi động, bảng phân vùng hoặc cài đặt đã đổi sau lần sao lưu, RSED hỏi trước khi trả lại toàn bộ flash. Sau khi ghi, RSED đối chiếu toàn bộ flash với bản sao.

Bạn khôi phục được bất kỳ bản sao nào của bo, kể cả sau khi đã cài nhiều mô hình khác. Nếu sau đó bo không khởi động, giữ **BOOT** khi cắm bo rồi khôi phục lại.

## Xóa trắng bo

Dùng bước này khi bạn muốn làm lại từ đầu. Ở tab **5**, bấm **Xóa trắng bo**.

![Hộp xác nhận xóa toàn bộ flash](../../images/vi/esp32-erase.png)

1. Thao tác này xóa bộ khởi động, ứng dụng, mô hình và cài đặt mic.
2. Bấm **Xóa trắng bo** để xác nhận.

Để dùng lại ESP32-S3, [cài một mô hình có sẵn](2-install-a-detector.md), vì mô hình đó mang theo bộ khởi động. Với các chip [không có mô hình có sẵn](1-prepare-the-board.md#kiểm-tra-loại-bo), app không có bộ khởi động. Hãy sao lưu trước khi xóa.

---

**Trang trước:** [Gắn mic vào bo](3-board-microphone.md) · **Trang tiếp theo:** [Điều khiển bo bằng lệnh](5-board-commands.md)
