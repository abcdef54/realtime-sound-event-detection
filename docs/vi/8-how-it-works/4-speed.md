# Vì sao RSED đủ nhanh cho ESP32

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 4 trên 6 · [English](../../en/8-how-it-works/4-speed.md)

Strix 4.0 chạy kịp thời gian thực trên ESP32-S3 với cấu hình hiện tại: cửa sổ dài 2 giây và bước trượt (hop) 1 giây. Mỗi giây có một cửa sổ mới, nên bo có 1.000 ms để xử lý xong. Toàn bộ mô hình, từ tính phổ đến luật cảnh báo, mất **347 ms** trên một lõi.

Kết quả này chỉ đúng với Strix 4.0. Mô hình của bạn có thể có mạng, độ dài cửa sổ hoặc bước trượt khác, nên không chắc chắn sẽ kịp. Hãy [đo lại mô hình đó](#mô-hình-của-bạn-cần-đo-lại).

Trang này cho biết những thay đổi nào làm được điều đó và mỗi thay đổi tiết kiệm bao nhiêu thời gian.

Mọi số đo đến từ một ESP32-S3 N16R8 ở 240 MHz.

## Thời gian nằm ở đâu

| Bước | Thời gian cho mỗi giây âm thanh | Tỷ lệ |
|---|---:|---:|
| Tính phổ | 44,0 ms | 12,7% |
| Mạng nơ-ron, gồm cả bước đổi đầu vào sang INT8 | 301,7 ms | 86,8% |
| Các head và luật cho cả hai môi trường | 1,7 ms | 0,5% |
| **Tổng** | **347,3 ms** | 100% |

Bo còn rảnh 653 ms. Cửa sổ đầu tiên của một bản ghi mất 385 ms, vì chưa có phần phổ nào trước đó để dùng lại.

Khi dùng mic riêng, Wi-Fi và MQTT, bo mất 350 ms. Trang [Mô hình và điểm số](../6-reference/7-detectors-and-scores.md#tốc-độ-trên-esp32-s3) có cả bộ nhớ trong hai trường hợp.

## Từng tối ưu, trước và sau

Mỗi dòng thêm một thay đổi so với dòng trên. Thời gian là của Strix 4.0 cho mỗi giây âm thanh.

| Firmware | Tính phổ | Mạng nơ-ron | Tổng |
|---|---:|---:|---:|
| Mạng INT8 viết bằng C thường | 58,4 ms | 1.768,9 ms | 1.828,9 ms |
| + ESP-NN cho mạng | 58,4 ms | 320,0 ms | 380,0 ms |
| + ESP-DSP cho phổ | 41,4 ms | 320,2 ms | 363,3 ms |
| + đóng gói lớp tích chập đầu | 41,4 ms | 301,3 ms | 344,4 ms |
| + chuyển phổ sang PSRAM, **bản phát hành** | 44,0 ms | 301,7 ms | **347,3 ms** |
| + lõi thứ hai, tùy chọn | 44,0 ms | 276,5 ms | 322,2 ms |

Bản phát hành nhanh gấp **5,3 lần** cùng mạng đó viết bằng C thường. Bản C thường mất nhiều hơn 1.000 ms cho phép. Mọi dòng đều đã dùng INT8 và dùng lại phổ cũ. Mỗi dòng là trung vị của 247 cửa sổ từ 31 bản ghi, riêng dòng đầu là 21 cửa sổ từ bốn bản ghi trong số đó.

Bốn dòng cuối cho ra cùng đặc trưng, điểm và cảnh báo, đến từng byte. ESP-DSP làm tròn phổ khác với hai dòng đầu, nên có [khác biệt nhỏ giữa bo và máy tính](3-pc-and-esp32.md#khác-biệt-bắt-đầu-từ-đâu).

### INT8 và ESP-NN

ESP32-S3 có lệnh SIMD, tính được nhiều số 8 bit cùng lúc. Bộ hàm ESP-NN của Espressif dùng các lệnh này cho các lớp của mạng. Mạng FP32 không dùng được. Trong một phép đo trước đây, bản FP32 của cùng mạng MN04 mất 3.944 ms.

### Mã tính phổ nhanh hơn

Bản đầu tiên của `rsed_mel.c` mất 146,5 ms cho trọn cửa sổ 2 giây. Ba thay đổi giảm còn 80,5 ms. Bảng ở trên chỉ cho thấy thay đổi thứ hai.

| Phần | Trước | Sau | Thay đổi |
|---|---:|---:|---|
| Nhân cửa sổ và lọc đầu vào | 27,4 ms | 13,3 ms | Vòng lặp nhanh hơn |
| FFT | 64,2 ms | 39,1 ms | FFT của ESP-DSP, viết riêng cho chip này |
| Logarit | 31,3 ms | 5,6 ms | Tra bảng và không dùng phép chia |
| Các phần khác | 23,6 ms | 22,5 ms | Gần như không đổi |

### Dùng lại phổ cũ

Hai cửa sổ cạnh nhau có chung 1 giây âm thanh. Bo giữ lại 97 trong 200 cột của phổ và chỉ tính 103 cột còn lại. 103 cột này gồm giây mới và các cột ở rìa, nơi âm thanh xung quanh đã thay đổi. Nhờ đó thời gian tính phổ giảm từ 80,5 xuống 41,4 ms.

### Đóng gói lớp tích chập đầu

Lớp đầu tiên đọc một ảnh có một kênh, và ESP-NN không có đường tính nhanh cho dạng này. Firmware sắp xếp lại đầu vào để lớp này dùng được một hàm nhanh có sẵn trong ESP-NN. Mạng chạy nhanh hơn 18,9 ms, và đầu ra giống hệt, đến từng byte. Trong một phép đo riêng với Strix 3.4, riêng lớp này giảm từ 31,5 xuống 12,4 ms. Mã nằm trong [`esp32s3_conv.c`](../../../rsed_c/firmware/main/esp32s3_conv.c).

### Chuyển phổ sang PSRAM

Thay đổi này tiết kiệm bộ nhớ, không tiết kiệm thời gian. Phổ chiếm 100 KiB và từng là vùng nhớ lớn nhất trong RAM trong. Khi nằm ở PSRAM, phổ làm mỗi giây âm thanh tốn thêm 3 ms, đổi lại RAM trong có chỗ cho những phần không dùng được PSRAM.

### Lõi thứ hai, tùy chọn

ESP-NN chia được một số lớp cho hai lõi. Bản chuẩn không chia một lớp chậm ở gần đầu mạng, nên firmware chia thêm lớp đó. Việc chia này tiết kiệm 8,6 ms.

Bản phát hành dùng một lõi. Lõi thứ hai chỉ tiết kiệm 7% thời gian, cần thêm tới 53 KiB bộ nhớ trong và không còn rảnh cho việc khác.

## Bộ nhớ

| Dữ liệu | Kích thước | Nơi lưu |
|---|---:|---|
| Mạng nơ-ron | 969.552 byte | Flash |
| Bộ nhớ làm việc của mạng | 541 KiB | PSRAM |
| Hai giây âm thanh | 125 KiB | PSRAM |
| Phổ | 100 KiB | PSRAM |

Bộ nhớ làm việc lớn hơn phần RAM trong còn trống, nên Strix 4.0 cần PSRAM. RSED chỉ hỗ trợ bo có PSRAM octal. Trang [Mic và bo mạch được hỗ trợ](../6-reference/8-hardware.md) có danh sách.

## Mô hình của bạn cần đo lại

Bo chạy kịp khi thời gian xử lý một cửa sổ ngắn hơn bước trượt. Bước trượt 1 giây cho bo 1.000 ms. Bước trượt 0,5 giây chỉ cho 500 ms. Mạng lớn hơn hoặc cửa sổ dài hơn thường cần nhiều thời gian hơn.

Sau khi [nạp mô hình lên bo](../5-custom-detectors/6-run-on-esp32.md), mở **Chi tiết** ở tab **5** và tìm dòng [**Kịp thời gian xử lý**](../4-esp32/2-install-a-detector.md#bước-6-so-bo-với-máy-tính). Đo lại mỗi khi bạn đổi mô hình, độ dài cửa sổ, bước trượt hoặc loại bo.

## Đo từng tối ưu trên bo của bạn

[Build firmware](../7-development/6-firmware.md) rồi làm theo phần về ứng dụng `bench` ở trang đó. Các tùy chọn `RSED_S3_STEM`, `RSED_MEL_FFT`, `RSED_DETECT_DUAL_CORE` và `RSED_S3_POINTWISE_SPLIT` bật hoặc tắt các tối ưu này. `CONFIG_NN_ANSI_C=y` trong `sdkconfig` thay ESP-NN bằng C thường.

[Từng tối ưu trên Strix 4.0](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/speed/README.md) · [Strix 4.0 trên bo](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Mạng và lớp tích chập đầu](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Phổ](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Trang trước:** [Máy tính và ESP32 khác nhau thế nào](3-pc-and-esp32.md) · **Trang tiếp theo:** [Bo hoạt động một mình như thế nào](5-board-alone.md)
