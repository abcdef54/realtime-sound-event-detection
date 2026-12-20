# Dùng RSED trong Python

[Tài liệu](../README.md) › Phần 3. Lệnh và Python › Trang 2 trên 2 · [English](../../en/3-commands-and-python/2-python.md)

Lưu mỗi ví dụ thành một tệp `.py` và chạy bằng `python` trong môi trường đã kích hoạt.

Các ví dụ dùng thư mục `am-thanh` đã tạo ở [Cảnh báo đầu tiên](../1-get-started/3-first-detection.md#bước-6-chuẩn-bị-một-thư-mục-âm-thanh-để-test).

## Bước 1. Chạy mô hình trên một tệp

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("am-thanh/glass_break.mp3", rate))
	result = detector.predict(Audio(pcm, rate))

for event in result.events:
	print(event.profile, event.label, event.alert_s)
```

```text
home glass_break 6.0
hospital glass_break 6.0
```

`load_audio` đổi tệp sang mono ở tần số mà mô hình cần. `alert_s` là giây mà cảnh báo xuất hiện. `start_s` và `end_s` là khoảng thời gian của sự kiện.

## Bước 2. Xử lý âm thanh đến từng đoạn

Dùng cách này khi chương trình của bạn nhận âm thanh liên tục. Ví dụ gửi từng đoạn nửa giây.

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector, closing(detector.open_stream()) as stream:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("am-thanh/glass_break.mp3", rate))
	for start in range(0, len(pcm), rate // 2):
		update = stream.push(Audio(pcm[start:start + rate // 2], rate))
		for window in update.windows:
			if window.onset:
				print(window.profile, f"{window.end_s:.0f} s", window.fired)
	stream.finish()
```

```text
home 6 s ('glass_break',)
hospital 6 s ('glass_break',)
```

`window.onset` là `True` khi một cảnh báo mới bắt đầu. `window.fired` chứa các âm thanh đang được báo.

## Bước 3. Chấm điểm một thư mục

```python
from pathlib import Path

from rsed.recordings import RecordingStore
from rsed.recordings.benchmarks import METRICS, unpack
from rsed.recordings.dataset import scan
from rsed.recordings.dataset_runs import run_dataset

store = RecordingStore.named("thu_nghiem")
dataset = scan(Path("am-thanh"))[0]
run = run_dataset(store, dataset, "strix_4.0")
for profile, score in unpack(run.benchmark)[METRICS[0]].items():
	print(profile, f"{score.hits}/{score.events}", score.precision, f"{run.rate(profile):.1f} cảnh báo mỗi giờ")
```

```text
home 1/1 1.0 480.0 cảnh báo mỗi giờ
hospital 1/1 1.0 600.0 cảnh báo mỗi giờ
```

Kết quả nằm trong không gian làm việc `thu_nghiem`. Để xem trong app, chạy `rsed tui --store thu_nghiem`.

## Bước 4. Nghe từ mic

```python
from threading import Event

from rsed.reallife import live
from rsed.reallife.microphone import microphones
from rsed.recordings import RecordingStore

stop, new = Event(), live.NewSounds()

def update(seconds, peak, windows):
	for window in windows:
		if sounds := new(window, "home"):
			print(f"{window.end:.0f} s", ", ".join(sounds))
	if seconds >= 20:
		stop.set()
	return []

mic = microphones()[0]
live.record(RecordingStore.named(), "strix_4.0", mic, stop, Event(), update, print, keep="none")
```

Chương trình nghe 20 giây và in mỗi âm thanh mới. `keep="none"` nghĩa là không lưu âm thanh.

`rsed.sdk` là phần API ổn định. Các phần còn lại, ví dụ `rsed.reallife`, có thể đổi giữa các phiên bản. Để tạo mô hình của bạn, đọc [hướng dẫn tạo mô hình riêng](../5-custom-detectors/1-choose-a-way.md). [Trang SDK](../7-development/2-python-sdk.md) mô tả đầy đủ các kiểu dữ liệu.

## Đổi môi trường mà không chạy lại

Sau khi chạy `glass_break` ở trang [Dùng lệnh rsed](1-command-line.md), bạn có thể đổi môi trường mà không xử lý lại âm thanh.

```python
import numpy as np
from rsed.detector import Detector, bundle_path
from rsed.recordings import RecordingStore

detector = Detector.load(bundle_path("strix_4.0"))
with np.load(RecordingStore.named().features_file("glass_break", "strix_4.0")) as cache:
	features = detector.features(cache["main"], cache["extra"])

for profile in ("home", "hospital"):
	decisions = detector.run(features, profile)
	print(profile, decisions.onset.sum(), "alerts")
```

---

**Trang trước:** [Dùng lệnh rsed](1-command-line.md) · **Trang tiếp theo:** [Chuẩn bị ESP32-S3](../4-esp32/1-prepare-the-board.md)
