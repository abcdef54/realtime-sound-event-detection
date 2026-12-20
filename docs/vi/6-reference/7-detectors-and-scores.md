# Mô hình và điểm số

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 7 trên 9 · [English](../../en/6-reference/7-detectors-and-scores.md)

App và các lệnh dùng được các mô hình này mà không cần tải thêm gì.

## Các mô hình có sẵn

Chạy `rsed detectors` để tìm mã mô hình có sẵn dùng với `rsed real-life run --model`. Mỗi [gói](../../../src/rsed/resources/detectors) gồm mô hình trích xuất đặc trưng, cấu hình, các bộ phân loại đã huấn luyện và quy tắc cảnh báo.

```bash
rsed detectors                   # Liệt kê bộ phát hiện và cấu hình đã cài
rsed detectors strix_4.0         # Xem các loại âm thanh, đặc trưng và độ dài cửa sổ và bước trượt
rsed models                      # Liệt kê các mạng EfficientAT dùng cho rsed infer
rsed real-life run --help        # Xem các tùy chọn và ví dụ của lệnh
```

Khi viết tập lệnh, thêm `--json` vào `rsed detectors` hoặc `rsed models` để nhận kết quả dạng JSON. Dùng `rsed --help` để xem tất cả các lệnh.

| Mã gói | Backbone | Cấu hình | Khi nào nên dùng |
|---|---|---|---|
| [`strix_4.0`](../../../src/rsed/resources/detectors/strix_4.0) | MN04 | Cả hai | Bắt đầu với bản ghi mới |
| [`tyto_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/tyto_3.6/README.md) | MN02 | Cả hai | Thử mô hình nhỏ hơn với 54 đặc trưng mỗi cửa sổ |
| [`strix_3.8`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/README.md) | MN04 | Cả hai | So sánh với ngưỡng cảnh báo của phiên bản trước |
| [`strix_3.7_quiet`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) | MN04 | Quiet | So sánh khả năng phát hiện tiếng người lớn khóc trong phòng yên tĩnh |
| [`strix_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.6/README.md) | MN04 | Cả hai | Tái lập thí nghiệm phát hiện tiếng kính vỡ |

## Kết quả của Strix 4.0

Khi phát hành Strix 4.0, nhóm thử nghiệm dùng cùng 98 bản ghi từ YouTube, phim và chương trình truyền hình trên PC và ESP32-S3. Mỗi kết quả cho biết mô hình phát hiện được bao nhiêu trong số 355 sự kiện đã gắn nhãn và tỷ lệ tương ứng (recall).

**Class-aware** kiểm tra loại âm thanh, với [một số ngoại lệ cho các âm thanh tương tự nhau](../../../src/rsed/reallife/evaluate.py). **@5s** tính các lần phát hiện trong 5 giây đầu kể từ khi sự kiện bắt đầu. **@any** bỏ giới hạn 5 giây nhưng vẫn yêu cầu thời điểm phát hiện khớp với sự kiện.

| Cấu hình | Thiết bị | Class-aware @5s | Class-aware @any |
|---|---|---:|---:|
| Quiet (`home`) | PC | 287/355 (80,85%) | 305/355 (85,92%) |
| Quiet | ESP32-S3 | 284/355 (80,00%) | 303/355 (85,35%) |
| Hospital (`hospital`) | PC | 251/355 (70,70%) | 272/355 (76,62%) |
| Hospital | ESP32-S3 | 244/355 (68,73%) | 270/355 (76,06%) |

Khi chạy lại trên Linux với mã C tính phổ từ RSED 0.5.0, Quiet phát hiện 289 sự kiện trong 5 giây đầu và 306 sự kiện khi bỏ giới hạn này. Kết quả Hospital giữ nguyên. Khi kiểm thử hồi quy, hãy [kiểm tra bộ nhãn và môi trường chạy](../7-development/4-tests.md#tạo-lại-kết-quả-tham-chiếu) trước khi so sánh.

Trên PC với cấu hình `hospital`, Strix 4.0 phát hiện thêm 2 trường hợp tiếng hét và 2 trường hợp trẻ khóc trong vòng 5 giây so với Strix 3.8. Kết quả ở Quiet giữ nguyên. Nhóm đã dùng các bản ghi này để tinh chỉnh bộ phát hiện. Hiệu quả tại một bệnh viện mới vẫn chưa được kiểm chứng.

[Ghi chú phát hành](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [Kết quả PC](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [Kết quả ESP32-S3](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [So sánh 16 phiên bản mô hình](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Tốc độ trên ESP32-S3

**ESP32-S3 N16R8** chạy Strix 4.0 theo thời gian thực ở 240 MHz. Firmware `detect` nhận âm thanh qua USB và đánh giá cả hai cấu hình ngay trên bo mạch. Các số đo dưới đây dựa trên 247 cửa sổ từ 31 đoạn âm thanh truyền liên tục, không tính thời gian truyền qua USB.

| Số lõi chạy mô hình | Thời gian trung vị cho 1 giây âm thanh | Phân vị thứ 95 | Bộ nhớ heap nội còn trống sau khi chạy |
|---|---:|---:|---:|
| 1 (mặc định) | 344,4 ms | 344,5 ms | 104,9 KiB |
| 2 | 319,2 ms | 319,8 ms | 75,3 KiB |

Ứng dụng chiếm **1,35 MiB** trong tổng số 16 MiB flash. Bộ nhớ PSRAM còn trống **6,87 MiB** trên tổng số 8 MiB. Với cấu hình mặc định, lõi thứ hai có thể đảm nhiệm các tác vụ khác.

[Số đo và dữ liệu gốc của Strix 4.0 trên bo mạch](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Các thử nghiệm trước trên bo mạch](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md)

---

**Trang trước:** [Gói mô hình](6-detector-packages.md) · **Trang tiếp theo:** [Mic và bo mạch được hỗ trợ](8-hardware.md)
