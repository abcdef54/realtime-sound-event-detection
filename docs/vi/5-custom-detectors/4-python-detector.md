# Viết mô hình bằng Python

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 4 trên 6 · [English](../../en/5-custom-detectors/4-python-detector.md)

Lớp của bạn nhận âm thanh và trả về các sự kiện, theo API trong `rsed.sdk`. Bạn tự chọn gói Python và cách xử lý. Ví dụ này báo `pulse` tại mẫu âm thanh lớn đầu tiên.

## Bước 1. Viết bộ phát hiện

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

## Bước 2. Tạo gói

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

## Bước 3. Cài gói và cho phép chạy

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

Sau mỗi lần sửa mã, tạo lại gói, gỡ bản cũ bằng `rsed detectors remove pulse_demo`, rồi cài và cho phép chạy lại. [Trang adapter Python](../7-development/3-python-adapters.md) mô tả cách gỡ lỗi và xử lý âm thanh theo từng đoạn.

---

**Trang trước:** [Đóng gói mô hình có sẵn](3-package-a-model.md) · **Trang tiếp theo:** [Cài và dùng mô hình của bạn](5-install-and-use.md)
