# Chuẩn bị ESP32-S3

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 1 trên 6 · [English](../../en/4-esp32/1-prepare-the-board.md)

Đọc trang này trước khi bạn cắm bo lần đầu. Hãy [cài RSED trên máy tính](../1-get-started/2-installation.md) trước.

## Kiểm tra loại bo

Mỗi người có thể có một bo khác nhau. Đọc chữ in trên mô-đun ESP32 hoặc trang bán hàng để biết loại chip và cỡ flash.

| Bo của bạn | Mô hình có sẵn, ví dụ `strix_4.0` | Mô hình INT8 riêng |
|---|---|---|
| ESP32-S3 có từ 4 MB flash, có hoặc không có PSRAM | Dùng được, kể cả khi bo còn trống | Dùng được |
| ESP32, chip gốc có hai lõi và từ 4 MB flash | Thử nghiệm. Firmware này mới chạy trong trình giả lập | Có thể dùng. Xem [cài mô hình INT8](../5-custom-detectors/6-run-on-esp32.md#dùng-app) |
| ESP32 một lõi, S2, C2, C3, C5, C6, C61, H2, P4 | Không dùng được | Có thể dùng. Xem [cài mô hình INT8](../5-custom-detectors/6-run-on-esp32.md#dùng-app) |

RSED đọc chip, flash và PSRAM trước khi ghi, rồi chọn firmware phù hợp. Nếu không có firmware nào phù hợp, RSED dừng và không thay đổi bo.

PSRAM là bộ nhớ thêm có trên một số mô-đun. Mô hình có sẵn cho cùng kết quả khi có và khi không có PSRAM. Trên ESP32-S3 có PSRAM **octal**, ví dụ N16R8, bo giữ được 41 giây âm thanh và 64 kết quả gần nhất trong lúc máy tính bận. Các bo khác giữ được 1,3 giây và 8 kết quả gần nhất.

[Trang mic và bo mạch](../6-reference/8-hardware.md) ghi rõ những loại nào đã được thử trên phần cứng thật.

## Cắm bo và tìm cổng

1. Dùng cáp USB có truyền dữ liệu. Với ESP32-S3, cắm vào **cổng USB tích hợp** của chip, thường ghi là `USB` trên bo. Trên bo có hai cổng, cổng `UART` hoặc `COM` không dùng được cho mô hình có sẵn. ESP32 gốc chỉ có cổng đi qua chip chuyển USB, và RSED dùng cổng đó.
2. Đóng các chương trình đang dùng cổng, ví dụ Arduino IDE, trình theo dõi cổng nối tiếp hoặc một cửa sổ RSED khác.
3. Với ESP32 cắm qua cổng USB tích hợp, RSED tự tìm cổng. Bạn chỉ cần tự xem tên cổng khi dùng bộ chuyển USB.

| Hệ điều hành | Cách xem cổng | Ví dụ |
|---|---|---|
| Windows | **Device Manager → Ports** | `COM8` |
| Linux | `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| macOS | `ls /dev/cu.usbmodem*` | `/dev/cu.usbmodem101` |
| WSL 2 | [Chuyển USB từ Windows sang WSL](../7-development/6-firmware.md#chuyển-usb-sang-wsl-2), rồi xem như Linux | `/dev/ttyACM0` |

Tên cổng trong bảng là của cổng USB tích hợp. Bộ chuyển USB của ESP32 gốc thường có tên `/dev/ttyUSB0` trên Linux và `/dev/cu.usbserial` kèm một số trên macOS. Trong app, nhấn **O** ở tab 5 rồi chọn cổng đó.

Trên Linux, nếu máy báo không có quyền dùng cổng, xem nhóm sở hữu cổng bằng `ls -l /dev/ttyACM0` và các nhóm của bạn bằng `id`. Thêm tài khoản của bạn vào nhóm đó rồi đăng nhập lại. Trên Ubuntu, nhóm này thường là `dialout`, nên hãy chạy `sudo usermod -aG dialout "$USER"`.

## Kết nối trong app

Mở tab **5**. App tự tìm một bo trên cổng USB tích hợp và kết nối lại khi bạn cắm lại. Để quay lại cách này, nhấn **O** rồi chọn **Kết nối tự động**.

Khi có nhiều bo, nhấn **O**. Danh sách cho biết mỗi bo đang chạy gì, cổng và phần cuối của mã bo. App nhớ bo bạn chọn, kể cả khi cổng của bo thay đổi. Với bộ chuyển USB, chọn hoặc nhập tên cổng.

Trên WSL 2, app có thể tự gắn bo cho bạn. App cần usbipd-win trên Windows và bo mà bạn đã chia sẻ một lần, theo [Chuyển USB sang WSL 2](../7-development/6-firmware.md#chuyển-usb-sang-wsl-2). Windows không dùng được cổng trong lúc WSL giữ bo.

## Điều cần biết trước khi ghi

- Cài mô hình sẽ thay chương trình đang có trên bo.
- RSED đề nghị sao lưu toàn bộ flash trước khi ghi. Với bo 16 MB, việc này mất khoảng 90 giây.
- Giữ cáp USB và nguồn điện cho đến khi RSED báo xong.

## Chọn cách làm việc với bo

| Cách | Phù hợp khi | Đọc |
|---|---|---|
| App | Bạn cài lần đầu và muốn thấy từng bước | [Cài mô hình lên bo](2-install-a-detector.md) |
| Lệnh `rsed` | Bạn cài cho nhiều bo hoặc viết script | [Điều khiển bo bằng lệnh](5-board-commands.md) |
| Python | Bạn muốn điều khiển bo từ chương trình của mình | [Điều khiển bo bằng Python](6-board-python.md) |
| ESP-IDF | Bạn muốn sửa firmware | [Build firmware ESP32](../7-development/6-firmware.md) |

---

**Trang trước:** [Dùng RSED trong Python](../3-commands-and-python/2-python.md) · **Trang tiếp theo:** [Cài mô hình lên bo](2-install-a-detector.md)
