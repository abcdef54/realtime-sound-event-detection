# Firmware thử Waveform v1

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 7 trên 10 · [English](../../en/7-development/7-waveform-firmware.md)

Hầu hết mọi người không cần trang này. Để chạy mô hình INT8 của bạn trên bo, đọc [Chạy mô hình riêng trên ESP32](../5-custom-detectors/6-run-on-esp32.md).

Dùng một ESP32-S3 N16R8 dành riêng để thử các mô hình phân loại INT8 nhận dạng sóng mà bạn tin cậy. Khi nạp, ứng dụng này thay mô hình đang chạy. Ứng dụng nhận đồ thị qua USB vào PSRAM, kiểm tra FlatBuffer và trả về mã SHA-256. Desktop kiểm tra mã đó trước khi gửi các cửa sổ. Mỗi câu trả lời gồm điểm thô và thời gian suy luận. Máy tính chuẩn bị âm thanh và áp dụng ngưỡng.

Build trong terminal ESP-IDF 6.1 từ thư mục gốc của kho mã nguồn.

~~~sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=waveform build
~~~

**Giữ lại firmware gốc trước.** Kiểm tra cổng, định danh bo, dung lượng flash, bảng phân vùng thật và một bản sao đầy đủ khôi phục được. Giữ mọi bản sao ngoài kho mã nguồn. Cấu hình đã thử là bo 16 MiB không mã hóa, có bảng phân vùng của RSED 0.25, trong đó ứng dụng đang dùng là `ota_0` 6 MiB tại 0x20000. Không dùng các địa chỉ này với sơ đồ khác. Xem [quy trình sao lưu và khôi phục](#sao-lưu-ghi-và-khôi-phục).

Chỉ với sơ đồ đó, lệnh sau ghi riêng ứng dụng. Thay PORT bằng cổng thật. Đóng các phần mềm khác đang dùng cổng và giữ nguồn.

~~~sh
esptool --chip esp32s3 -p PORT write-flash 0x20000 build_wave/rsed_fw.bin
~~~

Nhấn **5 → U** và kiểm tra dòng RSED Waveform v1. Ở tab **4**, chọn gói INT8 và **Chạy trên ESP32**. So sai khác thô, thời gian suy luận trên bo và độ chính xác. Khi khôi phục ứng dụng gốc, thay **mọi sector mà ảnh thử đã ghi** bằng các byte gốc tương ứng. Đối chiếu toàn bộ flash với bản sao, rồi kiểm tra tên mô hình và mã băm bằng **5 → U**.

## Sao lưu, ghi và khôi phục

Waveform v1 chạy mô hình riêng từ PSRAM của ESP32-S3 N16R8. PC vẫn chuẩn bị âm thanh, đối chiếu đầu ra INT8, ghép sự kiện và lưu điểm. Mỗi lần chạy, ứng dụng kiểm tra loại firmware, gửi mô hình qua USB và đối chiếu SHA-256. Firmware Strix không nhận đồ thị động. Chế độ đo qua USB không ghi flash.

**Thay ứng dụng trên bo sẽ ngắt firmware hiện tại.** Ưu tiên bo thử riêng. Chỉ dùng các bước dưới đây khi đã xác nhận ứng dụng đang dùng là `ota_0` 6 MiB tại `0x20000`, flash 16 MiB, không mã hóa và có bản sao khôi phục được. Dừng nếu khác cấu hình. Đóng ứng dụng và trình theo dõi cổng trước khi ghi. Không ngắt nguồn trong lúc ghi.

1. Mở môi trường ESP-IDF 6.1. Trên Windows dùng ESP-IDF PowerShell. Trên Linux hoặc macOS, nạp `export.sh` của bản cài. Từ thư mục dự án, biên dịch bằng

```sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=waveform build
```

2. Thay `PORT` bằng cổng thật. Tạo thư mục riêng ngoài kho Git. Sao chép ảnh vừa biên dịch từ `build_wave/rsed_fw.bin` vào đó. Chuyển terminal sang thư mục riêng trước khi tiếp tục. Dùng tên tệp mới cho mỗi lần sao lưu. Đọc lại để kiểm tra trước khi tiếp tục.

```sh
esptool --chip esp32s3 -p PORT flash-id
esptool --chip esp32s3 -p PORT read-flash 0 0x1000000 original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

3. Xem bảng phân vùng bằng công cụ ESP-IDF. Với cấu hình dự án, bảng nằm ở sector 0x8000. Lệnh này chỉ đọc bản sao.

```sh
python -c "import os,sys,subprocess; from pathlib import Path; p=Path('partitions-copy.bin'); p.open('xb').write(Path('original.bin').read_bytes()[32768:36864]); subprocess.run([sys.executable,Path(os.environ['IDF_PATH'])/'components/partition_table/gen_esp32part.py',p],check=True)"
```

Chỉ sau khi đã xác nhận đúng bo và sơ đồ trên, ghi riêng ảnh ứng dụng.

```sh
esptool --chip esp32s3 -p PORT write-flash 0x20000 rsed_fw.bin
```

4. Mở lại RSED, nhấn **5 → U** và kiểm tra dòng **RSED Waveform v1**. Ở **4**, chọn mô hình INT8 và **Chạy trên ESP32**. Xem thời gian, số đầu ra khác PC và vùng tensor. Thử lại trên PC với cùng bộ. Để dùng lại Strix, đóng RSED, khôi phục bản ứng dụng gốc theo hướng dẫn bên dưới.

5. Tạo tệp chỉ chứa các sector mà ảnh thử đã ghi. Lệnh Python hoạt động trong cả hai loại terminal. Tệp `original.bin` phải thuộc đúng bo và đúng lần thử. Giữ nguyên tệp `rsed_fw.bin` đã nạp.

```sh
python -c "from pathlib import Path as P; b=P('original.bin').read_bytes(); n=(P('rsed_fw.bin').stat().st_size+4095)//4096*4096; assert len(b)==16777216 and 0<n<=6291456; P('app-original.bin').open('xb').write(b[131072:131072+n])"
esptool --chip esp32s3 -p PORT write-flash 0x20000 app-original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

6. Mở **5 → U** để kiểm tra lại tên và mã băm gốc. Nếu đối chiếu thất bại, giữ bản sao và kiểm tra cổng, định danh bo, phân vùng và log trước khi thao tác tiếp.

---

**Trang trước:** [Build firmware ESP32](6-firmware.md) · **Trang tiếp theo:** [Ví dụ về bộ phát hiện](8-detector-examples.md)
