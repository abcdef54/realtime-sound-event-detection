# Cài đặt RSED

[Tài liệu](../README.md) › Phần 1. Bắt đầu › Trang 2 trên 3 · [English](../../en/1-get-started/2-installation.md)

Chọn phần dành cho hệ điều hành của bạn. Ở bước cuối, bạn chạy một mẫu có sẵn để kiểm tra.

Mô hình đã nằm sẵn trong kho mã nguồn. Bạn không cần GPU.

## Windows 10 và 11

1. Cài [Git](https://git-scm.com/downloads) và [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Cài [MSYS2](https://www.msys2.org/). Mở cửa sổ **MSYS2 UCRT64** và chạy `pacman -S mingw-w64-ucrt-x86_64-gcc`.
3. Mở PowerShell và chạy các lệnh sau.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\Activate.ps1
```

Tùy chọn `--no-editable` cho phép đường dẫn thư mục có dấu tiếng Việt. Nếu PowerShell chặn `Activate.ps1`, bỏ qua dòng đó và gõ `.\.venv\Scripts\rsed.exe` thay cho `rsed` trong mọi lệnh bên dưới.

## Linux và WSL 2

1. Cài [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Trên Ubuntu, chạy `sudo apt install git build-essential`.
3. Chạy các lệnh sau.

```bash
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
```

## macOS

RSED chưa được thử trên máy Mac. App cần gói LiteRT cho bộ xử lý của bạn. Nếu `uv` không tìm thấy gói này, hãy dùng Windows hoặc Linux.

1. Chạy `xcode-select --install` để cài trình biên dịch C.
2. Nếu đã có Homebrew, chạy `brew install uv`.
3. Chạy các lệnh trong phần [Linux và WSL 2](#linux-và-wsl-2).
4. Mở **Privacy & Security → Microphone** và cho phép terminal dùng mic.

Giữ phím **Fn** nếu các phím từ **F1** đến **F12** không đến được app.

## Kiểm tra bản cài

Chạy mô hình trên mẫu kính vỡ dài 10 giây có sẵn.

```text
rsed detect --sample glass_break
```

Bạn sẽ thấy một cảnh báo kính vỡ ở giây thứ 6 cho mỗi môi trường. Thời gian chạy và bộ nhớ ở dòng đầu khác nhau trên từng máy.

```text
181.6 ms  ·  RTF 0.018  ·  RSS 50.7 MiB
Strix 4.0 (int8)  10.00 s
home  1 alert(s)
  6.00 s  glass_break
hospital  1 alert(s)
  6.00 s  glass_break
```

`home` là môi trường yên tĩnh. `hospital` là nơi đông người. Hai môi trường dùng chung mô hình và khác nhau ở ngưỡng cảnh báo. RTF là thời gian xử lý chia cho độ dài âm thanh. RTF dưới 1 nghĩa là máy xử lý nhanh hơn thời gian thực.

## Thêm FFmpeg để dùng mic và nghe âm thanh

FFmpeg là phần không bắt buộc. RSED vẫn chạy khi không có FFmpeg, trừ các tính năng ở cột thứ hai.

| Không cần FFmpeg | Chỉ có khi cài FFmpeg |
|---|---|
| Phát hiện âm thanh trong tệp WAV, FLAC, MP3 và OGG | Nghe bằng mic của máy tính |
| Chấm điểm thư mục và so sánh mô hình | Nghe âm thanh trong app và nghe tiếng báo |
| Duyệt và gán nhãn trên trang web, có âm thanh | Thêm tệp video, M4A và AAC |
| Đưa mô hình lên ESP32 và dùng mic của bo | Hiện video cạnh bản ghi trên trang web |

Trên Windows và Linux, app cài giúp bạn.

1. Mở app bằng `rsed tui` và nhấn **F2**.
2. Xuống phần **Tính năng thêm** ở cuối danh sách.
3. Bấm **Cài FFmpeg**, rồi bấm **Cài đặt**.

![Hộp Cài đặt với nút Cài FFmpeg](../../images/vi/extra-features.png)

1. FFmpeg thêm những gì.
2. Máy này đã có FFmpeg chưa.
3. Nút để cài. Sau khi cài, chỗ này có nút **Gỡ FFmpeg**.

RSED tải từ 50 đến 90 MB từ [FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds), kiểm tra mã SHA-256 và đặt các chương trình vào `~/RSED/tools/ffmpeg`. Trên Linux, chúng chiếm khoảng 500 MB. Các bản này theo giấy phép GPL. Môi trường Python không thay đổi.

Nếu FFmpeg đã có trong PATH, app tự tìm thấy và không hiện nút. Bạn cũng có thể tự cài bằng `sudo apt install ffmpeg` trên Ubuntu hoặc `brew install ffmpeg` trên macOS. App không có bản tải cho macOS.

Trên Linux, bản do app cài thu âm qua PulseAudio hoặc PipeWire, có sẵn trong Ubuntu. Nếu máy chỉ có ALSA, hãy cài FFmpeg từ bản phân phối Linux của bạn.

Trên WSL 2, app cài chương trình cho Linux, nên không dùng được mic của Windows. Để dùng mic đó, thêm thư mục chứa `ffmpeg.exe` của Windows vào PATH.

## Mở lại RSED lần sau

Mở terminal mới trong thư mục `realtime-sound-event-detection` và kích hoạt môi trường.

| Hệ điều hành | Lệnh |
|---|---|
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Linux, WSL 2 và macOS | `source .venv/bin/activate` |

Sau đó chạy lệnh `rsed` bất kỳ, ví dụ `rsed tui --lang vi` để mở app. Để luôn dùng tiếng Việt trong app và phần trợ giúp của lệnh, chạy `rsed language vi` một lần.

## Cập nhật RSED

Đóng RSED. Chạy `git pull` trong thư mục `realtime-sound-event-detection`. Sau đó chạy lệnh cho hệ điều hành của bạn.

| Hệ điều hành | Lệnh |
|---|---|
| Windows | `uv sync --locked --python 3.12 --extra desktop --no-editable --reinstall-package rsed` |
| Linux, WSL 2 và macOS | `uv sync --locked --python 3.12 --extra desktop` |

Bản ghi và kết quả của bạn nằm ở thư mục khác, nên việc cập nhật không thay đổi chúng.

## Chọn cấu hình cài đặt khác

Hầu hết mọi người chỉ cần cấu hình `desktop`, là cấu hình mà các lệnh trên cài.

Thay `desktop` bằng một cấu hình bên dưới. Dùng `--branch <tag>` khi clone để chọn bản phát hành cụ thể. Các bản cũ có thể dùng cách cài đặt khác.

| Cấu hình | Dùng khi |
|---|---|
| `desktop` | Chạy trên CPU, giao diện terminal, mic, web và USB |
| `lite` | Phân tích bản ghi bằng dòng lệnh trên CPU |
| `research` | Huấn luyện và đánh giá trên CPU |
| `cuda` | Nghiên cứu trên Linux với GPU NVIDIA và driver tương thích |
| `export` | Xuất mô hình bằng TensorFlow trên CPU |
| `full` | Desktop, nghiên cứu, xuất mô hình và kiểm thử trên CPU |

Lite và Desktop dùng mã C để tính phổ và LiteRT để chạy mô hình. Cả hai đều không tải PyTorch, TensorFlow hay CUDA. Nếu dùng pip, chạy `python -m pip install '.[desktop]'` trong môi trường Python 3.12. RSED hỗ trợ Python 3.10 đến 3.14.

## Tải bản nhỏ hơn

Với Lite hoặc Desktop, dùng các lệnh sau thay cho bước clone. Cả hai đều có sẵn bản ghi mẫu.

```sh
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set src/rsed rsed_c/core
```

Tiếp tục từ bước `uv sync` theo hệ điều hành. Chạy `git sparse-checkout disable` khi cần đầy đủ mã nguồn.

---

**Trang trước:** [RSED làm được gì](1-introduction.md) · **Trang tiếp theo:** [Cảnh báo đầu tiên](3-first-detection.md)
