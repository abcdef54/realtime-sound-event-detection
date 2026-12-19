# Hướng dẫn RSED Desktop

[English](../en/desktop.md)

Nếu bạn dùng lần đầu, hãy theo [hướng dẫn test trên máy tính](test-on-computer.md) hoặc [hướng dẫn ESP32-S3](esp32-s3.md). Hai trang đó có hình cho từng bước và có cả lệnh `rsed` tương ứng. Trang này mô tả đầy đủ từng tab.

Dùng **1 → Kiểm tra** để thử ứng dụng. Dùng **2 → F7 → Cài mẫu** để tự chạy từng bước. Muốn thử bo đang có Strix 4.0, chọn **Strix 4.0** ở tab 2 rồi nhấn **S**, **B**, **D**. Chỉ cần thay firmware khi muốn chạy một mô hình khác trên bo.

## Cài từ mã nguồn

Cài Git và [uv](https://docs.astral.sh/uv/getting-started/installation/). Chạy trong terminal. Nếu đã có thư mục dự án, bỏ qua bước tải.

```sh
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
```

### Windows 10 và 11 x64

Cài MSYS2. Trong cửa sổ **MSYS2 UCRT64**, chạy `pacman -S mingw-w64-ucrt-x86_64-gcc`. Cài FFmpeg đủ `ffmpeg.exe`, `ffprobe.exe` và `ffplay.exe`, thêm thư mục chứa ba tệp vào PATH. Trong PowerShell ở thư mục dự án, chạy

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\rsed.exe tui --lang vi
```

Sau khi đổi mã nguồn, thêm `--reinstall-package rsed` vào lệnh đồng bộ. Dùng **Device Manager → Ports** để tìm cổng như `COM8`. Nếu bo đang gắn vào WSL, Windows chưa dùng được cổng đó. Chọn **Settings → Privacy & security → Microphone** để cấp quyền cho ứng dụng desktop khi cần thu.

### Linux và WSL 2

Trên Ubuntu, cài công cụ biên dịch và âm thanh bằng `sudo apt install build-essential ffmpeg`. Trong thư mục dự án, chạy

```sh
uv sync --locked --python 3.12 --extra desktop
./.venv/bin/rsed tui --lang vi
```

Dùng `ls -l /dev/serial/by-id/` để xác định thiết bị. Trên Ubuntu, nếu cổng thuộc nhóm `dialout` và bị từ chối, chạy `sudo usermod -aG dialout "$USER"` rồi đăng nhập lại. Cổng USB tích hợp thường là `/dev/ttyACM0`.

WSL đọc ổ E của Windows tại `/mnt/e`. Ổ lưu trữ và cổng nối tiếp của bo là hai thiết bị riêng. Để chuyển bo vào WSL, cài usbipd-win trên Windows, mở PowerShell rồi chạy `usbipd list`. Xác định BUSID của thiết bị `303a:1001`. Nếu chưa chia sẻ, chạy `usbipd bind --busid <BUSID>` trong PowerShell quản trị một lần. Dùng `usbipd attach --wsl --busid <BUSID>`. Khi trả bo về Windows, đóng ứng dụng rồi dùng `usbipd detach --busid <BUSID>`. Thay cả phần trong dấu ngoặc bằng giá trị thực.

### macOS

Chưa thử trực tiếp trên máy Mac. Cài Command Line Tools bằng `xcode-select --install`. Nếu đã có Homebrew, dùng `brew install uv ffmpeg`. Chạy hai lệnh của Linux trong Terminal. Dùng `ls /dev/cu.*` và chọn cổng `/dev/cu.usbmodem…` bằng **O**. Cấp quyền mic cho Terminal trong **Privacy & Security → Microphone**. Có thể cần giữ **Fn** với phím F1–F12. Nếu uv không tìm thấy bản LiteRT tương thích với kiến trúc và Python, dùng môi trường Windows hoặc Linux đã kiểm thử.

## Chạy thử trong vài phút

1. Mở **1 → Kiểm tra** hoặc nhấn **Ctrl+R**. Theo dõi tên bước, số bước trên tổng số 15 và thời gian đã chạy. Hộp tổng kết hiện khi kiểm tra xong. Dấu ✓ là đạt, ! là có sai khác, ○ là chưa xác minh và ✗ là lỗi. Đóng bằng Esc. Doctor dùng thư mục tạm riêng, không ghi lịch sử hoặc thay gói trong dự án. Doctor chỉ liệt kê đầu vào mic, kiểm tra công cụ phát và thử bo đã kết nối với firmware hiện có. Doctor không bật mic hay nạp firmware.
2. Nhấn **2**, **F7** và **Cài mẫu · FP32**. Chọn `rsed_demo_tone` bằng Enter. Gói mẫu tính độ tương đồng với âm 440 Hz theo từng cửa sổ 100 ms. Nhãn `alarm` chỉ để thử quy trình.
3. Nhấn **4**, **Ctrl+T**, chọn mô hình vừa cài, chọn **Chạy trên PC**. Bộ mẫu gồm hai tệp WAV dài một giây. Một tệp có một sự kiện và tệp còn lại có nhãn rỗng. Kết quả mong đợi của mô hình mẫu là 1/1 và F1 bằng 100%. Hai giây này không đại diện cho độ chính xác thực tế.
4. Nhấn **8**, chọn dòng FP32, nhấn Enter và chọn **Âm mẫu**. Hộp kết quả cho biết số cửa sổ và sai khác điểm lớn nhất. Bản gốc còn nguyên. Đóng hộp kết quả. Nhấn **Enter** trên dòng INT8 để sang tab 4. Chọn **Bộ mẫu**, nhấn **Enter** và xác nhận mô hình INT8. Chọn **Chạy trên PC**.
5. Nhấn **H** ở **4**, chọn một lần chạy và chọn **So sánh**. Xác định A và B, nhấn **R**. Cũng có thể mở **7**, nhấn **S** để chọn các điểm đã lưu. Muốn so sánh thiết bị, nạp bản INT8 một lần ở tab 8 theo hướng dẫn bên dưới. Ở tab 4, chạy lại cùng bộ mẫu và chọn **Chạy trên ESP32**.
6. Nhấn **1 → Đặt lại mẫu**. **Chỉ kết quả** xóa lượt đo của bộ mẫu và so sánh chỉ gồm các lượt đó trong dự án hiện tại. **Kết quả và gói mẫu** gỡ thêm hai bản do quy trình mẫu tạo, dùng chung mọi dự án. Bản ghi, nhãn cá nhân, tệp đã xuất, dữ liệu nhập và kết quả trên thư mục riêng vẫn còn. Dùng **J** ở tab 3 để gỡ các bản ghi mẫu đã thêm bằng **S**.

## Từng trang

Nhấn số để đổi trang. **F1** mở hướng dẫn của trang đang xem. **?** hoặc **Ctrl+P** tìm lệnh. **G** đổi ngôn ngữ, **L** đổi giao diện sáng tối, **Q** thoát khi không có tác vụ. Nếu cửa sổ hẹp, mở rộng terminal hoặc dùng Tab và các phím tắt.

### 1 · Trang chủ

**F10** tạo hoặc chọn dự án. Dữ liệu từng dự án gồm bản ghi, nhãn, kết quả, báo cáo và bộ nhớ đệm riêng. **F2** đổi mặc định, **F3** xem phụ thuộc và cổng, **F4** xem log tác vụ thông thường. **S** chạy mẫu kính vỡ, **Shift+S** chọn mẫu khác. **Ctrl+R** kiểm tra và **Ctrl+G** đặt lại mẫu.

### 2 · Mô hình

**F7** nhận ZIP hoặc thư mục chứa `manifest.json`. Dán đường dẫn, nhấn Enter hoặc duyệt bằng ↓, Space và Ctrl+Enter. Dùng ↑↓ xem thông tin. Enter chọn mô hình chạy. **I** xem điểm theo âm. **F5** đọc lại danh sách. **F8** gỡ gói đã cài, giữ kết quả cũ. Mô hình đã chuyển đổi chỉ có một dòng, là bản INT8. Chỉ chạy gói tin cậy. Xem [định dạng gói](detector-packages.md).

| Cột ESP32 | Cách hiểu |
|---|---|
| detect | Mô hình tích hợp cần đúng firmware, mã băm, thứ tự lớp và cấu hình. Xem tab 5. |
| FP32 | Gói TFLite có thể thử đổi ở tab 8. Phép đổi vẫn có thể thất bại. |
| INT8 | Đã qua kiểm tra định dạng. Nạp một lần ở tab 8 để chạy độc lập và thử qua USB. |
| Chưa đạt | Tab 8 nêu lý do, chẳng hạn lệnh chưa hỗ trợ, dạng tensor không khớp hoặc mô hình ONNX. |

### 3 · Bản ghi

**A** thêm tệp âm thanh, video hoặc thư mục vào dự án. Chọn thư mục sẽ gồm cả thư mục con. **/** lọc, **Z** sắp xếp. **J** đổi tên, mở thư mục hoặc gỡ. Sau xác nhận, bản ghi chuyển vào `recordings/.removed` và vẫn chiếm dung lượng. **Ctrl+U** khôi phục bản vừa gỡ. Tệp nguồn được giữ nguyên.

**R** chạy trên PC. **B** chạy PC rồi bo với bộ tích hợp phù hợp hoặc bản INT8 đã nạp. Chọn đúng dòng **Đang chạy trên ESP32** ở tab 2. **V** đổi giữa PC, ESP32 và hai bên. **D** chỉ xem khác biệt. Hai cảnh báo có thể cùng thời điểm báo nhưng kết thúc khác nhau. Cột kết quả ghi **Lệch đoạn** khi biết hai khoảng. **Space** nghe, **Enter** chọn cảnh báo, **N** xem dòng thời gian, **W** xem phổ và chỉnh nhãn trên web. Giữ terminal mở khi dùng trang web. **K** mở hoặc nhập kết quả, **X** xuất CSV, **F9** tạo báo cáo HTML. Chỉ chọn kèm âm thanh khi muốn người nhận nghe được.

### 4 · Đánh giá

Bảng **Bộ dữ liệu** luôn có **Bộ mẫu** gồm tone.wav và quiet.wav. Dùng **↑↓** rồi **Enter** hoặc **Chạy bộ đã chọn**. Ctrl+T mở thẳng bộ mẫu. Phím **E** bên dưới dành cho bản ghi và các đoạn mẫu có sẵn.

1. Nhấn **D** hoặc **Ctrl+D** và chọn thư mục. RSED quét cả thư mục con. Sau khi quét thành công, ứng dụng lưu đường dẫn trong dự án. Bạn có thể nhấn **Esc** ở bước chọn mô hình và chạy sau.
2. Chọn mô hình, kiểm tra số tệp rồi chọn **Chạy trên PC**. Muốn dùng bo, chọn **Kiểm tra ESP32** nếu chưa đọc firmware. Chọn **Chạy trên ESP32** khi firmware phù hợp.
3. Để gỡ thư mục khỏi bảng, chọn dòng rồi nhấn **Delete** hoặc **Gỡ đường dẫn** và xác nhận. Tệp gốc và lịch sử điểm vẫn còn. Dùng **D** để thêm lại.

RSED không sao chép cả thư mục vào tab **Bản ghi**. Mở ứng dụng không quét lại các thư mục đã lưu. Với USB lớn, hãy tạo thư mục nhỏ riêng và kiểm tra số tệp trước khi chạy. **Esc** dừng mà không lưu điểm dở dang. **H** mở lịch sử, chạy lại cùng thư mục hoặc so sánh. **F12** xuất điểm của dòng thư mục đang chọn. Với bản ghi, chọn thiết bị để xuất điểm mô hình đang dùng. **F11** nhập điểm tổng hợp.

Đặt `clip.json` cạnh `clip.wav` để chấm điểm. Thời gian tính bằng giây. Nhãn phải thuộc danh sách lớp của mô hình. [Trang định dạng nhãn](label-format.md) ghi mọi quy tắc.

```json
{"events": [{"hazard": "alarm", "start": 0.1, "end": 0.9}]}
```

Dùng `{"events": []}` khi đã xác minh tệp không có sự kiện. Bỏ tệp JSON nếu chưa gán nhãn. Không suy ra độ chính xác từ số cảnh báo mỗi giờ. **E** chấm bản ghi có nhãn hoặc chạy mẫu tương thích khi chưa có bản ghi. **P** đổi môi trường, **C** đổi yêu cầu khớp loại âm, **T** đổi giới hạn thời gian, **I** xem từng loại. Gói ngoài dùng giao nhau của hai khoảng cùng lớp.

### 5 · ESP32

**O** chọn cổng, **U** đọc lại tên mô hình. Nếu đang chọn khác mô hình, bấm **Chọn mô hình trên bo**. Bấm **Chi tiết** để xem thông số. Đối chiếu tên firmware, số lõi suy luận, lớp, môi trường, mã băm và RAM. Vùng tensor là dung lượng đã dùng trên dung lượng cấp phát. RAM trong và PSRAM là dung lượng trống trên tổng. Với INT8 đã nạp, **Y** chạy bản ghi đang chọn trên bo. Với bộ tích hợp, chạy **R** ở 3 trước khi nhấn **Y**. Nếu báo sai firmware, không đổi tên mô hình để bỏ qua kiểm tra. Xem [hướng dẫn Strix](esp32-firmware.md).

### 6 · Thu âm

Chọn bộ tích hợp hoặc INT8 ở tab 2. **Nghe từ** chọn mic, **F5** quét lại danh sách. Danh sách có cả [mic của ESP32](#dùng-mic-gắn-trên-esp32). **Chạy ở** chọn PC hoặc ESP32. ESP32 phải đang chạy đúng mô hình đã chọn. Nếu dùng mic máy tính, bo nhận âm thanh qua USB. Xem [mic và bo mạch được hỗ trợ](hardware.md). Nhấn **R** để bắt đầu. Khi bộ tích hợp chạy trên ESP32, PC cũng chạy song song, nên bạn có thể nhấn **V** ở tab 3 để so sánh hai kết quả. Với INT8, ứng dụng chạy lại bản thu trên thiết bị đã chọn khi lưu. Nếu ESP32 mất kết nối, PC chạy tiếp và bản ghi vẫn có kết quả PC. **Lưu** chọn phần nào được giữ trên ổ đĩa. Xem [Nghe nhiều giờ](#nghe-nhiều-giờ). Với Strix, cửa sổ đầu tiên cần hai giây âm thanh, sau đó thêm một giây cho mỗi lần cập nhật. Mic vẫn chạy khi đổi tab. **Esc** dừng và lưu. **X** ngay ở trang 6 dừng và hủy. **Báo cho tôi** (Ctrl+N) chọn loại âm thanh cần báo, môi trường dùng để báo và cách báo: tiếng báo, thông báo trên máy tính hoặc cả hai. Ứng dụng cũng hiện dòng báo ở mọi tab. Bạn có thể tắt một loại âm ngay khi đang thu. Kết quả đã lưu vẫn có đủ mọi âm thanh. Kiểm tra bản đã lưu ở 3. Nếu không thấy mic, kiểm tra quyền và đường dẫn FFmpeg.

#### Nghe nhiều giờ

1. Ở tab 6, đặt mục **Lưu** thành một trong ba lựa chọn.

| Lưu | Phần được giữ trên máy này | Khi nào dùng |
|---|---|---|
| **Toàn bộ bản thu** | Một bản ghi WAV cùng các cảnh báo. Mỗi giờ tốn khoảng 0,5 GB. | Thử trong vài phút |
| **Chỉ quanh cảnh báo** | Mỗi cảnh báo có một bản ghi, bắt đầu ít nhất 10 giây trước cảnh báo và kết thúc 5 giây sau khi hết tiếng, dài tối đa 60 giây. RSED ghi thêm log cảnh báo. | Nghe cả đêm hoặc cả ngày |
| **Không lưu âm thanh, chỉ ghi log** | Giờ, loại âm và môi trường của từng cảnh báo | Nơi không được phép ghi âm |

2. Nhấn **Ctrl+N** và tắt những âm thanh bạn đã biết trước, ví dụ tiếng chó nhà. Âm đã tắt vẫn có trong log nhưng không tạo bản ghi.
3. Nhấn **R**. Hãy tắt chế độ ngủ của máy tính. RSED không nghe được khi máy ngủ.
4. Bạn vẫn dùng được tab 1 và tab 3. Bạn có thể nghe bản ghi hoặc mở dòng thời gian trong lúc RSED đang nghe. Mic cũng nghe thấy âm thanh bạn phát.
5. Nhấn **Esc** để dừng.

**Log cảnh báo** (Ctrl+E) liệt kê mọi cảnh báo và những lúc bắt đầu nghe, dừng nghe hoặc mất mic. Nhấn **Enter** để mở bản ghi của một cảnh báo. Log là tệp `alerts.csv` trong thư mục dự án và mở được bằng Excel.

Nếu mic bị ngắt, RSED tự mở lại sau mỗi 5 giây. Nếu RSED hoặc terminal bị đóng giữa chừng, lần mở sau ứng dụng sẽ hỏi bạn có muốn lưu phần âm thanh còn trên ổ đĩa không. Hãy chờ một phút rồi mới mở lại RSED, vì tệp mới hơn có thể thuộc về một cửa sổ khác đang chạy.

#### Dùng mic gắn trên ESP32

Bo có thể nghe bằng mic I2S hoặc PDM gắn trực tiếp, có hoặc không có máy tính. Bạn cần ESP32-S3 N16R8 và một mô hình tích hợp. Hãy kiểm tra linh kiện ở [trang hỗ trợ](hardware.md#mic-gắn-trên-esp32) trước.

1. Ở tab 2, chọn một mô hình tích hợp rồi nhấn **F**. Nếu cột ESP32 ghi **F để cập nhật**, bo đang chạy firmware cũ hơn tính năng này. Nhấn **F** để cập nhật.
2. Ngắt điện rồi nối mic. Đây là các chân ứng dụng gợi ý. Bạn có thể chọn chân khác.

| Mic I2S | ESP32-S3 | Mic PDM | ESP32-S3 |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK hoặc BCLK | GPIO 4 | CLK | GPIO 42 |
| WS hoặc LRCL | GPIO 5 | DAT | GPIO 41 |
| SD hoặc DOUT | GPIO 6 | SEL, nếu có | GND |
| L/R | GND | | |

3. Cắm vào cổng USB tích hợp. Ở tab 6, đặt **Nghe từ** thành **Mic của ESP32** rồi nhấn **Ctrl+B**.
4. Chọn loại mic và nhập số GPIO. Bấm **Thử mic** rồi vỗ tay. Chỉnh độ khuếch đại đến khi tiếng vỗ tay to đạt khoảng -10 dBFS.
5. Không bắt buộc. Nhập **GPIO báo động** nếu bạn nối LED, mô-đun còi chủ động hoặc mô-đun rơ-le. Bấm **Thử báo động** để bật trong 2 giây.
6. Bấm **Lưu**. Bo giữ cài đặt này cả khi mất điện.
7. Đặt **Chạy ở** thành **ESP32** để dùng quyết định của bo, hoặc **PC** để chỉ dùng mic của bo. Nhấn **R**.

**Khi không có máy tính.** Sau bước 6, bo nghe bất cứ khi nào có điện. Bo dùng môi trường và các âm đã tắt của lần nghe gần nhất ở tab 6. Bo giữ 256 cảnh báo gần nhất cho đến khi mất điện hoặc khởi động lại. Để đọc, hãy kết nối bo mà không ngắt điện rồi bấm **Đọc từ ESP32** trong log cảnh báo (Ctrl+E). Nếu bo vẫn cắm USB trong lúc RSED đóng thì bo chưa hề mất điện.

**Bản sao lưu.** Cài đặt đã lưu nằm trong flash. Sau khi bạn đổi cài đặt, lần nhấn **F** tiếp theo sẽ hỏi sao lưu mới. Nếu bạn khôi phục bản sao cũ hơn, ứng dụng hỏi trước khi trả lại toàn bộ flash, và cài đặt cũng trở về như cũ.

| Vấn đề | Cần kiểm tra |
|---|---|
| **Không có tín hiệu** | Số GPIO, dây 3V3 và GND. Đặt **Kênh** đúng bên mà chân L/R chọn |
| **ESP32 không khởi động được mic** | Thử GPIO khác. Chân đầu tiên có thể đang được dùng trên bo của bạn |
| **Quá nhỏ** hoặc **Quá to** | Độ khuếch đại và khoảng cách tới nguồn âm |
| **Âm thanh bị mất** trong phần chi tiết ở tab 5 | Hãy báo lỗi. Các mô hình đủ nhanh để đọc hết mọi giây |

### 7 · So sánh

PC tính chênh lệch B trừ A. A và B ghi nơi chạy suy luận. Có thể so PC với PC, ESP32 với ESP32 hoặc hai thiết bị. Muốn so thiết bị, dùng cùng mô hình, phiên bản, bản ghi, nhãn và môi trường. **S** đổi nguồn khi có ít nhất hai bảng điểm. **R** so sánh. Khi thiếu dự đoán, thao tác chạy bổ sung chỉ dùng PC sau khi xác nhận. Kết quả trên bo phải có trước.

**O** xem phạm vi, lý do loại và số đo. **I** xem từng loại âm, **F** lọc, **U** duyệt, **Enter** xem chi tiết, **H** mở lịch sử, **X** xuất JSON và CSV. Điểm tổng hợp không có âm thanh. [Cách ghép và đọc kết quả](comparing-detectors.md).

**Kịp thời gian xử lý** nghĩa là bước chậm nhất đã đo không vượt khoảng giữa hai cửa sổ. Với detect, bước gồm tạo phổ, suy luận và áp quy tắc. Với INT8 qua USB, phép đo chỉ gồm suy luận trên bo. Thời gian mỗi tệp trên bo gồm truyền USB và phần xử lý phía PC. Bộ nhớ đệm có thể rút ngắn thời gian PC. Xem riêng độ chính xác, sai khác INT8 và tốc độ. Dòng PC hoặc kết quả cũ thiếu thời gian không xác nhận được khả năng chạy trên ESP32.

### 8 · Chuyển mô hình

Cài gói bằng **F7** ở tab 2. Mở tab 8, chọn dòng FP32 và nhấn Enter hoặc **Ctrl+K**. Chọn một WAV đại diện cho môi trường thực tế. Bộ hiệu chuẩn dùng tối đa 20 giây, hai triệu khung nguồn và 32 cửa sổ mỗi tệp. Phần chuyển đổi chạy bằng LiteRT trên PC. Theo dõi bước hiện tại và thời gian đã chạy. Mô hình nhỏ có thể hoàn tất cả 5 bước trong chưa đầy một giây. Ứng dụng kiểm tra đầu ra và cài gói `_int8` riêng. Gói này thay dòng FP32 ở tab 2 và tab 8. Bản FP32 gốc vẫn còn trên máy. Chọn bản này ở tab 4 để so điểm. Dòng FP32 hiện lại khi bạn đang chọn nó. **Delete** hoặc **F8** gỡ bản INT8 hoặc gỡ cả hai. Muốn chuyển lại, hãy gỡ bản INT8 trước. Đánh giá trên dữ liệu riêng với cùng ngưỡng trước khi sử dụng.

Chỉ hỗ trợ gói TFLite waveform mono NT hoặc NTC có một đầu vào và một đầu ra điểm cố định. Kiểm tra danh sách phép toán trong [embedded.py](../../src/rsed/adapters/embedded.py). Giới hạn gói mô hình đầu vào 8 MiB, đồ thị INT8 2 MiB và vùng tensor 2 MiB. Với ONNX, Python hoặc đồ thị bị chặn, xuất lại TFLite từ mã huấn luyện với phép toán phù hợp. Đổi đuôi tệp không chuyển được mô hình.

### F6 · Hàng đợi

Lọc danh sách ở 3. **P** chọn đích cho tác vụ mới, **K** thêm dòng đang chọn, **A** thêm mọi dòng hiện ra. **R** chạy, tạm dừng hoặc tiếp tục. **D** xem log. **Y** thử lại dòng lỗi, **Enter** mở kết quả. **Delete** gỡ tác vụ, **C** dọn dòng đã xong. **F6** quay lại. Chọn **PC + ESP32** để chạy cùng một bản ghi trên PC rồi trên mô hình INT8 đã nạp. Nếu một bước lỗi, mở log bằng **D**.

## Nạp mô hình để bo tự chạy

**Chỉ nạp một lần.** Khi cấp nguồn, bo tự chạy âm thanh đã lưu. Khi nhận dữ liệu từ RSED qua USB, bo dùng chính mô hình đó để xử lý, rồi tiếp tục âm thanh đã lưu. Không cần nạp thêm firmware để dùng tab 4.

Nếu tab 8 đã hiện **Đã nạp · Tùy chọn**, hãy nhấn **Enter** để sang tab 4. Với bản cũ chỉ chạy độc lập, chọn **Cập nhật ESP32**. RSED sao lưu và cập nhật phần chương trình, giữ nguyên mô hình và âm thanh.

| Mục tiêu | Thao tác |
|---|---|
| Chạy mô hình trên âm thanh lưu trong flash, không cần PC sau khi nạp | Tab 8 → **Nạp mô hình** |
| Chạy bộ dữ liệu từ PC qua USB trên mô hình INT8 tùy chỉnh | Tab 4 → **Bộ mẫu** → chọn đúng INT8 → **Chạy trên ESP32** |
| Dùng lại Strix 4.0 sau khi nạp | Tab 5 → **Bản sao và khôi phục** |

Chế độ độc lập chạy lặp lại âm mẫu hoặc một tệp âm thanh bạn chọn. Bo tự chuẩn hóa âm thanh, lượng tử hóa đầu vào, suy luận và so điểm với ngưỡng từng lớp. Phiên bản này chưa thu âm môi trường từ mic. Khi thử qua USB, PC chuẩn bị dữ liệu, kiểm tra điểm INT8 và lưu kết quả. ESP32 chạy mô hình. Muốn dùng mic máy tính, mở tab 6.

### Đổi mô hình trên ESP32

Tab 2 cho biết bo có thể làm gì với từng mô hình. Chọn một mô hình rồi nhấn **F** để đưa lên bo.

| Cột ESP32 | Ý nghĩa | Khi nhấn **F** |
|---|---|---|
| Đang chạy | Bo đang kết nối chạy đúng mô hình này. | Không ghi lại. Mô hình tùy chỉnh có thể đổi âm thanh. **F để cập nhật** nghĩa là ứng dụng có firmware mới hơn |
| Đã chạy | Đúng mô hình này đã từng chạy trên chip được ghi bên cạnh. | Cài mô hình tích hợp hoặc nạp bản INT8 |
| Bản sao | Có bản sao lưu của bo đang kết nối chứa mô hình này. | Cài firmware có sẵn trong ứng dụng. Nếu ứng dụng không có firmware cho bo này thì khôi phục bản sao mới nhất |
| INT8 | Mô hình tùy chỉnh đã sẵn sàng để nạp. | Bắt đầu các bước nạp bên dưới |
| FP32 | Mô hình tùy chỉnh cần bản INT8. | Nhắc mở tab 8 |
| Có thể cài | Bản Desktop có sẵn firmware của mô hình này cho ESP32-S3 N16R8. | Bắt đầu [cài mô hình](#cài-mô-hình-tích-hợp) |
| Chỉ PC | Chưa có firmware cho chip đang kết nối và chưa có bản sao nào của bo này chứa mô hình. | Chỉ tới [cách build bằng ESP-IDF](esp32-firmware.md#tạo-lại-bản-build-tham-chiếu) |

Trước mỗi lần ghi, ứng dụng so flash hiện tại với các bản sao trên máy. Nếu chưa có bản nào khớp, ứng dụng hỏi bạn có muốn sao lưu không. **Có, sao lưu** đọc toàn bộ flash, mất khoảng 90 giây với bo 16 MB, rồi mới ghi mô hình. **Không sao lưu** ghi ngay và bạn không khôi phục lại được firmware cũ. Mô hình đã thay đổi được tính là mô hình mới, nên dấu **Đã chạy** cũ không còn áp dụng.

### Cài mô hình tích hợp

Bản Desktop có sẵn firmware của mọi mô hình tích hợp cho **ESP32-S3 N16R8** (flash 16 MB, PSRAM octal 8 MB). Bo mới hoặc bo trống cũng dùng được. Bạn không cần ESP-IDF. Ứng dụng từ chối mọi bo khác trước khi ghi.

1. Cắm vào cổng USB tích hợp của bo. Đóng các ứng dụng khác đang giữ cổng. Nếu tab 5 không nhận được phản hồi từ RSED, hãy làm tiếp bước sau.
2. Ở tab 2, chọn một mô hình, ví dụ **strix_4.0**, rồi nhấn **F**. Bo khởi động lại. Ứng dụng kiểm tra chip, dung lượng flash và PSRAM rồi tìm bản sao của flash hiện tại.
3. Đọc kỹ phần sẽ bị thay thế. Nếu bo đã chạy được ứng dụng ESP-IDF và còn đủ chỗ, chỉ phần ứng dụng thay đổi. Nếu không, ứng dụng ghi cả bộ khởi động và bảng phân vùng, đồng thời xóa cấu hình do firmware cũ lưu.
4. Nếu ứng dụng hỏi về sao lưu, chọn **Có, sao lưu** hoặc **Không sao lưu**. Nếu không, chọn **Nạp mô hình**. Chờ hộp **Nạp mô hình lên ESP32 thành công**. Ứng dụng đọc mã băm của mô hình từ bo trước khi báo thành công.

Nếu không kết nối được, giữ nút **BOOT** khi cắm lại USB rồi thử lại. Nếu ứng dụng báo thiếu esptool, chạy lệnh hiện trên màn hình. Cấu hình `desktop` đã có sẵn esptool.

### Xóa trắng bo

Nút **Xóa trắng bo** ở tab 5 xóa toàn bộ flash, gồm cả bộ khởi động và cấu hình đã lưu. Dùng nút này khi muốn làm lại từ đầu. Xóa một bản sao lưu chỉ thay đổi máy tính.

1. Ở tab 5, chọn **Xóa trắng bo**. Ứng dụng tìm bản sao của flash hiện tại.
2. Nếu chưa có bản sao nào khớp, chọn **Có, sao lưu** hoặc **Không sao lưu**.
3. Xác nhận **Xóa trắng bo**. Ứng dụng xóa flash rồi kiểm tra mọi byte đều trống.

ESP32-S3 N16R8 trống nhận được [mô hình tích hợp](#cài-mô-hình-tích-hợp) từ tab 2. Nạp mô hình INT8 tùy chỉnh sau bước đó, vì mô hình này cần bộ khởi động. Ứng dụng không có bộ khởi động cho các bo khác. Hãy sao lưu trước khi xóa các bo đó.

### Chuẩn bị

- Dùng bản Desktop có esptool. Các ảnh ứng dụng đã đi kèm gói. Bạn không cần cài ESP-IDF để dùng các nút này.
- Đóng các ứng dụng giữ cổng. Ở tab 5, nhấn **O** để chọn đúng cổng nếu có nhiều bo hoặc dùng bộ chuyển USB sang UART. Windows thường hiển thị COM, Linux dùng /dev/ttyACM hoặc /dev/ttyUSB và macOS dùng /dev/cu. Với WSL, gắn thiết bị USB vào Linux trước.
- Chỉ dùng gói mô hình bạn tin cậy. Khi ghi flash, giữ nguồn ổn định và giữ cáp USB kết nối. Ứng dụng đang chạy sẽ bị thay thế. Mất nguồn khi ghi có thể khiến bo không khởi động được.
- **Sao lưu firmware** ở tab 5 khởi động lại bo, đọc toàn bộ flash và đối chiếu với thiết bị. Bản sao có thể chứa dữ liệu riêng tư. Giữ cả thư mục ngoài Git. Vị trí mặc định là ~/RSED/firmware-backups hoặc thư mục firmware-backups trong RSED_HOME. Dấu ~ chỉ thư mục người dùng. Nếu đã có bản sao giống hệt, RSED dùng lại bản đó và không lưu thêm 16 MB.

### Nạp và kiểm tra

1. Tại tab 2, nhấn **F7** và chọn **Cài mẫu · FP32** hoặc gói riêng. Đã có bản INT8 thì sang bước 3.
2. Tại tab 8, chọn dòng FP32 và nhấn **Enter**. Chọn **Âm mẫu** để thử. Đóng hộp kết quả.
3. Chọn dòng INT8 rồi bấm **Nạp mô hình**. Chọn **Âm mẫu** để dùng một giây âm 440 Hz và một giây yên lặng. Hoặc chọn **Chọn WAV** để lưu âm thanh riêng trên bo.
4. Kiểm tra tên mô hình và cổng. Nhấn **Esc** để dừng trước khi ghi nếu có sai khác.
5. Xác nhận **Nạp mô hình**. Nếu firmware hiện tại chưa có bản sao, chọn **Có, sao lưu** hoặc **Không sao lưu** thay cho bước này. RSED đối chiếu lại thiết bị, ghi riêng vùng ứng dụng và xác minh các sector vừa ghi. Chờ hộp **Nạp mô hình lên ESP32 thành công**. RSED tự chọn mô hình cho các tab khác.
6. Khi đã hoàn tất, bạn có thể cấp nguồn riêng cho bo. Sau mỗi lần khởi động, bo đọc lại mô hình và âm thanh từ flash. Khi cần xem kết quả, kết nối lại và bấm **U** ở tab 5.

Trong **5 → Chi tiết**, **Cửa sổ đã xử lý** hiển thị hai lần đọc trên cùng phiên kết nối. Số thứ hai phải lớn hơn số đầu. **Đạt ngưỡng** đếm cửa sổ có ít nhất một lớp đạt ngưỡng. Một sự kiện dài có thể đóng góp nhiều cửa sổ. So sánh hai số trong cùng dòng.

### Khôi phục

1. Tại tab 5, chọn **Bản sao và khôi phục**. Chọn bản sao theo tên mô hình và giờ máy tính rồi nhấn **Enter**. Bản sao của bo đang kết nối nằm đầu danh sách và có ghi **Bo này**. Nếu dùng bộ chuyển USB, hãy đối chiếu MAC. Tại đây bạn cũng có thể đổi tên, xem chi tiết hoặc xóa bản sao. Xóa bản sao không làm thay đổi ESP32. Có thể khôi phục bất kỳ bản sao nào của bo, kể cả sau khi đã nạp nhiều mô hình khác.
2. Kiểm tra cổng, tên mô hình và thời điểm rồi xác nhận. Ứng dụng kiểm tra đúng bo và dữ liệu ngoài vùng ứng dụng. Sau khi ghi, ứng dụng đối chiếu toàn bộ flash với bản sao.
3. Nếu bản cũ là RSED, nhấn **U** để kiểm tra tên và mã băm. Với firmware khác, dùng công cụ của firmware đó. Nếu bo không khởi động, vào chế độ tải theo hướng dẫn nhà sản xuất rồi thử khôi phục trên cổng đúng. Không tự xóa toàn bộ flash bằng công cụ khác.

### Phạm vi hỗ trợ

Đã thử thật trên ESP32-S3 N16R8, flash 16 MiB, PSRAM 8 MiB, USB Serial/JTAG, ứng dụng factory 15 MiB. Các ảnh cho ESP32, S2, S3 thông thường, C2, C3, C5, C6, C61, H2 và P4 đã biên dịch. Cần kiểm tra phần cứng từng bo trước khi triển khai thực tế.

RSED chọn ảnh theo chip, kiểm tra phiên bản và phân vùng. Cần bộ khởi động và ứng dụng ESP-IDF phù hợp, bảng phân vùng có mã kiểm tại 0x8000 và phân vùng factory hoặc OTA đầu tiên khi thông tin OTA còn trống. Ứng dụng từ chối phân vùng không xác định, OTA có lịch sử, Secure Boot hoặc flash mã hóa. Bo ESP32-S3 N16R8 còn trống cần [cài một mô hình tích hợp](#cài-mô-hình-tích-hợp) trước. Chức năng khôi phục chỉ ghi vùng ứng dụng. Nếu vùng khác đã đổi, ứng dụng dừng và hỏi trước khi khôi phục toàn bộ flash.

Mô hình cần vừa trong RAM và phân vùng cùng với âm thanh. Ảnh S3 octal dùng tối đa 2 MiB cho tensor. Các ảnh dùng RAM trong có thể chỉ chạy được mô hình nhỏ. Nếu không đủ RAM, bản sao vẫn còn để khôi phục. Chọn WAV ngắn, tối đa 4 triệu khung đầu vào và 2.097.152 mẫu sau đổi tần số. Hãy kiểm tra giới hạn phân vùng thực tế của bo.

## Vì sao bo Strix không nhận mô hình INT8?

Đổi sang INT8 tạo một bản sao trên PC. Firmware là chương trình đang chạy trên bo. Strix 4.0 chỉ chạy mô hình tích hợp của nó. Để thay Strix bằng mô hình tùy chỉnh, dùng **Nạp mô hình** ở tab 8. Giữ bản sao Strix để khôi phục khi cần.

- Để thử bản INT8 ngay, chọn dòng INT8 ở tab 8, nhấn **Enter** và chạy bộ mẫu trên **PC**.
- Để thử bo đang chạy Strix 4.0, ở tab 4 chọn bộ dữ liệu, chọn mô hình strix_4.0 và kiểm tra ESP32. Chọn **Chạy trên ESP32**. Dùng mẫu kính vỡ ở tab 1 để thử nhận dạng với Strix.
- Để đo mô hình tùy chỉnh, chọn đúng bản INT8 đang chạy trên bo. Sau khi đổi bo hoặc firmware, nhấn **Kiểm tra lại ESP32** ở tab 4 hoặc **U** ở tab 5. Ứng dụng không tự thay firmware.

## Phụ lục cho lập trình viên dùng Waveform v1

Bỏ qua phần này nếu bạn đã dùng **Nạp mô hình** ở tab 8. Các lệnh sau thay chương trình hiện tại bằng bản thử nghiệm chỉ chạy khi kết nối PC.

Waveform v1 chạy mô hình tùy chỉnh từ PSRAM của ESP32-S3 N16R8. PC vẫn chuẩn bị âm thanh, đối chiếu đầu ra INT8, ghép sự kiện và lưu điểm. Mỗi lần chạy, ứng dụng kiểm tra loại firmware, gửi mô hình qua USB và đối chiếu SHA-256. Firmware Strix không nhận đồ thị động. Chế độ đo qua USB không ghi flash.

**Thay ứng dụng trên bo sẽ ngắt firmware hiện tại.** Ưu tiên bo thử riêng. Chỉ dùng các bước dưới đây khi đã xác nhận bảng phân vùng factory 15 MiB tại `0x10000`, flash 16 MiB, không mã hóa và có bản sao khôi phục được. Dừng nếu khác cấu hình. Đóng ứng dụng và trình theo dõi cổng trước khi ghi. Không ngắt nguồn trong lúc ghi.

1. Mở môi trường ESP-IDF 6.1. Trên Windows dùng ESP-IDF PowerShell. Trên Linux hoặc macOS, nạp `export.sh` của bản cài. Từ thư mục dự án, biên dịch bằng

```sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D RSED_APP=waveform build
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
esptool --chip esp32s3 -p PORT write-flash 0x10000 rsed_fw.bin
```

4. Mở lại RSED, nhấn **5 → U** và kiểm tra dòng **RSED Waveform v1**. Ở **4**, chọn mô hình INT8 và **Chạy trên ESP32**. Xem thời gian, số đầu ra khác PC và vùng tensor. Thử lại trên PC với cùng bộ. Để dùng lại Strix, đóng RSED, khôi phục bản ứng dụng gốc theo hướng dẫn bên dưới.

5. Tạo tệp chỉ chứa các sector mà ảnh thử đã ghi. Lệnh Python hoạt động trong cả hai loại terminal. Tệp `original.bin` phải thuộc đúng bo và đúng lần thử. Giữ nguyên tệp `rsed_fw.bin` đã nạp.

```sh
python -c "from pathlib import Path as P; b=P('original.bin').read_bytes(); n=(P('rsed_fw.bin').stat().st_size+4095)//4096*4096; assert len(b)==16777216 and 0<n<=15728640; P('app-original.bin').open('xb').write(b[65536:65536+n])"
esptool --chip esp32s3 -p PORT write-flash 0x10000 app-original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

6. Mở **5 → U** để kiểm tra lại tên và mã băm gốc. Nếu đối chiếu thất bại, giữ bản sao và kiểm tra cổng, định danh bo, phân vùng và log trước khi thao tác tiếp.
