# Mic và bo mạch được hỗ trợ

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 8 trên 10 · [English](../../en/6-reference/8-hardware.md)

Trang này ghi rõ RSED dùng được với gì, từng phần đã được thử ra sao, và những gì chưa hỗ trợ. Các bước làm nằm ở [Dùng mic gắn trên ESP32](../4-esp32/3-board-microphone.md#bước-1-nối-mic-vào-bo) và [Nghe nhiều giờ](../2-app/5-live-listening.md#nghe-nhiều-giờ). Các lệnh `rsed listen` và `rsed board mic` có cùng giới hạn.

| Ký hiệu | Ý nghĩa |
|---|---|
| **Đã thử** | Đã chạy trên phần cứng thật và cho kết quả như mô tả |
| **Mô phỏng** | Mã đã chạy trong bài kiểm thử, không có thiết bị thật. Hãy thử trước khi dùng lâu dài |
| **Chưa hỗ trợ** | RSED từ chối, hoặc không có tác dụng |

## Chọn cách dùng

| Bạn có | Nghe từ | Chạy ở |
|---|---|---|
| Máy tính có mic | Mic của máy tính | PC |
| Máy tính có mic và một ESP32 | Mic của máy tính | PC hoặc ESP32 |
| ESP32 có gắn mô-đun mic | Mic của ESP32 | PC hoặc ESP32 |
| ESP32 có gắn mô-đun mic, đặt xa máy tính | Không cần chọn. ESP32 nghe khi có điện | ESP32 |
| ESP32 và không có mic nào | Dùng bản ghi ở tab 3 hoặc âm mẫu | PC hoặc ESP32 |

Các cách kết hợp dùng được với những mô hình sau:

| Nghe từ | Chạy ở | Mô hình có sẵn | Mô hình riêng dạng sóng |
|---|---|---|---|
| Máy tính | PC | Có | Có |
| Máy tính | ESP32 | Có | Có, sau khi [nạp mô hình](../5-custom-detectors/6-run-on-esp32.md#dùng-app) |
| ESP32 | PC | Có | Có, khi bo đang chạy một mô hình có sẵn |
| ESP32 | ESP32 | Có | **Chưa hỗ trợ** |
| ESP32 không có máy tính | ESP32 | Có | **Chưa hỗ trợ**. Bo chỉ lặp lại đoạn âm thanh lưu trong flash |

## Mic của máy tính

RSED dùng được mọi đầu vào mà FFmpeg liệt kê, ví dụ mic của laptop, mic USB hoặc tai nghe có mic.

| Hệ điều hành | Trạng thái |
|---|---|
| Windows 10 và 11 | Mô phỏng |
| WSL 2 với `ffmpeg.exe` của Windows | Đã thử phần liệt kê mic. Mô phỏng phần thu âm |
| Linux với PulseAudio, PipeWire hoặc ALSA | Mô phỏng |
| macOS | Mô phỏng |

Chưa hỗ trợ: dùng hai mic cùng lúc, camera mạng và điện thoại, và âm thanh do chính máy tính phát ra.

## Bo mạch cho mô hình có sẵn

| Bo mạch | Trạng thái |
|---|---|
| ESP32-S3 **N16R8**: flash 16 MB, PSRAM octal 8 MB | Đã thử |
| ESP32-S3 có 4 hoặc 8 MB flash và PSRAM octal, ví dụ N8R8 hoặc Seeed XIAO ESP32S3 Sense | Hỗ trợ. Firmware và cách chia flash đã được thử trên một bo N16R8 |
| ESP32-S3 có PSRAM quad hoặc không có PSRAM, ví dụ N8R2, N8 hoặc N16 | Hỗ trợ. Firmware không dùng PSRAM và đã được thử trên một bo N16R8 đã tắt PSRAM |
| ESP32 có hai lõi và từ 4 MB flash | Thử nghiệm. Firmware cho kết quả đúng trong trình giả lập nhưng chưa từng chạy trên bo thật, nên chưa biết tốc độ, mic và Wi-Fi hoạt động ra sao |
| ESP32-S3 có flash octal, ví dụ N32R8V | Chưa hỗ trợ |
| ESP32 một lõi, S2, C2, C3, C5, C6, C61, H2, P4 | Chưa hỗ trợ |

Ứng dụng kiểm tra chip, flash và PSRAM trước khi ghi, và từ chối các bo chưa hỗ trợ. Với ESP32-S3, hãy cắm vào **cổng USB tích hợp** của bo. Cổng USB sang UART của nó không nói chuyện được với firmware này. Trên ESP32 gốc, firmware dùng cổng USB sang UART.

Mọi loại bo chạy cùng mô hình và cho cùng kết quả. Chúng khác nhau ở phần bộ nhớ dành cho lúc máy tính hoặc mạng bận.

| | Có PSRAM octal | Không có |
|---|---|---|
| Âm thanh chờ phân tích hoặc chờ app | 41 giây | 1,3 giây |
| Kết quả chờ app | 64 | 8 |
| Số cảnh báo bo gửi tới server MQTT trong một lượt | 16 | 4 |
| Cảnh báo trong flash | Khoảng 8.000 | Khoảng 8.000 |

Mô hình INT8 riêng chạy được trên nhiều chip hơn. Xem [Nạp mô hình để bo tự chạy](../5-custom-detectors/6-run-on-esp32.md#dùng-app).

## Mic gắn trên ESP32

Bo đọc một mic ở 32 kHz.

| Mic | Trạng thái |
|---|---|
| I2S, mẫu 24 bit trong khe 32 bit, ví dụ INMP441 hoặc ICS-43434 | Đã thử với một mô-đun mic thật. Bo nghe gần 9 giờ và không mất âm thanh |
| PDM, ví dụ SPM1423 | Đã thử đầu vào bằng tín hiệu do chính chip phát ra chân dữ liệu. **Chưa** thử với mic thật |
| Mô-đun analog, ví dụ MAX4466, MAX9814 hoặc KY-037 | Chưa hỗ trợ |
| Bo có chip codec âm thanh, ví dụ ESP32-S3-BOX | Chưa hỗ trợ |
| Mic cần tín hiệu MCLK, mic TDM và dàn nhiều mic | Chưa hỗ trợ |
| Mic USB cắm vào ESP32 | Chưa hỗ trợ |

Trong bài thử I2S, âm thanh thu được lệch không quá một bước 16 bit so với nguồn. Cảnh báo từ đầu vào của bo giống hệt cảnh báo khi phát lại cùng âm thanh qua USB. Hãy dùng **Thử mic** để kiểm tra mô-đun của bạn.

Với ESP32-S3, dùng GPIO 1 đến 18, 21, 38 đến 42, 47 hoặc 48. Với ESP32 gốc, dùng GPIO 4, 5, 13, 14, 18, 19, 21 đến 23, 25 đến 27, 32 hoặc 33. Riêng chân dữ liệu còn dùng được GPIO 34 đến 36 và 39. Các chân khác dành cho flash, PSRAM, USB, cổng nối tiếp hoặc chế độ khởi động.

## Cảnh báo

| Cách báo | Trạng thái |
|---|---|
| Tiếng báo và thông báo trên Windows qua WSL 2 | Windows đã nhận thông báo và chạy trình phát âm thanh ở mức câm. Bấm **Thử** trong **Báo cho tôi** (Ctrl+N) để tự nghe và nhìn |
| Tiếng báo và thông báo trên Windows, Linux và macOS | Mô phỏng |
| Dòng báo trong ứng dụng và log cảnh báo | Đã thử |
| GPIO của ESP32, mức cao hoặc thấp khi có cảnh báo | Đã thử mức điện ở chân. Chưa nối đèn hay còi |
| Còi thụ động, hoặc LED RGB như đèn ở GPIO 48 của nhiều bo | Chưa hỗ trợ. Cả hai cần tín hiệu chứ không phải một mức điện |
| Cảnh báo của ESP32 gửi tới [server MQTT](../4-esp32/5-board-commands.md#bước-7-gửi-cảnh-báo-tới-server-mqtt) qua Wi-Fi | Đã thử với Mosquitto 2.1 trong mạng nội bộ. Cảnh báo không mất khi server dừng, khi mất mạng và khi bo khởi động lại. Chưa có bài thử nào chạy trọn một ngày |
| Bluetooth, email và tin nhắn điện thoại | Chưa hỗ trợ |

Một GPIO có thể bật LED qua điện trở. Hãy dùng transistor hoặc mô-đun cho còi chủ động hoặc rơ-le.

## ESP32 không có máy tính

Trang [Bo hoạt động một mình như thế nào](../8-how-it-works/5-board-alone.md) giải thích toàn bộ đường đi từ lúc nạp đến lúc rút cáp.

| Câu hỏi | Trả lời |
|---|---|
| Khi nào bo nghe? | Bất cứ khi nào có điện, sau khi bạn lưu cài đặt mic một lần |
| Bo báo theo quy tắc nào? | Môi trường và các âm đã tắt của lần nghe gần nhất bằng mic của ESP32 |
| Bo giữ lại những gì? | Khoảng 8.000 cảnh báo, hoặc khoảng 4.000 khi dùng server MQTT, kể cả khi mất điện. Bo không giữ âm thanh |
| Khi nào cảnh báo bị mất? | Khi vùng flash đầy, cảnh báo mới thay cảnh báo cũ nhất. Khi bạn cài mô hình có các âm hoặc môi trường khác, bo bỏ các cảnh báo cũ. Lệnh `rsed board erase` xóa hết cảnh báo |
| Firmware bị treo thì sao? | [Watchdog khởi động lại bo](../8-how-it-works/5-board-alone.md#khi-firmware-bị-treo) sau 10 giây, rồi bo nghe tiếp |
| Ứng dụng có khởi động lại bo không? | Chỉ khi cài, sao lưu, khôi phục hoặc xóa firmware. Ứng dụng lưu các cảnh báo vào log cảnh báo trước |
| Bo biết giờ bằng cách nào? | Bo lấy giờ từ internet khi có Wi-Fi. Khi không có Wi-Fi, bo đếm số giây từ lúc có điện, và máy tính đổi thành ngày giờ. Nếu lúc đó bo mất điện, giờ của các cảnh báo trước đó không còn biết được |
| Khi nào bo tạm nghỉ? | Khi nhận âm thanh từ máy tính. Bo nghe lại sau yêu cầu cuối cùng 10 giây |

## An toàn

RSED có lúc bỏ sót và có lúc báo nhầm. Đừng dùng RSED làm thiết bị báo cháy, báo động y tế hoặc chống trộm duy nhất. Xem điểm của từng mô hình ở [trang kết quả](5-result-files.md).

## Phần đã thử và chưa thử

Các lệnh và ví dụ trong bộ tài liệu này đã chạy trên WSL 2 ngày 19 tháng 12 năm 2026.

| Phần | Đã thử | Chưa thử |
|---|---|---|
| Máy tính | Lệnh, app và ví dụ Python trên WSL 2 | Các lệnh cho Windows và macOS chưa được chạy lại |
| Mic của máy tính | Mic mô phỏng | Mic thật |
| Bo | Lệnh, ví dụ Python và bản build ESP-IDF trên một ESP32-S3 N16R8. Firmware cho 4, 8 và 16 MB flash, có và không có PSRAM, trên cùng bo đó | Các mô-đun ESP32-S3 khác. ESP32 gốc ngoài trình giả lập. Ảnh cho mô hình INT8 riêng trên các chip khác, đã build nhưng chưa từng chạy |
| Mic gắn trên bo | Một mô-đun mic I2S, và đầu vào PDM bằng tín hiệu do chính chip phát ra | Mic PDM |
| Wi-Fi và MQTT | Một ESP32-S3 với server Mosquitto và chứng chỉ riêng. Mạng bị ngắt trong 20 phút | Chạy liên tục 24 giờ, mất điện khi bo đang gửi, và kết nối trọn vẹn tới server có chứng chỉ công khai |
| Chân báo động | Mức điện ở chân | Đèn, còi hoặc rơ-le |
| Mô hình riêng | `beeps` trên PC, `beeps_int8` trên PC và trên bo | Lệnh cài đặt để huấn luyện, chỉ được kiểm tra bằng `--dry-run` |

---

**Trang trước:** [Mô hình và điểm số](7-detectors-and-scores.md) · **Trang tiếp theo:** [Xử lý lỗi](9-troubleshooting.md)
