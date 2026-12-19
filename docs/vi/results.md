# Kết quả đã lưu của mô hình · v1

[English](../en/results.md)

Một lần chạy chứa dự đoán của một mô hình cho một bản ghi. Để xem dự đoán từ công cụ khác, nhập danh sách sự kiện cùng với âm thanh. Bạn có thể [thử cặp tệp WAV và JSON có sẵn](detector-examples.md#xem-sự-kiện-mà-không-cài-mô-hình) mà không cần cài mô hình.

## Xem một lần chạy

1. Làm theo [hướng dẫn cài Desktop](README.md#bắt-đầu-nhanh) và mở `rsed tui`.
2. Nhấn **3** để mở **Bản ghi**. Nếu âm thanh chưa có trong danh sách, nhấn **A** để thêm.
3. Chọn bản ghi và nhấn **K** để mở **Kết quả đã lưu**. Tiêu đề cho biết mã bản ghi cần dùng trong tệp JSON.
4. Nhấn **A** trong hộp này để nhập [tệp JSON](#tệp-ví-dụ). Nhấn **Enter** để xem.

Kết quả Strix đã có tự hiện trong danh sách. Việc xem hoặc nhập kết quả không thay đổi tệp gốc và mô hình đang dùng.

| Phím | Thao tác |
|---|---|
| A | Dán đường dẫn của một tệp JSON v1. |
| Enter hoặc B | Hiện lần chạy đang chọn, hoặc mọi lần chạy trên cùng dòng thời gian. |
| ← → hoặc P | Chuyển giữa các mốc, hoặc lần lượt xem các kết quả cùng thời điểm và cùng loại. |
| Space hoặc W | Nghe quanh mốc, hoặc mở phổ và danh sách sự kiện chỉ để xem. |
| X | Xuất CSV của lần chạy đang chọn, mỗi sự kiện một dòng. |
| E | Chấm lần chạy đang chọn theo các nhãn phù hợp. |

## Cách tính điểm

Nhấn **E** để so dự đoán với nhãn. Mô hình phải khai báo mọi mã lớp có trong nhãn, trừ `other`.

RSED chấm riêng từng môi trường. RSED xét các dự đoán theo thứ tự thời điểm kết thúc. Mỗi dự đoán khớp với nhãn chưa dùng, cùng lớp, có phần chồng lên nhau lớn hơn 0 và kết thúc sớm nhất. Hai khoảng chỉ chạm nhau ở một đầu thì không tính là chồng lên nhau.

Ví dụ, nếu hai dự đoán `chirp` cùng chồng lên một nhãn `chirp`, chỉ một dự đoán được tính là khớp. Precision là 1/2, tức số dự đoán khớp chia cho tổng số dự đoán. Recall là 1/1, tức số nhãn khớp chia cho tổng số nhãn. F1 là trung bình điều hòa của hai số này, khoảng 0,67.

[Điểm của Strix](README.md#kết-quả-của-strix-40) dùng quyết định của từng cửa sổ và đánh giá từng cảnh báo. Chỉ so hai điểm khi bản ghi và quy tắc khớp giống nhau.

## Tệp ví dụ

Bắt đầu với một tệp dài mười giây tên `garden.wav`. Chạy lệnh sau một lần. Nếu bạn đã chuẩn bị bản ghi, bỏ qua bước này.

```text
rsed real-life prepare garden.wav
```

Lưu ví dụ sau thành `birds.json`. Đối chiếu mã bản ghi và độ dài với tệp `meta.json` của bản ghi. Cả hai giá trị phải khớp.

```json
{
  "result_version": 1,
  "time_unit": "seconds",
  "recording": {"id": "garden", "duration_s": 10},
  "detector": {"id": "birds", "version": "1.2", "fingerprint": "example-weights-v2"},
  "runtime": "ONNX Runtime",
  "hardware": "CPU",
  "classes": ["chirp", "whistle"],
  "profiles": ["outside"],
  "score_kind": "logit",
  "events": [
    {"label": "chirp", "profile": "outside", "start_s": 2, "end_s": 3.5, "score": 4.1},
    {"label": "whistle", "profile": "outside", "start_s": 6, "end_s": 8, "alert_s": 6.5}
  ]
}
```

Nhập dự đoán từ cùng thư mục làm việc.

```text
rsed real-life import-results garden birds.json
```

Lệnh nhập in ra một đường dẫn trong `predictions/<id>/`. Nội dung JSON giống nhau cho cùng tên tệp. Để xuất các sự kiện đã nhập, thay `FILE.json` bằng tên tệp trong đường dẫn đó.

```text
rsed real-life export-results garden FILE.json --out birds.csv
```

Tệp CSV có một dòng cho `chirp` và một dòng cho `whistle`.

Nếu bạn cũng chạy Strix 4.0 trên `garden`, xuất lần chạy đó bằng tên tệp gốc.

```text
rsed real-life export-results garden model_strix_4.0.json --out alerts.csv
```

## Quy tắc định dạng

- Dùng [cách tính thời gian và quy tắc cửa sổ của SDK](detector-api.md#cửa-sổ-và-xử-lý-từng-đoạn). Thời gian là số giây hữu hạn tính từ mẫu đầu tiên của bản ghi. Mỗi khoảng có độ dài lớn hơn 0. Mốc dùng `alert_s` nếu có, nếu không thì dùng `start_s`. Âm thanh dừng phát ở cuối thật của bản ghi.
- `classes` ghi các mã lớp không trùng nhau theo thứ tự điểm. Bỏ `profiles` và mọi trường `profile` nếu mô hình không có môi trường. Dùng danh sách `events` rỗng khi lần chạy không phát hiện gì.
- Điểm của sự kiện và `evidence`, tức danh sách giải thích, là tùy chọn. `score_kind` mô tả loại điểm, gồm `raw` cho giá trị chưa chuẩn hóa. Xác suất phải nằm trong [0, 1].
- Trường tùy chọn `windows` có `start_s`, `end_s`, `profile` nếu cần và `values` với một điểm cho mỗi lớp. Trường tùy chọn `windowing` ghi `sample_rate`, `channels`, `window_frames`, `hop_frames` và `tail` là `align_end`, `pad` hoặc `drop`. Trường tùy chọn `performance` ghép tên phép đo kèm đơn vị với một số.

### Python và tính tương thích của tệp

Adapter Python có thể gọi `rsed.recordings.results.result_document(info, prediction, slug, duration, runtime=..., hardware=...)`.

Tệp mới của RSED giữ các mảng cửa sổ, mặt nạ quyết định và vết tính điểm bên cạnh các trường dùng chung. Sự kiện nhiều nhãn dùng chung khoảng thời gian và thời điểm báo gốc. Tệp cũ chỉ được chuyển đổi trong bộ nhớ. Các phần mở rộng v1 chưa biết được giữ lại khi nhập. RSED từ chối phiên bản không hỗ trợ trước khi lưu.
