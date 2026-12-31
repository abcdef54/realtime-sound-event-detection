# Chạy mô hình riêng trên ESP32

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 6 trên 6 · [English](../../en/5-custom-detectors/6-run-on-esp32.md)

Mô hình INT8 riêng chạy được trên ESP32-S3 và có thể chạy trên các chip ESP32 khác. Mô hình chạy lặp lại đoạn âm thanh bạn lưu trên bo, hoặc nhận âm thanh qua USB. Mô hình này chưa dùng được mic gắn trên bo.

## Dùng app

Dùng phần này khi bạn có mô hình TFLite riêng, hoặc khi không có mô hình có sẵn nào chạy được trên bo của bạn. Mô hình phải nhận dạng sóng âm thanh làm đầu vào. [Hướng dẫn tạo mô hình riêng](1-choose-a-way.md) mô tả cách huấn luyện và đóng gói.

Bo phải đang chạy được một ứng dụng ESP-IDF, vì RSED giữ bộ khởi động và chỉ thay ứng dụng. Nếu ESP32-S3 còn trống, cài một mô hình có sẵn trước.

**Cài gói.** Nhấn **2** rồi nhấn **F7**.

![Hộp cài mô hình với ô đường dẫn và nút Cài mẫu](../../images/vi/package-install.png)

1. Dán đường dẫn tệp ZIP của bạn.
2. Nếu bạn chưa có gói, chọn **Cài mẫu · FP32**. Mẫu này nhận ra âm 440 Hz.

**Đổi sang INT8.** Nhấn **8**. Bỏ qua phần này nếu gói của bạn đã là INT8.

![Tab INT8 với mô hình FP32](../../images/vi/int8-convert.png)

1. Tab **8 INT8**.
2. Chọn mô hình.
3. Nhấn **Ctrl+K**.

![Hộp chọn âm thanh để đổi sang INT8](../../images/vi/int8-calibration.png)

1. **Âm mẫu** phù hợp với mô hình mẫu.
2. Với mô hình của bạn, bấm **Chọn WAV** và dùng âm thanh giống nơi sử dụng thật.

**Nạp lên bo.**

![Tab INT8 với mô hình đã sẵn sàng nạp](../../images/vi/int8-flash.png)

1. Chọn dòng INT8.
2. Bấm **Nạp mô hình**.
3. Sau khi nạp, **Thử mô hình này ở tab 4** chấm điểm trên PC hoặc trên bo.

![Hộp chọn âm thanh để bo tự chạy](../../images/vi/int8-audio.png)

1. **Âm mẫu** lưu một âm thử ngắn lên bo.
2. **Chọn WAV** lưu âm thanh của bạn.

Sau đó xác nhận như trang [Cài mô hình lên bo](../4-esp32/2-install-a-detector.md#bước-3-xác-nhận). Khi không có máy tính, bo chạy lặp lại đoạn âm thanh này. Mô hình INT8 riêng chưa dùng được mic gắn trên bo.

## Dùng lệnh

Chỉ mô hình TFLite `float32` đổi được sang INT8. Dùng âm thanh giống nơi sử dụng thật cho `--audio`.

```text
rsed detectors convert beeps --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8
```

```text
Largest score difference 0.0039 over 4 windows
Converted  beeps_int8
```

Chấm lại bản INT8 trên PC như trên để biết việc đổi có làm giảm điểm hay không. Sau đó nạp lên bo. Nếu ESP32-S3 đang trống, cài một mô hình có sẵn trước, vì mô hình đó mang theo bộ khởi động.

```text
rsed board install strix_4.0
rsed board install beeps_int8 --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8 --board
```

PC và bo cho cùng điểm trên dữ liệu tập.

```text
PC  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
ESP32  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

Để thử các bước đó với gói mẫu thay cho `beeps`, chạy các lệnh sau.

```text
rsed detectors install demo
rsed detectors convert rsed_demo_tone
rsed board install rsed_demo_tone_int8
```

## Đọc kết quả trên bo

Ở tab **5**, nhấn **U** và mở **Chi tiết**.

- **Cửa sổ đã xử lý** đếm số cửa sổ bo đã chạy. Số thứ hai phải lớn hơn số đầu.
- **Đạt ngưỡng** đếm các cửa sổ có ít nhất một âm đạt ngưỡng. Một âm dài có thể chiếm nhiều cửa sổ.

Cả hai số không đo độ chính xác. Để đo, chấm một thư mục ở tab 4 và chọn **Chạy trên ESP32**.

## Biết các giới hạn

| Giới hạn | Giá trị |
|---|---|
| Mô hình gốc | 8 MiB |
| Mô hình INT8 | 2 MiB |
| Bộ nhớ tensor | 2 MiB trên ESP32-S3 có PSRAM octal. Các bo khác dùng RAM trong chip nên chỉ vừa mô hình nhỏ |
| Âm thanh lưu trên bo | Bốn triệu khung trong tệp nguồn, và 2.097.152 mẫu sau khi đổi tần số, nếu phân vùng ứng dụng còn chỗ. Bo đã cài mô hình có sẵn của phiên bản này có 6 MiB cho chương trình, mô hình và âm thanh |

Mô hình phải là TFLite nhận dạng sóng mono, có một đầu vào và một đầu ra kích thước cố định, theo bố cục `NT` hoặc `NTC`. Với mô hình ONNX hoặc bộ phát hiện Python, xuất TFLite từ mã huấn luyện. Đổi đuôi tệp không chuyển được mô hình.

Firmware này chạy mô hình bằng TensorFlow Lite Micro, không dùng [engine riêng của RSED](../8-how-it-works/7-engine.md), vì mô hình của bạn có thể có các lớp khác. Firmware hỗ trợ các phép tính sau: `FULLY_CONNECTED`, `CONV_2D`, `DEPTHWISE_CONV_2D`, `MAX_POOL_2D`, `AVERAGE_POOL_2D`, `MEAN`, `REDUCE_MAX`, `REDUCE_MIN`, `ADD`, `MUL`, `NEG`, `ABS`, `PAD`, `RESHAPE`, `CONCATENATION`, `QUANTIZE`, `SOFTMAX`, `LOGISTIC`, `RELU`, `RELU6` và `HARD_SWISH`. Tab 8 nêu tên phép tính chưa được hỗ trợ.

## Kiểm tra một bo khác

RSED chỉ ghi mô hình INT8 riêng khi mọi điều sau đều đúng. Nếu không, RSED dừng và không thay đổi gì.

- Bo đã có bộ khởi động ESP-IDF và ứng dụng ESP-IDF phù hợp với chip.
- Bảng phân vùng nằm ở `0x8000` và có mã kiểm.
- Thông tin OTA cho biết ứng dụng nào khởi động, hoặc còn trống. RSED dừng khi một bản cập nhật còn chờ kiểm tra lần đầu.
- Secure Boot và mã hóa flash đang tắt.

Hãy giữ một [bản sao lưu](../4-esp32/4-backup-restore-erase.md) để quay lại firmware cũ.

## Vì sao bo Strix không nhận mô hình INT8

Đổi sang INT8 tạo một bản sao trên PC. Firmware là chương trình đang chạy trên bo. Strix 4.0 chỉ chạy mô hình có sẵn của nó. Để thay Strix bằng mô hình riêng, dùng **Nạp mô hình** ở tab 8. Giữ bản sao Strix để khôi phục khi cần.

- Để thử bản INT8 ngay, chọn dòng INT8 ở tab 8, nhấn **Enter** và chạy bộ mẫu trên **PC**.
- Để thử bo đang chạy Strix 4.0, ở tab 4 chọn bộ dữ liệu, chọn mô hình strix_4.0 và kiểm tra ESP32. Chọn **Chạy trên ESP32**. Dùng mẫu kính vỡ ở tab 1 để thử nhận dạng với Strix.
- Để đo mô hình riêng, chọn đúng bản INT8 đang chạy trên bo. Sau khi đổi bo hoặc firmware, nhấn **Kiểm tra lại ESP32** ở tab 4 hoặc **U** ở tab 5. Ứng dụng không tự thay firmware.

---

**Trang trước:** [Cài và dùng mô hình của bạn](5-install-and-use.md) · **Trang tiếp theo:** [Các tab và phím của app](../6-reference/1-app-pages-and-keys.md)
