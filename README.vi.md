# Phát hiện sự kiện âm thanh theo thời gian thực

[English](README.md) · **Tiếng Việt**

RSED nhận diện âm thanh và ghi lại thời điểm phát hiện trên PC hoặc ESP32-S3. Hệ thống nhận biết 8 nhóm âm thanh gồm tiếng nổ (kể cả pháo hoa), kính vỡ, tiếng hét, chuông báo động, tiếng trẻ khóc, còi hú, tiếng chó sủa và tiếng người lớn khóc hoặc kêu đau.

Bộ phát hiện mặc định **Strix 4.0** dùng chung một mô hình với hai bộ ngưỡng cảnh báo. Quiet (`home`) dành cho phòng yên tĩnh. Hospital (`hospital`) dành cho không gian trong nhà đông người.

[Nghe 6 ví dụ](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu) · [Xem kết quả đánh giá](#kết-quả-của-strix-40) · [Chạy trên ESP32-S3](#esp32-s3) · [Đọc nhật ký nghiên cứu](https://abcdef54.github.io/realtime-sound-event-detection/)

Nhánh `main` có sẵn các mẫu `glass_break`, `dog_bark` và `alarm`. Danh sách bản ghi của bạn ban đầu trống. Các bản ghi và nhãn dùng trong báo cáo không đi kèm ứng dụng.

Các hướng dẫn từng bước, bằng app, bằng lệnh `rsed` và bằng Python:

1. [Test mô hình trên máy tính](docs/huong-dan-test-local.md)
2. [Cài và dùng mô hình trên ESP32-S3](docs/huong-dan-esp32-s3.md)
3. [Tạo mô hình riêng và dùng trong app, lệnh `rsed` và Python](docs/huong-dan-mo-hinh-rieng.md)
4. [Cấu trúc và các thành phần của mã nguồn](docs/cau-truc-ma-nguon.md)

Hai trang tra cứu: [định dạng nhãn và thư mục dữ liệu](docs/dinh-dang-nhan.md) và [nơi lưu kết quả](docs/noi-luu-ket-qua.md).

**[Hướng dẫn 8 tab, Doctor, bộ mẫu và ESP32](docs/desktop.vi.md)**

[Nạp mô hình INT8 để chạy độc lập và khôi phục firmware](docs/desktop.vi.md#nạp-mô-hình-để-bo-tự-chạy)

## Bắt đầu nhanh

Chọn hướng dẫn theo hệ điều hành để cài bản Desktop và chạy đoạn âm thanh mẫu dài 10 giây trên CPU. Gói cài đặt đã có sẵn mô hình.

### Windows 10 hoặc 11 (x64) · PowerShell

Lite và Desktop chạy trực tiếp trên Windows. Cài Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) và trình biên dịch C. Với [MSYS2](https://www.msys2.org/), mở **MSYS2 UCRT64** và chạy [`pacman -S mingw-w64-ucrt-x86_64-gcc`](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gcc) một lần. Sau đó mở PowerShell.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 --single-branch https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\rsed.exe --version
.\.venv\Scripts\rsed.exe detect --sample glass_break
```

Cả `home` và `hospital` đều báo một lần kính vỡ (`glass_break`) ở **giây thứ 6**.

Nếu cài MSYS2 ở nơi khác, hãy sửa đường dẫn tương ứng. Trong các lệnh tiếp theo, thay `rsed` bằng `.\.venv\Scripts\rsed.exe`. Tùy chọn `--no-editable` hỗ trợ đường dẫn có dấu tiếng Việt. Sau khi cập nhật mã nguồn, chạy lại lệnh đồng bộ với `--reinstall-package rsed`. Dùng Linux hoặc WSL 2 để huấn luyện và xuất mô hình.

### Linux và WSL 2 (x86-64)

Cài Git, trình biên dịch C (Ubuntu dùng `sudo apt install build-essential`) và [uv](https://docs.astral.sh/uv/getting-started/installation/). Chạy từ terminal mới. Lệnh dưới đây tải phiên bản mới nhất, bỏ qua lịch sử Git và tạo môi trường Python 3.12 theo `uv.lock`.

```bash
git clone --depth 1 --single-branch https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
rsed --version
rsed detect --sample glass_break
```

Cả `home` và `hospital` đều báo một lần kính vỡ (`glass_break`) ở **giây thứ 6**.

### Chọn tác vụ

| Nhu cầu | Cách thực hiện |
|---|---|
| Kiểm tra một tệp mà không lưu bản ghi | `rsed detect clip.wav` |
| Nghe trực tiếp từ mic | `rsed listen` |
| Chấm điểm một thư mục âm thanh | `rsed benchmark run am-thanh` |
| Cài mô hình lên ESP32-S3 | `rsed board install strix_4.0` |
| Duyệt bản ghi và nghe lại cảnh báo | [Giao diện terminal](#mở-giao-diện-terminal-tùy-chọn) |
| Lưu kết quả và xem trên trình duyệt | [Chạy thử trên bản ghi mẫu](#chạy-thử-trên-bản-ghi-mẫu) |
| So sánh các mô hình trên cùng một bản ghi | [Ví dụ dài hai giây](examples/detectors/README.md) |
| Xem dự đoán từ công cụ khác | [Nhập JSON và xuất CSV](docs/results.md) |
| Tích hợp mô hình | [ONNX hoặc TFLite](docs/detector-packages.md) · [Adapter Python](docs/python-adapters.md) · [SDK Python](docs/detector-api.md) |

Các hướng dẫn trong ba dòng cuối hiện có bằng tiếng Anh.

<details>
<summary>Các gói cài đặt và cách giảm dung lượng tải về</summary>

Thay `desktop` bằng một cấu hình bên dưới. Dùng `--branch <tag>` khi clone để chọn bản phát hành cụ thể. Các bản cũ có thể dùng cách cài đặt khác.

| Cấu hình | Dùng khi |
|---|---|
| `desktop` | Chạy trên CPU, giao diện terminal, mic, web và USB |
| `lite` | Phân tích bản ghi bằng dòng lệnh trên CPU |
| `research` | Huấn luyện và đánh giá trên CPU |
| `cuda` | Nghiên cứu trên Linux với GPU NVIDIA và driver tương thích |
| `export` | Xuất mô hình bằng TensorFlow trên CPU |
| `full` | Desktop, nghiên cứu, xuất mô hình và kiểm thử trên CPU |

Lite và Desktop dùng mã C để tính phổ và LiteRT để chạy mô hình. Cả hai đều không tải PyTorch, TensorFlow hay CUDA. Nếu dùng pip, chạy `python -m pip install '.[desktop]'` trong môi trường Python 3.12.

Thêm `--json` vào lệnh `rsed detect clip.wav` để xem điểm theo từng đoạn âm thanh.

#### Chỉ tải phần cần dùng trên PC

Với Lite hoặc Desktop, dùng các lệnh sau thay cho bước clone. Cả hai đều có sẵn bản ghi mẫu.

```sh
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set src/rsed rsed_c/core
```

Tiếp tục từ bước `uv sync` theo hệ điều hành. Chạy `git sparse-checkout disable` khi cần đầy đủ mã nguồn.

</details>

### Mở giao diện terminal (tùy chọn)

![Trang chủ của RSED khi mở dự án mới](docs/terminal.vi.png)

```bash
rsed tui --lang vi
```

Trong dự án trống, mở **3 · Bản ghi** để chọn một trong ba mẫu có nhãn. Nhấn **Space** để nghe thử hoặc **Enter** để chạy mẫu trên PC. Sau lần chạy đầu, hai mẫu còn lại vẫn hiện trong danh sách. Nhấn **Shift+S** để mở danh sách mẫu trong bất kỳ dự án nào.

Để thử cả ba mẫu cùng lúc, mở **4 · Đánh giá** trong dự án trống rồi nhấn **E**. Ứng dụng chạy mô hình và hiển thị Recall, Precision và F1 trên ba mẫu đó. Khi dự án đã có bản ghi, **E** chấm kết quả đã lưu. Nếu dự án chỉ có bản ghi mẫu, nhấn **Shift+E** để chạy và chấm cả bộ.

Dùng **A** để thêm tệp của bạn, **R** để chạy và **W** để xem kết quả trên web.

### Quản lý dự án

Nhấn **F10** để tạo hoặc đổi dự án. Dự án đầu tiên ở `~/RSED/Default`. Mỗi dự án có tệp `project.json` cùng bản ghi, nhãn, dự đoán, điểm, lịch sử so sánh, báo cáo và bộ nhớ đệm riêng.

```sh
rsed workspace create "Phòng thử"
rsed workspace list
rsed workspace use Default
rsed workspace current
```

Dùng tên dự án hoặc đường dẫn tuyệt đối. Đặt `RSED_HOME` để đổi thư mục chứa các dự án. Đặt `RSED_WORKSPACE` để chọn một dự án có sẵn cho phiên hiện tại.

<details>
<summary>Phím tắt, phát âm thanh và xử lý hàng loạt</summary>

Dùng `rsed tui --lang vi --store demo` để lưu riêng bản ghi thử nghiệm. Bạn có thể bấm chuột hoặc dùng phím tắt.

| Thao tác | Phím |
|---|---|
| Di chuyển giữa các mục | `Tab`, `Shift+Tab` |
| Tìm lệnh hoặc xem trợ giúp theo tab | `?` hoặc `Ctrl+P` để tìm lệnh, `F1` để xem trợ giúp |
| Đổi ngôn ngữ hoặc giao diện sáng tối | `G` đổi ngôn ngữ, `L` đổi giao diện |
| Mở cài đặt hoặc kiểm tra công cụ và cổng kết nối | `F2` mở cài đặt, `F3` kiểm tra |
| Xem hoặc xóa 50 thông báo tác vụ gần nhất | `F4` |
| Sao chép dòng đang chọn hoặc trạng thái nếu terminal hỗ trợ | `Ctrl+Y` |
| Sắp xếp bảng đánh giá | Bấm tiêu đề cột hoặc nhấn `Z` để chuyển giữa Recall, Precision và F1 |
| Dừng tác vụ hoặc thoát | `Esc` để dừng, `Q` để thoát |

Máy lưu cài đặt tại `%APPDATA%\rsed` trên Windows hoặc `$XDG_CONFIG_HOME/rsed` (thường là `~/.config/rsed`) trên Linux. Mỗi dự án lưu lịch sử tác vụ riêng. Lịch sử có thể chứa tên tệp và chi tiết lỗi. Tham số khi khởi chạy được ưu tiên trong phiên đó. Để đặt lại cài đặt, chọn **Về mặc định** rồi **Lưu**.

| Phím | Màn hình | Thao tác |
|---|---|---|
| 1 | Trang chủ | Xem tỷ lệ phát hiện sau khi chấm các bản ghi đã gán nhãn |
| 2 | Mô hình | Dùng ↑↓ và Enter để chọn bộ phát hiện, nhấn `I` để xem điểm từng loại âm thanh |
| 3 | Bản ghi | `Space` nghe, `/` tìm, `J` quản lý, `R` chạy trên PC, `B` chạy trên cả hai thiết bị, `W` mở giao diện web, **F9** xuất báo cáo HTML |
| 4 | Đánh giá | [**D** để chạy một bộ dữ liệu, **H** xem lịch sử](docs/comparing-detectors.vi.md#đánh-giá-trên-một-thư-mục-âm-thanh), `P` đổi môi trường, `C` đổi cách đối chiếu loại âm thanh, `T` đổi giới hạn thời gian, Enter xem điểm từng loại, `E` chấm kết quả đã lưu theo nhãn của bạn |
| 5 | ESP32-S3 | `O` đổi cổng kết nối, `U` kiểm tra firmware và bộ nhớ, `Y` chạy lại trên bo mạch bản ghi đã xử lý trên PC |
| 6 | Thu âm | `F5` tìm lại mic, `R` bắt đầu thu, `Ctrl+N` chọn cách báo, `Ctrl+E` log cảnh báo, `Ctrl+B` mic của ESP32, `Esc` dừng và lưu, `X` hủy bản thu |
| 7 | [So sánh](docs/comparing-detectors.vi.md) | `A` chọn mốc, `B` chọn ứng viên, `R` so sánh, `F` lọc thay đổi, `U` duyệt, `H` lịch sử, `X` xuất tệp |
| 8 | INT8 | F7 ở tab 2 cài mẫu. Đổi sang INT8 và [nạp một lần để chạy độc lập và dùng qua USB](docs/desktop.vi.md#nạp-mô-hình-để-bo-tự-chạy) |

#### Kết nối bo mạch

**Tự động kết nối ESP32** qua cổng USB Serial/JTAG tích hợp trên bo mạch, hỗ trợ Windows, Linux và WSL 2. Mở tab 5 để ứng dụng tìm bo mạch và tự kết nối lại khi cắm lại USB. Khi chạy trên ESP32 hoặc chạy hàng loạt, ứng dụng cũng tự tìm cổng. Nếu dùng bộ chuyển đổi USB hoặc có nhiều bo mạch, nhấn `O` để chọn cổng cố định. Chọn **Kết nối tự động** để chuyển lại hoặc chạy `rsed tui --port auto`.

**WSL 2** cần usbipd-win trên Windows. Chạy `usbipd list` trong PowerShell. Nếu ESP32 chưa được chia sẻ, mở PowerShell với quyền quản trị và chạy `usbipd bind --busid <BUSID>` một lần với BUSID hiện tại của bo mạch. RSED tự kết nối khi chỉ có một ESP32 đã chia sẻ. Windows không dùng được cổng COM đó trong lúc WSL giữ kết nối.

#### Nhập bản ghi và quản lý hàng đợi

**Thêm bản ghi** bằng phím `A`. Dán đường dẫn, kéo tệp vào ô đường dẫn nếu terminal hỗ trợ, hoặc nhấn ↓ để duyệt. Dùng Space để đánh dấu từng tệp, Backspace để lên thư mục cha rồi chọn **Thêm** hoặc nhấn `Ctrl+Enter`. **Thêm thư mục** bao gồm cả thư mục con. Tệp trùng tên được thêm hậu tố. Lựa chọn giữ video áp dụng cho cả lần thêm.

**Chạy hàng loạt** với `F6`. Nếu cần, dùng `/` ở tab 3 để lọc bản ghi trước. Trong hàng đợi, `P` chọn PC hoặc PC + ESP32 cho tác vụ mới. Nhấn `K` để thêm bản ghi đã chọn hoặc `A` để thêm tất cả bản ghi đang hiển thị. `R` chạy, tạm dừng hoặc tiếp tục. Nhấn Enter để xem kết quả trong khi máy xử lý các bản ghi khác, `D` để xem log và `Y` để thử lại dòng bị lỗi.

Mỗi dự án lưu hàng đợi tại `recordings/.queue.json`. Nếu bị gián đoạn, mở lại dự án, nhấn `F6` rồi `R`. Ứng dụng chạy lại từ đầu bước bị gián đoạn. Khi thử lại qua USB, ứng dụng dùng lại kết quả và đặc trưng đã lưu trên PC nếu còn đủ hai tệp. Bỏ các dòng đã xong vẫn giữ bản ghi và kết quả.

#### Nghe và xem chi tiết

**Nghe** bằng phím `Space` ngay cả khi chưa chạy mô hình. Nhấn Enter để xem danh sách cảnh báo, Esc để quay lại đúng bản ghi đã chọn. Chọn một cảnh báo rồi nhấn Space để nghe ba giây trước và sau cảnh báo. Khi đang nghe, dùng Space để tạm dừng hoặc phát tiếp, ←/→ để tua, `[` và `]` để chuyển cảnh báo, `L` để lặp, `S` để đổi tốc độ, `+`/`-` để chỉnh âm lượng, `F` để phát cả bản ghi và Esc để đóng. Thêm `ffplay` của FFmpeg vào PATH hoặc đặt biến `RSED_FFPLAY`. Nhấn `F3` để kiểm tra.

**Xem chi tiết cảnh báo** bằng `N` hoặc nhấn Enter trên một sự kiện. Bấm vào dấu trên biểu đồ hoặc dùng ←/→, phóng to và thu nhỏ bằng `+`/`-`. Nhấn `P` để chuyển kết quả giữa thiết bị và môi trường, `W` để xem trên web. Space phát hoặc tạm dừng ngay trên dòng thời gian. Dùng Shift+←/→ để tua hai giây, `,`/`.` để chỉnh âm lượng và `F` để chuyển giữa đoạn trích và cả bản ghi. Esc dừng phát và đóng dòng thời gian. Khi xem riêng một thiết bị, các cảnh báo trùng thời điểm và cùng nhóm âm thanh được gộp thành một sự kiện. Bảng so sánh và CSV vẫn tách riêng từng môi trường.

Phần chi tiết hiển thị cửa sổ đầu tiên phát hiện từng âm thanh, các điểm gần nhất và quy tắc đã kích hoạt cảnh báo. Điểm mô hình chưa được hiệu chuẩn thành mức độ tin cậy. Kết quả cũ hoặc từ bo mạch có thể thiếu chi tiết quy tắc. Chạy lại trên PC để lưu đầy đủ.

**Quản lý** bằng phím `J` để đổi tên, mở thư mục hoặc gỡ bản ghi. Tệp gốc và nhãn được giữ nguyên. Dữ liệu đã gỡ vẫn chiếm dung lượng tại `recordings/.removed`. Nhấn `Ctrl+U` để khôi phục bản ghi vừa gỡ. Bấm tiêu đề cột hoặc nhấn `Z` để sắp xếp.

#### Micrô và video

**Thu âm trực tiếp** cần có FFmpeg trong `PATH`. Nhấn `6` hoặc `M`, chọn mic rồi nhấn `R` để bắt đầu. Strix 4.0 hiển thị kết quả Yên tĩnh và Bệnh viện khi thu đủ 2 giây, sau đó cập nhật mỗi giây. Mic vẫn thu khi bạn chuyển tab. Sau khi lưu, nhấn `3` để xem bản ghi và cảnh báo hoặc `W` để xem phổ âm thanh. Nếu dùng WSL, thêm `ffmpeg.exe` vào `PATH` để chọn mic của Windows. Để nghe qua đêm, hãy [chỉ lưu âm thanh quanh cảnh báo](docs/desktop.vi.md#nghe-nhiều-giờ). ESP32 cũng nghe được bằng [mic gắn trên bo](docs/desktop.vi.md#dùng-mic-gắn-trên-esp32), có hoặc không có máy tính. Xem [mic và bo mạch được hỗ trợ](docs/hardware.vi.md).

**Thêm tệp video** cần FFmpeg và FFprobe. Trên Ubuntu, chạy `sudo apt install ffmpeg`. Nếu dùng bản Windows, hãy thêm thư mục chứa hai chương trình vào `PATH` của WSL. Nhấn `A` rồi dán đường dẫn đến tệp MP4, MOV, MKV hoặc WebM. Chọn `Y` để giữ video phát đồng bộ hoặc `N` để chỉ lấy âm thanh. Cả hai lựa chọn đều dùng đường âm thanh đầu tiên để chạy mô hình và giữ nguyên tệp gốc.

#### Xem và so sánh cảnh báo

Với mô hình tùy chỉnh, chọn **Xem mọi mô hình** để đổi kết quả và cấu hình, xem điểm theo cửa sổ nếu có và sửa nhãn sự kiện.

**Xem trên web** bằng cách nhấn `W`. Trình duyệt mở đúng thời điểm và môi trường của cảnh báo đang chọn. Dùng `V` trước khi nhấn `W` để chọn kết quả PC hoặc ESP32. Khi xem song song, trang web mở kết quả PC, trừ khi chỉ ESP32 phát cảnh báo. Nếu chưa có kết quả, RSED sẽ chạy mô hình trên PC. Giữ giao diện terminal mở và dùng `[` hoặc `]` trong trình duyệt để duyệt từng cửa sổ âm thanh, xem điểm và theo dõi phổ âm.

Với bản ghi ngắn hơn 2 giây, RSED thêm khoảng lặng vào cuối để đủ một cửa sổ khi chạy trên PC và ESP32-S3. Tab Bản ghi hiển thị thời lượng thêm vào. Tệp gốc và âm thanh phát lại vẫn giữ nguyên.

**Chạy PC + ESP32** (`B`) phân tích bản ghi trên PC trước, sau đó gửi cùng bản ghi đến bo mạch có [firmware tương ứng](#esp32-s3). Hai cảnh báo khớp khi có cùng thời điểm báo, khoảng âm thanh nếu có, cấu hình môi trường và các loại âm thanh. Nhấn `V` để lần lượt xem kết quả trên PC, ESP32 và cả hai thiết bị cạnh nhau. Nhấn `D` để chỉ xem cảnh báo không khớp. Nhấn lại để xem tất cả. Phím `X` xuất toàn bộ cảnh báo ra tệp CSV mới trong thư mục bản ghi. Nếu kết nối USB gặp lỗi, bạn vẫn có thể xem kết quả PC.

**Benchmark** mặc định dùng **Class-aware @any**. Class-aware yêu cầu nhận diện đúng loại âm thanh. Class-agnostic chấp nhận bất kỳ loại âm thanh nào được phát hiện. @5s giới hạn thời gian phát hiện trong 5 giây kể từ khi sự kiện bắt đầu. @any bỏ giới hạn này.

- **Recall** là tỷ lệ sự kiện đã gắn nhãn mà mô hình phát hiện được.
- **Precision** là tỷ lệ cảnh báo đúng trong số cảnh báo được đánh giá. Khi có đủ dữ liệu, hệ thống dùng nhãn sự kiện để suy ra kết quả cho các cảnh báo chưa được người nghe đánh giá.
- **F1** là trung bình điều hòa của precision và recall theo chế độ đang chọn.

Nhấn `I` để xem ba chỉ số theo từng loại âm thanh. Nếu một cảnh báo có nhiều loại, mỗi loại được tính một lần và đối chiếu riêng với nhãn sự kiện. Dấu gạch ngang cho biết chưa đủ dữ liệu để tính chỉ số.

Trong tab **Đánh giá**, nhấn **F12** để xuất điểm tổng hợp hoặc **F11** để mở tệp điểm. [Cách so sánh kết quả và đọc số đo hiệu năng](docs/comparing-detectors.vi.md).

#### Chia sẻ báo cáo ngoại tuyến

Trong **Bản ghi**, chọn bản ghi đã có kết quả. Nhấn **F9** để xuất các kết quả hiện có trên PC và ESP32 của mô hình đã chọn. Để xuất riêng một kết quả đã lưu hoặc nhập từ tệp, nhấn **K**, chọn kết quả rồi nhấn **F9**.

Chọn **Không kèm âm thanh** để chia sẻ tên bản ghi, phổ âm và kết quả phát hiện. Chỉ chọn **Kèm cả bản ghi** nếu mọi người nhận tệp đều được phép nghe toàn bộ bản ghi. Chọn **Mở báo cáo** để kiểm tra trước khi chia sẻ.

Nếu dùng dòng lệnh, chạy `rsed real-life report clip --lang vi --out clip.html`. Thay `clip` bằng mã bản ghi. Thêm `--include-audio` nếu muốn kèm âm thanh. Người nhận có thể mở tệp HTML bằng trình duyệt mà không cần cài RSED hoặc kết nối mạng.

</details>

### Chạy thử trên bản ghi mẫu

Lệnh `prepare` tạo bản ghi trên máy, `run` lưu dự đoán và `review` khởi động giao diện web.

```sh
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break
rsed review real-life
```

Mở [giao diện web trên máy của bạn](http://127.0.0.1:8765), chọn bản ghi và nhấn phát. Với mỗi cấu hình, bạn sẽ thấy một cảnh báo kính vỡ ở **giây thứ 6**. Nhấn `Ctrl+C` trong terminal để dừng máy chủ.

**Trên Linux hoặc WSL**, hãy kích hoạt lại môi trường ảo khi mở terminal mới. Điều chỉnh đường dẫn nếu bạn đã tải mã nguồn vào thư mục khác.

```bash
cd ~/realtime-sound-event-detection
source .venv/bin/activate
rsed review real-life
```

### Dùng tệp âm thanh của bạn

Dừng máy chủ web bằng `Ctrl+C` trước. Trong WSL, tệp Windows `C:\Audio\clip.wav` có đường dẫn `/mnt/c/Audio/clip.wav`.

```bash
rsed real-life prepare "/path/to/clip.wav"
rsed real-life run clip --model strix_4.0
rsed review real-life
```

Dùng tên thư mục cuối cùng trong đường dẫn mà lệnh `prepare` in ra làm mã bản ghi (trong ví dụ này là `clip`). Để xử lý tất cả bản ghi đã chuẩn bị, chạy `rsed real-life run all`.

| Dữ liệu | Vị trí |
|---|---|
| Thời điểm cảnh báo và loại âm thanh | `predictions/clip/model_strix_4.0.json` |
| Đặc trưng mô hình đã lưu để dùng lại | `cache/clip/features_c_strix_4.0.npz` |
| Nhãn sự kiện và đánh giá cảnh báo của bạn | `annotations/clip.json` |
| Kết quả chấm mặc định | `benchmarks/strix_4.0/results.json` |

Các đường dẫn trên tính từ thư mục mà `rsed workspace current` hiển thị. Để sao chép dự án cũ, chạy `rsed workspace import OLD_RECORDINGS --labels OLD_LABELS`. Thay hai tên thư mục bằng đường dẫn thực tế. Lệnh giữ nguyên dữ liệu gốc và bỏ qua mã bản ghi đã có trong dự án.

Sau khi gắn nhãn sự kiện và đánh giá cảnh báo trên web, chạy `rsed real-life eval` để tính recall của sự kiện và precision của cảnh báo.

## Kết quả của Strix 4.0

Khi phát hành Strix 4.0, nhóm thử nghiệm dùng cùng 98 bản ghi từ YouTube, phim và chương trình truyền hình trên PC và ESP32-S3. Mỗi kết quả cho biết mô hình phát hiện được bao nhiêu trong số 355 sự kiện đã gắn nhãn và tỷ lệ tương ứng (recall).

**Class-aware** kiểm tra loại âm thanh, với [một số ngoại lệ cho các âm thanh tương tự nhau](src/rsed/reallife/evaluate.py). **@5s** tính các lần phát hiện trong 5 giây đầu kể từ khi sự kiện bắt đầu. **@any** bỏ giới hạn 5 giây nhưng vẫn yêu cầu thời điểm phát hiện khớp với sự kiện.

| Cấu hình | Thiết bị | Class-aware @5s | Class-aware @any |
|---|---|---:|---:|
| Quiet (`home`) | PC | 287/355 (80,85%) | 305/355 (85,92%) |
| Quiet | ESP32-S3 | 284/355 (80,00%) | 303/355 (85,35%) |
| Hospital (`hospital`) | PC | 251/355 (70,70%) | 272/355 (76,62%) |
| Hospital | ESP32-S3 | 244/355 (68,73%) | 270/355 (76,06%) |

Khi chạy lại trên Linux với mã C tính phổ từ RSED 0.5.0, Quiet phát hiện 289 sự kiện trong 5 giây đầu và 306 sự kiện khi bỏ giới hạn này. Kết quả Hospital giữ nguyên. Khi kiểm thử hồi quy, hãy [kiểm tra bộ nhãn và môi trường chạy](docs/detector-testing.md#reproduce-the-reference-results) trước khi so sánh.

Trên PC với cấu hình `hospital`, Strix 4.0 phát hiện thêm 2 trường hợp tiếng hét và 2 trường hợp trẻ khóc trong vòng 5 giây so với Strix 3.8. Kết quả ở Quiet giữ nguyên. Nhóm đã dùng các bản ghi này để tinh chỉnh bộ phát hiện. Hiệu quả tại một bệnh viện mới vẫn chưa được kiểm chứng.

[Ghi chú phát hành](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [Kết quả PC](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [Kết quả ESP32-S3](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [So sánh 16 phiên bản mô hình](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Các gói mô hình phát hiện

Trong tab **Mô hình**, nhấn **F7** để [cài gói mô hình từ ngoài](docs/detector-packages.md) và **F8** để gỡ. Bạn có thể [chạy mô hình ONNX hoặc TFLite tương thích](docs/detector-packages.md#run-a-waveform-detector) trên CPU. Nhấn **Enter** để chọn mô hình, sau đó nhấn **3** và **R** để chạy trên bản ghi.

Chạy `rsed detectors` để tìm mã mô hình có sẵn dùng với `rsed real-life run --model`. Mỗi [gói](src/rsed/resources/detectors) gồm mô hình trích xuất đặc trưng, cấu hình, các bộ phân loại đã huấn luyện và quy tắc cảnh báo.

```bash
rsed detectors                   # Liệt kê bộ phát hiện và cấu hình đã cài
rsed detectors strix_4.0         # Xem các loại âm thanh, đặc trưng và độ dài cửa sổ và bước trượt
rsed models                      # Liệt kê các mạng EfficientAT dùng cho rsed infer
rsed real-life run --help        # Xem các tùy chọn và ví dụ của lệnh
```

Khi viết tập lệnh, thêm `--json` vào `rsed detectors` hoặc `rsed models` để nhận kết quả dạng JSON. Dùng `rsed --help` để xem tất cả các lệnh.

| Mã gói | Backbone | Cấu hình | Khi nào nên dùng |
|---|---|---|---|
| [`strix_4.0`](src/rsed/resources/detectors/strix_4.0) | MN04 | Cả hai | Bắt đầu với bản ghi mới |
| [`tyto_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/tyto_3.6/README.md) | MN02 | Cả hai | Thử mô hình nhỏ hơn với 54 đặc trưng mỗi cửa sổ |
| [`strix_3.8`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/README.md) | MN04 | Cả hai | So sánh với ngưỡng cảnh báo của phiên bản trước |
| [`strix_3.7_quiet`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) | MN04 | Quiet | So sánh khả năng phát hiện tiếng người lớn khóc trong phòng yên tĩnh |
| [`strix_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.6/README.md) | MN04 | Cả hai | Tái lập thí nghiệm phát hiện tiếng kính vỡ |

### Nguyên lý hoạt động

RSED chuyển âm thanh về một kênh (mono) ở 32 kHz. Mỗi giây, hệ thống phân tích một cửa sổ âm thanh dài 2 giây. Mạng nền (backbone) [EfficientAT](https://github.com/fschmid56/EfficientAT) 8 bit trích xuất đặc trưng. [Bộ phát hiện](src/rsed/detector) tính điểm cho từng loại âm thanh, kiểm tra các cửa sổ gần nhất rồi gộp những lần phát hiện liên tiếp thành một cảnh báo.

<details>
<summary>Chạy quy tắc ra quyết định bằng Python với đặc trưng đã lưu</summary>

Sau khi xử lý `clip.wav` ở trên, bạn có thể đổi cấu hình môi trường mà không cần xử lý lại âm thanh.

```python
import numpy as np
from rsed.detector import Detector, bundle_path

detector = Detector.load(bundle_path("strix_4.0"))
from rsed.recordings import RecordingStore

with np.load(RecordingStore.named().features_file("clip", "strix_4.0")) as cache:
    features = detector.features(cache["main"], cache["extra"])

for profile in ("home", "hospital"):
    decisions = detector.run(features, profile)
    print(profile, decisions.onset.sum(), "alerts")
```

</details>

## ESP32-S3

Bo mạch nhận âm thanh từ PC qua USB hoặc từ [mic I2S hay PDM gắn trên bo](docs/desktop.vi.md#dùng-mic-gắn-trên-esp32). Nếu đã nạp Strix 4.0, chuyển đến [bước phát lại](rsed_c/README.md#replay-a-recording). Với ESP32-S3 N16R8, bản Desktop [cài Strix 4.0 hoặc mô hình tích hợp khác ngay ở tab 2](docs/desktop.vi.md#cài-mô-hình-tích-hợp), hoặc bằng lệnh `rsed board install strix_4.0`, mà không cần ESP-IDF. Để tự tạo gói firmware độc lập, dùng Git và Python 3. Nếu đã tải đầy đủ mã nguồn, chỉ chạy lệnh cuối.

```bash
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set rsed_c/core rsed_c/firmware rsed_c/host src/rsed/resources/detectors/strix_4.0
python3 rsed_c/host/package_embedded.py
```

Trong PowerShell, thay `python3` bằng `py -3`. Giải nén `exports/rsed-embedded-strix_4.0.zip` rồi xem hướng dẫn biên dịch bằng ESP-IDF 6.1 trong ZIP.

**ESP32-S3 N16R8** chạy Strix 4.0 theo thời gian thực ở 240 MHz. Firmware `detect` nhận âm thanh qua USB và đánh giá cả hai cấu hình ngay trên bo mạch. Các số đo dưới đây dựa trên 247 cửa sổ từ 31 đoạn âm thanh truyền liên tục, không tính thời gian truyền qua USB.

| Số lõi chạy mô hình | Thời gian trung vị cho 1 giây âm thanh | Phân vị thứ 95 | Bộ nhớ heap nội còn trống sau khi chạy |
|---|---:|---:|---:|
| 1 (mặc định) | 344,4 ms | 344,5 ms | 104,9 KiB |
| 2 | 319,2 ms | 319,8 ms | 75,3 KiB |

Ứng dụng chiếm **1,35 MiB** trong tổng số 16 MiB flash. Bộ nhớ PSRAM còn trống **6,87 MiB** trên tổng số 8 MiB. Với cấu hình mặc định, lõi thứ hai có thể đảm nhiệm các tác vụ khác.

Xem [hướng dẫn nạp firmware và chọn cổng](rsed_c/README.md#detector-on-the-board) cho Windows, Linux hoặc WSL 2. Gói độc lập đã có Strix 4.0. Chỉ bản dựng phục vụ nghiên cứu mới cần tệp kiểm thử ESC-50.

Để tự động kết nối, mở tab 5 trong TUI. Nếu dùng dòng lệnh, hãy [chạy bản ghi mẫu trên PC](#chạy-thử-trên-bản-ghi-mẫu) trước, sau đó chọn lệnh theo hệ điều hành. Thêm `--port` khi máy có nhiều bo.

```powershell
.\.venv\Scripts\rsed.exe real-life board glass_break
```

```bash
.venv/bin/rsed real-life board glass_break
```

[Số đo và dữ liệu gốc của Strix 4.0 trên bo mạch](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Các thử nghiệm trước trên bo mạch](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md)

## Phát triển

Nếu bạn tự xây dựng mô hình, hãy thử [SDK Python](docs/detector-api.md) với ví dụ âm thanh 16 kHz. Để chạy trên CLI hoặc TUI, hãy [đóng gói mô hình tương thích](docs/detector-packages.md) hoặc [viết và kiểm thử adapter Python](docs/python-adapters.md).

Dùng cấu hình Full để tạo lại mô hình và chạy kiểm thử trên Linux. Nếu chỉ cần kiểm tra bộ phát hiện, xem [các bài kiểm thử liên quan](docs/detector-testing.md).

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

### Tạo lại bộ phát hiện

Chạy `rsed build recipes` để xem những mô hình có thể huấn luyện và hiệu chuẩn bằng dòng lệnh. Ví dụ dưới đây tạo lại Strix 3.5. Strix 4.0 có [các tập lệnh phát hành và kiểm chứng riêng](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results/labelled_hazards/strix_4.0).

<details>
<summary>Chuẩn bị dữ liệu và chạy quy trình tạo Strix 3.5</summary>

Quy trình huấn luyện cần ba tệp đánh giá trong `results/reviews/` gồm `background_review.csv`, `fsd50k_alarm_review.csv` và `fsd50k_crying_review.csv`. Dùng nhãn của bạn hoặc tải [các tệp dùng cho thí nghiệm gốc](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/src/rsed/metadata). Các mô hình có sẵn chạy độc lập với những tệp này.

Các tệp trọng số được tải vào `checkpoints/`, trừ khi bạn đặt biến môi trường `RSED_CHECKPOINT_DIR`.

- Đặt các phần của [CochlScene](https://zenodo.org/records/7080122) từ `CochlScene.z01` đến `.z05` cùng với `CochlScene.zip` trong một thư mục.
- Lưu siêu dữ liệu của [Dataset-AOB](https://zenodo.org/records/4319802) tại `data/aob/downloads/metadata_DatasetEVAL-AOB.csv` và giải nén âm thanh đánh giá vào `data/aob/extracted/EVALUATION_dataset_AOB/`.
- Lệnh tải dữ liệu sẽ tải [SINS Node 1](https://zenodo.org/records/2546677), [FSD50K](https://zenodo.org/records/4060432) và [ESC-50](https://github.com/karolpiczak/ESC-50).

```bash
export RSED_COCHLSCENE=/path/to/cochlscene
.venv/bin/rsed data download all
.venv/bin/rsed hazards select

render_windows() {
  .venv/bin/rsed hazards extract --taggers mn04 --cache-dir cache/v6 \
    --window-seconds 2 --hop-seconds 1 "$@"
}

render_windows --conditions sins_8k --splits tune --kinds stream \
  --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
render_windows --conditions sins_8k --splits test --kinds mix stream
render_windows --conditions cochl_full --splits tune --kinds mix \
  --repeats-tune 3 --cache-suffix _r3
render_windows --conditions cochl_full --splits tune val --kinds stream

.venv/bin/rsed build mixtures
.venv/bin/rsed build export --recipe strix_3.5
.venv/bin/rsed build features --recipe strix_3.5
.venv/bin/rsed build freeze --recipe strix_3.5
```

[Quy trình đánh giá theo môi trường](src/rsed/build/sites.py) dùng SINS cho phòng yên tĩnh và CochlScene cho không gian đông người. Hệ thống đo recall trên các đoạn âm thanh đã phối trộn và đo số cảnh báo sai trên các bản ghi âm nền.

</details>

### Nhật ký nghiên cứu

[Xem dòng thời gian và các kết quả đánh giá bằng tiếng Việt](https://abcdef54.github.io/realtime-sound-event-detection/).

[Mã nguồn Python](src/rsed) · [Quy trình tạo mô hình](src/rsed/build/recipe.py) · [Mã C chạy trên thiết bị](rsed_c) · [Kiểm thử](tests) · [Báo cáo đánh giá](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results)
