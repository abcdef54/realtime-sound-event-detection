# Hướng dẫn cài và dùng mô hình trên ESP32-S3

[English](../en/esp32-s3.md)

Làm theo trang này để đưa mô hình lên ESP32-S3, so kết quả của bo với máy tính, gắn mic và để bo tự nghe khi không có máy tính.

Cài RSED trên máy tính trước, theo [phần cài đặt của hướng dẫn test trên máy tính](test-on-computer.md#cài-đặt). Sau đó đọc [phần chuẩn bị](#chuẩn-bị) và chọn một cách làm.

| Cách | Phù hợp khi |
|---|---|
| [A. Dùng app](#a-dùng-app) | Bạn cài lần đầu và muốn thấy từng bước |
| [B. Dùng lệnh `rsed`](#b-dùng-lệnh-rsed) | Bạn cài cho nhiều bo hoặc viết script |
| [C. Dùng Python API](#c-dùng-python-api) | Bạn muốn điều khiển bo từ chương trình của mình |
| [D. Build bằng ESP-IDF](#d-build-firmware-bằng-esp-idf) | Bạn muốn sửa firmware |

## Chuẩn bị

### Kiểm tra loại bo

Mỗi người có thể có một bo khác nhau. Đọc chữ in trên mô-đun ESP32 hoặc trang bán hàng để biết loại chip, flash và PSRAM.

| Bo của bạn | Mô hình có sẵn, ví dụ `strix_4.0` | Mô hình INT8 riêng |
|---|---|---|
| ESP32-S3 **N16R8** (flash 16 MB, PSRAM octal 8 MB) | Dùng được, kể cả khi bo còn trống | Dùng được |
| ESP32-S3 có flash hoặc PSRAM khác | Không dùng được | Có thể dùng. Xem [cài mô hình INT8](#cài-mô-hình-int8-cho-bo-khác) |
| ESP32, S2, C2, C3, C5, C6, C61, H2, P4 | Không dùng được | Có thể dùng. Xem [cài mô hình INT8](#cài-mô-hình-int8-cho-bo-khác) |

RSED đọc chip, flash và PSRAM trước khi ghi. Nếu bo không phù hợp, RSED dừng và không thay đổi bo.

[Trang mic và bo mạch](hardware.md) ghi rõ những loại nào đã được thử trên phần cứng thật.

### Cắm bo và tìm cổng

1. Dùng cáp USB có truyền dữ liệu. Cắm vào **cổng USB tích hợp** của chip, thường ghi là `USB` trên bo. Với các bo có hai cổng, cổng `UART` hoặc `COM` không dùng được cho mô hình có sẵn.
2. Đóng các chương trình đang dùng cổng, ví dụ Arduino IDE, trình theo dõi cổng nối tiếp hoặc một cửa sổ RSED khác.
3. Xem tên cổng nếu máy có nhiều bo. Nếu chỉ có một bo, RSED tự tìm cổng.

| Hệ điều hành | Cách xem cổng | Ví dụ |
|---|---|---|
| Windows | **Device Manager → Ports** | `COM8` |
| Linux | `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| macOS | `ls /dev/cu.usbmodem*` | `/dev/cu.usbmodem101` |
| WSL 2 | [Chuyển USB từ Windows sang WSL](esp32-firmware.md#chuyển-usb-sang-wsl-2), rồi xem như Linux | `/dev/ttyACM0` |

Trên Linux, nếu máy báo không có quyền dùng cổng, xem nhóm sở hữu cổng bằng `ls -l /dev/ttyACM0` và các nhóm của bạn bằng `id`. Thêm tài khoản của bạn vào nhóm đó rồi đăng nhập lại.

### Điều cần biết trước khi ghi

- Cài mô hình sẽ thay chương trình đang có trên bo.
- RSED đề nghị sao lưu toàn bộ flash trước khi ghi. Với bo 16 MB, việc này mất khoảng 90 giây.
- Giữ cáp USB và nguồn điện cho đến khi RSED báo xong.

## A. Dùng app

Mở app bằng lệnh sau.

```text
rsed tui --lang vi
```

Trong mỗi hình, số trong vòng tròn đỏ ứng với số trong phần giải thích. Các hình dùng một bo mô phỏng ở cổng `COM8`, nên tên cổng và số đo trên máy bạn sẽ khác.

### Bước 1. Kiểm tra kết nối

Nhấn **5** rồi nhấn **U**.

![Tab ESP32 khi bo chưa có firmware của RSED](../images/vi/esp32-new.png)

1. Tab **5 ESP32**.
2. Cổng đang dùng. **Tự động** nghĩa là app tự tìm bo.
3. **U Kiểm tra bo mạch** đọc lại bo.
4. **O Đổi cổng** chọn cổng khác khi bạn cắm nhiều bo.
5. Trạng thái của bo. Bo mới hoặc bo có firmware khác sẽ không phản hồi. Đó là điều bình thường. Hãy làm tiếp bước 2.

### Bước 2. Chọn mô hình để cài

Nhấn **2**. Chọn một dòng rồi nhấn **F**.

![Tab Mô hình với cột ESP32 và nút Đưa lên ESP32](../images/vi/esp32-choose.png)

1. Mô hình sẽ được cài. Nếu bạn chưa biết chọn gì, dùng `strix_4.0`.
2. Cột **ESP32** cho biết bo dùng được mô hình nào. **Có thể cài** nghĩa là app có sẵn firmware.
3. **F Đưa lên ESP32** kiểm tra bo rồi hỏi bạn trước khi ghi.

### Bước 3. Xác nhận

Bo khởi động lại để app kiểm tra chip và flash. Nếu bo còn trống, bạn sẽ thấy hộp này.

![Hộp xác nhận ghi mô hình vào bo trống](../images/vi/esp32-confirm.png)

1. Đọc phần sẽ bị thay thế và tên cổng.
2. Bấm **Nạp mô hình**.

Nếu bo đang có chương trình mà máy tính chưa có bản sao, bạn sẽ thấy hộp sau thay cho hộp trên.

![Hộp hỏi sao lưu firmware hiện tại](../images/vi/esp32-backup.png)

1. **Có, sao lưu** chép flash về máy rồi cài. Hãy chọn nút này nếu bạn còn cần chương trình cũ.
2. **Không sao lưu** cài ngay. Bạn sẽ không lấy lại được chương trình cũ.

### Bước 4. Chờ ghi xong

![App đang ghi firmware và hiện bước hiện tại](../images/vi/esp32-writing.png)

1. Bước đang chạy và thời gian đã qua. Đừng rút cáp.

![Hộp báo nạp mô hình thành công](../images/vi/esp32-done.png)

1. App đọc lại tên và mã băm của mô hình từ bo trước khi báo thành công. Nhấn **Esc** để đóng.

### Bước 5. Xem bo đang chạy gì

Nhấn **5**.

![Tab ESP32 khi bo đang chạy Strix 4.0](../images/vi/esp32-info.png)

1. Mô hình, bộ nhớ, môi trường và các loại âm thanh, do chính bo trả lời.
2. **Chi tiết** hiện hoặc ẩn phần đầy đủ.
3. **Sao lưu firmware** chép toàn bộ flash về máy.
4. **Bản sao và khôi phục** mở danh sách bản sao. Xem [bước 11](#bước-11-khôi-phục-firmware-cũ).
5. **Xóa trắng bo** xóa toàn bộ flash. Xem [bước 12](#bước-12-xóa-trắng-bo).

### Bước 6. So bo với máy tính

Nhấn **3**, chọn một bản ghi rồi nhấn **B**. Nếu chưa có bản ghi, chọn một mẫu có sẵn.

![Tab Bản ghi với cảnh báo của PC và ESP32 khớp nhau](../images/vi/esp32-compare.png)

1. Bản ghi được gửi qua USB. Bo không cần mic ở bước này.
2. **B Chạy PC + ESP32** chạy mô hình trên cả hai.
3. Tốc độ của bo. `347.90/1000 ms` nghĩa là bo cần khoảng 348 ms cho mỗi giây âm thanh.
4. Mỗi dòng so một cảnh báo. **Khớp** nghĩa là hai bên báo cùng loại âm thanh ở cùng thời điểm.

### Bước 7. Nối mic vào bo

Bỏ qua các bước 7 đến 10 nếu bạn chỉ phát lại bản ghi. Dùng một mô-đun mic số loại I2S hoặc PDM, ví dụ INMP441. Mô-đun analog như MAX4466 hoặc KY-037 không dùng được.

Rút điện của bo rồi nối dây. Bảng này là cách nối gợi ý. Bạn có thể dùng GPIO khác, vì app cho phép nhập số chân.

| Chân trên mic I2S | Nối vào bo | Chân trên mic PDM | Nối vào bo |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK hoặc BCLK | GPIO 4 | CLK | GPIO 42 |
| WS hoặc LRCL | GPIO 5 | DAT | GPIO 41 |
| SD hoặc DOUT | GPIO 6 | | |
| L/R | GND | | |

Nếu bo của bạn có sẵn mic, dùng số chân trong sơ đồ mạch của bo đó. Với ESP32-S3 N16R8, các chân dùng được là GPIO 1 đến 18, 21, 38 đến 42, 47 và 48.

Để bật đèn hoặc còi khi có cảnh báo, nối thêm một GPIO, ví dụ GPIO 7. Nối LED qua điện trở. Với còi hoặc rơ-le, dùng transistor hoặc mô-đun điều khiển.

### Bước 8. Nhập chân của mic

Cắm lại bo. Nhấn **6**.

![Tab Thu âm khi chọn Mic của ESP32 lần đầu](../images/vi/esp32-mic-select.png)

1. Ở **Nghe từ**, chọn **Mic của ESP32**.
2. App nhắc rằng bạn chưa chọn chân.
3. Nhấn **Ctrl+B** để mở phần cài đặt.

![Hộp Mic của ESP32 với loại mic, các chân GPIO và kết quả thử](../images/vi/esp32-mic-pins.png)

1. Chọn loại mic.
2. Nhập GPIO của từng dây. Hai ô tiếp theo là chân chọn kênh và chân dữ liệu.
3. Nhập GPIO báo động, nếu bạn có nối đèn hoặc còi.
4. Bấm **Thử mic** rồi vỗ tay gần mic.
5. Kết quả thử. Nếu dòng này báo không có tín hiệu, kiểm tra dây, số GPIO và kênh.
6. Bấm **Lưu**. Bo giữ cài đặt này cả khi mất điện.

### Bước 9. Nghe bằng mic của bo

![Tab Thu âm với mic của ESP32 và mô hình chạy trên ESP32](../images/vi/esp32-mic-listen.png)

1. **Nghe từ** là **Mic của ESP32**.
2. **Chạy ở** là **ESP32**. Chọn **PC** nếu bạn muốn máy tính chạy mô hình.
3. Nhấn **R** để bắt đầu và **Esc** để dừng.
4. Số cảnh báo mà bo đã nghe được khi không có máy tính.
5. **Ctrl+E Log cảnh báo** mở danh sách cảnh báo.

### Bước 10. Để bo tự chạy không cần máy tính

1. Làm xong bước 8 và nghe thử một lần ở bước 9. Bo nhớ môi trường và các loại âm thanh bạn đã chọn.
2. Cắm bo vào củ sạc USB. Bo bắt đầu nghe ngay khi có điện. Chân báo động bật khi có cảnh báo.
3. Để đọc cảnh báo, nối bo với máy tính mà **không ngắt điện của bo**. Sau đó mở tab 6, nhấn **Ctrl+E** và bấm **Đọc từ ESP32**.

![Log cảnh báo với nút Đọc từ ESP32](../images/vi/esp32-mic-log.png)

1. **Đọc từ ESP32** chuyển cảnh báo từ bo về log trên máy.

Bo giữ 256 cảnh báo gần nhất trong RAM và không giữ âm thanh. Khi mất điện, các cảnh báo này mất. Nếu bạn cần giữ chúng, cấp cho bo một nguồn thứ hai trước khi đổi cáp USB. Xem tài liệu của bo để biết bo có cho phép dùng hai nguồn cùng lúc không.

### Bước 11. Khôi phục firmware cũ

Ở tab **5**, bấm **Bản sao và khôi phục**.

![Danh sách bản sao firmware trên máy tính](../images/vi/esp32-backups.png)

1. Chọn bản sao theo tên và thời gian. **Bo này** nghĩa là bản sao thuộc về bo đang cắm.
2. Nhấn **Enter** để khôi phục.
3. **Delete** xóa bản sao trên máy tính. Bo không thay đổi.

![Hộp xác nhận khôi phục firmware](../images/vi/esp32-restore.png)

1. Kiểm tra tên mô hình, thời gian và cổng.
2. Bấm **Khôi phục firmware**.

Một bản sao chỉ khôi phục được lên đúng bo đã tạo ra nó.

### Bước 12. Xóa trắng bo

Dùng bước này khi bạn muốn làm lại từ đầu. Ở tab **5**, bấm **Xóa trắng bo**.

![Hộp xác nhận xóa toàn bộ flash](../images/vi/esp32-erase.png)

1. Thao tác này xóa bộ khởi động, ứng dụng, mô hình và cài đặt mic.
2. Bấm **Xóa trắng bo** để xác nhận.

Để dùng lại bo N16R8, quay về bước 2. Với các bo khác, app không có sẵn bộ khởi động. Hãy sao lưu trước khi xóa.

### Cài mô hình INT8 cho bo khác

Dùng phần này khi bạn có mô hình TFLite riêng, hoặc khi bo của bạn không phải N16R8. Mô hình phải nhận dạng sóng âm thanh làm đầu vào. [Hướng dẫn tạo mô hình riêng](custom-detector.md) mô tả cách huấn luyện và đóng gói.

Bo phải đang chạy được một ứng dụng ESP-IDF, vì RSED giữ bộ khởi động và chỉ thay ứng dụng. Nếu bo N16R8 còn trống, cài một mô hình có sẵn trước.

**Cài gói.** Nhấn **2** rồi nhấn **F7**.

![Hộp cài mô hình với ô đường dẫn và nút Cài mẫu](../images/vi/package-install.png)

1. Dán đường dẫn tệp ZIP của bạn.
2. Nếu bạn chưa có gói, chọn **Cài mẫu · FP32**. Mẫu này nhận ra âm 440 Hz.

**Đổi sang INT8.** Nhấn **8**. Bỏ qua phần này nếu gói của bạn đã là INT8.

![Tab INT8 với mô hình FP32](../images/vi/int8-convert.png)

1. Tab **8 INT8**.
2. Chọn mô hình.
3. Nhấn **Ctrl+K**.

![Hộp chọn âm thanh để đổi sang INT8](../images/vi/int8-calibration.png)

1. **Âm mẫu** phù hợp với mô hình mẫu.
2. Với mô hình của bạn, bấm **Chọn WAV** và dùng âm thanh giống nơi sử dụng thật.

**Nạp lên bo.**

![Tab INT8 với mô hình đã sẵn sàng nạp](../images/vi/int8-flash.png)

1. Chọn dòng INT8.
2. Bấm **Nạp mô hình**.
3. Sau khi nạp, **Thử mô hình này ở tab 4** chấm điểm trên PC hoặc trên bo.

![Hộp chọn âm thanh để bo tự chạy](../images/vi/int8-audio.png)

1. **Âm mẫu** lưu một âm thử ngắn lên bo.
2. **Chọn WAV** lưu âm thanh của bạn.

Sau đó xác nhận như bước 3. Khi không có máy tính, bo chạy lặp lại đoạn âm thanh này. Mô hình INT8 riêng chưa dùng được mic gắn trên bo.

## B. Dùng lệnh `rsed`

Các lệnh tự tìm cổng. Nếu có nhiều bo, thêm `--port COM8` hoặc `--port /dev/ttyACM0`. Trước khi ghi, lệnh hỏi bạn xác nhận. Trong script, thêm `--yes` để bỏ câu hỏi.

### Bước 1. Cài mô hình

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

Nếu bo đang có chương trình mà máy tính chưa có bản sao, lệnh sao lưu trước rồi mới ghi. Thêm `--no-backup` để bỏ qua việc sao lưu.

### Bước 2. Xem bo đang chạy gì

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
```

### Bước 3. So bo với máy tính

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

Để chấm điểm cả thư mục trên bo, [chuẩn bị thư mục `am-thanh`](test-on-computer.md#chuẩn-bị-một-thư-mục-âm-thanh-để-test) rồi dùng lệnh sau.

```text
rsed benchmark run am-thanh --board
```

```text
ESP32  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
```

Trên máy tính, môi trường `hospital` có 5 cảnh báo với cùng thư mục. Phần tính phổ và mô hình trên bo có sai số làm tròn nhỏ, nên một điểm số nằm sát ngưỡng có thể cho kết quả khác.

### Bước 4. Cài đặt mic và chân báo động

Nối dây theo [bảng ở bước 7 của phần A](#bước-7-nối-mic-vào-bo).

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

### Bước 5. Nghe bằng mic của bo

```text
rsed listen --mic board --on board
```

Nhấn **Ctrl+C** để dừng. Thay `--on board` bằng `--on pc` để máy tính chạy mô hình. Thêm `--save alerts` để giữ âm thanh quanh mỗi cảnh báo.

Sau đó bạn có thể cắm bo vào củ sạc để bo tự nghe. Để đọc các cảnh báo mà bo đã nghe, nối bo với máy tính mà không ngắt điện của bo rồi chạy lệnh sau.

```text
rsed board alerts
```

### Bước 6. Sao lưu, khôi phục và xóa

```text
rsed board backup
rsed board backups
rsed board restore 20261219T140708Z
rsed board erase
```

`rsed board backups` in tên từng bản sao. Dùng phần đầu của tên trong lệnh `restore`. Nếu bạn đã đổi cài đặt mic sau khi sao lưu, lệnh `restore` dừng lại và nhắc thêm `--all`. Tùy chọn này trả lại cả cài đặt cũ.

Bản sao nằm trong `RSED/firmware-backups` ở thư mục người dùng. Bản sao có thể chứa mật khẩu Wi-Fi của firmware cũ, nên đừng đưa lên Git.

### Bước 7. Cài mô hình INT8

Mô hình INT8 cần một bo đã có bộ khởi động. Nếu ESP32-S3 N16R8 của bạn đang trống, chạy `rsed board install strix_4.0` trước.

```text
rsed detectors install demo
rsed detectors convert rsed_demo_tone
rsed board install rsed_demo_tone_int8
```

Với mô hình của bạn, thay `demo` bằng đường dẫn ZIP và thay tên mô hình tương ứng. Thêm `--audio clip.wav` vào lệnh `convert`, với `clip.wav` là âm thanh giống nơi sử dụng thật. Thêm `--audio clip.wav` vào lệnh `install` để chọn âm thanh mà bo lặp lại.

## C. Dùng Python API

Mô-đun `rsed.board` làm cùng các bước với app và lệnh `rsed board`. Nếu bạn có nhiều bo, thay `"auto"` bằng tên cổng.

### Bước 1. Cài mô hình

**Đoạn mã này ghi vào bo.** `confirm` nhận thông tin của bo trước khi ghi. Trả về `False` để dừng.

```python
from rsed import board

def ask(state):
	print("Cổng", state["port"], "· bo trống:", state["blank"], "· bản sao:", state["folder"] or "chưa có")
	return input("Ghi vào bo này? (y) ") == "y"

info = board.install("strix_4.0", "auto", confirm=ask, progress=print)
print(info["detector"], "đang chạy trên", info["serial_port"])
```

```text
Strix 4.0 đang chạy trên /dev/ttyACM0
```

Nếu `ask` trả về `False`, `board.install` báo lỗi `board.Cancelled`.

### Bước 2. Gửi âm thanh cho bo

```python
from rsed import board
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES

pcm = to_int16(load_audio(SAMPLES["glass_break"], 32000))
with board.connect() as esp32:
	info = esp32.info()
	windows = esp32.stream(pcm)

for number, window in enumerate(windows):
	for profile, onset, fired in zip(info["sites"], window.onset, window.fired):
		if onset:
			print(number + 2, "s", profile, [name for name, on in zip(info["hazards"], fired) if on])
```

```text
6 s home ['glass_break']
6 s hospital ['glass_break']
```

Bo nhận âm thanh 32 kHz, mono, số nguyên 16 bit. Cửa sổ đầu tiên kết thúc ở giây thứ 2 và mỗi cửa sổ sau cách nhau 1 giây.

### Bước 3. Cài đặt mic và đọc cảnh báo

```python
from dataclasses import replace

from rsed import board
from rsed.reallife.board_mic import level

with board.connect() as esp32:
	settings = replace(esp32.settings(), source="i2s", clk=4, ws=5, din=6, gain_db=20, alert_pin=7, hold_s=5)
	esp32.apply(settings, save=True)
	print("Mức cao nhất:", level(esp32, settings))

print(board.read_alerts(), "cảnh báo mới")
```

`level` nghe thử vài giây và trả về biên độ cao nhất. Giá trị 0 nghĩa là không có tín hiệu. `board.read_alerts()` ghi cảnh báo vào `alerts.csv` của không gian làm việc.

### Bước 4. Nhận cảnh báo trực tiếp từ mic của bo

```python
import time

from rsed import board

with board.connect() as esp32:
	sounds = esp32.info()["hazards"]
	reply = esp32.live(restart=True)
	end = time.monotonic() + 20
	while time.monotonic() < end:
		reply = esp32.live(reply.window + len(reply.windows), reply.block)
		for window in reply.windows:
			if window.onset[0]:
				print([name for name, on in zip(sounds, window.fired[0]) if on])
		time.sleep(0.5)
```

Ví dụ này nghe 20 giây. Chỉ số `0` là môi trường đầu tiên trong `info["sites"]`, tức là `home`.

### Bước 5. Sao lưu và khôi phục

**Dòng cuối ghi vào bo.**

```python
from rsed import board

board.backup(progress=print)
copies = board.backups()
for copy in copies:
	print(copy.created, copy.name, copy.folder.name)
board.restore(copies[0].folder, everything=True)
```

`copies[0]` là bản sao mới nhất. `everything=True` trả lại cả vùng khởi động và cài đặt đã lưu. `board.erase()` xóa trắng bo.

Không gọi `install`, `backup`, `restore` hay `erase` bên trong khối `with board.connect()`, vì hai bên cần cùng một cổng.

## D. Build firmware bằng ESP-IDF

Dùng cách này khi bạn muốn sửa mã C. Bạn cần Python 3 và [ESP-IDF 6.1](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/get-started/index.html). Cấu hình có sẵn dành cho ESP32-S3 N16R8.

1. Từ thư mục gốc của kho mã nguồn, tạo gói dự án.

```bash
python3 rsed_c/host/package_embedded.py
```

2. Giải nén `exports/rsed-embedded-strix_4.0.zip`.
3. Mở terminal ESP-IDF trong thư mục vừa giải nén rồi build.

```bash
cd firmware
idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build
```

4. Nạp lên bo. **Lệnh này thay firmware và không tự sao lưu.** Chạy `rsed board backup` trước nếu bạn cần firmware cũ.

```bash
idf.py -p /dev/ttyACM0 flash
```

5. Chạy `rsed board info` để kiểm tra.

[README của firmware](esp32-firmware.md) mô tả các bản build khác, gồm bản đo tốc độ và cách tạo lại ảnh có sẵn trong app.

## Việc nào làm được bằng cách nào

| Việc | App | Lệnh | Python |
|---|---|---|---|
| Xem bo đang chạy gì | Tab 5, **U** | `rsed board info` | `board.info()` |
| Cài mô hình | Tab 2, **F** | `rsed board install ID` | `board.install(...)` |
| Sao lưu | Tab 5 | `rsed board backup` | `board.backup()` |
| Khôi phục | Tab 5 | `rsed board restore BACKUP` | `board.restore(...)` |
| Xóa trắng | Tab 5 | `rsed board erase` | `board.erase()` |
| Phát lại bản ghi trên bo | Tab 3, **B** | `rsed real-life board ID` | `esp32.stream(pcm)` |
| Chấm điểm thư mục trên bo | Tab 4 | `rsed benchmark run FOLDER --board` | Dùng lệnh |
| Cài đặt mic | Tab 6, **Ctrl+B** | `rsed board mic` | `esp32.apply(...)` |
| Nghe trực tiếp | Tab 6, **R** | `rsed listen --mic board` | `esp32.live(...)` |
| Đọc cảnh báo bo tự nghe | Tab 6, **Ctrl+E** | `rsed board alerts` | `board.read_alerts()` |
| Đổi mô hình sang INT8 | Tab 8, **Ctrl+K** | `rsed detectors convert ID` | `rsed.adapters.quantize.convert` |

## Khi gặp lỗi

| Bạn thấy | Cách xử lý |
|---|---|
| `No RSED reply` hoặc **Không nhận được phản hồi từ RSED** | Bo chưa có firmware của RSED. Cài mô hình. Nếu đã cài, đóng các chương trình khác đang dùng cổng |
| Không tìm thấy bo | Đổi cáp USB có truyền dữ liệu. Cắm vào cổng USB tích hợp của chip |
| Không kết nối được khi ghi | Giữ nút **BOOT** trong lúc cắm lại USB, rồi thử lại |
| Bo hiện `waiting for download` | Rút cáp rồi cắm lại mà không giữ **BOOT** |
| RSED từ chối bo | Bo không phải N16R8, hoặc flash đã mã hóa. Xem [loại bo](#kiểm-tra-loại-bo) |
| `Expected a matching ESP-IDF bootloader and application` | Bo chưa có bộ khởi động. Với N16R8, cài một mô hình có sẵn trước rồi cài mô hình INT8 |
| `No signal` khi thử mic | Kiểm tra nguồn 3V3, GND, số GPIO và kênh trái hoặc phải |
| `Use GPIO 1-18, 21, 38-42, 47 or 48` | Chân bạn chọn đã dùng cho flash, PSRAM, USB hoặc khởi động. Chọn chân khác |
| Ghi bị ngắt giữa chừng | Giữ **BOOT** khi cắm lại rồi cài lại, hoặc khôi phục bản sao |

## Phần đã thử và chưa thử

Ngày 19 tháng 12 năm 2026, các lệnh, ví dụ Python và bản build ESP-IDF trong trang này đã chạy trên một ESP32-S3 N16R8 nối với WSL 2.

- **Mic trên bo:** đầu vào I2S và PDM đã được thử bằng tín hiệu do chính chip phát ra. Chưa thử với mô-đun mic thật.
- **Chân báo động:** đã đo mức điện ở chân. Chưa nối đèn, còi hay rơ-le.
- **Các chip khác:** ảnh INT8 đã build cho từng chip. Chỉ ESP32-S3 N16R8 đã chạy thật.
- **Windows và macOS:** chưa chạy lại các lệnh trên bo cho hướng dẫn này.

RSED có lúc bỏ sót và có lúc báo nhầm. Đừng dùng RSED làm thiết bị báo cháy, báo động y tế hoặc chống trộm duy nhất.
