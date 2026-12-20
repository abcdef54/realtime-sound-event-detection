# SDK Python

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 2 trên 10 · [English](../../en/7-development/2-python-sdk.md)

Dùng `rsed.sdk` để chạy Strix hoặc viết bộ phát hiện bằng Python. Ví dụ với Strix chạy độc lập. Hai ví dụ tiếp theo dùng chung một phiên Python và cho thấy cách [xem dự đoán của bạn](../6-reference/5-result-files.md) mà không cần cài mô hình vào app.

Làm theo [hướng dẫn cài đặt](../1-get-started/2-installation.md) trước. Chạy ví dụ bằng Python của môi trường đó. Trên Windows, dùng `.\.venv\Scripts\python.exe`. Trên Linux hoặc WSL, dùng `.venv/bin/python`.

## Chạy Strix trên một bản ghi

Từ thư mục gốc của kho mã nguồn, thử mẫu kính vỡ có sẵn. Đoạn mã nạp mô hình, đổi âm thanh sang định dạng mô hình cần và in thời điểm của từng cảnh báo.

```python
from pathlib import Path
from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES
from rsed.sdk import Audio, predict_once

sample = SAMPLES["glass_break"]
detector = load_builtin("strix_4.0")
rate = detector.info.audio.sample_rate
pcm = to_int16(load_audio(sample, rate))
prediction = predict_once(detector, Audio(pcm, rate))
for event in prediction.events:
    print(event.profile, event.label, event.alert_s)
```

Bạn sẽ thấy cảnh báo kính vỡ ở giây thứ 6 cho mỗi môi trường. Mã `home` là Yên tĩnh và `hospital` là Bệnh viện. Mô hình xử lý bản ghi một lần rồi áp dụng ngưỡng của từng môi trường. Chạy `rsed detectors` để xem các mô hình. Truyền mã của một mô hình có sẵn vào `load_builtin`.

## Thử bộ phát hiện chỉ trả về sự kiện

Đoạn mã sau tạo một giây im lặng và chèn một xung ở giữa. Bộ phát hiện đánh dấu mỗi mẫu khác 0. Dòng cuối kiểm tra xung ở 0,5 giây.

```python
import numpy as np
from rsed.sdk import (
    Audio, AudioFormat, Cancellation, Detection, DetectorInfo, Prediction,
    check_cancelled, predict_once,
)

class Pulses:
    info = DetectorInfo("pulses", "1.0", "pulses-v1", ("pulse",), AudioFormat(16000))

    def predict(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
        check_cancelled(cancel)
        rate = audio.sample_rate
        events = tuple(
            Detection("pulse", i / rate, (i + 1) / rate)
            for i in np.flatnonzero(audio.samples[:, 0])
        )
        return Prediction(events)

    def close(self) -> None:
        pass

pcm = np.zeros(16000, dtype=np.int16)
pcm[8000] = 100
result = predict_once(Pulses(), Audio(pcm, 16000))
assert result.events[0].start_s == 0.5
```

## Xem dự đoán của bạn

Tiếp tục trong cùng phiên Python với ví dụ xung. Dùng một thư mục mà bạn có thể tạo hai tệp mới là `pulse.wav` và `predictions.json`. App phát tệp WAV và đọc tệp JSON để biết bộ phát hiện đã tìm thấy gì.

```python
import json
from pathlib import Path
from rsed.reallife.run import predict_document

import soundfile as sf

sf.write("pulse.wav", pcm, 16000, subtype="PCM_16")
doc = predict_document(Pulses(), Audio(pcm, 16000), "pulse", runtime="NumPy", hardware="CPU")
Path("predictions.json").write_text(json.dumps(doc), encoding="utf-8")
```

Trong terminal ở thư mục đó, chuẩn bị bản ghi và gắn dự đoán.

```text
rsed real-life prepare pulse.wav --parts 1
rsed real-life import-results pulse predictions.json
rsed tui
```

Trong tab **Bản ghi**, chọn `pulse`, nhấn **K** rồi **Enter**. Mốc nằm ở 0,5 giây. Với âm thanh của bạn, dùng mã bản ghi mà lệnh `prepare` in ra. Mã và độ dài phải khớp khi bạn [nhập dự đoán](../6-reference/5-result-files.md). Để chạy suy luận ngay trong app, [đóng gói mô hình ONNX hoặc TFLite nhận dạng sóng](../6-reference/6-detector-packages.md) hoặc [viết adapter Python](3-python-adapters.md).

## Một bộ phát hiện cần có gì

Bộ phát hiện theo [giao diện Detector](../../../src/rsed/sdk/contracts.py) khi có `info`, `predict` và `close`. Bạn không cần kế thừa lớp nào.

- **Định danh.** Giữ nguyên `id` giữa các phiên bản, đổi `version` khi phát hành và dùng một mã nhận dạng tạo lại được từ các tệp và cấu hình ảnh hưởng đến dự đoán. Ví dụ trên dùng hằng số vì thuật toán cố định. Khai báo các nhãn không trùng nhau theo thứ tự điểm. Chỉ khai báo môi trường khi bộ phát hiện phân biệt chúng.
- **Âm thanh.** Phía gọi đưa vào PCM 16 bit có dấu, không rỗng, đúng tần số và số kênh đã khai báo. [Audio](../../../src/rsed/sdk/audio.py) cho một mảng NumPy chỉ đọc, kích thước `(số mẫu, số kênh)`. Mảng một chiều trở thành mono. Không thay đổi vùng nhớ trong lúc gọi. Adapter phải sao chép dữ liệu nếu muốn giữ lại. Phía gọi lo việc giải mã, đổi tần số và đổi số kênh.
- **Thời gian.** Mỗi phát hiện gồm khoảng `[start_s, end_s)` tính bằng giây từ mẫu đầu tiên của bản ghi. Các sự kiện có thể chồng lên nhau. Dùng `alert_s` cho thời điểm cảnh báo xuất hiện. Giới hạn gồm cả phần mô hình tự thêm ở cuối. Ví dụ, một đoạn một giây được thêm cho đủ hai giây có thể tạo cảnh báo ở giây thứ hai. Giữ độ dài thật của âm thanh để phát lại.
- **Kết quả.** Trả về `Prediction()` khi không phát hiện gì. Mỗi sự kiện dùng một nhãn đã khai báo. Sự kiện và cửa sổ dùng một môi trường đã khai báo, hoặc `None` khi không có môi trường. Điểm là tùy chọn và phải hữu hạn. Ghi ý nghĩa của điểm vào `score_kind`, mặc định là `raw`. Logit và xác suất cần cách đọc khác nhau.
- **Vòng đời.** `predict_once` quản lý đối tượng bạn đưa vào, kiểm tra định dạng đầu vào và đầu ra, rồi luôn đóng đối tượng, kể cả khi có lỗi. Để dùng lại, gọi `predict` riêng cho từng bản ghi, gọi `validate_prediction` với số mẫu và đóng trong khối `finally`. Việc đóng nhiều lần phải an toàn.
- **Hủy.** Phía gọi giữ một tín hiệu tùy chọn, ví dụ `threading.Event`. Gọi `check_cancelled(cancel)` giữa các đoạn hoặc các lô. Để `InterruptedError` đi tiếp và bỏ kết quả chưa xong. `predict_once` cũng kiểm tra trước và sau khi suy luận.

### Cửa sổ và xử lý từng đoạn

Bỏ trống `windowing` nếu bộ phát hiện không có cửa sổ cố định. Nếu có, dùng `Windowing(window_frames, hop_frames, tail)` với đơn vị là khung ở tần số đã khai báo. Một khung gồm một mẫu của mỗi kênh. `hop_frames` là khoảng cách giữa hai lần bắt đầu cửa sổ. Giá trị này phải lớn hơn 0 và không dài hơn cửa sổ.

| Cách xử lý cửa sổ cuối | Hành vi | Vị trí bắt đầu với 7 khung, cửa sổ 4, bước 2 |
|---|---|---|
| `ALIGN_END` | Căn cửa sổ đầy đủ cuối cùng vào cuối bản ghi. Chỉ thêm im lặng cho đoạn ngắn hơn một cửa sổ. | 0, 2, 3 |
| `PAD` | Nếu còn khung chưa xử lý, thêm một cửa sổ ở bước tiếp theo với im lặng ở bên phải. | 0, 2, 4 |
| `DROP` | Chỉ dùng các cửa sổ đầy đủ theo bước. | 0, 2 |

Không cách nào thêm cửa sổ cho một luồng rỗng. Mọi khả năng đều là tùy chọn.

- `STREAMING` cần `open_stream()`. Đưa vào các đoạn liên tiếp đúng định dạng đã khai báo. Mỗi lần `push` chỉ trả về kết quả vừa chốt, theo thời gian của bản ghi. Kiểm tra với tổng số khung và `final=False`. Gọi `finish` một lần để xử lý phần cuối và kiểm tra với `final=True`. Sau khi xong hoặc bị hủy, `reset` xóa âm thanh đang giữ, lịch sử quyết định và đồng hồ trước khi dùng lại. Đóng luồng trước khi đóng bộ phát hiện.
- `WINDOW_SCORES` cho phép mỗi cửa sổ trả về một giá trị hữu hạn cho mỗi nhãn. `EVIDENCE` cho phép sự kiện có phần giải thích.
- `CALIBRATION` và `EMBEDDED` chỉ khai báo rằng có hỗ trợ. Việc triển khai và hiệu chỉnh cần công cụ riêng.

## Xử lý bản ghi theo từng đoạn

Dùng luồng khi âm thanh đến từng đoạn. Ví dụ này chia mẫu có sẵn thành các khối khoảng nửa giây. Lần gọi cuối lấy các cảnh báo còn đang diễn ra khi bản ghi kết thúc.

```python
from contextlib import closing
from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES
from rsed.sdk import Audio

sample = SAMPLES["glass_break"]
with closing(load_builtin()) as detector, closing(detector.open_stream()) as stream:
    rate = detector.info.audio.sample_rate
    samples = to_int16(load_audio(sample, rate))
    step = rate // 2
    events = []
    for i in range(0, len(samples), step):
        update = stream.push(Audio(samples[i:i + step], rate))
        events.extend(update.events)
    events.extend(stream.finish().events)
    print([(e.profile, e.label, e.alert_s) for e in events])
```

Để phản hồi ngay, đọc `update.windows`. Mỗi cửa sổ của mô hình có sẵn ghi các nhãn đang báo trong `fired` và cho biết có cảnh báo mới trong `onset`. Nhiều cửa sổ có thể thuộc một sự kiện, nên `update.events` chỉ báo sự kiện khi đã biết thời điểm kết thúc.

## Trang liên quan

[Xem hoặc xuất dự đoán](../6-reference/5-result-files.md) · [Kiểm thử thay đổi của bộ phát hiện](4-tests.md#tạo-lại-kết-quả-tham-chiếu) · [Các kiểu dữ liệu Python](../../../src/rsed/sdk)

---

**Trang trước:** [Cấu trúc mã nguồn](1-source-structure.md) · **Trang tiếp theo:** [Adapter Python](3-python-adapters.md)
