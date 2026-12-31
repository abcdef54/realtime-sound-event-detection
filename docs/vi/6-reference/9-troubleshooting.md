# Xử lý lỗi

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 9 trên 10 · [English](../../en/6-reference/9-troubleshooting.md)

## Máy tính và app

| Bạn thấy | Cách xử lý |
|---|---|
| Không tìm thấy lệnh `rsed` | Kích hoạt môi trường lại, hoặc gọi `.venv/bin/rsed` trên Linux và `.\.venv\Scripts\rsed.exe` trên Windows |
| Lỗi biên dịch `_mel` khi cài | Cài trình biên dịch C ở phần cài đặt. Trên Windows, đặt lại `$env:Path` rồi chạy lại `uv sync` |
| Không có mic trong danh sách | Nhấn **F2** để cài FFmpeg và cấp quyền mic cho ứng dụng desktop. Sau đó nhấn **F5** ở tab 6 |
| Không nghe được âm thanh trong app | Nhấn **F3** để xem RSED có tìm thấy `ffplay` không. Nhấn **F2** để cài FFmpeg |
| `No labeled runs to score` | Bản ghi chưa có nhãn. Gắn nhãn bằng `rsed review real-life` |
| `Unknown annotation class` | Nhãn trong tệp JSON không thuộc mô hình. Dùng đúng [mã nhãn](3-label-files.md#mã-nhãn) |

Trang [Tệp nhãn](3-label-files.md#kiểm-tra-thư-mục) giải thích các thông báo về tệp nhãn.

## ESP32

| Bạn thấy | Cách xử lý |
|---|---|
| `No RSED reply` hoặc **Không nhận được phản hồi từ RSED** | Bo chưa có firmware của RSED. Cài mô hình. Nếu đã cài, đóng các chương trình khác đang dùng cổng |
| Không tìm thấy bo | Đổi cáp USB có truyền dữ liệu. Cắm vào cổng USB tích hợp của chip |
| Không kết nối được khi ghi | Giữ nút **BOOT** trong lúc cắm lại USB, rồi thử lại |
| App báo thiếu esptool | Chạy lệnh mà app hiện ra. Cấu hình `desktop` đã có sẵn esptool |
| Bo hiện `waiting for download` | Rút cáp rồi cắm lại mà không giữ **BOOT** |
| RSED từ chối bo | Loại chip hoặc cỡ flash chưa được hỗ trợ, hoặc flash đã mã hóa. Xem [loại bo](../4-esp32/1-prepare-the-board.md#kiểm-tra-loại-bo) |
| `Expected a matching ESP-IDF bootloader and application` | Bo chưa có bộ khởi động. Với ESP32-S3, cài một mô hình có sẵn trước rồi cài mô hình INT8 |
| `No signal` khi thử mic | Kiểm tra nguồn 3V3, GND, số GPIO và kênh trái hoặc phải |
| `Use GPIO` kèm một dãy số | Chân bạn chọn đã dùng cho flash, PSRAM, USB hoặc khởi động. Chọn một chân trong dãy đó |
| Ghi bị ngắt giữa chừng | Giữ **BOOT** khi cắm lại rồi cài lại, hoặc khôi phục bản sao |
| `The board connects when it has Wi-Fi and knows the time` | Kiểm tra mạng bằng `rsed board wifi`. Nếu trạng thái là `Connected` nhưng không có dòng `Clock`, bo không truy cập được `pool.ntp.org` |
| `The server did not answer` | Kiểm tra tên, cổng và tường lửa của server. Cổng này phải dùng TLS |
| `The board does not trust the certificate of the server` | Tên bạn nhập phải có trong chứng chỉ, và chứng chỉ phải còn hạn. Với CA riêng, thêm chứng chỉ của CA bằng `--ca` |
| `The server did not accept the user name or the password` | Chạy lại `rsed board mqtt --server` với đúng tài khoản |
| `The server did not confirm the test message` | Server hoặc mạng dừng trong lúc thử. Kiểm tra trạng thái bằng `rsed board mqtt` rồi gửi thử lại |
| Server xác nhận cảnh báo nhưng chương trình của bạn không nhận được | Cho tài khoản của bo quyền gửi vào [cả hai topic](10-mqtt-messages.md#topic) |

## Mô hình riêng

| Bạn thấy | Cách xử lý |
|---|---|
| `SHA-256 mismatch` | Tệp mô hình đã đổi sau khi tạo manifest. Tạo lại gói |
| `Missing or undeclared artifacts` | Gói có tệp chưa ghi trong `artifacts`, ví dụ `__pycache__`. Tạo lại gói |
| `Probability outside [0, 1]` | Đầu ra chưa qua sigmoid. Thêm sigmoid vào mô hình, hoặc đổi `score_kind` thành `logit` và đặt lại ngưỡng |
| `Install ONNX Runtime with the onnx extra` | Cài lại với `--extra onnx` |
| `Unknown annotation class` | Tệp nhãn dùng mã không có trong `labels` của mô hình |
| `Mô hình này chưa hỗ trợ mic trực tiếp` ở tab 6 | Đổi mô hình TFLite sang INT8, hoặc dùng `rsed listen` |
| Mô hình báo liên tục | Tăng `thresholds`, hoặc thêm âm thanh nền vào dữ liệu huấn luyện |

---

**Trang trước:** [Mic và bo mạch được hỗ trợ](8-hardware.md) · **Trang tiếp theo:** [Tin nhắn MQTT của ESP32](10-mqtt-messages.md)
