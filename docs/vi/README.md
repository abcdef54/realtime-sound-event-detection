# Tài liệu RSED

[English](../en/README.md)

RSED nghe âm thanh và báo cho bạn khi có âm thanh nguy hiểm hoặc quan trọng, ví dụ kính vỡ hoặc còi hú. RSED chạy trên máy tính hoặc trên bo ESP32-S3.

Bộ tài liệu này đi từ lần cài đặt đầu tiên đến firmware của riêng bạn. Hãy đọc theo thứ tự, hoặc bắt đầu ở dòng đúng với mục tiêu của bạn.

![Trang chủ của RSED khi mở dự án mới](../images/vi/terminal.png)

## Bắt đầu từ đâu

| Mục tiêu của bạn | Đọc |
|---|---|
| Dùng RSED lần đầu | [Phần 1](1-get-started/1-introduction.md), theo thứ tự |
| Thử bản ghi của bạn và xem điểm | Phần 1, rồi [Làm việc với bản ghi](2-app/1-recordings.md) và [Chấm điểm một thư mục âm thanh](2-app/3-score-a-folder.md) |
| Nghe bằng mic | Phần 1, rồi [Nghe trực tiếp bằng mic](2-app/5-live-listening.md) |
| Chạy RSED trên ESP32-S3 | Phần 1, rồi [Phần 4](4-esp32/1-prepare-the-board.md) |
| Viết script hoặc chương trình | Phần 1, rồi [Phần 3](3-commands-and-python/1-command-line.md) |
| Dùng mô hình của bạn | Phần 1, rồi [Phần 5](5-custom-detectors/1-choose-a-way.md) |
| Tìm một thông báo lỗi | [Xử lý lỗi](6-reference/9-troubleshooting.md) |
| Sửa mã nguồn | [Cấu trúc mã nguồn](7-development/1-source-structure.md) |
| Hiểu cách RSED ra quyết định | [Phần 8](8-how-it-works/1-architecture.md) |

## Mục lục

### Phần 1. Bắt đầu

Biết RSED làm được gì, cài đặt và thấy cảnh báo đầu tiên.

1. [RSED làm được gì](1-get-started/1-introduction.md): Các loại âm thanh, hai môi trường và các từ dùng trong tài liệu
2. [Cài đặt RSED](1-get-started/2-installation.md): Windows, Linux, WSL 2 và macOS, có bước kiểm tra ở cuối
3. [Cảnh báo đầu tiên](1-get-started/3-first-detection.md): Làm quen với app bằng một mẫu có sẵn

### Phần 2. Dùng app

Làm mọi việc trên màn hình, mỗi bước có một hình.

1. [Làm việc với bản ghi](2-app/1-recordings.md): Thêm, chạy, nghe, xem chi tiết, đổi tên và gỡ âm thanh
2. [Xem lại cảnh báo và chia sẻ báo cáo](2-app/2-review-and-report.md): Gắn nhãn trong trình duyệt, so hai thiết bị và xuất báo cáo HTML
3. [Chấm điểm một thư mục âm thanh](2-app/3-score-a-folder.md): Chạy mô hình trên nhiều tệp và đọc recall, precision, F1
4. [So sánh hai mô hình](2-app/4-compare-detectors.md): Xem mô hình này bắt được gì mà mô hình kia bỏ sót
5. [Nghe trực tiếp bằng mic](2-app/5-live-listening.md): Nhận cảnh báo khi có âm thanh, trong vài phút hoặc nhiều ngày
6. [Sắp xếp dự án, hàng đợi và cài đặt](2-app/6-workspaces-and-queue.md): Tách riêng dự án, chạy nhiều bản ghi và đổi mặc định

### Phần 3. Lệnh và Python

Làm cùng những việc đó từ terminal hoặc từ chương trình của bạn.

1. [Dùng lệnh rsed](3-commands-and-python/1-command-line.md): Phát hiện, chấm điểm, xem lại và so sánh từ terminal
2. [Dùng RSED trong Python](3-commands-and-python/2-python.md): Gọi mô hình từ chương trình của bạn

### Phần 4. ESP32-S3

Đưa mô hình lên bo, gắn mic và để bo tự nghe.

1. [Chuẩn bị ESP32-S3](4-esp32/1-prepare-the-board.md): Kiểm tra loại bo, cắm bo và tìm cổng
2. [Cài mô hình lên bo](4-esp32/2-install-a-detector.md): Nạp một mô hình có sẵn và so kết quả với máy tính
3. [Gắn mic vào bo](4-esp32/3-board-microphone.md): Nối mic, thử mic và để bo tự nghe khi không có máy tính
4. [Sao lưu, khôi phục hoặc xóa trắng bo](4-esp32/4-backup-restore-erase.md): Lưu firmware cũ, quay lại firmware đó hoặc làm lại từ đầu
5. [Điều khiển bo bằng lệnh](4-esp32/5-board-commands.md): Cài, kiểm tra, nghe, sao lưu và xóa từ terminal
6. [Điều khiển bo bằng Python](4-esp32/6-board-python.md): Cài, gửi âm thanh, đọc cảnh báo và khôi phục từ chương trình của bạn

### Phần 5. Mô hình riêng

Huấn luyện hoặc đóng gói mô hình của bạn rồi dùng trong RSED.

1. [Chọn cách tạo mô hình](5-custom-detectors/1-choose-a-way.md): So ba cách làm và thử một ví dụ có sẵn
2. [Huấn luyện một mô hình nhỏ](5-custom-detectors/2-train-a-model.md): Từ thư mục âm thanh có nhãn thành một gói mô hình
3. [Đóng gói mô hình có sẵn](5-custom-detectors/3-package-a-model.md): Đưa tệp TFLite hoặc ONNX vào một gói cho RSED
4. [Viết mô hình bằng Python](5-custom-detectors/4-python-detector.md): Dùng bước xử lý riêng, ví dụ log-mel hoặc PyTorch
5. [Cài và dùng mô hình của bạn](5-custom-detectors/5-install-and-use.md): Kiểm tra gói, rồi chạy trong app, bằng lệnh và trong Python
6. [Chạy mô hình riêng trên ESP32](5-custom-detectors/6-run-on-esp32.md): Đổi mô hình TFLite sang INT8 và nạp lên bo

### Phần 6. Tra cứu

Tra phím, lệnh, định dạng tệp hoặc lỗi.

1. [Các tab và phím của app](6-reference/1-app-pages-and-keys.md): Mỗi tab làm gì và dùng phím nào
2. [Lệnh và biến môi trường](6-reference/2-commands.md): Mọi lệnh rsed và việc tương ứng trong app và Python
3. [Tệp nhãn và thư mục dữ liệu](6-reference/3-label-files.md): Định dạng JSON, mã nhãn và các thông báo lỗi
4. [Nơi lưu kết quả](6-reference/4-saved-files.md): Mọi tệp RSED ghi ra, cách mở và cách xóa
5. [Định dạng tệp kết quả](6-reference/5-result-files.md): Tệp JSON chứa các cảnh báo của một bản ghi
6. [Gói mô hình](6-reference/6-detector-packages.md): Manifest, yêu cầu với mô hình và các lệnh quản lý gói
7. [Mô hình và điểm số](6-reference/7-detectors-and-scores.md): Các mô hình có sẵn, độ chính xác và tốc độ
8. [Mic và bo mạch được hỗ trợ](6-reference/8-hardware.md): Loại nào dùng được, đã thử ra sao và loại nào không dùng được
9. [Xử lý lỗi](6-reference/9-troubleshooting.md): Tìm thông báo hoặc hiện tượng và cách xử lý
10. [Tin nhắn MQTT của ESP32](6-reference/10-mqtt-messages.md): Các topic và trường JSON cho chương trình trên server của bạn

### Phần 7. Phát triển

Sửa mã nguồn, mô hình hoặc firmware.

1. [Cấu trúc mã nguồn](7-development/1-source-structure.md): Âm thanh thành cảnh báo ra sao và từng phần mã nằm ở đâu
2. [SDK Python](7-development/2-python-sdk.md): Các kiểu dữ liệu và quy tắc mà một mô hình phải theo
3. [Adapter Python](7-development/3-python-adapters.md): Quyền chạy, gỡ lỗi và phiên bản API của mô hình Python
4. [Kiểm thử thay đổi của mô hình](7-development/4-tests.md): Chạy bài kiểm thử nào và giữ hành vi nào
5. [Tạo lại một mô hình có sẵn](7-development/5-rebuild-a-detector.md): Chuẩn bị dữ liệu và chạy quy trình huấn luyện
6. [Build firmware ESP32](7-development/6-firmware.md): Build, nạp, phát lại và đo bằng ESP-IDF, và kiểm tra engine
7. [Firmware thử Waveform v1](7-development/7-waveform-firmware.md): Chạy mô hình INT8 từ PSRAM khi có PC kết nối
8. [Ví dụ về bộ phát hiện](7-development/8-detector-examples.md): So nhiều bộ phát hiện trên một bản ghi hai giây
9. [Chạy INT8 nhanh hơn trên x86](7-development/9-int8-on-x86.md): Build tệp `.so` tùy chọn cho CPU có AVX-VNNI
10. [Tìm ngưỡng cho nơi của bạn](7-development/10-tune-thresholds.md): Tune lại trên 24 giờ âm thanh của chính bạn

### Phần 8. Cách RSED hoạt động

Hiểu thiết kế, các đánh đổi và số liệu phía sau.

1. [Từ âm thanh đến cảnh báo](8-how-it-works/1-architecture.md): Đặc trưng, các linear head và ba luật cảnh báo
2. [Hai môi trường và cách tune](8-how-it-works/2-profiles-and-tuning.md): Vì sao có hai bộ ngưỡng, kèm số liệu trước và sau
3. [Máy tính và ESP32 khác nhau thế nào](8-how-it-works/3-pc-and-esp32.md): Khác biệt nhỏ từ đâu ra và ảnh hưởng đến mức nào
4. [Vì sao RSED đủ nhanh cho ESP32](8-how-it-works/4-speed.md): Từng bước, kèm thời gian trước và sau
5. [Bo hoạt động một mình như thế nào](8-how-it-works/5-board-alone.md): Từ lúc nạp đến lúc rút cáp, và những gì bo làm sau đó
6. [Mô hình được ghi lên ESP32 như thế nào](8-how-it-works/6-flashing.md): Công cụ flash, những gì được ghi và cách RSED kiểm tra
7. [Engine riêng của RSED](8-how-it-works/7-engine.md): Phần mã chạy mạng trên ESP32, khác TensorFlow Lite Micro ở đâu và vì sao kết quả vẫn giống

## Xem thêm

- [Nghe sáu ví dụ](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu).
- [Đọc nhật ký nghiên cứu](https://abcdef54.github.io/realtime-sound-event-detection/) về lịch sử các mô hình.
- Đọc [các thay đổi theo phiên bản](../../CHANGELOG.md), [giấy phép MIT](../../LICENSE) và [nguồn của các phần bên thứ ba](../../README.md#license-and-credits), bằng tiếng Anh.
- [Báo lỗi hoặc đặt câu hỏi](https://github.com/abcdef54/realtime-sound-event-detection/issues).

---

**Trang tiếp theo:** [RSED làm được gì](1-get-started/1-introduction.md)
