# Lệnh và biến môi trường

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 2 trên 10 · [English](../../en/6-reference/2-commands.md)

Chạy `rsed COMMAND --help` để xem mọi tùy chọn của một lệnh kèm ví dụ. Danh sách này lấy từ `rsed --help`.

## Lệnh dùng hằng ngày

| Lệnh | Công dụng |
|---|---|
| `rsed tui` | Mở app |
| `rsed language vi` | Đổi phần trợ giúp của lệnh và app sang tiếng Việt. `en` đổi lại tiếng Anh |
| `rsed detect FILE` | Phát hiện âm thanh trong một tệp và không lưu gì |
| `rsed listen` | Phát hiện âm thanh trực tiếp từ mic |
| `rsed detectors` | Liệt kê mô hình. `validate`, `install`, `convert` và `remove` quản lý gói |
| `rsed benchmark run FOLDER` | Chấm điểm một thư mục. `list`, `export` và `import` quản lý điểm đã lưu |
| `rsed workspace` | `create`, `use`, `list`, `current` và `import` quản lý dự án |
| `rsed review real-life` | Mở trang web để nghe và gắn nhãn |

## Lệnh cho bản ghi

| Lệnh | Công dụng |
|---|---|
| `rsed real-life prepare FILE` | Thêm một bản ghi |
| `rsed real-life run ID` | Chạy mô hình trên một bản ghi. `all` chạy mọi bản ghi |
| `rsed real-life eval` | Chấm điểm các bản ghi có nhãn |
| `rsed real-life compare A B` | So sánh hai mô hình |
| `rsed real-life board ID` | Phát lại bản ghi trên ESP32 và so với PC |
| `rsed real-life report ID` | Ghi báo cáo HTML |
| `rsed real-life import-results`, `export-results` | Đọc và ghi [tệp kết quả](5-result-files.md) |
| `rsed real-life video` | Tìm video của một bản ghi theo âm thanh và thêm vào trang web. `--folder` chọn thư mục chứa video |
| `rsed real-life verdicts` | So đánh giá cảnh báo của bạn với đánh giá mà RSED suy ra từ nhãn |
| `rsed real-life split` | So các sự kiện cắt riêng với bản ghi gốc |

## Lệnh cho ESP32

| Lệnh | Công dụng |
|---|---|
| `rsed board list` | Liệt kê các bo đang cắm và mã bo |
| `rsed board info` | Cho biết bo đang chạy gì |
| `rsed board install ID` | Đưa mô hình lên bo |
| `rsed board backup`, `backups`, `restore` | Lưu, liệt kê và khôi phục firmware |
| `rsed board erase` | Xóa toàn bộ flash |
| `rsed board mic` | Cài đặt mic và chân báo động |
| `rsed board wifi` | Kết nối bo với mạng Wi-Fi |
| `rsed board mqtt` | Chọn server MQTT nhận cảnh báo |
| `rsed board alerts` | Đọc các cảnh báo bo tự nghe |

## Lệnh để phát triển mô hình

Hầu hết các lệnh này cần cấu hình `research`, `export` hoặc `full` trong phần [cài đặt](../1-get-started/2-installation.md#chọn-cấu-hình-cài-đặt-khác).

| Lệnh | Công dụng |
|---|---|
| `rsed build` | Huấn luyện, hiệu chuẩn và xuất các mô hình có sẵn |
| `rsed data` | Tải và kiểm tra các bộ dữ liệu SINS, FSD50K và ESC-50 |
| `rsed hazards` | Liệt kê loại âm thanh và chuẩn bị âm thanh huấn luyện |
| `rsed models`, `download-model`, `infer` | Liệt kê, tải và chạy các mạng EfficientAT |

## Việc với ESP32 trong app, bằng lệnh và bằng Python

| Việc | App | Lệnh | Python |
|---|---|---|---|
| Chọn một trong nhiều bo | Tab 5, **O** | `rsed board list` | `board.connect("ID")` |
| Xem bo đang chạy gì | Tab 5, **U** | `rsed board info` | `board.info()` |
| Cài mô hình | Tab 2, **F** | `rsed board install ID` | `board.install(...)` |
| Sao lưu | Tab 5 | `rsed board backup` | `board.backup()` |
| Khôi phục | Tab 5 | `rsed board restore BACKUP` | `board.restore(...)` |
| Xóa trắng | Tab 5 | `rsed board erase` | `board.erase()` |
| Phát lại bản ghi trên bo | Tab 3, **B** | `rsed real-life board ID` | `esp32.stream(pcm)` |
| Chấm điểm thư mục trên bo | Tab 4 | `rsed benchmark run FOLDER --board` | Dùng lệnh |
| Cài đặt mic | Tab 6, **Ctrl+B** | `rsed board mic` | `esp32.apply(...)` |
| Kết nối Wi-Fi | Tab 5, **Ctrl+L** | `rsed board wifi` | `esp32.join_wifi(...)` |
| Gửi cảnh báo tới server MQTT | Tab 5, **Ctrl+O** | `rsed board mqtt` | `esp32.use_mqtt(...)` |
| Nghe trực tiếp | Tab 6, **R** | `rsed listen --mic board` | `esp32.live(...)` |
| Đọc cảnh báo bo tự nghe | Tab 6, **Ctrl+E** | `rsed board alerts` | `board.read_alerts()` |
| Đổi mô hình sang INT8 | Tab 8, **Ctrl+K** | `rsed detectors convert ID` | `rsed.adapters.quantize.convert` |

## Biến môi trường

| Biến | Thay đổi gì |
|---|---|
| `RSED_HOME` | Thư mục chứa mọi dự án và các bản sao firmware |
| `RSED_WORKSPACE` | Dự án dùng trong phiên này |
| `RSED_DETECTOR_DIR` | Thư mục chứa các mô hình riêng đã cài |
| `RSED_FFMPEG` | Chương trình FFmpeg dùng cho mic và video. Khi không đặt, RSED dùng bản cài bằng **F2**, rồi đến PATH |
| `RSED_FFPLAY` | Chương trình `ffplay` dùng để phát âm thanh |
| `RSED_CHECKPOINT_DIR` | Thư mục chứa các mạng đã tải |
| `RSED_COCHLSCENE` | Thư mục bộ dữ liệu CochlScene cho `rsed build` và `rsed hazards`. Khi không đặt, RSED đọc từ `data/cochlscene` |
| `RSED_INT8_DELEGATE` | Tệp `.so` giúp [mô hình INT8 chạy nhanh hơn trên x86](../7-development/9-int8-on-x86.md) |

---

**Trang trước:** [Các tab và phím của app](1-app-pages-and-keys.md) · **Trang tiếp theo:** [Tệp nhãn và thư mục dữ liệu](3-label-files.md)
