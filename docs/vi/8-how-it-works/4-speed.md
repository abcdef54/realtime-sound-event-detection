# Vì sao RSED đủ nhanh cho ESP32

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 4 trên 7 · [English](../../en/8-how-it-works/4-speed.md)

Strix 4.0 chạy kịp thời gian thực trên ESP32-S3 với cấu hình hiện tại: cửa sổ dài 2 giây và bước trượt (hop) 1 giây. Mỗi giây có một cửa sổ mới, nên bo có 1.000 ms để xử lý xong. Toàn bộ mô hình, từ tính phổ đến luật cảnh báo, mất **116 ms** trên một lõi.

Kết quả này chỉ đúng với Strix 4.0. Mô hình của bạn có thể có mạng, độ dài cửa sổ hoặc bước trượt khác, nên không chắc chắn sẽ kịp. Hãy [đo lại mô hình đó](#mô-hình-của-bạn-cần-đo-lại).

Trang này cho biết những thay đổi nào làm được điều đó và mỗi thay đổi tiết kiệm bao nhiêu thời gian. Thay đổi lớn nhất là [engine riêng của RSED](7-engine.md), có trang riêng.

Mọi số đo đến từ một ESP32-S3 N16R8 ở 240 MHz.

## Thời gian nằm ở đâu

| Bước | Thời gian cho mỗi giây âm thanh | Tỷ lệ |
|---|---:|---:|
| Tính phổ | 24,3 ms | 21,1% |
| Mạng nơ-ron | 89,5 ms | 77,5% |
| Các head và luật cho cả hai môi trường | 1,7 ms | 1,4% |
| **Tổng** | **115,5 ms** | 100% |

Bo còn rảnh 884 ms. Cửa sổ đầu tiên của một bản ghi mất 167 ms, vì chưa có giây nào trước đó để dùng lại.

Khoảng 40% công việc này được chia nhỏ và làm ngay trong lúc âm thanh đến. Sau mẫu cuối cùng của một cửa sổ, bo cần khoảng 60 ms để có kết quả.

Mục [Tốc độ trên ESP32-S3](../6-reference/7-detectors-and-scores.md#tốc-độ-trên-esp32-s3) có cả thời gian và bộ nhớ khi dùng mic, Wi-Fi và MQTT.

## Từng bước, trước và sau

Mỗi dòng thêm một thay đổi so với dòng trên, riêng dòng cuối thay cả engine. Thời gian là của Strix 4.0 cho mỗi giây âm thanh.

| Firmware | Tính phổ | Mạng nơ-ron | Tổng |
|---|---:|---:|---:|
| Mạng INT8 viết bằng C thường | 58,4 ms | 1.768,9 ms | 1.828,9 ms |
| + ESP-NN cho mạng | 58,4 ms | 320,0 ms | 380,0 ms |
| + ESP-DSP cho phổ | 41,4 ms | 320,2 ms | 363,3 ms |
| + đóng gói lớp tích chập đầu | 41,4 ms | 301,3 ms | 344,4 ms |
| + chuyển phổ sang PSRAM, phiên bản 0.26.0 | 44,0 ms | 301,7 ms | 347,3 ms |
| Engine của RSED, **phiên bản này** | 24,3 ms | 89,5 ms | **115,5 ms** |

Phiên bản này nhanh gấp **3,0 lần** phiên bản 0.26.0 và gấp **15,8 lần** cùng mạng đó viết bằng C thường. Bản C thường mất nhiều hơn 1.000 ms cho phép. Mọi dòng đều đã dùng INT8 và dùng lại phổ cũ. Dòng đầu là trung vị của 21 cửa sổ từ bốn bản ghi. Bốn dòng tiếp theo là trung vị của 247 cửa sổ từ 31 bản ghi. Dòng cuối là trung vị của 50 cửa sổ từ 12 bản ghi.

Bốn dòng cuối cho ra cùng đặc trưng, điểm và cảnh báo, đến từng byte. ESP-DSP làm tròn phổ khác với hai dòng đầu, và engine của RSED làm tròn đúng theo cách đó. Đây là nguồn của [khác biệt nhỏ giữa bo và máy tính](3-pc-and-esp32.md#khác-biệt-bắt-đầu-từ-đâu).

### INT8 và bộ xử lý vector

ESP32-S3 có các lệnh tính 16 số 8 bit cùng lúc. Mạng FP32 không dùng được các lệnh này. Trong một phép đo trước đây, bản FP32 của cùng mạng MN04 mất 3.944 ms. Các phiên bản đến 0.26.0 dùng những lệnh này qua ESP-NN, bộ hàm của Espressif. Engine của RSED có các vòng lặp riêng cho chúng.

### Mã tính phổ nhanh hơn

Bản đầu tiên của `rsed_mel.c` mất 146,5 ms cho trọn cửa sổ 2 giây. Ba thay đổi giảm còn 80,5 ms. Bảng ở trên chỉ cho thấy thay đổi thứ hai.

| Phần | Trước | Sau | Thay đổi |
|---|---:|---:|---|
| Nhân cửa sổ và lọc đầu vào | 27,4 ms | 13,3 ms | Vòng lặp nhanh hơn |
| FFT | 64,2 ms | 39,1 ms | FFT của ESP-DSP, viết riêng cho chip này |
| Logarit | 31,3 ms | 5,6 ms | Tra bảng và không dùng phép chia |
| Các phần khác | 23,6 ms | 22,5 ms | Gần như không đổi |

[Mã tính phổ mới](7-engine.md#phần-tính-phổ-cũng-được-viết-lại) đi cùng engine của RSED. Nó cần 47,0 ms cho trọn một cửa sổ và cho ra cùng các byte đó.

### Dùng lại giây chung

Hai cửa sổ cạnh nhau có chung 1 giây âm thanh. Các phiên bản đến 0.26.0 giữ lại phần phổ mà cả hai cửa sổ cần. Nhờ đó thời gian tính phổ giảm từ 80,5 xuống 41,4 ms.

Engine của RSED chỉ tính mỗi cột phổ một lần. Nó còn giữ lại kết quả của 13 lớp đầu của mạng, tiết kiệm 29 ms cho mỗi cửa sổ.

### Lớp đầu tiên của mạng

Lớp đầu tiên đọc một ảnh có một kênh, và ESP-NN không có đường tính nhanh cho dạng này. Các phiên bản đến 0.26.0 sắp xếp lại đầu vào để lớp này dùng được một hàm nhanh khác của ESP-NN, tiết kiệm 18,9 ms. Trong engine của RSED, lớp này có vòng lặp riêng và không cần bước đó.

### Một lõi

Mô hình dùng một lõi. Lõi còn lại chạy Wi-Fi, MQTT và USB, nên các việc này không làm chậm phần phân tích. Bo chỉ dùng 116 ms trong 1.000 ms, nên thêm lõi thứ hai cho mạng cũng không giúp mô hình tốt hơn.

## Bộ nhớ

| Dữ liệu | Kích thước | Nơi lưu |
|---|---:|---|
| Mạng nơ-ron | 865.408 byte | Flash |
| Bộ nhớ làm việc của mạng | 62 KiB | RAM trong |
| Âm thanh cho cột phổ kế tiếp | 2,5 KiB | RAM trong |
| Âm thanh từ mic, khi có PSRAM | 41 giây, 2,5 MiB | PSRAM |
| Âm thanh từ mic, khi không có PSRAM | 1,3 giây, 80 KiB | RAM trong |

Phiên bản 0.26.0 cần 542 KiB cho mạng, 125 KiB cho hai giây âm thanh và 100 KiB cho phổ của chúng. Từng đó không vừa RAM trong, nên phiên bản đó chỉ chạy trên bo có PSRAM. Engine của RSED không bao giờ giữ âm thanh, phổ hoặc tensor lớn của cả một cửa sổ. Trang [Mic và bo mạch được hỗ trợ](../6-reference/8-hardware.md) có danh sách bo.

## Mô hình của bạn cần đo lại

Bo chạy kịp khi thời gian xử lý một cửa sổ ngắn hơn bước trượt. Bước trượt 1 giây cho bo 1.000 ms. Bước trượt 0,5 giây chỉ cho 500 ms. Mạng lớn hơn hoặc cửa sổ dài hơn thường cần nhiều thời gian hơn.

Engine của RSED chỉ chạy các mô hình có sẵn. Mô hình của bạn chạy bằng TensorFlow Lite Micro, nên các số đo ở trang này không áp dụng cho nó.

Sau khi [nạp mô hình lên bo](../5-custom-detectors/6-run-on-esp32.md), mở **Chi tiết** ở tab **5** và tìm dòng [**Kịp thời gian xử lý**](../4-esp32/2-install-a-detector.md#bước-6-so-bo-với-máy-tính). Đo lại mỗi khi bạn đổi mô hình, độ dài cửa sổ, bước trượt hoặc loại bo.

## Đo các bước này trên bo của bạn

- Với phiên bản này, cài mô hình rồi phát lại một bản ghi. Kết quả có thời gian của từng bước.
- Với các dòng từ phiên bản 0.26.0 trở về trước, build firmware từ tag `v0.26.0`. Các tùy chọn `RSED_S3_STEM` và `RSED_MEL_FFT` của bản đó tắt được từng bước. `CONFIG_NN_ANSI_C=y` trong `sdkconfig` thay ESP-NN bằng C thường.
- [Ứng dụng `bench`](../7-development/6-firmware.md#đo-tốc-độ) đo một mạng bằng TensorFlow Lite Micro và ESP-NN.

[Từng bước trên Strix 4.0 đến phiên bản 0.26.0](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/speed/README.md) · [Strix 4.0 trên bo](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Mạng và lớp tích chập đầu](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Phổ](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Trang trước:** [Máy tính và ESP32 khác nhau thế nào](3-pc-and-esp32.md) · **Trang tiếp theo:** [Bo hoạt động một mình như thế nào](5-board-alone.md)
