# Cài và dùng mô hình của bạn

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 5 trên 6 · [English](../../en/5-custom-detectors/5-install-and-use.md)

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

![Hộp cài mô hình với đường dẫn của beeps.zip](../../images/vi/custom-install.png)

1. Dán đường dẫn của tệp ZIP và nhấn **Enter**.

Bỏ qua bước này nếu bạn đã cài bằng lệnh.

### Bước 2. Chọn mô hình

Chọn dòng của mô hình và nhấn **Enter**.

![Tab Mô hình với beeps đang được chọn](../../images/vi/custom-select.png)

1. Dấu ● chỉ mô hình đang dùng.
2. Phần này cho biết phiên bản, tần số lấy mẫu và các nhãn.

### Bước 3. Chạy trên một bản ghi

Nhấn **3**. Nhấn **A** để thêm tệp, chọn bản ghi rồi nhấn **R**.

![Tab Bản ghi với một cảnh báo Low beep](../../images/vi/custom-recording.png)

1. Bản ghi đang chọn.
2. **R Chạy trên PC**.
3. Cảnh báo của mô hình bạn.

### Bước 4. Chấm điểm

Nhấn **4**, nhấn **D** và chọn thư mục kiểm tra. Chọn mô hình của bạn rồi bấm **Chạy trên PC**. Xem hình của từng bước ở trang [Chấm điểm một thư mục âm thanh](../2-app/3-score-a-folder.md#bước-1-chọn-thư-mục-để-chấm-điểm).

![Tab Đánh giá với điểm của beeps](../../images/vi/custom-score.png)

1. Thư mục kiểm tra.
2. Số sự kiện tìm được, recall, precision và F1.
3. Số tệp có nhãn và tốc độ.

Để so hai phiên bản của mô hình, chấm cả hai trên cùng thư mục rồi làm theo [bước so sánh điểm của thư mục](../2-app/4-compare-detectors.md#bước-4-so-điểm-của-một-thư-mục).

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

## Thêm về gói mô hình trong app

1. [Cài RSED Desktop](../1-get-started/2-installation.md), mở `rsed tui` rồi nhấn **2** để mở **Mô hình**.
2. Nhấn **F7**. Dán đường dẫn của tệp ZIP hoặc thư mục rồi nhấn **Enter**, hoặc nhấn **↓** để duyệt. **Enter** mở thư mục và **Backspace** lên thư mục cha.
3. Với tệp ZIP, nhấn **Space** hoặc bấm chuột để chọn, rồi nhấn **Ctrl+Enter** hoặc bấm **Cài ZIP đã chọn**. Với thư mục, mở thư mục chứa `manifest.json` rồi chọn **Cài từ thư mục này**.
4. Chọn mô hình vừa cài và nhấn **Enter**. Nếu dòng đó ghi **Chỉ xem**, gói đã cài nhưng chưa chạy được. Nhấn **Enter** để xem lý do.
5. Nhấn **3**, chọn một bản ghi và nhấn **R**. Chọn một cảnh báo để xem chi tiết. **W** mở trang web và **X** xuất CSV.

Dùng **F6** để chạy hàng loạt. **F5** đọc lại danh sách mô hình sau khi bạn thay đổi bên ngoài app. **F8** hỏi trước khi gỡ một bản đã cài. Kết quả đã lưu vẫn nằm ở **Bản ghi → K**.

Gói nhận dạng sóng xử lý bản ghi trên PC. Dùng [tab 8](6-run-on-esp32.md#biết-các-giới-hạn) để đổi sang INT8 và tab 4 để thử trên bo với [Waveform v1](../7-development/7-waveform-firmware.md). Để nghe trực tiếp trong app, mô hình phải là bản INT8. Để phát lại trên ESP32, bo phải có firmware phù hợp.

## Chấm điểm các kết quả đã lưu

Ở tab **4**, nhấn **E** rồi nhấn **Enter** để xem điểm theo từng loại âm. Bản ghi cần ít nhất một sự kiện có nhãn khác `other`. Mọi nhãn đó phải thuộc mô hình đang chọn. Khi so sánh, dùng cùng bản ghi và cùng [quy tắc khớp khoảng thời gian](../6-reference/5-result-files.md#cách-tính-điểm).

---

**Trang trước:** [Viết mô hình bằng Python](4-python-detector.md) · **Trang tiếp theo:** [Chạy mô hình riêng trên ESP32](6-run-on-esp32.md)
