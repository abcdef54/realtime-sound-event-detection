# Vì sao RSED đủ nhanh cho ESP32

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 4 trên 5 · [English](../../en/8-how-it-works/4-speed.md)

ESP32-S3 phải xong một cửa sổ trước khi cửa sổ tiếp theo đến, nên có 1.000 ms. Strix 4.0 cần **344 ms** trên một lõi. Trang này cho biết những thay đổi nào làm được điều đó và mỗi thay đổi tiết kiệm bao nhiêu thời gian.

Mọi số đo đến từ một ESP32-S3 N16R8 ở 240 MHz.

## Thời gian nằm ở đâu

| Bước | Thời gian cho mỗi giây âm thanh | Tỷ lệ |
|---|---:|---:|
| Tính phổ | 41,4 ms | 12,0% |
| Mạng nơ-ron, gồm cả bước đổi đầu vào sang INT8 | 301,3 ms | 87,5% |
| Các head và luật cho cả hai môi trường | 1,7 ms | 0,5% |
| **Tổng** | **344,4 ms** | 100% |

Bo còn rảnh 656 ms. Cửa sổ đầu tiên của một bản ghi mất 383 ms, vì chưa có phần phổ nào trước đó để dùng lại.

## Từng tối ưu, trước và sau

Mỗi dòng là một phép đo riêng. Một số dòng dùng mô hình trước đây có cùng mạng MN04, nên đừng cộng các mức tiết kiệm với nhau.

| Tối ưu | Phần được đo | Trước | Sau |
|---|---|---:|---:|
| INT8 thay cho FP32 | Mạng MN04 | 3.944 ms | **299,7 ms** |
| Mã tính phổ nhanh hơn | Phổ của trọn cửa sổ 2 giây | 146,5 ms | **80,5 ms** |
| Dùng lại phổ cũ | Phổ cho mỗi giây mới | 80,5 ms | **41,4 ms** |
| Đóng gói lớp tích chập đầu | Lớp đầu của Strix 3.4 | 31,5 ms | **12,4 ms** |
| | Cả mạng của Strix 3.4 | 307,2 ms | **288,1 ms** |
| Lõi thứ hai, tùy chọn | Strix 4.0, mọi bước | 344,4 ms | **319,2 ms** |

### INT8 thay cho FP32

ESP32-S3 có lệnh SIMD, tính được nhiều số 8 bit cùng lúc. Bộ hàm ESP-NN của Espressif dùng các lệnh này cho các lớp của mạng. Mạng FP32 không dùng được. Nếu không có INT8, MN04 cần gần 4 giây cho một cửa sổ, quá chậm.

### Mã tính phổ nhanh hơn

Bản đầu tiên của `rsed_mel.c` mất 146,5 ms. Ba thay đổi giảm còn 80,5 ms.

| Phần | Trước | Sau | Thay đổi |
|---|---:|---:|---|
| Nhân cửa sổ và lọc đầu vào | 27,4 ms | 13,3 ms | Vòng lặp nhanh hơn |
| FFT | 64,2 ms | 39,1 ms | FFT của ESP-DSP, viết riêng cho chip này |
| Logarit | 31,3 ms | 5,6 ms | Tra bảng và không dùng phép chia |
| Các phần khác | 23,6 ms | 22,5 ms | Gần như không đổi |

FFT của ESP-DSP cũng là lý do có [khác biệt nhỏ giữa bo và máy tính](3-pc-and-esp32.md#khác-biệt-bắt-đầu-từ-đâu).

### Dùng lại phổ cũ

Hai cửa sổ cạnh nhau có chung 1 giây âm thanh. Bo giữ lại 97 trong 200 cột của phổ và chỉ tính 103 cột còn lại. 103 cột này gồm giây mới và các cột ở rìa, nơi âm thanh xung quanh đã thay đổi.

### Đóng gói lớp tích chập đầu

Lớp đầu tiên đọc một ảnh có một kênh, và ESP-NN không có đường tính nhanh cho dạng này. Firmware sắp xếp lại đầu vào để lớp này dùng được một hàm nhanh có sẵn trong ESP-NN. Đầu ra giống hệt, đến từng byte. Mã nằm trong [`esp32s3_conv.c`](../../../rsed_c/firmware/main/esp32s3_conv.c).

### Lõi thứ hai, tùy chọn

ESP-NN chia được một số lớp cho hai lõi. Bản chuẩn không chia một lớp chậm ở gần đầu mạng, nên firmware chia thêm lớp đó. Trong một phép đo riêng với Strix 3.4, cách chia này giảm lớp đó từ 23,0 xuống 13,3 ms và cả mạng từ 271,9 xuống 262,3 ms.

Bản phát hành dùng một lõi. Lõi thứ hai chỉ tiết kiệm 7% thời gian, tốn thêm 30 KiB bộ nhớ trong và không còn rảnh cho việc khác.

## Bộ nhớ

| Dữ liệu | Kích thước | Nơi lưu |
|---|---:|---|
| Mạng nơ-ron | 969.552 byte | Flash |
| Bộ nhớ làm việc của mạng | 541 KiB | PSRAM |
| Hai giây âm thanh | 125 KiB | PSRAM |
| Phổ | 100 KiB | RAM trong |

Bộ nhớ làm việc lớn hơn phần RAM trong còn trống, nên Strix 4.0 cần PSRAM. RSED chỉ hỗ trợ bo có PSRAM octal. Trang [Mic và bo mạch được hỗ trợ](../6-reference/8-hardware.md) có danh sách.

## Đã thử nhưng không dùng

- **Đặt bộ nhớ làm việc trong RAM trong.** Chuyển một số vùng đệm vào RAM trong chỉ tiết kiệm tối đa 0,5 ms với MN04.
- **Mạng lớn hơn.** Riêng mạng MN05 đã mất 390,7 ms. Mạng động dymn04 mất 1.272 ms, vượt giới hạn.

## Đo trên bo của bạn

[Build firmware](../7-development/6-firmware.md) rồi làm theo phần về ứng dụng `bench` ở trang đó. Các tùy chọn `RSED_S3_STEM`, `RSED_MEL_FFT` và `RSED_DETECT_DUAL_CORE` bật hoặc tắt các tối ưu này.

[Strix 4.0 trên bo](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Mạng và lớp tích chập đầu](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Phổ](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Trang trước:** [Máy tính và ESP32 khác nhau thế nào](3-pc-and-esp32.md) · **Trang tiếp theo:** [Bo hoạt động một mình như thế nào](5-board-alone.md)
