# Chạy INT8 nhanh hơn trên x86

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 9 trên 9 · [English](../../en/7-development/9-int8-on-x86.md)

Delegate trên máy tính tăng tốc tích chập 1×1 bằng phép nhân vô hướng AVX-VNNI và tích chập theo chiều sâu bằng AVX2. Cả hai cộng dồn bằng số 32 bit, rồi áp dụng hệ số của từng kênh, hai bước làm tròn tham chiếu và giới hạn của hàm kích hoạt đi kèm. LiteRT chạy các lớp còn lại bằng nhân tham chiếu. Mỗi tiến trình trích đặc trưng có trình thông dịch và trọng số đã đóng gói riêng.

## Build và sử dụng

Chạy các lệnh này từ thư mục gốc của kho mã nguồn, trên Linux x86-64 có AVX2 và AVX-VNNI. Bản đã đo dùng GCC 15.2, CMake và ai-edge-litert 2.4.0 trong môi trường `export`. CMake tải sáu tệp header đã cố định mã kiểm. Để build ngoại tuyến, thêm `-DLITERT_SOURCE_DIR=/path/to/LiteRT-v2.4.0` ở bước cấu hình.

```bash
cmake -S rsed_c/host/int8 -B build/host-int8 -DCMAKE_BUILD_TYPE=Release
cmake --build build/host-int8
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python -m pytest -q tests/test_int8_delegate.py
.venv-export/bin/python -m rsed build features --recipe strix_3.5 --workers 8
```

Biến này cũng tăng tốc `rsed real-life run` và `rsed real-life split`. Hai lệnh đó đối chiếu 1% số cửa sổ của mỗi bản ghi với TFLite Micro. Các script nghiên cứu tạo `TFLiteRefFeatureModel` cũng dùng biến này. Bản build thông thường dùng lại các cửa sổ đã lưu và chỉ đối chiếu với TFLite Micro trên các dòng mới. Bỏ biến này để đo riêng bộ chạy tham chiếu.

## Số đo trên i7-12700H

| Mô hình | Tham chiếu, một luồng | Delegate, một luồng | Trích bằng tham chiếu, 8 tiến trình | Trích bằng delegate, 8 tiến trình |
|---|---:|---:|---:|---:|
| MN04 nghiên cứu | 22,50 ms/cửa sổ | 7,19 ms/cửa sổ | 21,03 s | 11,39 s |
| MN05 nghiên cứu | 28,16 ms/cửa sổ | 8,52 ms/cửa sổ | 25,92 s | 11,70 s |

Phép đo một luồng tính thời gian chép đầu vào và chạy trên 64 tensor cùng thứ tự cho mỗi mô hình, gồm đầu vào INT8 hằng số và ngẫu nhiên. Phép đo trích đặc trưng chạy một lần cho mỗi cấu hình trên 4.608 cửa sổ thật. Thời gian gồm khởi động tiến trình, dựng âm thanh, lọc, log-mel, suy luận và gom đặc trưng vào bộ nhớ. Thời gian dừng trước bước đối chiếu với TFLite Micro và ghi bộ nhớ đệm. Mỗi mô hình dùng flatbuffer và thông tin lượng tử hóa riêng từ nghiên cứu cho nhà yên tĩnh.

Để lặp lại phép so sánh trích đặc trưng, gọi `rsed.build.extract.run` với mô hình đặc trưng và bố cục của MN04 hoặc MN05, `workers=8` và bảng `sins_8k_test_mix_w2_h1`. Chọn 512 chỉ số dòng bằng `np.linspace(0, len(table.rows) - 1, 512, dtype=int)` và đưa vào mọi chỉ số cửa sổ của các dòng đó. Đặt `OMP_NUM_THREADS=1` và `OPENBLAS_NUM_THREADS=1` cho cả hai lần chạy. Mô hình Strix 3.5 đã đóng gói, trên mẫu nhỏ hơn gồm 1.152 cửa sổ, mất 11,10 / 7,97 / 7,65 s với 4 / 8 / 12 tiến trình tham chiếu và 5,56 / 5,13 / 4,97 s với delegate.

`rsed real-life run` với Bubo 3.5 trên 98 bản ghi (99,8 phút), không có đặc trưng lưu sẵn, mỗi bản ghi một tiến trình, tám tiến trình cùng lúc, mỗi tiến trình một luồng:

| Cách trích đặc trưng | Thời gian |
|---|---:|
| Chỉ TFLite Micro (trước đây) | 69,4 s |
| Nhân tham chiếu của LiteRT và đối chiếu TFLite Micro | 53,0 s |
| Delegate và đối chiếu TFLite Micro | 37,0 s |

Tệp đặc trưng và tệp quyết định của ba lần chạy giống nhau từng byte.

## Đối chiếu từng byte

- Cả hai mô hình nghiên cứu khớp mọi đầu ra chính và phụ của bản tham chiếu trên toàn bộ 4.608 cửa sổ. TFLite Micro tự tạo lại đúng từng byte trên 288 cửa sổ, lấy từ mỗi dòng thứ mười sáu đã chọn.
- Kiểm thử hồi quy so Tyto và Strix 3.5 trực tiếp với TFLite Micro. Kiểm thử cũng mở đầu ra của các tích chập trung gian trong một bản sao của đồ thị Strix, để kiểm tra trước khi các lớp sau làm tròn hoặc giới hạn chúng.
- Khi phát lại mô hình, đầu vào và đầu ra mong đợi trong firmware đo tốc độ ESP32-S3 đã lưu, kết quả đúng toàn bộ 118 byte của MN02, 215 byte của MN04 và 263 byte của MN05. Log của bo ghi sai khác lớn nhất bằng 0 trên cùng dữ liệu. Dữ liệu MN05 trong firmware dùng bản xuất riêng cho phép đo tốc độ. [Log đo tốc độ ESP32-S3](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/mn05_dymn04.log)

---

**Trang trước:** [Ví dụ về bộ phát hiện](8-detector-examples.md) · **Trang tiếp theo:** [Từ âm thanh đến cảnh báo](../8-how-it-works/1-architecture.md)
