# Bo hoạt động một mình như thế nào

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 5 trên 7 · [English](../../en/8-how-it-works/5-board-alone.md)

Khi có mô hình có sẵn và một mic, bo ESP32 không cần máy tính, Wi-Fi hay internet. Trang này chỉ toàn bộ đường đi từ lúc nạp đến lúc rút cáp, và những gì bo làm sau đó.

## Từ lúc nạp đến lúc rút cáp

Mỗi bước có link tới trang có hình.

1. [Chuẩn bị bo](../4-esp32/1-prepare-the-board.md) và nối bo với máy tính.
2. [Cài một mô hình có sẵn](../4-esp32/2-install-a-detector.md), ví dụ Strix 4.0. Từ lúc này firmware và mô hình nằm trong flash.
3. Ngắt điện rồi [nối mic](../4-esp32/3-board-microphone.md#bước-1-nối-mic-vào-bo). Nếu muốn, nối thêm đèn hoặc mô-đun còi vào chân báo động.
4. Nối lại bo và [lưu cài đặt mic](../4-esp32/3-board-microphone.md#bước-2-nhập-chân-của-mic).
5. [Nghe một lần từ app](../4-esp32/3-board-microphone.md#bước-3-nghe-bằng-mic-của-bo) với môi trường và các âm bạn muốn. Bo nhớ lựa chọn này.
6. Rút bo khỏi máy tính và cắm vào củ sạc USB. Bo nghe ngay khi có điện.

Mô hình INT8 riêng chưa dùng được mic gắn trên bo. Khi không có máy tính, mô hình riêng chạy lặp lại đoạn âm thanh lưu trong flash.

## Bo làm gì sau khi có điện

```mermaid
flowchart TB
	A["Có điện"] --> B["Kiểm tra tệp mô hình"]
	B --> C{"Đã lưu<br/>cài đặt mic?"}
	C -- Chưa --> D["Chờ máy tính"]
	C -- Rồi --> E["Thu âm liên tục"]
	E --> F["Mỗi giây: phân tích<br/>2 giây gần nhất"]
	F --> G{"Có cảnh báo?"}
	G -- Không --> F
	G -- Có --> H["Bật chân báo động<br/>Ghi cảnh báo vào flash"]
	H --> F
```

1. Bo kiểm tra mô hình trong flash và giữ kết quả. App đọc kết quả này khi bạn nối bo.
2. Bo đọc cài đặt mic từ flash. Nếu chưa lưu cài đặt, bo chờ máy tính.
3. Một tác vụ riêng thu âm ở 32 kHz vào một bộ đệm, nên việc phân tích không bao giờ làm gián đoạn việc thu âm. Bộ đệm chứa 41 giây trong PSRAM, hoặc 1,3 giây trên bo không có PSRAM.
4. Mỗi giây, bo có kết quả cho 2 giây gần nhất, với [cùng các bước như trên máy tính](1-architecture.md). [Engine của RSED](7-engine.md) làm một phần việc này mỗi 10 ms, ngay trong lúc âm thanh đến. Trên ESP32-S3, việc này chiếm khoảng 0,12 giây trong mỗi giây.
5. Khi một trong ba luật đúng, bo bật chân báo động rồi ghi cảnh báo vào flash.
6. Nếu bạn đã [chọn server MQTT](../4-esp32/5-board-commands.md#bước-7-gửi-cảnh-báo-tới-server-mqtt), một tác vụ riêng gửi cảnh báo từ flash. Phần phân tích không chờ mạng.

## Chân báo động làm gì

Chân này đổi mức điện khi có cảnh báo. Chân giữ mức đó trong thời gian bạn đặt, từ 1 đến 60 giây, tính từ cửa sổ cuối cùng có cảnh báo. Mặc định là 5 giây. Bạn cũng chọn chân ở mức cao hay thấp khi có cảnh báo.

Âm bạn đã tắt không làm chân thay đổi. Bo vẫn ghi âm đó vào log cảnh báo.

## Cảnh báo mất bao lâu

| Phần | Thời gian |
|---|---|
| Âm thanh phải đến cuối một cửa sổ | Tối đa 1 giây |
| Tính toán sau mẫu âm thanh cuối của cửa sổ, trên ESP32-S3 | Khoảng 0,06 giây |
| Luật cần thêm cửa sổ, ví dụ 2 trên 3 | 0 đến 3 giây với hầu hết các âm |
| Từ flash tới server MQTT trong mạng nội bộ | 0,3 đến 0,8 giây trong 12 lần thử |

Trên 98 bản ghi thực tế, một nửa số sự kiện bo tìm được có cảnh báo trong vòng 1,5 giây ở Yên tĩnh và 1,7 giây ở Bệnh viện. Các số này tính theo vị trí trong âm thanh, chưa gồm thời gian tính toán.

## Bo nhớ những gì

| Dữ liệu | Nơi lưu | Sau khi mất điện |
|---|---|---|
| Mô hình, cài đặt mic, môi trường, các âm đã tắt, mạng Wi-Fi, server MQTT | Flash | Vẫn còn |
| Khoảng 8.000 cảnh báo: thời điểm, loại âm và môi trường | Flash | Vẫn còn |
| Âm thanh | PSRAM, 41 giây. Khi không có PSRAM, 1,3 giây trong RAM trong | Mất. Bo không bao giờ lưu âm thanh |

Bo ghi mỗi cảnh báo ngay khi nghe được, kèm mã kiểm tra. Khi mất điện, bo chỉ có thể mất cảnh báo đang ghi đúng lúc đó. Khi vùng này đầy, cảnh báo mới thay cảnh báo cũ nhất. Bo chỉ bỏ một cảnh báo khỏi danh sách của máy tính sau khi máy tính đã nhận được.

Server MQTT có danh sách riêng, nên cả hai nơi đều nhận đủ cảnh báo. Bo đánh dấu một cảnh báo là đã gửi sau khi server xác nhận. Các dấu này dùng chung vùng nhớ, nên vùng này chứa khoảng 4.000 cảnh báo khi bo gửi từng cái một.

Bo không có đồng hồ riêng. Khi có Wi-Fi, bo lấy giờ từ internet. Khi không có Wi-Fi, bo đếm số giây từ lúc có điện, và máy tính đổi thành ngày giờ. Mất điện làm mất số đếm này, nên giờ của các cảnh báo trước đó không còn biết được.

Nếu cùng một âm xuất hiện lại trong vòng 10 giây, bo tính là cùng một cảnh báo.

Để đọc cảnh báo, nối bo với máy tính. [Trang gắn mic](../4-esp32/3-board-microphone.md#bước-4-để-bo-tự-chạy-không-cần-máy-tính) chỉ cách làm.

## Khi firmware bị treo

Watchdog trong chip theo dõi firmware. Nếu phần phân tích, phần cảnh báo hoặc mic không có tiến triển trong 10 giây, watchdog khởi động lại bo. Sau đó bo đọc cài đặt từ flash và nghe tiếp. Bạn không cần rút điện.

Các cảnh báo vẫn còn trong flash. Để biết vì sao bo khởi động lần gần nhất, mở phần chi tiết ở tab **5** hoặc chạy `rsed board info`.

## Khi có máy tính

Bo chỉ gửi dữ liệu qua USB khi máy tính hỏi, nên bo không bao giờ bị dừng vì máy tính im lặng hoặc không có máy tính. Khi app gửi một bản ghi sang bo, bo ngừng dùng mic. Bo nghe lại sau yêu cầu cuối cùng 10 giây.

## Phần đã thử

Đầu vào mic đã được thử bằng tín hiệu do chính chip tạo ra, và mức điện của chân báo động đã được đo. Chưa ai chạy bo với mô-đun mic thật, đèn hoặc củ sạc trong thời gian dài. Hãy chạy thử một ngày trước khi bạn dựa vào thiết bị. [Trang phần cứng](../6-reference/8-hardware.md) liệt kê từng phần đã thử.

RSED có lúc bỏ sót và có lúc báo nhầm. Đừng dùng RSED làm thiết bị báo cháy, báo động y tế hoặc chống trộm duy nhất.

---

**Trang trước:** [Vì sao RSED đủ nhanh cho ESP32](4-speed.md) · **Trang tiếp theo:** [Mô hình được ghi lên ESP32 như thế nào](6-flashing.md)
