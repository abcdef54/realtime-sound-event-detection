# Gắn mic vào bo

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 3 trên 6 · [English](../../en/4-esp32/3-board-microphone.md)

Bo phải đang chạy một [mô hình có sẵn](2-install-a-detector.md). Trang [Mic và bo mạch được hỗ trợ](../6-reference/8-hardware.md) liệt kê các linh kiện dùng được.

Nếu cột **ESP32** ở tab 2 ghi **F để cập nhật**, bo đang chạy firmware cũ. Nhấn **F** ở dòng đó trước khi làm tiếp.

## Bước 1. Nối mic vào bo

Dùng một mô-đun mic số loại I2S hoặc PDM, ví dụ INMP441. Mô-đun analog như MAX4466 hoặc KY-037 không dùng được.

Rút điện của bo rồi nối dây. Bảng này là cách nối gợi ý. Bạn có thể dùng GPIO khác, vì app cho phép nhập số chân.

| Chân trên mic I2S | Nối vào bo | Chân trên mic PDM | Nối vào bo |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK hoặc BCLK | GPIO 4 | CLK | GPIO 42 |
| WS hoặc LRCL | GPIO 5 | DAT | GPIO 41 |
| SD hoặc DOUT | GPIO 6 | | |
| L/R | GND | | |

Nếu bo của bạn có sẵn mic, dùng số chân trong sơ đồ mạch của bo đó. Với ESP32-S3, các chân dùng được là GPIO 1 đến 18, 21, 38 đến 42, 47 và 48. Với ESP32 gốc, các chân dùng được là GPIO 4, 5, 13, 14, 18, 19, 21 đến 23, 25 đến 27, 32 và 33. Riêng chân dữ liệu còn dùng được GPIO 34 đến 36 và 39.

Để bật đèn hoặc còi khi có cảnh báo, nối thêm một GPIO, ví dụ GPIO 7. Nối LED qua điện trở. Với còi hoặc rơ-le, dùng transistor hoặc mô-đun điều khiển.

## Bước 2. Nhập chân của mic

Cắm lại bo. Nhấn **6**.

![Tab Thu âm khi chọn Mic của ESP32 lần đầu](../../images/vi/esp32-mic-select.png)

1. Ở **Nghe từ**, chọn **Mic của ESP32**.
2. App nhắc rằng bạn chưa chọn chân.
3. Nhấn **Ctrl+B** để mở phần cài đặt.

![Hộp Mic của ESP32 với loại mic, các chân GPIO và kết quả thử](../../images/vi/esp32-mic-pins.png)

1. Chọn loại mic.
2. Nhập GPIO của từng dây. Hai ô tiếp theo là chân chọn kênh và chân dữ liệu.
3. Nhập GPIO báo động, nếu bạn có nối đèn hoặc còi.
4. Bấm **Thử mic** rồi vỗ tay gần mic.
5. Kết quả thử. Nếu dòng này báo không có tín hiệu, kiểm tra dây, số GPIO và kênh.
6. Bấm **Lưu**. Bo giữ cài đặt này cả khi mất điện.

## Bước 3. Nghe bằng mic của bo

![Tab Thu âm với mic của ESP32 và mô hình chạy trên ESP32](../../images/vi/esp32-mic-listen.png)

1. **Nghe từ** là **Mic của ESP32**.
2. **Chạy ở** là **ESP32**. Chọn **PC** nếu bạn muốn máy tính chạy mô hình.
3. Nhấn **R** để bắt đầu và **Esc** để dừng.
4. Số cảnh báo mà bo đã nghe được khi không có máy tính.
5. **Ctrl+E Log cảnh báo** mở danh sách cảnh báo.

## Bước 4. Để bo tự chạy không cần máy tính

1. Làm xong bước 2 và nghe thử một lần ở bước 3. Bo nhớ môi trường và các loại âm thanh bạn đã chọn.
2. Cắm bo vào củ sạc USB. Bo bắt đầu nghe ngay khi có điện. Chân báo động bật khi có cảnh báo.
3. Để đọc cảnh báo, nối bo với máy tính. Sau đó mở tab 6, nhấn **Ctrl+E** và bấm **Đọc từ ESP32**.

![Log cảnh báo với nút Đọc từ ESP32](../../images/vi/esp32-mic-log.png)

1. **Đọc từ ESP32** chuyển cảnh báo từ bo về log trên máy.

Bo giữ khoảng 8.000 cảnh báo trong flash, kể cả khi mất điện. Bo không giữ âm thanh.

Để nhận cảnh báo mà không cần máy tính cạnh bo, [gửi cảnh báo tới server MQTT](5-board-commands.md#bước-7-gửi-cảnh-báo-tới-server-mqtt).

Bo không có đồng hồ riêng. Để biết giờ của từng cảnh báo, [kết nối bo với Wi-Fi](5-board-commands.md#bước-6-kết-nối-bo-với-wi-fi). Nếu không có Wi-Fi, khi mất điện bo không còn biết giờ của các cảnh báo trước đó. Log khi đó ghi giờ máy tính đọc cảnh báo, kèm ghi chú "nghe từ trước, không rõ giờ".

Trang [Bo hoạt động một mình như thế nào](../8-how-it-works/5-board-alone.md) giải thích bo làm gì sau khi bạn rút cáp.

## Chỉnh độ khuếch đại và thử đèn

Trong hộp ở bước 2, bấm **Thử mic** rồi vỗ tay. Chỉnh độ khuếch đại đến khi tiếng vỗ tay to đạt khoảng -10 dBFS. Bấm **Thử báo động** để bật GPIO báo động trong 2 giây.

## Xử lý lỗi mic

| Vấn đề | Cần kiểm tra |
|---|---|
| **Không có tín hiệu** | Số GPIO, dây 3V3 và GND. Đặt **Kênh** đúng bên mà chân L/R chọn |
| **ESP32 không khởi động được mic** | Thử GPIO khác. Chân đầu tiên có thể đang được dùng trên bo của bạn |
| **Quá nhỏ** hoặc **Quá to** | Độ khuếch đại và khoảng cách tới nguồn âm |
| **Âm thanh bị mất** trong phần chi tiết ở tab 5 | Hãy báo lỗi. Các mô hình đủ nhanh để đọc hết mọi giây |

**Bản sao lưu.** Cài đặt đã lưu nằm trong flash. Sau khi bạn đổi cài đặt, lần nhấn **F** tiếp theo sẽ hỏi sao lưu mới. Nếu bạn khôi phục bản sao cũ hơn, app hỏi trước khi trả lại toàn bộ flash, và cài đặt cũng trở về như cũ.

---

**Trang trước:** [Cài mô hình lên bo](2-install-a-detector.md) · **Trang tiếp theo:** [Sao lưu, khôi phục hoặc xóa trắng bo](4-backup-restore-erase.md)
