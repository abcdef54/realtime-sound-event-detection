# Chọn cách tạo mô hình

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 1 trên 6 · [English](../../en/5-custom-detectors/1-choose-a-way.md)

Bạn có thể đưa mô hình của mình vào RSED. Sau khi cài, bạn dùng mô hình đó trong app, trong lệnh `rsed` và trong Python như một mô hình có sẵn.

## Chọn cách làm

| Bạn có | Cách làm |
|---|---|
| Âm thanh đã gán nhãn, chưa có mô hình | [A. Huấn luyện một mô hình nhỏ](2-train-a-model.md) |
| Một tệp `.tflite` hoặc `.onnx` nhận dạng sóng âm thanh | [B. Đóng gói mô hình có sẵn](3-package-a-model.md) |
| Mô hình cần bước xử lý riêng, ví dụ log-mel hoặc PyTorch | [C. Viết bộ phát hiện bằng Python](4-python-detector.md) |

Mỗi loại mô hình chạy được ở những nơi sau.

| Nơi chạy | TFLite | ONNX | Python |
|---|---|---|---|
| Tệp âm thanh, tab 3 | Có | Có | Có |
| Chấm điểm thư mục, tab 4 | Có | Có | Có |
| So sánh, tab 7 | Có | Có | Có |
| Mic của máy tính, lệnh `rsed listen` | Có | Có | Không |
| Mic của máy tính, tab 6 | Sau khi đổi sang INT8 | Không | Không |
| ESP32 qua USB, tab 8 | Sau khi đổi sang INT8 | Không | Không |
| Mic gắn trên ESP32, bo tự nghe | Không | Không | Không |

## Thử toàn bộ các bước với gói mẫu

Gói mẫu phát hiện âm 440 Hz. Gói này cho bạn thấy từng bước mà không cần huấn luyện.

1. Nhấn **2** rồi **F7**. Chọn **Cài mẫu · FP32** và nhấn **Enter**.
2. Nhấn **4** rồi **Ctrl+T**. Chọn `rsed_demo_tone` và bấm **Chạy trên PC**. Bộ mẫu có hai tệp, mỗi tệp một giây. Kết quả là 1/1 sự kiện và F1 bằng 100%.
3. Nhấn **8**. Chọn dòng FP32, nhấn **Enter** và chọn **Âm mẫu**. RSED cài một bản INT8.
4. Nhấn **Enter** trên dòng INT8 để mở tab 4. Chạy lại bộ mẫu trên PC.
5. Nhấn **1** và chọn **Đặt lại mẫu** để xóa kết quả mẫu và hai gói mẫu. Bản ghi và nhãn của bạn vẫn còn.

Điểm trên hai tệp tự tạo không nói lên điều gì về âm thanh thật.

---

**Trang trước:** [Điều khiển bo bằng Python](../4-esp32/6-board-python.md) · **Trang tiếp theo:** [Huấn luyện một mô hình nhỏ](2-train-a-model.md)
