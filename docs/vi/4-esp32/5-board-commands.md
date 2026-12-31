# Điều khiển bo bằng lệnh

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 5 trên 6 · [English](../../en/4-esp32/5-board-commands.md)

Các lệnh tự tìm cổng. Trước khi ghi, lệnh hỏi bạn xác nhận. Trong script, thêm `--yes` để bỏ câu hỏi.

## Chọn bo khi có nhiều bo

Khi có nhiều bo, lệnh chạy trong terminal hiện danh sách và hỏi số của bo. Lệnh sau hiện cùng danh sách đó.

```text
rsed board list
```

```text
   Runs            Port            ID
1  Strix 4.0       /dev/ttyACM0    7c:e8:b1:00:00:01
2  not known yet   on Windows      7c:e8:b1:00:00:02
```

Để bỏ câu hỏi, thêm `--port` cùng mã bo ở cột `ID` hoặc tên cổng. Mã bo gắn với bo và không đổi khi cổng thay đổi.

```text
rsed board info --port 7c:e8:b1:00:00:01
```

**Trong script, luôn thêm `--port`.** Script không nhận được câu hỏi. Nếu thiếu `--port`, script dùng bo đang có cổng mở, và dừng lại khi có nhiều bo như vậy.

Trong WSL, danh sách có cả các bo mà Windows đang giữ. Khi bạn chọn một bo như vậy, RSED nối bo vào WSL và chương trình trên Windows không dùng được bo đó nữa. Nếu bạn chưa từng chia sẻ bo, `rsed board list` in ra lệnh cần chạy một lần trong PowerShell.

## Bước 1. Cài mô hình

```text
rsed board install strix_4.0
```

Với một bo trống và `--yes`, lệnh in ra như sau.

```text
ESP32-S3  16 MB flash  /dev/ttyACM0
The flash is blank.
  · Identify chip and read protection settings
  · Check current flash against backup
  · Write detector firmware
  · Write bootloader and partition table
  · Verify written sectors
  · Confirm the detector starts
strix_4.0 runs on the ESP32.
```

Trong terminal, dòng cuối luôn chuyển động và cho biết bước đang chạy cùng thời gian đã qua. Bước dài nhất là đọc toàn bộ flash để sao lưu, khoảng 90 giây, nên bước này có thêm phần trăm. Mỗi bước dài hơn một giây giữ lại thời gian khi xong.

Nếu bo đang có chương trình mà máy tính chưa có bản sao, lệnh sao lưu trước rồi mới ghi. Thêm `--no-backup` để bỏ qua việc sao lưu.

## Bước 2. Xem bo đang chạy gì

```text
rsed board info
```

```text
Runs        Strix 4.0
Port        /dev/ttyACM0
Profiles    home, hospital
Sounds      explosion, glass_break, scream, alarm, baby_cry, siren, dog_bark, adult_cry
Microphone  not set up
New alerts  0
Last start  USB
Running for 0 h 0 min
```

## Bước 3. So bo với máy tính

Chạy mẫu trên máy tính, rồi phát lại trên bo.

```text
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break
rsed real-life board glass_break
```

Dòng sau nghĩa là thời điểm bắt đầu của mọi cảnh báo trên bo khớp với máy tính. Hãy xem số `onsets` của từng môi trường.

```text
1/1 glass_break: 9 windows, features differ in 4, home: vs PC 0 decisions / 0 onsets, hospital: vs PC 1 decisions / 0 onsets
```

Để chấm điểm cả thư mục trên bo, [chuẩn bị thư mục `am-thanh`](../1-get-started/3-first-detection.md#bước-6-chuẩn-bị-một-thư-mục-âm-thanh-để-test) rồi dùng lệnh sau.

```text
rsed benchmark run am-thanh --board
```

```text
ESP32  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
```

Trên máy tính, môi trường `hospital` có 5 cảnh báo với cùng thư mục. Phần tính phổ và mô hình trên bo có sai số làm tròn nhỏ, nên một điểm số nằm sát ngưỡng có thể cho kết quả khác.

## Bước 4. Cài đặt mic và chân báo động

Nối dây theo [bảng ở trang Gắn mic vào bo](3-board-microphone.md#bước-1-nối-mic-vào-bo).

```text
rsed board mic --type i2s --clk 4 --ws 5 --din 6 --gain 20 --test
rsed board mic --alert-pin 7 --hold 5 --test-alert
rsed board mic
```

Lệnh đầu lưu chân của mic và nghe thử 3 giây. Lệnh thứ hai lưu chân báo động và bật chân đó 2 giây. Lệnh cuối in cài đặt đã lưu.

```text
Microphone  I2S, clock 4, word select 5, data 6, left channel, gain 20 dB
Alert pin   GPIO 7, high for 5 s
```

Với mic PDM, dùng `--type pdm --clk 42 --din 41`. Nếu chân L/R nối vào 3V3, thêm `--channel right`.

## Bước 5. Nghe bằng mic của bo

```text
rsed listen --mic board --on board
```

Nhấn **Ctrl+C** để dừng. Thay `--on board` bằng `--on pc` để máy tính chạy mô hình. Thêm `--save alerts` để giữ âm thanh quanh mỗi cảnh báo.

Sau đó bạn có thể cắm bo vào củ sạc để bo tự nghe. Để đọc các cảnh báo mà bo đã nghe, nối bo với máy tính rồi chạy lệnh sau. Bo giữ các cảnh báo này cả khi mất điện.

```text
rsed board alerts
```

## Bước 6. Kết nối bo với Wi-Fi

ESP32-S3 chỉ dùng được mạng 2,4 GHz có bảo mật WPA2, WPA3 hoặc không có mật khẩu. Bo không dùng được mạng yêu cầu tên người dùng hoặc mở trang đăng nhập.

```text
rsed board wifi --name "Mạng nhà tôi"
rsed board wifi
rsed board wifi --forget
```

Lệnh đầu hỏi mật khẩu, lưu mạng rồi chờ kết quả. Với mạng không có mật khẩu, thêm `--open`. Lệnh thứ hai hiện trạng thái. Lệnh cuối xóa mạng.

Đây là trạng thái khi bo chưa tìm thấy mạng.

```text
Network           Mạng nhà tôi
State             Not connected
Network not found. The ESP32 only uses 2.4 GHz.
The board tries again on its own.
```

Bo vẫn nghe khi chưa có mạng. Thời gian chờ giữa hai lần thử tăng từ 1 giây lên 5 phút. Để bo thử ngay, chạy lại lệnh đầu.

Bo không bao giờ gửi mật khẩu ngược lại máy tính. Bản sao lưu firmware của bo có chứa mật khẩu.

## Bước 7. Gửi cảnh báo tới server MQTT

Bạn cần mạng Wi-Fi ở bước 6 và một server MQTT có TLS. Bo cũng cần internet, vì bo lấy giờ từ `pool.ntp.org`. Khi chưa biết giờ, bo không kiểm tra được chứng chỉ của server nên không kết nối.

```text
rsed board mqtt --server mqtt.example.com --user ward-3
rsed board mqtt
rsed board mqtt --forget
```

Lệnh đầu hỏi mật khẩu, lưu server rồi chờ kết quả. Nếu server không cần đăng nhập, bỏ `--user`. Cổng thường dùng là 8883. Với cổng khác, viết `--server mqtt.example.com:8884`. Lệnh thứ hai hiện trạng thái. Lệnh cuối xóa server.

Nếu chứng chỉ của server do CA riêng của bạn cấp, thêm chứng chỉ của CA đó.

```text
rsed board mqtt --server 192.168.1.10 --user ward-3 --ca ca.crt
```

Đây là trạng thái sau khi kết nối.

```text
Server            192.168.1.10:8883
State             Connected
User              ward-3
Certificate       Own file
Topic             rsed/0a1b2c3d/alerts
Alerts to send    0
```

Để kiểm tra đường đi tới chương trình của bạn mà không cần tạo tiếng động, gửi một tin thử.

```text
rsed board mqtt --test
```

```text
The server confirmed the test message. Look for it in the program that gets the alerts.
```

Lệnh hiện trạng thái trước. Khi chưa có kết nối hoặc server không xác nhận tin, lệnh kết thúc với một lỗi.

Từ lúc này, bo gửi mọi cảnh báo mới. Các cảnh báo trước đó vẫn nằm trên bo để bạn đọc bằng `rsed board alerts`. Khi mất mạng hoặc server tắt, cảnh báo mới chờ trong flash, kể cả khi mất điện. Khi có kết nối lại, bo gửi theo đúng thứ tự.

Nếu bạn lưu một server khác, bo gửi các cảnh báo đang chờ tới server mới. Để bỏ các cảnh báo này, chạy `rsed board mqtt --forget` trước khi lưu server mới.

Server có thể nhận một cảnh báo hai lần. Trang [Tin nhắn MQTT của ESP32](../6-reference/10-mqtt-messages.md) mô tả các topic và các trường cho chương trình trên server của bạn.

Bo lưu mật khẩu không mã hóa và không bao giờ gửi mật khẩu ngược lại máy tính. Bản sao lưu firmware của bo có chứa mật khẩu.

## Bước 8. Sao lưu, khôi phục và xóa

```text
rsed board backup
rsed board backups
rsed board restore 20261219T140708Z
rsed board erase
```

`rsed board backups` in tên từng bản sao. Dùng phần đầu của tên trong lệnh `restore`. Nếu bạn đã đổi cài đặt mic sau khi sao lưu, lệnh `restore` dừng lại và nhắc thêm `--all`. Tùy chọn này trả lại cả cài đặt cũ.

Bản sao nằm trong `RSED/firmware-backups` ở thư mục người dùng. Bản sao có thể chứa mật khẩu Wi-Fi và mật khẩu của server MQTT, nên đừng đưa lên Git.

Để cài mô hình INT8 của bạn bằng lệnh, đọc [Chạy mô hình riêng trên ESP32](../5-custom-detectors/6-run-on-esp32.md).

---

**Trang trước:** [Sao lưu, khôi phục hoặc xóa trắng bo](4-backup-restore-erase.md) · **Trang tiếp theo:** [Điều khiển bo bằng Python](6-board-python.md)
