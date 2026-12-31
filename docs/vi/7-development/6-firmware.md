# Build firmware ESP32

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 6 trên 10 · [English](../../en/7-development/6-firmware.md)

Firmware phát hiện âm thanh chạy trên ESP32-S3 có từ 4 MB flash. Firmware cũng build được cho ESP32 gốc, nhưng chưa có bo thật nào chạy bản đó. Mạng nơ-ron chạy trong [engine riêng của RSED](../8-how-it-works/7-engine.md).

PC gửi âm thanh mono 32 kHz dạng số nguyên 16 bit có dấu qua USB. Bo tính cả hai môi trường Yên tĩnh và Bệnh viện. Bo cũng nghe được bằng [mic I2S hoặc PDM gắn trên bo](#mic-gắn-trên-bo).

## Mô hình trên bo

| Tình trạng hiện tại | Bước tiếp theo |
|---|---|
| Bo đã chạy firmware `detect` phù hợp | [Phát lại một bản ghi](#phát-lại-một-bản-ghi) |
| Bo mới hoặc chạy firmware khác | [Cài từ app Desktop](../4-esp32/2-install-a-detector.md#bước-2-chọn-mô-hình-để-cài) hoặc bằng `rsed board install strix_4.0`, hoặc [tìm cổng nối tiếp](#chọn-cổng-nối-tiếp) rồi [build và nạp Strix](#build-và-nạp-strix-40) |
| Bạn đã sửa mã C hoặc một mô hình | [Build từ kho mã nguồn](#build-từ-kho-mã-nguồn) |
| Bạn đã sửa engine | [Kiểm tra engine trên máy tính](#kiểm-tra-engine-trên-máy-tính) trước |
| Bạn muốn đo một mạng bằng TensorFlow Lite Micro | [Chạy phép đo tốc độ](#đo-tốc-độ) |

### Chọn cổng nối tiếp

Dùng cổng USB gốc của bo và cáp có truyền dữ liệu. Cổng thuộc về hệ điều hành đang chạy công cụ. Thay cổng và mã bus trong ví dụ bằng giá trị trên máy bạn.

| Nơi bạn chạy RSED hoặc ESP-IDF | Cách tìm cổng | Ví dụ |
|---|---|---|
| Windows PowerShell | Device Manager → Ports (COM & LPT) | `COM8` |
| Linux | `ls -l /dev/serial/by-id/` hoặc `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| WSL 2 | Gắn thiết bị USB từ Windows, rồi xem cổng Linux trong WSL | `/dev/ttyACM0` |

#### Chuyển USB sang WSL 2

Bỏ qua phần này nếu bạn dùng Windows hoặc Linux trực tiếp. Khi WSL giữ thiết bị, Windows không dùng được cổng COM của bo.

1. Cài usbipd-win trên Windows.
2. Trong PowerShell, chạy `usbipd list`. Tìm BUSID của thiết bị USB `303a:1001`. Thay `1-1` bên dưới bằng BUSID đó.
3. Nếu thiết bị chưa được chia sẻ, chạy `usbipd bind --busid 1-1` một lần trong PowerShell có quyền quản trị.
4. Để nạp hoặc phát lại bằng lệnh, chạy `usbipd attach --wsl --busid 1-1` nếu thiết bị chưa gắn. App tự gắn được khi chỉ có một bo đã chia sẻ.
5. Khi dùng xong, đóng app trong WSL. Chạy `usbipd detach --busid 1-1` để trả thiết bị cho Windows.

### Build và nạp Strix 4.0

Tệp ZIP độc lập có sẵn mạng nơ-ron và toàn bộ mã C. Bạn cần ESP-IDF 6.1 để build, và cần [RSED Desktop](../1-get-started/2-installation.md) để tạo tệp ZIP, vì script phải đổi mô hình cho đúng chip.

1. Từ thư mục gốc của kho mã nguồn, với môi trường RSED Desktop đã kích hoạt, chạy `python rsed_c/host/package_embedded.py`.
2. Giải nén `exports/rsed-embedded-strix_4.0.zip`.
3. Mở terminal ESP-IDF 6.1 trong thư mục `rsed-embedded-strix_4.0` vừa giải nén. Trên Windows, dùng terminal của ESP-IDF. Trên Linux hoặc WSL, nạp `export.sh` của bản cài nếu cần.
4. Build firmware. Lần build đầu có thể tải thêm thành phần.

```text
cd firmware
idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build
```

Lệnh này dành cho ESP32-S3 có 16 MB flash và PSRAM octal. Tệp `README.md` trong ZIP có lệnh cho các mô-đun ESP32-S3 khác.

**Lệnh nạp thay firmware trên bo đã chọn và không tự sao lưu.** Chạy `rsed board backup` trước nếu bạn cần firmware cũ. Kiểm tra cổng và đóng các phần mềm đang dùng cổng. Chạy lệnh của hệ điều hành bạn dùng trong cùng thư mục `firmware`.

| Máy | Lệnh nạp |
|---|---|
| Windows | `idf.py -p COM8 flash` |
| Linux hoặc WSL | `idf.py -p /dev/ttyACM0 flash` |

### Phát lại một bản ghi

Cài [RSED Desktop](../1-get-started/2-installation.md). Trở về thư mục gốc của kho mã nguồn.

1. Chạy `rsed tui` và chọn **Strix 4.0** trong **Mô hình**.
2. Nhấn **5**. App đọc firmware từ cổng USB của ESP32 nếu chỉ có một bo. Nếu có nhiều bo, nhấn **O** để chọn bo.
3. Nhấn **S** để chạy mẫu trên PC.
4. Trong **Bản ghi**, chọn mẫu và nhấn **B** để so hai thiết bị. Nhấn **D** để chỉ hiện các dòng khác nhau.

Để phát lại bằng lệnh, [chuẩn bị và chạy mẫu trên PC](../3-commands-and-python/1-command-line.md#bước-4-lưu-bản-ghi-và-xem-trên-trình-duyệt) trước. Lệnh tự tìm bo nếu chỉ có một bo. Thêm `--port` khi có nhiều bo. Lệnh dùng đặc trưng đã lưu của PC để so sánh.

```powershell
.\.venv\Scripts\rsed.exe real-life board glass_break --model strix_4.0
```

```bash
.venv/bin/rsed real-life board glass_break --model strix_4.0
```

Firmware kiểm tra mã băm của mô hình đặc trưng khi khởi động. Khi phát lại, RSED kiểm tra gói mô hình, các mã băm, các lớp âm thanh và các môi trường. RSED ghi `predictions/<id>/model_strix_4.0_board.json` trong dự án đang dùng. Dùng `all` để phát lại mọi bản ghi và ghi `results/real_life/.benchmarks/replay_strix_4.0.json`.

### Mic gắn trên bo

[App Desktop](../4-esp32/3-board-microphone.md#bước-1-nối-mic-vào-bo) và lệnh `rsed board mic` đặt các chân, mức khuếch đại và chân báo động. [Trang hỗ trợ](../6-reference/8-hardware.md) liệt kê các loại mic. [detect.cc](../../../rsed_c/firmware/main/detect.cc) mô tả các yêu cầu USB và [mic_input.h](../../../rsed_c/firmware/main/mic_input.h) đọc âm thanh.

| Đặc điểm | Hành vi |
|---|---|
| Bo mới | Không có mic. Firmware không ghi gì vào flash cho đến khi bạn lưu cài đặt |
| Cài đặt đã lưu | Nằm trong phân vùng `nvs`. Cài đặt vẫn còn sau khi bạn cài mô hình khác |
| Âm thanh từ PC | Tạm dừng mic. Mic chạy lại sau 10 giây không có yêu cầu |
| USB | Bo chỉ trả lời khi được hỏi. Không có PC thì bo vẫn chạy |

`check_board_mic.py` thử cả hai kiểu đầu vào mà không cần mic. I2S1 phát một tín hiệu đã biết ra chân dữ liệu và I2S0 thu lại. **Tháo mic trước**, vì hai đầu ra trên một chân có thể làm hỏng mic. Bo phải đang chạy một mô hình có sẵn.

```bash
python rsed_c/host/check_board_mic.py --port /dev/ttyACM0
```

Ngày 19 tháng 12 năm 2026, bản Strix 4.0 đã đạt với I2S và PDM trên cả hai kênh. Độ kết hợp với tín hiệu gốc là 1,0000. Cả 23 cửa sổ giống với khi phát lại cùng âm thanh qua USB, và không mất âm thanh.

### Wi-Fi

[wifi.h](../../../rsed_c/firmware/main/wifi.h) kết nối với mạng mà `rsed board wifi` đã lưu.

| Đặc điểm | Hành vi |
|---|---|
| Bo mới | Không có mạng. Firmware không nạp driver Wi-Fi |
| Nhân | Các task Wi-Fi và mạng chạy trên nhân 1. Phần phân tích chạy trên nhân 0 |
| Mất kết nối | Bo thử lại sau 1, 2, 4 giây và tăng dần, hai lần thử cách nhau tối đa 5 phút |
| Giờ | Bo hỏi `pool.ntp.org` khi có địa chỉ mạng |
| Mật khẩu | Nằm trong phân vùng `nvs`, không mã hóa. Khi bạn đổi mạng hoặc dùng `--forget`, mật khẩu cũ bị xóa khỏi flash |

### MQTT

[mqtt.h](../../../rsed_c/firmware/main/mqtt.h) gửi cảnh báo tới server mà `rsed board mqtt` đã lưu. [mqtt_message.h](../../../rsed_c/firmware/main/mqtt_message.h) tạo topic và JSON. Để theo quy tắc của một server khác, sửa file đó và [trang mô tả tin nhắn](../6-reference/10-mqtt-messages.md).

| Đặc điểm | Hành vi |
|---|---|
| Bo mới | Không có server. Firmware không chạy task MQTT |
| Client MQTT | Thành phần `espressif/mqtt`, vì ESP-IDF 6 không còn kèm sẵn. `dependencies.lock.esp32s3` và `dependencies.lock.esp32` khóa phiên bản |
| Đọc cảnh báo | PC và server có vị trí đọc riêng trong `alert_log.h`. Server đầu tiên bắt đầu từ cảnh báo tiếp theo. Server thay thế nhận cả các cảnh báo đang chờ, trừ khi bạn đã dùng `--forget` trước đó |
| Xác nhận | Task gửi tối đa 16 cảnh báo, hoặc 4 trên bo không có PSRAM, rồi chờ đủ xác nhận trong tối đa 20 giây. Sau đó một bản ghi trong flash đánh dấu tất cả là đã gửi. Nếu thiếu xác nhận, task kết nối lại và gửi lại |
| Mất kết nối | Bo thử lại sau 1, 2, 4 giây và tăng dần, hai lần thử cách nhau tối đa 60 giây |
| Chứng chỉ | Phải luôn bật `CONFIG_MBEDTLS_HAVE_TIME_DATE`. Nếu tắt, bo chấp nhận cả chứng chỉ hết hạn |
| Bộ nhớ | TLS và bộ đệm MQTT dùng PSRAM. Trên bo không có PSRAM, chúng dùng RAM trong, và TLS chỉ giữ các bộ đệm lớn trong lúc một tin nhắn đang được gửi |
| Tài khoản | Nằm trong phân vùng `nvs`, không mã hóa. Khi bạn đổi server hoặc dùng `--forget`, tài khoản cũ bị xóa khỏi flash |

**Luôn để task USB có mức ưu tiên cao hơn task cảnh báo và các task MQTT trên nhân 1.** Driver USB của ESP-IDF bỏ byte mà không báo lỗi khi bộ đệm đầy. Khi các mức ưu tiên bằng nhau, TLS giữ nhân đủ lâu để làm mất yêu cầu của PC.

## Xử lý lỗi

- Nếu cổng đang bận, đóng trình theo dõi cổng (`Ctrl+]` trong trình theo dõi của ESP-IDF) hoặc phần mềm khác đang dùng cổng.
- Nếu Linux từ chối truy cập, xem chủ và nhóm của thiết bị bằng `ls -l`, và xem nhóm của tài khoản bằng `id`.
- Nếu cổng đổi tên sau khi cắm lại, dùng Tự động trong app hoặc bỏ `--port`. Trên WSL, xem BUSID hiện tại bằng `usbipd list`.
- Nếu bo in `waiting for download`, rút cáp rồi cắm lại mà không giữ BOOT.

## Build từ kho mã nguồn

Dùng quy trình này sau khi bạn sửa mã C. Bạn cần môi trường RSED Desktop và một terminal ESP-IDF 6.1.

1. Trong thư mục gốc của kho mã nguồn, tạo tệp mạng cho chip. Nếu bạn đã sửa mô hình, chạy `rsed build c-header strix_4.0` trước.

```bash
python rsed_c/host/gen_net.py esp32s3 src/rsed/resources/detectors/strix_4.0/features_int8.tflite rsed_c/firmware/models/network.net
```

2. Trong `rsed_c/firmware`, build firmware rồi ghi lên bo.

```bash
idf.py -B build_detect -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_detect/sdkconfig -D RSED_APP=detect -D RSED_DETECTOR=strix_4_0 build
idf.py -B build_detect -p /dev/ttyACM0 flash
```

Các lệnh này dành cho ESP32-S3 có 16 MB flash và PSRAM octal. Với bo khác, thêm `-D "SDKCONFIG_DEFAULTS=..."` vào lệnh `idf.py` đầu tiên, với các tệp sau theo đúng thứ tự. Dùng một thư mục build mới cho mỗi loại bo.

| Bo | Các tệp |
|---|---|
| ESP32-S3 không có PSRAM octal, 16 MB flash | `sdkconfig.defaults;variants/internal_ram.defaults` |
| ESP32-S3 có PSRAM octal, 8 MB flash | `sdkconfig.defaults;variants/flash_8mb.defaults` |
| ESP32-S3 không có PSRAM octal, 8 MB flash | `sdkconfig.defaults;variants/internal_ram.defaults;variants/flash_8mb.defaults` |
| ESP32 có 4 MB flash | `sdkconfig.defaults;variants/internal_ram.defaults;variants/esp32.defaults;variants/flash_4mb.defaults` |

Với 4 MB flash, dùng `variants/flash_4mb.defaults` thay cho `variants/flash_8mb.defaults`. Với ESP32 gốc, viết thêm `esp32` thay cho `esp32s3` trong cả hai lệnh. Tệp mạng của chip này không chạy được trên chip kia.

### INFO cho biết gì

Yêu cầu USB `INFO` mô tả firmware đang chạy. Kết quả ghi bộ nhớ theo byte. `arena` là bộ nhớ làm việc của engine. `arena_reserved` có cùng giá trị, còn firmware cũ dùng trường này cho một vùng dành sẵn lớn hơn. `inference_cores` luôn là 1. Với `internal` và `psram`, các trường cho biết tổng heap 8 bit, phần trống hiện tại, phần trống nhỏ nhất từ lúc khởi động và khối trống lớn nhất. Đọc các số này sau khi phát âm thanh để tính cả phần cấp phát lúc chạy.

`restart` trong `INFO` cho biết nguyên nhân của lần khởi động gần nhất: `power`, `usb`, `watchdog`, `crash`, `voltage`, `software` hoặc `other`. `uptime_s` đếm số giây từ lúc đó. `events` đếm số cảnh báo trong flash mà PC chưa đọc. `alert_log` là `ok` hoặc `error`. `wifi` và `mqtt` cho biết trạng thái của từng kết nối. `alerts_lost` đếm các cảnh báo chưa đọc bị mất từ lúc có điện: bị cảnh báo mới thay, thuộc mô hình có tên âm khác, hoặc bo không ghi được. Khi chạy bình thường, số này luôn là 0. Bản `detect` bật watchdog của task trong `watchdog_start`. Một task mới không được phép treo sẽ gọi `esp_task_wdt_add`, rồi gọi `esp_task_wdt_reset` sau mỗi phần việc. Bản `bench` và `waveform` không dùng watchdog của task.

[Số đo của Strix 4.0 và cách phát lại](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md)

### Tạo lại ảnh firmware trong Desktop

App kèm một bản build cho mỗi mô hình có sẵn và mỗi loại bo, không chứa ngày và đường dẫn trên máy build. Có ba loại bo: ESP32-S3 có PSRAM octal, ESP32-S3 không có loại PSRAM này, và ESP32. Trong terminal ESP-IDF 6.1.1, chạy các lệnh sau từ thư mục gốc của kho mã nguồn. Ghi tên mọi mô hình, vì `package.py` thay cả bộ.

```bash
bash rsed_c/firmware/release.sh .venv/bin/python build/firmware bubo_3.5 strix_3.5 strix_3.6 strix_3.7_quiet strix_3.8 strix_4.0 tyto_3.5 tyto_3.6
python rsed_c/firmware/package.py build/firmware
```

`release.sh` build ba loại cùng lúc. `KINDS=esp32` chỉ build một loại. `package.py` kiểm tra loại chip và mã băm của mô hình, rồi cập nhật `src/rsed/resources/esp32`. Script lưu mỗi ứng dụng mà không kèm mạng, vì Desktop tự tạo mạng từ mô hình trước khi ghi ứng dụng. Khi build ở thư mục khác, mã băm ELF mà ESP-IDF lưu và mã kiểm của ảnh sẽ khác, nhưng mã chương trình không đổi. Thử ảnh trên bo trước khi commit.

## Kiểm tra engine trên máy tính

Các script này biên dịch mã C của engine bằng GCC rồi so từng byte với TensorFlow Lite Micro, cho cả hai layout của tệp mạng. Bạn cần Linux hoặc WSL và cấu hình Full.

```bash
python rsed_c/tests/check_net.py strix_4.0
python rsed_c/tests/check_stream.py strix_4.0
```

`check_net.py` so mạng nơ-ron. `check_stream.py` so toàn bộ đường đi từ âm thanh đến đặc trưng, với các luồng âm thanh bắt đầu ở thời điểm ngẫu nhiên. Nếu bạn không đưa bản ghi nào, cả hai dùng các mẫu có sẵn. Máy tính chạy các vòng lặp viết bằng C. Phần hợp ngữ cho các chip cần bo hoặc trình giả lập, nên hãy phát lại một bản ghi trên bo sau khi bạn sửa phần đó.

## Đo tốc độ

Ứng dụng `bench` đo một mạng bằng TensorFlow Lite Micro và ESP-NN. Ứng dụng này không dùng engine của RSED. Thời gian của engine RSED nằm trong kết quả của mỗi lần [phát lại](#phát-lại-một-bản-ghi).

Trước tiên, tạo các tệp mô hình kèm đầu vào và đầu ra tham chiếu. Bước này cần cấu hình Full trên Linux hoặc WSL, checkpoint MN01 và đoạn thử ESC-50. Bước này thay nội dung của `rsed_c/firmware/models/`. Chạy trong thư mục gốc của kho mã nguồn.

```bash
rsed download-model --model mn01
rsed data download esc50
python rsed_c/host/stage_models.py src/rsed/resources/detectors/strix_4.0/features_int8.tflite
```

Trong `rsed_c/firmware`, build `bench` với cache dữ liệu lớn, vì TensorFlow Lite Micro giữ tensor trong PSRAM. Thay cổng của bạn vào cả lệnh nạp và lệnh thu kết quả.

```bash
idf.py -B build_bench -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_bench/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=bench build
idf.py -B build_bench -p /dev/ttyACM0 flash
```

Từ thư mục gốc của kho mã nguồn, trong môi trường Python có pyserial, chạy lệnh sau.

```bash
python rsed_c/host/collect_bench.py --port /dev/ttyACM0 --label mylabel --out results/esp32s3_latency
```

Nạp lại `detect` trước khi dùng app hoặc phát lại bản ghi.

Bản `bench` mặc định gom tích chập đầu vào 3×3, bước 2 của MN04 và MN05 thành các hàng cho nhân SIMD 1×1 của ESP-NN. Đặt `-D RSED_S3_STEM=OFF` để đo cách chạy ESP-NN ban đầu với cùng các mô hình. Phép đo báo trung vị và p95 theo hạng gần nhất trên 20 lần chạy INT8 sau khi khởi động. Khi nhân đã gom được bật, `STEM_CHECK` so lớp trung gian và đầu ra cuối của mô hình, bên ngoài phần đo thời gian.

Phép đo hai nhân cũng chia tích chập 1×1 ở đầu mạng theo vị trí khi kích thước đầu vào và đầu ra khớp nhau. Đặt `-D RSED_S3_POINTWISE_SPLIT=OFF` để so với cách chia việc chuẩn của ESP-NN mà vẫn giữ phần tối ưu tích chập đầu vào. `POINTWISE_CHECK` kiểm tra lớp được chia và mọi đầu ra cuối, bên ngoài phần đo thời gian.

Xem [số đo độ trễ trên ESP32-S3](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md).

## Kiểm tra phần tính phổ mel

Chạy từ thư mục gốc của kho mã nguồn trên Linux hoặc WSL, với GCC và cấu hình Full.

```bash
.venv/bin/python rsed_c/tests/check_mel.py
```

## Firmware và công cụ trên máy tính

| Đường dẫn | Công dụng |
|---|---|
| [core](../../../rsed_c/core) | Engine của RSED, phổ âm thanh và quy tắc báo bằng C, cùng các vòng lặp hợp ngữ cho ESP32 và ESP32-S3. `rsed build c-header` tạo header của mô hình. |
| [firmware](../../../rsed_c/firmware) | Dự án ESP-IDF. Ứng dụng `detect` đưa ra đặc trưng âm thanh qua `MEL` và `MODEL`. Ứng dụng `bench` đo thời gian của các mô hình đã chuẩn bị bằng TensorFlow Lite Micro. `variants` chứa cấu hình cho từng loại bo. |
| [host](../../../rsed_c/host) | `gen_net.py` tạo tệp mạng của engine. `package_embedded.py` tạo tệp ZIP độc lập. `stage_models.py` chuẩn bị mô hình và dữ liệu tham chiếu cho `bench`. `collect_bench.py` đọc kết quả từ cổng nối tiếp. `gen_mel_tables.py` tạo các bảng tính phổ. `check_board_mic.py` thử các đầu vào mic của bo. |
| [tests](../../../rsed_c/tests) | `check_net.py` và `check_stream.py` so engine với TensorFlow Lite Micro. `check_mel.py` và `check_detector.py` so mã C với Python. |

## Firmware INT8 độc lập

Desktop có sẵn các ảnh build từ [standalone](../../../rsed_c/standalone). Làm theo [hướng dẫn nạp và khôi phục](../5-custom-detectors/6-run-on-esp32.md#dùng-app) để thử một mô hình trên âm thanh lưu trong flash. Yêu cầu INFO đọc kết quả. Khi chạy, bo không cần đầu vào, mô hình hoặc đồng hồ từ máy tính.

Lệnh số 9 nhận một cửa sổ đầu vào đã lượng tử hóa cho mô hình có trong flash, rồi trả về điểm và thời gian chạy. Vòng lặp âm thanh trên bo chạy tiếp sau mỗi yêu cầu hoặc khi hết thời gian chờ đầu vào. Desktop kiểm tra mã mô hình và SHA-256 trước khi gửi âm thanh.

### Tạo lại ảnh ứng dụng

Dùng terminal ESP-IDF 6.1.1 có bộ công cụ cho các chip của bạn. Từ thư mục gốc của kho mã nguồn, chạy các lệnh sau trong Bash. Thư mục tạm tách riêng tệp khóa phụ thuộc, sdkconfig và kết quả build của từng chip. Các lệnh chỉ tạo ảnh ứng dụng. Giữ nguyên bootloader và bảng phân vùng đã có.

~~~bash
set -e
out=$(mktemp -d)
for profile in esp32 esp32s2 esp32s3 esp32s3-octal esp32c2 esp32c3 esp32c5 esp32c6 esp32c61 esp32h2 esp32p4
do
    cp -R rsed_c/standalone "$out/$profile"
    chip=$(echo "$profile" | cut -d- -f1)
    defaults=sdkconfig.defaults
    if [ "$profile" = esp32s3-octal ]
    then
        defaults="sdkconfig.defaults;octal.defaults"
    fi
    (cd "$out/$profile" && idf.py -D IDF_TARGET="$chip" -D SDKCONFIG_DEFAULTS="$defaults" build)
done
python rsed_c/standalone/package.py "$out"
~~~

Script đóng gói cập nhật các tệp nhị phân và danh sách SHA-256 trong mã nguồn Desktop. Cài lại Desktop trước khi thử. Mỗi tệp nhị phân chiếm tối đa 0x90000 byte. Bước đóng gói nối thêm header 144 byte, đồ thị TFLite căn theo 16 byte, ngưỡng của từng lớp dạng float32 và PCM16 mono. Firmware đọc phần dữ liệu này từ phân vùng ứng dụng đang chạy. Không nạp riêng tệp ứng dụng khi chưa có phần dữ liệu đó.

## Chỉ tải phần firmware

Để build Strix 4.0 mà không cần các tệp khác của kho mã nguồn, tạo tệp ZIP độc lập bằng các lệnh sau.

```bash
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set rsed_c/core rsed_c/firmware rsed_c/host src/rsed/deployment src/rsed/resources/detectors/strix_4.0
python3 -m venv .venv
.venv/bin/pip install numpy ai-edge-litert
PYTHONPATH=src .venv/bin/python rsed_c/host/package_embedded.py
```

Trong PowerShell, thay ba lệnh cuối bằng các lệnh sau.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\pip.exe install numpy ai-edge-litert
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe rsed_c/host/package_embedded.py
```

Giải nén `exports/rsed-embedded-strix_4.0.zip` rồi xem hướng dẫn biên dịch bằng ESP-IDF 6.1 trong ZIP.

---

**Trang trước:** [Tạo lại một mô hình có sẵn](5-rebuild-a-detector.md) · **Trang tiếp theo:** [Firmware thử Waveform v1](7-waveform-firmware.md)
