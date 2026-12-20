# Adapter Python

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 3 trên 10 · [English](../../en/7-development/3-python-adapters.md)

Adapter Python cho phép lệnh `rsed` và app chạy mã tiền xử lý và phát hiện sự kiện của bạn. Ví dụ này tạo một gói báo mẫu âm thanh lớn đầu tiên trong bản ghi.

Với mô hình nhận thẳng mẫu âm thanh, xem [gói ONNX và TFLite](../6-reference/6-detector-packages.md#chạy-mô-hình-nhận-dạng-sóng). Để xem các dự đoán đã có, [nhập tệp kết quả](../6-reference/5-result-files.md).

Cài bản [Desktop](../1-get-started/2-installation.md) trước. Dùng môi trường Desktop cho `rsed` và một môi trường Python riêng cho adapter.

## Tạo bộ phát hiện

Tạo thư mục mới tên `pulse_demo`. Lưu đoạn mã sau thành `pulse_demo/adapter.py`. Đầu vào là âm thanh mono 8 kHz. Một mẫu tạo ra sự kiện khi giá trị tuyệt đối vượt quá 20.000.

```python
import numpy as np
from rsed.sdk import Detection, Prediction, check_cancelled

class Pulse:
    def __init__(self, info):
        self.info = info

    def predict(self, audio, *, cancel=None):
        if audio.format != self.info.audio:
            raise ValueError("Wrong input format")
        check_cancelled(cancel)
        loud = np.flatnonzero(np.abs(audio.samples[:, 0].astype(float)) > 20000)
        if not len(loud):
            return Prediction()
        i, rate = int(loud[0]), audio.sample_rate
        return Prediction((Detection("pulse", i / rate, (i + 1) / rate),))

    def close(self):
        pass

def build(info):
    return Pulse(info)
```

Lưu đoạn mã sau thành `pack.py` **cạnh** thư mục đó và chạy `python pack.py` từ thư mục chứa tệp. Nếu mô hình có trọng số, thêm tệp trọng số vào `artifacts` và tính đường dẫn từ `__file__`. Đặt môi trường ảo và các tệp tự sinh ở ngoài gói.

```python
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

folder = Path("pulse_demo")
payload = (folder / "adapter.py").read_bytes()
manifest = dict(
    manifest_version=1, api_version=1, id="pulse_demo", version="1.0",
    name="First pulse", runtime="python", model="adapter.py",
    artifacts={"adapter.py": sha256(payload).hexdigest()},
    audio={"sample_rate": 8000, "channels": 1}, labels=["pulse"],
    preprocessing={"type": "none"}, outputs={"type": "events", "score_kind": "raw"},
    capabilities=[],
)
(folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
with ZipFile("pulse_demo.zip", "w") as package:
    for name in ("manifest.json", "adapter.py"):
        package.write(folder / name, name)
```

## Kiểm tra gói và cho phép chạy

Chạy các lệnh này từ thư mục chứa `pack.py`. Bước kiểm tra và bước cài đối chiếu tên tệp, thông tin mô tả và mã SHA-256. Cả hai bước không nạp adapter. Việc liệt kê mô hình và mở app cũng không chạy adapter.

```text
rsed detectors validate pulse_demo
rsed detectors install pulse_demo.zip
rsed detectors pulse_demo
```

### Cấp quyền cho trình thông dịch

> **Cảnh báo**
> Đọc mã và các phụ thuộc trước khi dùng `--trust-python`. Adapter có quyền truy cập tệp, mạng và tiến trình như tài khoản của bạn. Môi trường ảo chỉ tách phiên bản của các gói Python và không hạn chế quyền truy cập.

RSED không tự cài phụ thuộc của adapter. Dùng Python 3.10 trở lên và cài NumPy cùng các gói Python mà bạn đã xem xét. RSED tự cung cấp SDK.

Trên Linux hoặc WSL, chạy các lệnh sau từ thư mục chứa tệp ZIP.

```sh
python3 -m venv .pulse-env
.pulse-env/bin/python -m pip install "numpy>=1.24"
rsed detectors pulse_demo --trust-python .pulse-env/bin/python
```

Trên Windows, dùng PowerShell.

```powershell
py -3.12 -m venv .pulse-env
.\.pulse-env\Scripts\python.exe -m pip install "numpy>=1.24"
rsed detectors pulse_demo --trust-python .\.pulse-env\Scripts\python.exe
```

Quyền chạy gắn với đường dẫn trình thông dịch, manifest đã cài và mã băm của các tệp. Khi bạn thay đổi gói Python trong môi trường đó, mã được chạy có thể thay đổi. Hãy tự xem xét các thay đổi này. RSED mở một tiến trình mới để kiểm tra việc khởi tạo, rồi một tiến trình cho mỗi tệp. Mỗi tiến trình có giới hạn mười phút. Mã ở cấp ngoài cùng và hàm `build` không nên gây tác dụng phụ.

```text
rsed detectors pulse_demo --test --json
rsed tui --model pulse_demo
```

Nhấn **3** rồi **A** để thêm âm thanh, sau đó nhấn **R** để chạy. Bản ghi không có mẫu nào vượt ngưỡng trả về danh sách sự kiện rỗng.

### Thu hồi quyền hoặc cập nhật gói

Để chặn các lần chạy sau, dùng `rsed detectors pulse_demo --revoke`. Lệnh `rsed detectors remove pulse_demo` gỡ gói, xóa quyền và giữ kết quả đã lưu. Sau khi sửa gói, hãy tạo lại mã băm, cài lại và xem xét lại.

## Kiểm tra và gỡ lỗi

- Chạy `rsed detectors validate PATH` trước. Tìm các tệp chưa khai báo như `__pycache__`, tệp thiếu và mã băm cũ. Dùng `rsed detectors ID` để biết mô hình thiếu phần mềm chạy hay chưa được cấp quyền.
- Chạy `rsed detectors ID --test` để kiểm tra định dạng, nhãn, đoạn ngắn, điểm và thời gian. Traceback của Python đến từ môi trường riêng. Cài phụ thuộc còn thiếu vào môi trường đó. Thời gian tính bằng giây từ đầu bản ghi, kể cả khi xử lý từng đoạn.
- Trong kiểm thử của bạn, gọi `rsed.sdk.check_detector(detector, labels=("pulse",))` với đúng thứ tự nhãn, rồi đóng bộ phát hiện. So với các đoạn âm thanh đã biết để xác nhận ý nghĩa của từng điểm. Nếu chỉ kiểm tra kích thước và thứ tự, bạn sẽ không phát hiện được trọng số bị hoán đổi.
- Báo cáo đo thời gian của một lần dự đoán trên PCM tổng hợp, sau khi chạy khởi động. `real_time_factor` là thời gian suy luận chia cho độ dài âm thanh. Giá trị dưới 1 nghĩa là lần chạy này nhanh hơn thời gian phát âm thanh. `peak_rss_bytes` là bộ nhớ lớn nhất của tiến trình, gồm cả trình thông dịch và các gói Python. Với gói Python, các số này đo bên trong tiến trình con và không gồm thời gian khởi động và truyền dữ liệu. Đây là phép kiểm tra nhanh trên máy này, không phải số đo khi triển khai.

## Phiên bản API và khả năng

Định dạng manifest và API của adapter là hai số phiên bản riêng. RSED nhận phiên bản 1 của mỗi loại và từ chối phiên bản lạ trước khi chạy. Các bổ sung tương thích có thể thêm trường tùy chọn. Thay đổi không tương thích cần phiên bản API mới. Ghi phiên bản của bộ phát hiện vào `version`.

Trả về một đối tượng có `info` được cung cấp, các lần gọi `predict(audio, *, cancel=None)` độc lập với nhau, và hàm `close()` gọi được nhiều lần. RSED đổi âm thanh sang tần số đã khai báo và đưa vào PCM mono int16 chỉ đọc với kích thước (số mẫu, 1). Giao diện này nhận tối đa một môi trường. Dùng số và tuple thông thường của Python cho kết quả.

Bạn có thể khai báo `window_scores` với kế hoạch cửa sổ và điểm theo thứ tự, `evidence` cho phần giải thích, và `streaming` cho `open_stream()`. Bước kiểm tra so kết quả xử lý từng đoạn với kết quả trên cả tệp, kể cả sau khi đặt lại một luồng chưa xong và một luồng đã xong. Xem [cửa sổ và xử lý từng đoạn](2-python-sdk.md#cửa-sổ-và-xử-lý-từng-đoạn). Adapter Python đã cài chạy được trên tệp và hàng đợi. Nghe mic trực tiếp, chạy trên bo và hiệu chỉnh cần phần tích hợp riêng.

---

**Trang trước:** [SDK Python](2-python-sdk.md) · **Trang tiếp theo:** [Kiểm thử thay đổi của mô hình](4-tests.md)
