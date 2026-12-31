# Mô hình được ghi lên ESP32 như thế nào

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 6 trên 7 · [English](../../en/8-how-it-works/6-flashing.md)

Khi bạn nhấn **F** ở tab 2 hoặc chạy `rsed board install`, RSED ghi (flash) một chương trình vào bộ nhớ flash của bo. Trang này giải thích công cụ nào thực hiện việc ghi, chương trình gồm những gì, từng phần nằm ở đâu và RSED kiểm tra kết quả ra sao. Để xem từng bước có hình, đọc [Cài mô hình lên bo](../4-esp32/2-install-a-detector.md).

## Các công cụ

| Công cụ | Công dụng | Khi nào cần |
|---|---|---|
| [esptool](https://github.com/espressif/esptool) | Đọc, ghi, xóa và kiểm tra flash qua USB. Espressif làm công cụ này cho chip của họ | Luôn cần. Cấu hình `desktop` cài sẵn cùng RSED, và app tự chạy công cụ này |
| [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/) 6.1.1 | Biên dịch firmware từ mã C và C++ | Chỉ khi bạn sửa firmware. RSED có sẵn firmware đã biên dịch |
| [Engine của RSED](7-engine.md) | Chạy mạng INT8 của mô hình có sẵn trên chip. Phần này nằm trong firmware đã biên dịch | Không cần cài riêng |
| ESP-TFLite-Micro với ESP-NN | Làm việc đó cho mô hình INT8 của bạn | Không cần cài riêng |

App, lệnh `rsed board` và mô-đun Python `rsed.board` dùng chung mã nguồn và ghi cùng các byte.

## Flash chứa những gì

Trên bo, mô hình không phải là một tệp riêng. Mô hình là một phần của ứng dụng, nằm cạnh mã chạy nó. Bảng sau là các phần của một mô hình có sẵn trên ESP32-S3 N16R8:

| Địa chỉ | Phần | Kích thước | Nội dung |
|---|---|---:|---|
| `0x0` | Bộ khởi động (bootloader) | 22.144 byte | Khởi động ứng dụng khi có điện |
| `0x8000` | Bảng phân vùng | 3.072 byte | Ghi các địa chỉ trong bảng này |
| `0x9000` | Cài đặt (`nvs`) | 24 KiB | Chân mic và chân báo động, môi trường, các âm đã tắt, mạng Wi-Fi và server MQTT |
| `0xF000` | Dữ liệu sóng vô tuyến (`phy_init`) | 4 KiB | ESP-IDF dành sẵn |
| `0x10000` | Ứng dụng đang dùng (`otadata`) | 8 KiB | Bo khởi động ứng dụng nào trong hai ứng dụng |
| `0x12000` | Cài đặt của nơi lắp (`site_cfg`) | 56 KiB | Để dành. Firmware chưa dùng vùng này |
| `0x20000` | Ứng dụng 1 (`ota_0`) | tối đa 6 MiB | Firmware và mô hình |
| `0x620000` | Ứng dụng 2 (`ota_1`) | tối đa 6 MiB | Để dành cho bản cập nhật qua mạng |
| `0xC20000` | Cảnh báo (`alerts`) | 256 KiB | Các cảnh báo mà bo đã nghe. RSED không ghi vào đây khi cài mô hình |

Bo có 8 MB flash có cùng các phần này, với hai ứng dụng tối đa 3,8 MiB. Bo có 4 MB chỉ đủ chỗ cho một ứng dụng tối đa 3,6 MiB, nên sau này không nhận được bản cập nhật qua mạng. Trên ESP32 gốc, bộ khởi động bắt đầu tại `0x1000`.

Ứng dụng của Strix 4.0 cho bo này nặng 1.904.064 byte và gồm ba thứ:

- **Mạng INT8**, là một tệp mạng nặng 865.408 byte. RSED tạo tệp này từ `features_int8.tflite`, như mục [Từ mô hình đến tệp mạng](7-engine.md#từ-mô-hình-đến-tệp-mạng) giải thích.
- **Các head, luật và ngưỡng của cả hai môi trường**, dưới dạng hằng số trong C. `rsed build c-header` tạo các hằng số này từ `spec.json`.
- **Chương trình** đọc âm thanh, tính phổ, chạy mạng và trả lời qua USB.

RSED đã có mô hình cho máy tính, nên RSED lưu ứng dụng mà không kèm mạng. Trước khi ghi, RSED đổi mô hình cho đúng chip rồi ghép hai phần lại. Sau đó RSED so mã SHA-256 của kết quả với mã của bản build.

Có một chương trình cho mỗi loại trong ba loại bo: ESP32-S3 có PSRAM octal, ESP32-S3 không có loại PSRAM này, và ESP32. RSED chọn chương trình và bảng phân vùng theo những gì đọc được trên bo.

## Các bước khi ghi

1. **Nhận diện bo.** esptool khởi động lại chip vào chế độ nạp, rồi đọc loại chip, phiên bản chip, cỡ flash và PSRAM. RSED dừng nếu firmware không hợp với bo, hoặc nếu Secure Boot hay mã hóa flash đang bật.
2. **Tìm bản sao lưu.** Chip tính mã MD5 của toàn bộ flash. RSED so mã này với các bản sao đã lưu. Phân vùng cảnh báo không được tính, vì bo tự ghi vào đó. Nếu không bản nào khớp, RSED sao lưu toàn bộ flash trước, trừ khi bạn chọn không sao lưu.
3. **Chọn phần cần thay.** Nếu bo đã có đúng bảng phân vùng này, RSED chỉ thay ứng dụng đang dùng. Nếu không, RSED ghi cả vùng từ `0x0`. RSED 0.24 trở về trước dùng một ứng dụng 15 MiB. Khi gặp bảng đó, RSED giữ lại cài đặt của mic và chân báo động. Cài đặt của firmware khác bị xóa.
4. **Ghi.** Ứng dụng được ghi trước. Bộ khởi động và bảng phân vùng được ghi sau cùng.
5. **Kiểm tra từng byte.** Chip tính mã MD5 của mọi phần vừa ghi, và RSED so với mã MD5 trên máy tính.
6. **Kiểm tra mô hình.** Bo khởi động lại. Firmware kiểm tra mã kiểm của mạng trong flash và đối chiếu SHA-256 của mô hình bên trong với mã mà bo cần. RSED đọc kết quả qua USB và chỉ báo thành công khi cả tên lẫn mã của mô hình đều đúng.

Nếu cáp bị tuột khi đang ghi, ứng dụng mới có thể bị thiếu. Chế độ nạp nằm trong chính con chip chứ không nằm trong flash, nên bạn có thể giữ nút **BOOT**, cắm lại USB rồi ghi lại.

## Mô hình INT8 riêng

Mô hình riêng cũng không cần trình biên dịch. RSED có sẵn một chương trình cho mỗi loại chip được hỗ trợ, và chương trình đó đọc mô hình ở một vị trí cố định phía sau nó.

| Vị trí trong phân vùng ứng dụng | Nội dung |
|---|---|
| Đầu phân vùng | Chương trình cho loại chip, tối đa 576 KiB |
| `0x90000` | Phần đầu 144 byte, gồm cửa sổ, bước trượt, tần số lấy mẫu và mã SHA-256 của mô hình |
| Sau phần đầu | Mô hình INT8, ngưỡng của từng âm và đoạn âm thanh mà bo phát lặp lại |

Lần ghi này chỉ thay ứng dụng, nên bo phải có sẵn bộ khởi động và bảng phân vùng của ESP-IDF. Sau khi bo khởi động lại, RSED kiểm tra mã SHA-256 và chờ đến khi bo xử lý xong các cửa sổ mới. Trang [Chạy mô hình riêng trên ESP32](../5-custom-detectors/6-run-on-esp32.md) có các bước và giới hạn.

## Firmware bạn tự build

Nếu bạn sửa mã C, biên dịch bằng ESP-IDF rồi ghi bằng `idf.py flash`. Lệnh này cũng dùng esptool. Lệnh không tự sao lưu và không kiểm tra mô hình sau khi bo khởi động lại. Trang [Build firmware ESP32](../7-development/6-firmware.md) có các lệnh cần chạy.

## Tìm trong mã nguồn

| Bước | Tệp |
|---|---|
| Kết nối, sao lưu, ghi và kiểm tra MD5 | [`flash.py`](../../../src/rsed/deployment/flash.py) |
| Các phần của ứng dụng và mã SHA-256 | [`image.py`](../../../src/rsed/deployment/image.py) |
| Bảng phân vùng và vị trí của ứng dụng | [`layout.py`](../../../src/rsed/deployment/layout.py) |
| Thứ tự các bước và kiểm tra sau khi khởi động lại | [`jobs.py`](../../../src/rsed/deployment/jobs.py) |
| Các hàm cho chương trình của bạn | [`board.py`](../../../src/rsed/board.py) |
| Tệp mạng cho chip | [`network.py`](../../../src/rsed/deployment/network.py) |
| Firmware đã biên dịch và mã SHA-256 | [`resources/esp32`](../../../src/rsed/resources/esp32) |

---

**Trang trước:** [Bo hoạt động một mình như thế nào](5-board-alone.md) · **Trang tiếp theo:** [Engine riêng của RSED](7-engine.md)
