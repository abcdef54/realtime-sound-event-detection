# Tệp nhãn và thư mục dữ liệu

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 3 trên 10 · [English](../../en/6-reference/3-label-files.md)

Trang này mô tả thư mục âm thanh và tệp nhãn JSON mà RSED dùng để tính điểm. Tab **4 Đánh giá**, lệnh `rsed benchmark run` và hàm `scan` trong Python dùng chung định dạng này.

## Dữ liệu cần có để tính điểm

| Dữ liệu trong thư mục | RSED cho biết |
|---|---|
| Chỉ có âm thanh | Số cảnh báo, cảnh báo mỗi giờ, tốc độ và bộ nhớ |
| Âm thanh và tệp nhãn có sự kiện | Các số trên, cùng recall, precision và F1 |
| Âm thanh và tệp nhãn `{"events": []}` | Mọi cảnh báo trên tệp đó là báo sai, nên precision giảm |

Bạn không cần gán nhãn cho mọi tệp. RSED tính điểm trên các tệp có nhãn. Cảnh báo mỗi giờ tính trên mọi tệp.

## Cấu trúc thư mục

```text
am-thanh/
	glass_break.mp3
	glass_break.json
	nha-bep/
		clip_01.wav
		clip_01.json
		clip_02.wav
```

- Đặt tệp nhãn cạnh tệp âm thanh. Hai tệp có cùng tên và khác phần mở rộng.
- RSED đọc cả thư mục con. RSED bỏ qua tệp ẩn, thư mục ẩn và liên kết tượng trưng.
- Âm thanh có thể là `.wav`, `.flac`, `.ogg`, `.mp3`, `.aiff`, `.aif` hoặc `.opus`.
- Tần số lấy mẫu và số kênh có thể khác nhau. RSED tự đổi.
- Hai tệp âm thanh trong cùng thư mục không được trùng tên. Ví dụ, `clip.wav` và `clip.mp3` sẽ dùng chung `clip.json`, nên RSED báo lỗi.

Trong ví dụ trên, `clip_02.wav` chưa có nhãn. RSED vẫn chạy tệp này nhưng không tính điểm cho nó.

## Tệp nhãn JSON

```json
{
	"events": [
		{"hazard": "glass_break", "start": 4.5, "end": 7},
		{"hazard": "dog_bark", "start": 8.2, "end": 9.1}
	]
}
```

| Trường | Kiểu | Quy tắc |
|---|---|---|
| `events` | Danh sách | Bắt buộc. Mỗi phần tử là một sự kiện. |
| `hazard` | Chuỗi | Bắt buộc. Đúng một mã nhãn của mô hình, tối đa 200 ký tự. |
| `start` | Số | Bắt buộc. Giây bắt đầu, tính từ đầu tệp. Từ 0 trở lên. |
| `end` | Số | Bắt buộc. Giây kết thúc. Lớn hơn `start` và không vượt quá độ dài tệp. |

- Lưu tệp với mã hóa UTF-8.
- Viết thời gian là số, ví dụ `4.5`. Không viết `"4.5"`, `4,5` hoặc `0:04`.
- Hai sự kiện có thể chồng lên nhau.
- RSED bỏ qua các trường khác, ví dụ `note`.

### Tệp không có sự kiện và tệp chưa gán nhãn

- Đã nghe và chắc chắn không có âm thanh cần báo: ghi `{"events": []}`.
- Chưa nghe: không tạo tệp JSON.

Hai trường hợp này cho điểm khác nhau. Với `{"events": []}`, một cảnh báo được tính là báo sai.

## Mã nhãn

Chạy `rsed detectors strix_4.0` để xem mã nhãn của một mô hình. Các mô hình có sẵn dùng tám mã sau.

| Mã | Âm thanh | Mã | Âm thanh |
|---|---|---|---|
| `explosion` | Tiếng nổ | `baby_cry` | Trẻ khóc |
| `glass_break` | Kính vỡ | `siren` | Còi hú |
| `scream` | Tiếng hét | `dog_bark` | Chó sủa |
| `alarm` | Chuông báo động | `adult_cry` | Người lớn khóc hoặc rên |

- Mã phân biệt chữ hoa và chữ thường. `Glass Break` là mã sai.
- Dùng `other` để ghi chú một âm thanh khác. RSED không tính điểm cho nhãn này.
- Mô hình riêng có mã nhãn riêng. Các mã này nằm ở trường `labels` của [`manifest.json`](6-detector-packages.md#các-trường-của-manifestjson).

## Tạo tệp nhãn

### Viết bằng tay

1. Mở tệp âm thanh trong một chương trình có hiển thị thời gian, ví dụ Audacity.
2. Ghi lại giây bắt đầu và giây kết thúc của từng âm thanh cần báo.
3. Tạo tệp `.json` cùng tên bằng một trình soạn thảo văn bản.

### Gán nhãn trên trang web của RSED

1. Đưa tệp vào RSED và chạy mô hình.

	```text
	rsed real-life prepare am-thanh/glass_break.mp3 --parts 1
	rsed real-life run glass_break
	rsed review real-life
	```

2. Mở địa chỉ mà lệnh cuối in ra.
3. Nghe bản ghi. Nhấn **S** tại lúc âm thanh bắt đầu và **E** tại lúc kết thúc.
4. Chọn **Loại** rồi bấm **+ Thêm nhãn**.

RSED lưu nhãn ở `annotations/glass_break.json` trong [thư mục dự án](4-saved-files.md). Tệp này dùng cùng định dạng. Để chấm điểm cả thư mục, chép tệp đến cạnh tệp âm thanh.

### Tạo bằng Python

Dùng cách này khi bạn đã có thời gian của sự kiện trong bảng tính hoặc chương trình khác.

```python
import json
from pathlib import Path

folder = Path("du-lieu")
labels = {
	"clip_01.wav": [("glass_break", 4.5, 7), ("dog_bark", 8.2, 9.1)],
	"clip_02.wav": [],  # Đã nghe, không có âm thanh cần báo.
}
for name, events in labels.items():
	doc = {"events": [{"hazard": label, "start": start, "end": end} for label, start, end in events]}
	(folder / name).with_suffix(".json").write_text(json.dumps(doc), encoding="utf-8")
```

Thay `du-lieu`, tên tệp và thời gian bằng dữ liệu của bạn.

### Đổi từ nhãn của Audacity

Audacity xuất nhãn thành tệp `.txt`. Mỗi dòng gồm giây bắt đầu, giây kết thúc và tên nhãn, cách nhau bằng phím Tab.

1. Trong Audacity, đặt tên nhãn bằng mã nhãn của mô hình.
2. Xuất nhãn thành tệp `.txt` cùng tên với tệp âm thanh, trong thư mục `am-thanh`.
3. Chạy đoạn mã sau. Đoạn mã đã được thử với tệp viết tay theo định dạng này, chưa thử với tệp do Audacity xuất.

```python
import json
from pathlib import Path

for source in Path("am-thanh").glob("*.txt"):
	events = []
	for line in source.read_text(encoding="utf-8").splitlines():
		if not line.strip() or line.startswith("\\"):
			continue
		start, end, label = line.split("\t")
		events.append({"hazard": label.strip(), "start": float(start), "end": float(end)})
	source.with_suffix(".json").write_text(json.dumps({"events": events}, indent=2), encoding="utf-8")
```

## Kiểm tra thư mục

Chạy lệnh sau. Số ở cuối dòng đầu là số tệp có nhãn.

```text
rsed benchmark run am-thanh
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
```

Lệnh dừng ở tệp sai đầu tiên và in tên tệp.

| Bạn thấy | Nguyên nhân |
|---|---|
| `expected an events list` | Tệp JSON thiếu `events`, hoặc bắt đầu bằng `[` |
| `expected hazard and 0 ≤ start < end ≤ 10 s` | Thiếu trường, thời gian viết trong dấu ngoặc kép, hoặc thời gian vượt quá độ dài tệp |
| `invalid event` | Một phần tử của `events` không nằm trong `{}` |
| `Expecting value` hoặc `Expecting ',' delimiter` | Sai cú pháp JSON, ví dụ thiếu dấu phẩy hoặc dấu ngoặc |
| `Unknown annotation class` | Mã nhãn không thuộc mô hình đang chấm |
| `Two audio files share a label file` | Hai tệp âm thanh trùng tên. Đổi tên một tệp |
| `No supported audio files in this folder` | Thư mục không có tệp âm thanh được hỗ trợ |

## Cách RSED khớp cảnh báo với nhãn

- Mô hình có sẵn được chấm theo quyết định của từng cửa sổ 2 giây. Bạn có thể yêu cầu đúng loại âm hoặc chấp nhận mọi loại, và giới hạn trong 5 giây từ lúc âm thanh bắt đầu.
- Mô hình riêng được chấm theo khoảng thời gian. Một cảnh báo là đúng khi nó cùng loại và chồng lên khoảng của nhãn. Mỗi nhãn khớp với một cảnh báo.

Vì hai cách chấm khác nhau, không so trực tiếp điểm của mô hình riêng với điểm của mô hình có sẵn.

## Dùng CochlScene

Chọn thư mục chứa `CochlScene.zip` và các phần `.z01`, `.z02` của nó. Không cần giải nén. RSED hỏi bạn chọn phần `Train`, `Val` hoặc `Test`. Với lệnh, thêm `--split Test`.

CochlScene chỉ ghi bối cảnh, ví dụ quán cà phê. Bộ này không có thời gian của sự kiện, nên RSED chỉ cho biết số cảnh báo mỗi giờ.

---

**Trang trước:** [Lệnh và biến môi trường](2-commands.md) · **Trang tiếp theo:** [Nơi lưu kết quả](4-saved-files.md)
