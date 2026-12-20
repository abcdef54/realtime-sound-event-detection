# Đóng gói mô hình có sẵn

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 3 trên 6 · [English](../../en/5-custom-detectors/3-package-a-model.md)

Dùng cách này nếu bạn có tệp `.tflite` hoặc `.onnx` nhận dạng sóng âm thanh.

Gói là một tệp ZIP gồm `manifest.json` và tệp mô hình.

## Yêu cầu với mô hình

- Một đầu vào có kích thước cố định: `[1, số mẫu]` hoặc `[1, số mẫu, 1]`. Đầu vào là dạng sóng âm thanh, một kênh.
- Một đầu ra `[1, số nhãn]`, theo đúng thứ tự nhãn trong manifest.
- Kiểu `float32`. TFLite cũng dùng được `int8` và `uint8`.

RSED đổi mỗi mẫu âm thanh thành `(mẫu / 32768 - mean) / std`. Hãy huấn luyện mô hình với cùng cách đổi. RSED không tự thêm sigmoid hoặc softmax.

Nếu mô hình của bạn nhận log-mel, [viết mô hình bằng Python](4-python-detector.md).

## Tạo gói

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

Trang tra cứu mô tả [mọi trường của `manifest.json`](../6-reference/6-detector-packages.md#các-trường-của-manifestjson). Làm tiếp với [Cài và dùng mô hình của bạn](5-install-and-use.md).

---

**Trang trước:** [Huấn luyện một mô hình nhỏ](2-train-a-model.md) · **Trang tiếp theo:** [Viết mô hình bằng Python](4-python-detector.md)
