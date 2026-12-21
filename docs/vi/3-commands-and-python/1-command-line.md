# Dùng lệnh rsed

[Tài liệu](../README.md) › Phần 3. Lệnh và Python › Trang 1 trên 2 · [English](../../en/3-commands-and-python/1-command-line.md)

Chạy các lệnh trong terminal đã kích hoạt môi trường ở phần cài đặt. Thêm `--help` sau một lệnh để xem mọi tùy chọn.

Để đọc phần trợ giúp bằng tiếng Việt, chạy lệnh sau một lần. RSED nhớ lựa chọn này và app cũng mở bằng tiếng Việt.

```text
rsed language vi
```

Tên lệnh, tên tùy chọn, kết quả và thông báo lỗi vẫn là tiếng Anh. Chạy `rsed language en` để đổi lại.

Trang này dùng thư mục `am-thanh` đã tạo ở [Cảnh báo đầu tiên](../1-get-started/3-first-detection.md#bước-6-chuẩn-bị-một-thư-mục-âm-thanh-để-test). [Danh sách lệnh](../6-reference/2-commands.md) mô tả mọi lệnh.

## Bước 1. Xem các mô hình

```text
rsed detectors
```

```text
Detector ID          Backbone  Features  Profiles
bubo_3.5             mn05           263  home, hospital
strix_3.5            mn04           215  home, hospital
strix_3.6            mn04           221  home, hospital
strix_3.7_quiet      mn04           223  home
strix_3.8            mn04           221  home, hospital
strix_4.0            mn04           221  home, hospital  (default)
tyto_3.5             mn02           118  home, hospital
tyto_3.6             mn02            54  home, hospital
```

## Bước 2. Test một tệp

```text
rsed detect am-thanh/glass_break.mp3
rsed detect am-thanh/glass_break.mp3 --model tyto_3.6
```

Lệnh này không lưu gì. Thêm `--json` để lấy điểm của từng cửa sổ. Để giữ kết quả, ghi phần in ra vào một tệp.

```bash
rsed detect am-thanh/glass_break.mp3 --json > ket-qua.json
```

## Bước 3. Chấm điểm một thư mục

```text
rsed benchmark run am-thanh
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  5 alerts, 600.0 per hour  ·  found 1/1 events  ·  precision 100%
```

`found 1/1 events` nghĩa là mô hình tìm được 1 trên 1 sự kiện có nhãn. Kết quả cũng hiện ở tab 4 của app. Chạy `rsed benchmark list` để xem lại các lần chạy. RSED lưu mỗi lần chạy thành một tệp trong `benchmarks/datasets/` của [thư mục dự án](../6-reference/4-saved-files.md).

## Bước 4. Lưu bản ghi và xem trên trình duyệt

1. Đưa mẫu kính vỡ và nhãn của mẫu vào RSED.

```text
rsed real-life prepare --sample glass_break --parts 1
```

Với tệp của bạn, thay `--sample glass_break` bằng đường dẫn tệp. Lệnh in ra thư mục của bản ghi. Tên thư mục cuối là mã bản ghi, dùng trong các lệnh sau.

2. Chạy mô hình và lưu kết quả.

```text
rsed real-life run glass_break
```

```text
glass_break: home 1 alerts, hospital 1 alerts
```

3. Mở trang nghe và gắn nhãn. Mở địa chỉ mà lệnh in ra trong trình duyệt. Nhấn **Ctrl+C** trong terminal để dừng.

```text
rsed review real-life
```

## Bước 5. Chấm điểm và so sánh trên các bản ghi đã lưu

Mẫu có sẵn đã có nhãn. Với tệp của bạn, gắn nhãn các sự kiện ở bước 4 trước khi chấm điểm.

```text
rsed real-life eval
rsed real-life run glass_break --model tyto_3.6
rsed real-life compare strix_4.0 tyto_3.6
```

Lệnh `compare` lấy mô hình đầu làm A và mô hình sau làm B, giống [tab So sánh](../2-app/4-compare-detectors.md#bước-1-chọn-hai-mô-hình-để-so-sánh). Lệnh in recall, precision và F1 của hai mô hình trên cùng bản ghi. Dòng cuối là thư mục chứa kết quả.

```text
rsed real-life compare --list-runs
rsed real-life compare strix_4.0 tyto_3.6 --profile hospital --export
```

Lệnh đầu liệt kê các kết quả so sánh được. `--export` ghi thêm tệp CSV và JSON.

## Bước 6. Test trực tiếp bằng mic

```text
rsed listen --list
rsed listen --mic 1 --save alerts
```

Lệnh đầu in danh sách mic. Lệnh sau nghe từ mic số 1 và giữ âm thanh quanh mỗi cảnh báo. Mỗi cảnh báo hiện thành một dòng.

```text
21:41:41  glass_break  (3 s)
```

Nhấn **Ctrl+C** để dừng. Để dừng sau 60 giây, thêm `--seconds 60`. Để tắt báo chó sủa, thêm `--mute dog_bark`.

## Dùng bản ghi của bạn

Dừng máy chủ web bằng `Ctrl+C` trước. Trong WSL, tệp Windows `C:\Audio\clip.wav` có đường dẫn `/mnt/c/Audio/clip.wav`.

```bash
rsed real-life prepare "/path/to/clip.wav"
rsed real-life run clip --model strix_4.0
rsed review real-life
```

Dùng tên thư mục cuối cùng trong đường dẫn mà lệnh `prepare` in ra làm mã bản ghi (trong ví dụ này là `clip`). Để xử lý tất cả bản ghi đã chuẩn bị, chạy `rsed real-life run all`.

| Dữ liệu | Vị trí |
|---|---|
| Thời điểm cảnh báo và loại âm thanh | `predictions/clip/model_strix_4.0.json` |
| Đặc trưng mô hình đã lưu để dùng lại | `cache/clip/features_c_strix_4.0.npz` |
| Nhãn sự kiện và đánh giá cảnh báo của bạn | `annotations/clip.json` |
| Kết quả chấm mặc định | `benchmarks/strix_4.0/results.json` |

Các đường dẫn trên tính từ thư mục mà `rsed workspace current` hiển thị. Để sao chép dự án cũ, chạy `rsed workspace import OLD_RECORDINGS --labels OLD_LABELS`. Thay hai tên thư mục bằng đường dẫn thực tế. Lệnh giữ nguyên dữ liệu gốc và bỏ qua mã bản ghi đã có trong dự án.

Sau khi gắn nhãn sự kiện và đánh giá cảnh báo trên web, chạy `rsed real-life eval` để tính recall của sự kiện và precision của cảnh báo.

## Thêm tùy chọn khi so sánh

Dùng `--store NAME` để chọn dự án khác, `--agnostic` để chấp nhận mọi loại âm hoặc `--json` để đọc kết quả bằng chương trình. Đặt tên có khoảng trắng trong dấu ngoặc kép. Mỗi lần so sánh được lưu ở `comparisons/<id>/`. Nhấn **X** hoặc dùng `--export` để tạo thư mục mới chứa `metrics.csv`, `events.csv` và `comparison.json`. Các tệp này chứa mã bản ghi và thông tin duyệt. Âm thanh vẫn nằm trên máy.

---

**Trang trước:** [Sắp xếp dự án, hàng đợi và cài đặt](../2-app/6-workspaces-and-queue.md) · **Trang tiếp theo:** [Dùng RSED trong Python](2-python.md)
