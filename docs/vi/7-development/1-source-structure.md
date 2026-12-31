# Cấu trúc mã nguồn

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 1 trên 10 · [English](../../en/7-development/1-source-structure.md)

Trang này giải thích cách RSED biến âm thanh thành cảnh báo, và từng phần của mã nguồn nằm ở đâu. Đọc trang này trước khi bạn sửa mã. Để cài và chạy thử, đọc [trang cảnh báo đầu tiên](../1-get-started/3-first-detection.md) hoặc [hướng dẫn ESP32-S3](../4-esp32/1-prepare-the-board.md).

## Từ âm thanh đến cảnh báo

Mô hình có sẵn xử lý từng cửa sổ 2 giây, mỗi cửa sổ cách nhau 1 giây. Máy tính và ESP32 đi qua cùng năm bước.

```mermaid
flowchart LR
	A["Âm thanh<br/>32 kHz, mono"] --> B["Phổ log-mel<br/>128 dải × 200 khung"]
	B --> C["Mạng nơ-ron INT8<br/>tạo đặc trưng"]
	C --> D["Bộ phân loại tuyến tính<br/>một điểm cho mỗi âm"]
	D --> E["Quy tắc và ngưỡng<br/>theo môi trường"]
	E --> F["Cảnh báo"]
```

| Bước | Trên máy tính | Trên ESP32 |
|---|---|---|
| Đọc âm thanh | [`rsed/audio.py`](../../../src/rsed/audio.py) cho tệp, [`reallife/microphone.py`](../../../src/rsed/reallife/microphone.py) cho mic | USB trong [`detect.cc`](../../../rsed_c/firmware/main/detect.cc), mic trong [`mic_input.h`](../../../rsed_c/firmware/main/mic_input.h) |
| Phổ log-mel | [`rsed_mel.c`](../../../rsed_c/core/rsed_mel.c), gọi qua [`runtime/mel.py`](../../../src/rsed/runtime/mel.py) | [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) |
| Mạng nơ-ron | LiteRT, gọi từ [`runtime/tflm.py`](../../../src/rsed/runtime/tflm.py) | [Engine của RSED](../8-how-it-works/7-engine.md), [`rsed_net.c`](../../../rsed_c/core/rsed_net.c) |
| Bộ phân loại, quy tắc, ngưỡng | [`rsed/detector`](../../../src/rsed/detector) bằng Python | [`rsed_detector.c`](../../../rsed_c/core/rsed_detector.c) bằng C |

Máy tính tính phổ bằng `rsed_mel.c`. `setup.py` biên dịch tệp này thành mô-đun Python, nên việc cài đặt cần trình biên dịch C. Bo dùng mã khác cho cùng phép tính, nhanh hơn trên chip của nó. [Vài giá trị lệch nhau](../8-how-it-works/3-pc-and-esp32.md) một nấc nhỏ nhất. Phần quyết định được viết hai lần, bằng Python và C. Kiểm thử [`test_c_detector.py`](../../../tests/test_c_detector.py) so kết quả của hai bản.

### Vì sao tách mạng nơ-ron và bộ phân loại

Mạng nơ-ron là phần nặng và chỉ chạy một lần cho mỗi cửa sổ. Mạng này tạo một dãy số gọi là đặc trưng. Strix 4.0 có 221 đặc trưng. Chạy `rsed detectors` để xem số đặc trưng của từng mô hình. Mỗi bộ phân loại chỉ là một lớp tuyến tính trên dãy đó. Nhờ vậy, bạn có thể huấn luyện lại một âm thanh hoặc đổi ngưỡng mà không cần huấn luyện lại mạng.

### Quy tắc cảnh báo

Một cửa sổ có điểm cao chưa chắc đã tạo cảnh báo. Mỗi âm thanh có một quy tắc k trên n. Ví dụ, kính vỡ dùng quy tắc 2 trên 3, nghĩa là cần 2 trong 3 cửa sổ gần nhất vượt ngưỡng. Quy tắc thứ hai cộng điểm của 3 cửa sổ và báo khi tổng rất cao. Quy tắc thứ ba là cảnh báo sớm, chỉ cần một cửa sổ rất rõ. Cảnh báo bắt đầu ở cửa sổ đầu tiên thỏa một trong ba quy tắc. Trang [Từ âm thanh đến cảnh báo](../8-how-it-works/1-architecture.md#bước-5-quyết-định-bằng-ba-luật) có k và n của từng âm và ví dụ cho từng quy tắc.

Strix 4.0 còn có bước đổi tên. Khi một cửa sổ báo chó sủa nhưng điểm tiếng người lớn khóc rất cao, cảnh báo được ghi là người lớn khóc. Tiếng hét và tiếng trẻ khóc cũng được xử lý như vậy.

Mỗi môi trường có ngưỡng riêng. `home` dành cho nơi yên tĩnh và `hospital` dành cho nơi đông người.

## Các thư mục ở gốc

| Thư mục | Nội dung |
|---|---|
| [`src/rsed`](../../../src/rsed) | Gói Python: mô hình, app, lệnh và API |
| [`rsed_c`](../../../rsed_c) | Mã C và firmware ESP32 |
| [`tests`](../../../tests) | Kiểm thử bằng pytest |
| [`examples/detectors`](../../../examples/detectors) | Các gói mô hình mẫu và cách tạo chúng |
| [`docs`](../..) | Tài liệu trong `en` và `vi`, cùng tên tệp |

`pyproject.toml` khai báo phụ thuộc và các cấu hình cài đặt như `lite`, `desktop` và `full`. `uv.lock` khóa phiên bản.

Nhánh `research` chứa kết quả thí nghiệm và báo cáo. Nhánh `main` chỉ chứa ứng dụng.

## Gói Python `src/rsed`

Các thư mục chia thành bốn nhóm. Chạy `git ls-files src/rsed | cut -d/ -f3 | sort -u` để liệt kê đầy đủ.

### Chạy mô hình

| Nơi | Vai trò |
|---|---|
| [`sdk`](../../../src/rsed/sdk) | API ổn định: `Audio`, `Detection`, `Prediction` và giao diện `Detector` |
| [`adapters`](../../../src/rsed/adapters) | Đưa mọi loại mô hình về giao diện của `sdk`: mô hình có sẵn, ONNX, TFLite và Python. Phần đổi sang INT8 cũng ở đây |
| [`detector`](../../../src/rsed/detector) | Mô hình có sẵn: đọc gói, tính điểm, quy tắc và ngưỡng |
| [`runtime`](../../../src/rsed/runtime) | Tính phổ, chạy TFLite và giao thức USB với bo |
| [`packages.py`](../../../src/rsed/packages.py) | Kiểm tra, cài và gỡ gói mô hình ngoài |
| [`ffmpeg.py`](../../../src/rsed/ffmpeg.py) | Tìm FFmpeg, hoặc cài và gỡ bản nằm trong `~/RSED/tools` |
| [`resources`](../../../src/rsed/resources) | Các mô hình có sẵn, mẫu âm thanh và ảnh firmware |
| [`audio.py`](../../../src/rsed/audio.py) | Đọc tệp âm thanh và đổi sang 32 kHz mono |

### Làm việc với bản ghi và ESP32

| Nơi | Vai trò |
|---|---|
| [`recordings`](../../../src/rsed/recordings) | Bản ghi, nhãn, kết quả đã lưu, chấm điểm và báo cáo |
| [`workspace`](../../../src/rsed/workspace) | Tạo, chuyển và nhớ các dự án. Phần nhập dự án cũ cũng ở đây |
| [`samples`](../../../src/rsed/samples) | Đưa ba mẫu có sẵn vào danh sách bản ghi |
| [`demo.py`](../../../src/rsed/demo.py) | Đường dẫn đến các mẫu tổng hợp dùng để thử app |
| [`reallife`](../../../src/rsed/reallife) | Chạy mô hình trên bản ghi, mic máy tính và mic của bo. Phần nghe nhiều giờ và log cảnh báo cũng ở đây |
| [`comparisons`](../../../src/rsed/comparisons) | So hai mô hình trên cùng bản ghi |
| [`deployment`](../../../src/rsed/deployment) | Ghi, sao lưu, khôi phục và xóa flash của bo |
| [`board.py`](../../../src/rsed/board.py) | API Python cho ESP32. App và lệnh `rsed board` dùng chung các bước của `deployment` |

### Giao diện

| Nơi | Vai trò |
|---|---|
| [`cli`](../../../src/rsed/cli) | Các lệnh `rsed`. Mỗi lệnh là một lớp ngắn gọi vào phần mã dùng chung |
| [`language.py`](../../../src/rsed/language.py) | Ngôn ngữ đã lưu, dùng chung cho app và phần trợ giúp của lệnh |
| [`tui`](../../../src/rsed/tui) | App trong terminal, viết bằng Textual |
| [`review`](../../../src/rsed/review) | Trang web chạy trên máy để nghe, gắn nhãn và duyệt cảnh báo |
| [`registry.py`](../../../src/rsed/registry.py) | Bảng đăng ký theo tên, dùng cho lệnh, bộ dữ liệu và các phần khác |

### Tạo mô hình

Người dùng mô hình có sẵn không cần nhóm này. Nhóm này cần cấu hình cài đặt `full`.

| Nơi | Vai trò |
|---|---|
| [`datasets`](../../../src/rsed/datasets) | Tải và đọc CochlScene, SINS, FSD50K và ESC-50 |
| [`hazards`](../../../src/rsed/hazards) | Chọn âm thanh mẫu của từng loại và trộn vào âm thanh nền |
| [`models`](../../../src/rsed/models) | Mạng EfficientAT bằng PyTorch |
| [`config.py`](../../../src/rsed/config.py), [`checkpoints.py`](../../../src/rsed/checkpoints.py) | Danh sách các mạng EfficientAT, và phần tải và kiểm tra trọng số của chúng |
| [`taggers.py`](../../../src/rsed/taggers.py) | Chạy các mạng AudioSet qua một giao diện chung |
| [`labels.py`](../../../src/rsed/labels.py) | 527 nhãn của AudioSet. Danh sách nằm trong thư mục `metadata` |
| [`export`](../../../src/rsed/export) | Đổi mạng PyTorch sang TFLite INT8 |
| [`build`](../../../src/rsed/build) | Công thức của từng mô hình: huấn luyện bộ phân loại, chọn ngưỡng và đóng gói |

## Bên trong một mô hình có sẵn

Mỗi mô hình là một thư mục trong [`resources/detectors`](../../../src/rsed/resources/detectors). Thư mục [`strix_4.0`](../../../src/rsed/resources/detectors/strix_4.0) có các tệp sau.

| Tệp | Nội dung |
|---|---|
| `features_int8.tflite` | Mạng nơ-ron INT8, khoảng 1 MB |
| `features.json` | Thông tin về đầu ra của mạng |
| `head_main.npz`, `head_glass.npz`, `head_baby_cry.npz`, `head_adult_cry.npz` | Trọng số của các bộ phân loại |
| `spec.json` | Danh sách âm thanh, quy tắc, ngưỡng theo môi trường và mã băm của các tệp trên |

RSED kiểm tra mã băm khi nạp mô hình. Nếu bạn sửa một tệp, mô hình sẽ không chạy. Hãy tạo mô hình mới với tên khác.

Tên mô hình cho biết cỡ mạng: Tyto dùng `mn02`, Strix dùng `mn04` và Bubo dùng `mn05`. Số lớn hơn nghĩa là mạng lớn hơn.

## Mã C và firmware `rsed_c`

| Thư mục | Nội dung |
|---|---|
| [`core`](../../../rsed_c/core) | [Engine của RSED](../8-how-it-works/7-engine.md), phổ log-mel và bộ phát hiện bằng C, cùng hợp ngữ cho ESP32 và ESP32-S3 |
| [`firmware`](../../../rsed_c/firmware) | Dự án ESP-IDF cho ESP32-S3 và ESP32. `detect.cc` chạy toàn bộ bộ phát hiện. `bench.cc` đo tốc độ. `waveform.cc` chạy mô hình INT8 gửi qua USB |
| [`standalone`](../../../rsed_c/standalone) | Dự án ESP-IDF cho mô hình INT8 riêng trên nhiều loại chip |
| [`host`](../../../rsed_c/host) | Công cụ chạy trên máy tính: tạo tệp mạng, đóng gói dự án, tạo bảng và thử mic |
| [`tests`](../../../rsed_c/tests) | So mã C với mã Python |

Máy tính và bo nói chuyện qua USB theo kiểu hỏi và đáp. Bo chỉ gửi dữ liệu khi được hỏi, nên bo vẫn chạy bình thường khi cắm vào củ sạc. Phần đầu của [`detect.cc`](../../../rsed_c/firmware/main/detect.cc) mô tả từng yêu cầu. [`runtime/board.py`](../../../src/rsed/runtime/board.py) là phía máy tính.

Bản `detect` có bốn task, để một việc chậm không làm dừng các việc khác.

| Task | Việc | Tệp |
|---|---|---|
| Mic | Thu âm vào bộ đệm 41 giây | `mic_input.h` |
| Phân tích | Chạy bộ phát hiện. Chỉ task này dùng mô hình, luồng âm thanh và cài đặt mic | `detect.cc` |
| Cảnh báo | Ghi cảnh báo vào flash, bật và tắt chân cảnh báo. Task phân tích gửi tin về mỗi âm mới và không chờ | `alerts.h`, `alert_log.h` |
| USB | Trả lời máy tính. Task này giao việc cần mô hình cho task phân tích bằng `on_analysis` rồi chờ kết quả | `usb_commands.h` |
| MQTT | Gửi cảnh báo trong flash tới server và gửi trạng thái. Task này chỉ có khi bo đã lưu server | `mqtt.h`, `mqtt_message.h` |

## Dữ liệu của bạn nằm ở đâu

App không ghi vào thư mục mã nguồn. Thư mục mặc định là `RSED` trong thư mục người dùng. Đặt biến môi trường `RSED_HOME` để đổi nơi lưu.

| Trong `RSED` | Nội dung |
|---|---|
| `Default/recordings` | Âm thanh đã nhập |
| `Default/annotations` | Nhãn của bạn |
| `Default/predictions` | Kết quả của từng mô hình |
| `Default/benchmarks` | Điểm đã lưu |
| `Default/alerts.csv` | Log cảnh báo |
| `firmware-backups` | Bản sao firmware của các bo |

[Trang nơi lưu kết quả](../6-reference/4-saved-files.md) ghi rõ từng thao tác lưu tệp nào.

`Default` là không gian làm việc đầu tiên. Mỗi không gian làm việc khác có thư mục riêng.

## Muốn sửa gì thì mở tệp nào

| Bạn muốn | Bắt đầu từ | Kiểm thử liên quan |
|---|---|---|
| Dùng mô hình TFLite hoặc ONNX của bạn | [Hướng dẫn tạo mô hình riêng](../5-custom-detectors/1-choose-a-way.md). Không cần sửa mã | `tests/test_packages.py` |
| Dùng mô hình viết bằng Python | [Viết mô hình bằng Python](../5-custom-detectors/4-python-detector.md) | `tests/test_detector_examples.py` |
| Đổi ngưỡng, quy tắc hoặc âm thanh | [`build/recipe.py`](../../../src/rsed/build/recipe.py), rồi tạo mô hình mới | `tests/test_build.py` |
| Thêm cách tính điểm | [`detector/sources.py`](../../../src/rsed/detector/sources.py) và `rsed_detector.c` | `tests/test_c_detector.py` |
| Thêm một lệnh `rsed` | [`cli`](../../../src/rsed/cli). Đăng ký lớp bằng `@command` | `tests/test_architecture.py` |
| Sửa một trang của app | [`tui/views.py`](../../../src/rsed/tui/views.py) cho bố cục, [`tui/app.py`](../../../src/rsed/tui/app.py) cho thao tác | `tests/test_tui.py` |
| Sửa chữ tiếng Việt trong app | [`tui/i18n.py`](../../../src/rsed/tui/i18n.py) | `tests/test_tui.py` |
| Sửa chữ tiếng Việt trong phần trợ giúp của lệnh | [`cli/vietnamese.py`](../../../src/rsed/cli/vietnamese.py) | `tests/test_cli_language.py` |
| Sửa giao thức USB hoặc mic của bo | `usb_commands.h`, `mic_input.h` và `runtime/board.py` cùng lúc | `tests/test_live.py` |
| Sửa cách bo lưu cảnh báo | `alert_log.h` và `alerts.h` | `tests/test_board_alert_log.py` |
| Sửa topic hoặc tin nhắn MQTT | `mqtt_message.h` | `tests/test_board_mqtt_message.py` |
| Sửa engine hoặc tệp mạng của engine | `rsed_net.c`, `rsed_stream.c` và [`deployment/network.py`](../../../src/rsed/deployment/network.py) cùng lúc | `tests/test_board_stream.py` |
| Sửa cách ghi firmware | [`deployment`](../../../src/rsed/deployment) | `tests/test_deployment.py` |

Nếu bạn sửa mã C trong `core` hoặc `firmware`, hãy [tạo lại ảnh firmware có sẵn trong app](6-firmware.md#tạo-lại-ảnh-firmware-trong-desktop). Nếu không, nút **F** vẫn cài bản cũ.

## API nào dùng được lâu dài

- `rsed.sdk` là giao diện công khai. Hãy dựa vào phần này khi viết chương trình riêng.
- `rsed.board` và `rsed.adapters.load_builtin` là các lối vào nên dùng cho ESP32 và mô hình có sẵn.
- Các mô-đun khác phục vụ app và lệnh. Chúng có thể đổi giữa các phiên bản.

## Chạy kiểm thử

Cài cấu hình `full` trên Linux hoặc WSL 2, rồi chạy pytest từ thư mục gốc.

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

Kiểm thử không cần bo hay mic. [Trang kiểm thử mô hình](4-tests.md#tạo-lại-kết-quả-tham-chiếu) giải thích những hành vi cần giữ nguyên khi bạn sửa bộ phát hiện.

---

**Trang trước:** [Tin nhắn MQTT của ESP32](../6-reference/10-mqtt-messages.md) · **Trang tiếp theo:** [SDK Python](2-python-sdk.md)
