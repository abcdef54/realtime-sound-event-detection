# Máy tính và ESP32 khác nhau thế nào

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 3 trên 7 · [English](../../en/8-how-it-works/3-pc-and-esp32.md)

ESP32-S3 chạy cùng mô hình với máy tính, dùng cùng mô hình INT8, cùng các head, luật và ngưỡng. Kết quả rất gần nhau nhưng không phải lúc nào cũng giống hệt. Trang này cho biết khác biệt nhỏ đó từ đâu ra và ảnh hưởng đến mức nào.

## Phần nào giống hệt nhau

| Bước | Máy tính | ESP32-S3 | Kết quả có giống nhau không |
|---|---|---|---|
| Tính phổ | `rsed_mel.c` với FFT chung cho mọi máy | `rsed_spectrum.c` với FFT viết cho chip này | **Gần như giống.** Vài giá trị lệch một nấc INT8 nhỏ nhất |
| Mạng nơ-ron | Mô hình INT8, chạy bằng LiteRT | Cùng mô hình INT8, chạy bằng [engine của RSED](7-engine.md) | Có, khi đầu vào giống nhau |
| Head và luật | Python | C | Có, khi đặc trưng giống nhau |

Các phép thử cho hai dòng cuối không thấy khác biệt nào:

- Với 296 cửa sổ âm thanh thật, mạng cho ra đúng từng byte như nhau trên bo và trên máy tính. Phép thử này dùng TensorFlow Lite Micro, và [engine của RSED cho ra cùng các byte đó](7-engine.md#vì-sao-kết-quả-vẫn-giống).
- Với 5.909 cửa sổ của 98 bản ghi thực tế, luật bằng C trên bo và luật bằng Python cho cùng quyết định từ cùng đặc trưng.

## Khác biệt bắt đầu từ đâu

FFT đổi âm thanh thành các tần số. FFT trên bo nhanh hơn và làm tròn các chữ số cuối theo thứ tự khác. Sau khi đổi sang INT8, cứ 100.000 giá trị đầu vào thì có từ một đến bốn giá trị lệch một nấc.

Mạng INT8 có thể nhạy với một nấc như vậy. Một đầu vào thay đổi làm nhiều đầu ra xê dịch một chút, vì lớp nào cũng làm tròn kết quả về số nguyên. Thay đổi này thường quá nhỏ để nhận ra. Nó chỉ quan trọng khi một điểm đang nằm sát ngưỡng. Khi đó một bên báo còn bên kia không báo, hoặc báo chậm hơn một giây.

Máy tính cũng nhạy như vậy. Đây là tính chất của mô hình INT8, không phải của bo.

## Kết quả thay đổi bao nhiêu

Cùng 98 bản ghi được chạy trên máy tính và trên một ESP32-S3 N16R8 với Strix 4.0. Các bản ghi có 355 sự kiện đã gắn nhãn.

| Số đo | Yên tĩnh, máy tính | Yên tĩnh, ESP32 | Bệnh viện, máy tính | Bệnh viện, ESP32 |
|---|---:|---:|---:|---:|
| Đúng loại âm trong 5 giây | 287 | 284 | 251 | 244 |
| Loại âm bất kỳ trong 5 giây | 310 | 311 | 276 | 271 |
| Đúng loại âm, không giới hạn thời gian | 305 | 303 | 272 | 270 |
| Precision của cảnh báo | 70,09% | 70,81% | 75,58% | 77,60% |
| F1 trong 5 giây | 75,08% | 75,13% | 73,06% | 72,90% |

- Khoảng 3% cửa sổ có quyết định khác nhau: 185 trên 5.909 ở Yên tĩnh và 181 ở Bệnh viện.
- Khác biệt xảy ra theo cả hai chiều. Ở Yên tĩnh, có 4 sự kiện chỉ máy tính tìm được trong 5 giây và 1 sự kiện chỉ bo tìm được. Ở Bệnh viện, hai số này là 8 và 1.
- F1 thay đổi chưa đến 0,2 điểm phần trăm.

Dự án chấp nhận khác biệt này. Bo có thể tính theo thứ tự của FFT chung để giảm số đầu vào bị lệch, nhưng sẽ tốn thêm thời gian trong mỗi giây.

## INT8 và mô hình gốc

Đổi sang INT8 là thay đổi lớn hơn, và mọi mô hình có sẵn đều đã dùng INT8. Mạng gốc dùng số 32 bit (FP32). INT8 lưu mỗi số trong 8 bit, nên mô hình chỉ còn khoảng một phần ba kích thước và chạy nhanh gấp hơn 30 lần trên ESP32-S3. Bản FP32 của MN04 cần khoảng 4 giây cho một cửa sổ, quá chậm để chạy mỗi giây một cửa sổ.

INT8 làm điểm thay đổi nhiều hơn so với việc chuyển sang bo. Vì vậy các head và ngưỡng của Strix 4.0 được tạo từ đặc trưng INT8, không phải từ đặc trưng FP32. Bạn cũng nên làm như vậy với mô hình riêng: đo bản INT8, và đặt lại ngưỡng nếu điểm đã thay đổi.

## Kiểm tra trên bo của bạn

Mở một bản ghi ở tab 3 và nhấn **B** để chạy trên cả máy tính và bo. Nhấn **D** để chỉ xem các cảnh báo khác nhau. Trang [Cài mô hình lên bo](../4-esp32/2-install-a-detector.md) giải thích kết quả.

[Strix 4.0 trên bo, kèm toàn bộ dữ liệu](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [So sánh từng bước](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md) · [Lần so sánh mạng đầu tiên](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Trang trước:** [Hai môi trường và cách tune](2-profiles-and-tuning.md) · **Trang tiếp theo:** [Vì sao RSED đủ nhanh cho ESP32](4-speed.md)
