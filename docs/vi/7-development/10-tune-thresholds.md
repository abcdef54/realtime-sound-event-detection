# Tìm ngưỡng cho nơi của bạn

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 10 trên 10 · [English](../../en/7-development/10-tune-thresholds.md)

Chạy phần tìm ngưỡng của RSED trên bản ghi ở nơi của bạn. Kết quả là một bản sao của Strix 4.0 với ngưỡng mới. Mạng nơ-ron và các head không đổi. Trang [Hai môi trường và cách tune](../8-how-it-works/2-profiles-and-tuning.md) giải thích vì sao ngưỡng phụ thuộc vào nơi nghe.

Bạn cần RSED với cấu hình `desktop` và biết một ít Python.

## Bước 1. Thu âm thanh bình thường của nơi đó

Thu ít nhất 24 giờ bằng chính mic bạn sẽ dùng. Lưu âm thanh thành các tệp WAV, FLAC hoặc MP3, mỗi tệp dài tối đa một giờ, trong cùng một thư mục.

Nghe lại các đoạn đáng ngờ và bỏ những tệp có sự kiện thật, ví dụ tiếng hét hoặc còi hú. Phần tìm ngưỡng tính mọi cảnh báo là false positive, nên sự kiện thật sẽ làm ngưỡng cao quá mức.

**Đừng dùng bản ghi ngắn.** Giới hạn là 0,0625 false positive mỗi giờ cho từng âm và từng luật, tức một lần trong 16 giờ. Khi có ít âm thanh hơn, ngưỡng chỉ được đặt ngay trên điểm cao nhất đã nghe thấy. Trong một phép thử với 20 phút yên tĩnh, ngưỡng của tiếng hét giảm từ 0,97 xuống 0,07. Mô hình như vậy sẽ báo nhầm ngay khi nơi đó ồn hơn.

## Bước 2. Tìm ngưỡng

Lưu script này thành `tune.py`. Đổi `PROFILE` thành `hospital` nếu bạn muốn bắt đầu từ môi trường dành cho nơi đông người.

```python
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from rsed.adapters.features import int8_stream
from rsed.audio import find_audio_files, load_audio, tile_starts, to_int16
from rsed.detector import Detector, bundle_path
from rsed.detector.calibration import calibrate

MODEL, PROFILE, RATE = "strix_4.0", "home", 32000
detector = Detector.load(bundle_path(MODEL))
spec, site = detector.spec, detector.site(PROFILE)
window, hop = int(spec.window_seconds * RATE), int(spec.hop_seconds * RATE)

main, extra, row, hours = [], [], [], 0.0
for number, path in enumerate(find_audio_files(sys.argv[1])):
	pcm = to_int16(load_audio(path, RATE))
	a, b = int8_stream(detector, pcm, tile_starts(len(pcm), window, hop))
	main.append(a)
	extra.append(b)
	row.append(np.full(len(a), number))
	hours += len(pcm) / RATE / 3600
features = detector.features(np.concatenate(main), np.concatenate(extra), np.concatenate(row))

scores = detector.scores(features, site)
thresholds = {}
for column, key in enumerate(detector.keys):
	thresholds[key] = calibrate(scores[:, column], features.row, hours, spec.budget_per_hour, spec.rule(key))
tuned = replace(site, thresholds=thresholds)

for name, profile in ("before", site), ("after", tuned):
	print(f"{name:6} {detector.run(features, profile).onset.sum()} alerts in {hours:.2f} hours")
for key in detector.keys:
	print(f"{key:12} {site.thresholds[key][0]:.4f} -> {thresholds[key][0]:.4f}   {site.thresholds[key][1]:.2f} -> {thresholds[key][1]:.2f}")

folder = Path("strix_my_place")
shutil.copytree(bundle_path(MODEL), folder)
replace(spec, name="Strix 4.0 my place", sites={**spec.sites, PROFILE: tuned}).save(folder)
```

Chạy script với thư mục của bạn trong môi trường đã kích hoạt. Bản ghi 24 giờ mất khoảng 25 phút trên máy thử. Nếu thư mục `strix_my_place` đã có sẵn, script dừng ở cuối mà không lưu, nên hãy xóa hoặc đổi tên thư mục đó trước.

```text
python tune.py my-place
```

Đây là kết quả với 24 giờ từ ngôi nhà trong bộ dữ liệu SINS, vào ngày liền sau ngày dùng để tune Strix 4.0. Các tệp này có một độ lệch không đổi mà mic thông thường không có, nên phép thử trừ phần lệch đó trước.

```text
before 47 alerts in 23.97 hours
after  19 alerts in 23.97 hours
explosion    0.5000 -> 0.2340   -4.56 -> -5.31
glass_break  0.9206 -> 0.8951   8.39 -> 5.66
scream       0.9685 -> 0.9956   8.08 -> 13.28
alarm        0.9942 -> 0.9974   17.78 -> 20.69
baby_cry     0.9217 -> 0.9346   7.48 -> 7.59
siren        0.9899 -> 0.9991   8.93 -> 20.22
dog_bark     0.9749 -> 0.8417   13.71 -> 9.78
adult_cry    0.9821 -> 0.9902   12.08 -> 9.98
```

Cột số đầu là ngưỡng của luật k trên n, cột sau là ngưỡng của luật tích lũy. Giá trị `inf` nghĩa là luật tích lũy bị tắt cho âm đó.

Các hàm `one_window_threshold`, `primary_threshold`, `fallback_threshold` và `calibrate` trong [`calibration.py`](../../../src/rsed/detector/calibration.py) thực hiện việc tìm. Script không đổi cảnh báo sớm, mức dịch điểm của từng âm và hai mức gốc của tiếng nổ và pháo hoa. Trong 24 giờ, mỗi luật được báo tối đa một lần cho mỗi âm trong tám âm, tổng cộng là 16. Ba cảnh báo còn lại trong phép thử này là cảnh báo sớm của tiếng hét.

Để chấp nhận nhiều hoặc ít false positive hơn, thay `spec.budget_per_hour` trong script bằng giới hạn của bạn.

## Bước 3. Kiểm tra mô hình mới

Ngưỡng cao hơn bỏ sót nhiều sự kiện hơn. Ngưỡng thấp hơn báo nhầm nhiều hơn. Hãy thử mô hình mới trên bản ghi có sự kiện thật, và trên âm thanh bình thường mà bạn chưa dùng ở bước 2.

```python
from rsed.adapters.builtin import BuiltinDetector
from rsed.audio import load_audio, to_int16
from rsed.detector import Detector
from rsed.sdk import Audio

detector = BuiltinDetector(Detector.load("strix_my_place"))
pcm = to_int16(load_audio("recording.wav", 32000))
for event in detector.predict(Audio(pcm, 32000)).events:
	print(event.profile, event.label, event.alert_s)
```

## Bước 4. Dùng trong app hoặc trên bo

App liệt kê các mô hình nằm bên trong RSED. Nếu bạn cài từ mã nguồn, chép thư mục vào đó rồi mở lại app.

```bash
cp -r strix_my_place src/rsed/resources/detectors/
rsed detectors strix_my_place
```

App không có firmware biên dịch sẵn cho bản sao của bạn, nên bo cần một bản build bằng ESP-IDF. Tạo header chứa ngưỡng mới:

```bash
rsed build c-header strix_my_place
```

Sau đó làm theo phần [Tạo lại bản build tham chiếu](6-firmware.md#tạo-lại-bản-build-tham-chiếu), và dùng `strix_my_place` thay cho `strix_4.0` và `strix_4_0`.

---

**Trang trước:** [Chạy INT8 nhanh hơn trên x86](9-int8-on-x86.md) · **Trang tiếp theo:** [Từ âm thanh đến cảnh báo](../8-how-it-works/1-architecture.md)
