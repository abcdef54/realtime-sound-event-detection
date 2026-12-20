# Hướng dẫn tạo mô hình riêng

[English](../en/custom-detector.md)

Làm theo trang này để đưa mô hình của bạn vào RSED. Sau khi cài, bạn dùng mô hình đó trong lệnh `rsed`, trong app và trong Python như một mô hình có sẵn.

Cài RSED trước, theo [phần cài đặt](test-on-computer.md#cài-đặt). Chạy mọi lệnh từ thư mục gốc của kho mã nguồn.

## Chọn cách làm

| Bạn có | Cách làm |
|---|---|
| Âm thanh đã gán nhãn, chưa có mô hình | [A. Huấn luyện một mô hình nhỏ](#a-huấn-luyện-một-mô-hình-nhỏ) |
| Một tệp `.tflite` hoặc `.onnx` nhận dạng sóng âm thanh | [B. Đóng gói mô hình có sẵn](#b-đóng-gói-mô-hình-có-sẵn) |
| Mô hình cần bước xử lý riêng, ví dụ log-mel hoặc PyTorch | [C. Viết bộ phát hiện bằng Python](#c-viết-bộ-phát-hiện-bằng-python) |

Mỗi loại mô hình chạy được ở những nơi sau.

| Nơi chạy | TFLite | ONNX | Python |
|---|---|---|---|
| Tệp âm thanh, tab 3 | Có | Có | Có |
| Chấm điểm thư mục, tab 4 | Có | Có | Có |
| So sánh, tab 7 | Có | Có | Có |
| Mic của máy tính, lệnh `rsed listen` | Có | Có | Không |
| Mic của máy tính, tab 6 | Sau khi đổi sang INT8 | Không | Không |
| ESP32 qua USB, tab 8 | Sau khi đổi sang INT8 | Không | Không |
| Mic gắn trên ESP32, bo tự nghe | Không | Không | Không |

## A. Huấn luyện một mô hình nhỏ

Cách này dùng [`train_waveform.py`](../../examples/detectors/train_waveform.py). Script đọc thư mục âm thanh có nhãn, huấn luyện một mạng nhỏ bằng TensorFlow và ghi ra gói ZIP.

Nếu bạn muốn thử phần còn lại trước khi huấn luyện, dùng gói [`examples/detectors/beeps.zip`](../../examples/detectors/beeps.zip) và chuyển đến [phần cài đặt gói](#cài-và-kiểm-tra-gói).

### Bước 1. Cài công cụ huấn luyện

Dùng Linux hoặc WSL 2. Lệnh này tải thêm TensorFlow và PyTorch, nên cần vài GB dung lượng.

```bash
uv sync --locked --python 3.12 --extra desktop --extra export
source .venv/bin/activate
```

### Bước 2. Chuẩn bị dữ liệu

Tạo bộ dữ liệu mẫu. Script ghi 40 tệp vào `beeps/train` và 12 tệp vào `beeps/test`. Mỗi tệp dài 4 giây và có nhãn `low_beep`, nhãn `high_beep` hoặc chỉ có tiếng ồn.

```bash
python examples/detectors/make_beeps.py
```

Với dữ liệu của bạn, làm theo [trang định dạng nhãn](label-format.md) và các điểm sau.

- Tách thư mục huấn luyện và thư mục kiểm tra. Đặt các đoạn cắt từ cùng một bản thu vào cùng một thư mục.
- Đặt tên `hazard` theo âm thanh của bạn. Mỗi tên khác nhau trở thành một nhãn của mô hình.
- Thêm nhiều tệp `{"events": []}` chứa âm thanh nền ở nơi sử dụng thật. Nếu thiếu, mô hình sẽ báo sai nhiều.

### Bước 3. Huấn luyện

```bash
python examples/detectors/train_waveform.py beeps/train --id beeps --out beeps.zip
```

```text
224 training windows, 56 check windows
high_beep: found 4/4, false 0/52
low_beep: found 8/8, false 0/48
Saved beeps.zip  106 kB
```

Script giữ lại một phần năm số tệp để kiểm tra. Với mỗi nhãn, `found` là số cửa sổ có âm thanh được tìm thấy. `false` là số cửa sổ báo sai.

TensorFlow in thêm vài dòng cảnh báo về CUDA. Bạn có thể bỏ qua các dòng này.

| Tùy chọn | Ý nghĩa |
|---|---|
| `--id` | Mã của mô hình trong RSED. Dùng chữ thường, số, `_`, `-` và `.` |
| `--epochs` | Số lượt huấn luyện. Mặc định 40 |
| `--threshold` | Ngưỡng báo từ 0 đến 1. Mặc định 0.5. Tăng để giảm báo sai |

Mô hình này xử lý cửa sổ 1 giây ở 16 kHz. Để thay đổi kiến trúc, sửa hàm `network` trong script. Đây là điểm bắt đầu, chưa phải mô hình đã tối ưu. Tiếp tục ở [phần cài đặt gói](#cài-và-kiểm-tra-gói).

## B. Đóng gói mô hình có sẵn

Gói là một tệp ZIP gồm `manifest.json` và tệp mô hình.

### Yêu cầu với mô hình

- Một đầu vào có kích thước cố định: `[1, số mẫu]` hoặc `[1, số mẫu, 1]`. Đầu vào là dạng sóng âm thanh, một kênh.
- Một đầu ra `[1, số nhãn]`, theo đúng thứ tự nhãn trong manifest.
- Kiểu `float32`. TFLite cũng dùng được `int8` và `uint8`.

RSED đổi mỗi mẫu âm thanh thành `(mẫu / 32768 - mean) / std`. Hãy huấn luyện mô hình với cùng cách đổi. RSED không tự thêm sigmoid hoặc softmax.

Nếu mô hình của bạn nhận log-mel, dùng [cách C](#c-viết-bộ-phát-hiện-bằng-python).

### Tạo gói

Lưu đoạn mã sau thành `dong_goi.py` cạnh tệp `model.tflite` của bạn. Sửa các giá trị cho khớp với mô hình rồi chạy `python dong_goi.py`.

```python
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

data = Path("model.tflite").read_bytes()
manifest = {
	"manifest_version": 1,
	"api_version": 1,
	"id": "mo_hinh_cua_toi",
	"name": "Mô hình của tôi",
	"version": "1.0",
	"runtime": "tflite",
	"model": "model.tflite",
	"artifacts": {"model.tflite": hashlib.sha256(data).hexdigest()},
	"audio": {"sample_rate": 16000, "channels": 1},
	"labels": ["high_beep", "low_beep"],
	"profiles": ["home"],
	"capabilities": ["window_scores"],
	"windowing": {"window_frames": 16000, "hop_frames": 8000, "tail": "pad"},
	"preprocessing": {"type": "waveform", "layout": "NT"},
	"outputs": {"type": "window_scores", "score_kind": "probability", "thresholds": [0.5, 0.5]},
}
with ZipFile("mo_hinh_cua_toi.zip", "w") as package:
	package.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
	package.writestr("model.tflite", data)
```

Nếu bạn chưa có `model.tflite`, lấy tệp này từ `beeps.zip` để chạy thử.

### Các trường của `manifest.json`

| Trường | Giá trị |
|---|---|
| `manifest_version`, `api_version` | Luôn là `1` |
| `id` | Mã dùng trong lệnh. Bắt đầu bằng chữ thường hoặc số, gồm chữ thường, số, `_`, `-`, `.`, tối đa 64 ký tự. Không trùng mô hình có sẵn |
| `name`, `version` | Tên và phiên bản của bạn |
| `runtime` | `tflite`, `onnx` hoặc `python` |
| `model` | Tên tệp mô hình trong gói |
| `artifacts` | Mọi tệp trong gói trừ `manifest.json`, kèm mã SHA-256 |
| `audio` | Tần số lấy mẫu mà mô hình cần, và số kênh. `channels` là `1` |
| `labels` | Mã nhãn theo thứ tự đầu ra. Dùng cùng mã trong [tệp nhãn JSON](label-format.md) |
| `profiles` | Tối đa một môi trường. Bỏ trường này nếu không cần |
| `capabilities` | `["window_scores"]` cho TFLite và ONNX |
| `windowing.window_frames` | Số mẫu của một cửa sổ, bằng kích thước đầu vào |
| `windowing.hop_frames` | Số mẫu giữa hai cửa sổ. Không lớn hơn `window_frames` |
| `windowing.tail` | Cách xử lý phần cuối: `pad` thêm khoảng lặng, `align_end` lùi cửa sổ cuối, `drop` bỏ phần thừa |
| `preprocessing` | `type` là `waveform`. `layout` là `NT` cho `[1, số mẫu]` hoặc `NTC` cho `[1, số mẫu, 1]`. `mean` và `std` mặc định là 0 và 1 |
| `outputs.score_kind` | `probability`, `logit` hoặc `raw` |
| `outputs.thresholds` | Một ngưỡng cho mỗi nhãn, cùng đơn vị với đầu ra |

Gói ONNX cần thêm `--extra onnx` trong lệnh `uv sync`. Mô tả đầy đủ nằm ở [trang gói mô hình](detector-packages.md#định-dạng-của-gói).

## C. Viết bộ phát hiện bằng Python

Lớp của bạn nhận âm thanh và trả về các sự kiện, theo API trong `rsed.sdk`. Bạn tự chọn gói Python và cách xử lý. Ví dụ này báo `pulse` tại mẫu âm thanh lớn đầu tiên.

### Bước 1. Viết bộ phát hiện

Tạo thư mục `pulse_demo` và lưu đoạn mã sau thành `pulse_demo/adapter.py`.

```python
import numpy as np
from rsed.sdk import Detection, Prediction, check_cancelled


class Pulse:
	def __init__(self, info):
		self.info = info

	def predict(self, audio, *, cancel=None):
		if audio.format != self.info.audio:
			raise ValueError("Wrong audio format")
		check_cancelled(cancel)
		loud = np.flatnonzero(np.abs(audio.samples[:, 0].astype(float)) > 20000)
		if not len(loud):
			return Prediction()
		first, rate = int(loud[0]), audio.sample_rate
		return Prediction((Detection("pulse", first / rate, (first + 1) / rate),))

	def close(self):
		pass


def build(info):
	return Pulse(info)
```

- `build(info)` tạo bộ phát hiện. Tải trọng số của mô hình trong `__init__`, với đường dẫn tính từ `Path(__file__).parent`.
- `predict` nhận `audio.samples` là số nguyên 16 bit, kích thước `(số mẫu, 1)`, ở tần số bạn khai báo. Hàm phải báo lỗi khi định dạng âm thanh khác khai báo.
- `Detection(nhãn, bắt đầu, kết thúc)` dùng giây tính từ đầu tệp. Thời gian kết thúc không được vượt quá độ dài tệp.
- `close` giải phóng tài nguyên. RSED có thể gọi hàm này nhiều lần.

### Bước 2. Tạo gói

Lưu đoạn mã sau thành `dong_goi_python.py` **cạnh** thư mục `pulse_demo` rồi chạy. Với mô hình có trọng số, thêm tên tệp trọng số vào `files`.

```python
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

folder = Path("pulse_demo")
files = ["adapter.py"]
manifest = {
	"manifest_version": 1,
	"api_version": 1,
	"id": "pulse_demo",
	"name": "Pulse",
	"version": "1.0",
	"runtime": "python",
	"model": "adapter.py",
	"artifacts": {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in files},
	"audio": {"sample_rate": 8000, "channels": 1},
	"labels": ["pulse"],
	"preprocessing": {"type": "none"},
	"outputs": {"type": "events", "score_kind": "raw"},
	"capabilities": [],
}
with ZipFile("pulse_demo.zip", "w") as package:
	package.writestr("manifest.json", json.dumps(manifest, indent=2))
	for name in files:
		package.write(folder / name, name)
```

### Bước 3. Cài gói và cho phép chạy

> **Cảnh báo**
> Bộ phát hiện bằng Python chạy với quyền của tài khoản của bạn. Đọc mã trước khi cho phép, nhất là mã của người khác.

RSED chạy mã này trong một môi trường Python riêng. Tạo môi trường đó và cài các gói Python mà mã của bạn cần.

```bash
python3 -m venv .pulse-env
.pulse-env/bin/python -m pip install numpy
rsed detectors install pulse_demo.zip
rsed detectors pulse_demo --trust-python .pulse-env/bin/python
rsed detectors pulse_demo --test
rsed detect am-thanh/glass_break.mp3 --model pulse_demo
```

Trên Windows, dùng `py -3.12 -m venv .pulse-env` và `.\.pulse-env\Scripts\python.exe`.

Sau mỗi lần sửa mã, tạo lại gói, gỡ bản cũ bằng `rsed detectors remove pulse_demo`, rồi cài và cho phép chạy lại. [Trang adapter Python](python-adapters.md) mô tả cách gỡ lỗi và xử lý âm thanh theo từng đoạn.

## Cài và kiểm tra gói

Các phần còn lại dùng `beeps.zip` làm ví dụ. Thay `beeps` bằng mã của mô hình bạn.

```text
rsed detectors validate beeps.zip
rsed detectors install beeps.zip
rsed detectors beeps --test
```

```text
Valid  beeps
Installed  beeps
Passed  beeps  0.47 ms  RTF 0.0003  peak RSS 46.7 MiB
```

`Passed` nghĩa là mô hình trả về đúng định dạng. Dòng này không cho biết mô hình có chính xác hay không.

Để thay bằng phiên bản mới, chạy `rsed detectors remove beeps` rồi cài lại.

## Dùng trong lệnh `rsed`

Thêm `--model beeps` vào các lệnh quen thuộc.

```text
rsed detect beeps/test/clip_01.wav --model beeps
rsed benchmark run beeps/test --model beeps
```

```text
beeps  4.00 s  1 events
  1.000–2.500s  low_beep
PC  beeps  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

Nhãn của `clip_01.wav` là từ 1,19 đến 1,99 giây. RSED ghép các cửa sổ liền nhau đạt ngưỡng thành một sự kiện, nên khoảng phát hiện rộng hơn.

Điểm 100% chỉ cho thấy toàn bộ quy trình hoạt động. Tiếng bíp tạo bằng máy dễ nhận hơn nhiều so với âm thanh thật.

Để lưu kết quả vào tab 3 hoặc nghe bằng mic, dùng các lệnh sau.

```text
rsed real-life prepare beeps/test/clip_01.wav --parts 1
rsed real-life run clip_01 --model beeps
rsed listen --model beeps --seconds 20
```

## Dùng trong app

### Bước 1. Cài gói

Mở `rsed tui --lang vi`. Nhấn **2** rồi nhấn **F7**.

![Hộp cài mô hình với đường dẫn của beeps.zip](../images/vi/custom-install.png)

1. Dán đường dẫn của tệp ZIP và nhấn **Enter**.

Bỏ qua bước này nếu bạn đã cài bằng lệnh.

### Bước 2. Chọn mô hình

Chọn dòng của mô hình và nhấn **Enter**.

![Tab Mô hình với beeps đang được chọn](../images/vi/custom-select.png)

1. Dấu ● chỉ mô hình đang dùng.
2. Phần này cho biết phiên bản, tần số lấy mẫu và các nhãn.

### Bước 3. Chạy trên một bản ghi

Nhấn **3**. Nhấn **A** để thêm tệp, chọn bản ghi rồi nhấn **R**.

![Tab Bản ghi với một cảnh báo Low beep](../images/vi/custom-recording.png)

1. Bản ghi đang chọn.
2. **R Chạy trên PC**.
3. Cảnh báo của mô hình bạn.

### Bước 4. Chấm điểm

Nhấn **4**, nhấn **D** và chọn thư mục kiểm tra. Chọn mô hình của bạn rồi bấm **Chạy trên PC**. Xem hình của từng bước trong [hướng dẫn test](test-on-computer.md#bước-7-chọn-thư-mục-để-chấm-điểm).

![Tab Đánh giá với điểm của beeps](../images/vi/custom-score.png)

1. Thư mục kiểm tra.
2. Số sự kiện tìm được, recall, precision và F1.
3. Số tệp có nhãn và tốc độ.

Để so hai phiên bản của mô hình, chấm cả hai trên cùng thư mục rồi làm theo [bước so sánh điểm của thư mục](test-on-computer.md#bước-14-so-điểm-của-một-thư-mục).

## Dùng trong Python

Mô hình đã cài trả về cùng kiểu kết quả với mô hình có sẵn.

```python
from contextlib import closing

from rsed.adapters.external import load_external
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_external("beeps")) as detector:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("beeps/test/clip_01.wav", rate))
	result = detector.predict(Audio(pcm, rate))

for event in result.events:
	print(event.label, event.start_s, event.end_s)
```

```text
low_beep 1.0 2.5
```

## Chạy trên ESP32

Chỉ mô hình TFLite `float32` đổi được sang INT8. Dùng âm thanh giống nơi sử dụng thật cho `--audio`.

```text
rsed detectors convert beeps --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8
```

```text
Largest score difference 0.0039 over 4 windows
Converted  beeps_int8
```

Chấm lại bản INT8 trên PC như trên để biết việc đổi có làm giảm điểm hay không. Sau đó nạp lên bo. Nếu ESP32-S3 N16R8 đang trống, cài một mô hình có sẵn trước, vì mô hình đó mang theo bộ khởi động.

```text
rsed board install strix_4.0
rsed board install beeps_int8 --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8 --board
```

PC và bo cho cùng điểm trên dữ liệu tập.

```text
PC  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
ESP32  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

[Hướng dẫn ESP32](esp32-s3.md#cài-mô-hình-int8-cho-bo-khác) có các bước tương ứng trong app và danh sách bo.

Firmware hỗ trợ các phép tính sau: `FULLY_CONNECTED`, `CONV_2D`, `DEPTHWISE_CONV_2D`, `MAX_POOL_2D`, `AVERAGE_POOL_2D`, `MEAN`, `REDUCE_MAX`, `REDUCE_MIN`, `ADD`, `MUL`, `NEG`, `ABS`, `PAD`, `RESHAPE`, `CONCATENATION`, `QUANTIZE`, `SOFTMAX`, `LOGISTIC`, `RELU`, `RELU6` và `HARD_SWISH`. Tab 8 nêu tên phép tính chưa được hỗ trợ.

## Khi gặp lỗi

| Bạn thấy | Cách xử lý |
|---|---|
| `SHA-256 mismatch` | Tệp mô hình đã đổi sau khi tạo manifest. Tạo lại gói |
| `Missing or undeclared artifacts` | Gói có tệp chưa ghi trong `artifacts`, ví dụ `__pycache__`. Tạo lại gói |
| `Probability outside [0, 1]` | Đầu ra chưa qua sigmoid. Thêm sigmoid vào mô hình, hoặc đổi `score_kind` thành `logit` và đặt lại ngưỡng |
| `Install ONNX Runtime with the onnx extra` | Cài lại với `--extra onnx` |
| `Unknown annotation class` | Tệp nhãn dùng mã không có trong `labels` của mô hình |
| `Mô hình này chưa hỗ trợ mic trực tiếp` ở tab 6 | Đổi mô hình TFLite sang INT8, hoặc dùng `rsed listen` |
| Mô hình báo liên tục | Tăng `thresholds`, hoặc thêm âm thanh nền vào dữ liệu huấn luyện |

## Phần đã thử và chưa thử

Các lệnh và đoạn mã trong trang này đã chạy trên WSL 2 ngày 19 tháng 12 năm 2026. Phần nghe từ mic dùng mic mô phỏng. Bản `beeps_int8` đã chạy trên một ESP32-S3 N16R8. Lệnh `uv sync` ở bước 1 của cách A chỉ được kiểm tra bằng `--dry-run`. Các lệnh dành cho Windows chưa được chạy lại.
