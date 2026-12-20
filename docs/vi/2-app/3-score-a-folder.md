# Chấm điểm một thư mục âm thanh

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 3 trên 6 · [English](../../en/2-app/3-score-a-folder.md)

Tab **4 Đánh giá** chạy mô hình trên mọi tệp trong một thư mục. Khi có [tệp nhãn](../6-reference/3-label-files.md), app còn tính mô hình tìm được bao nhiêu sự kiện và bao nhiêu cảnh báo là đúng. Trang này dùng thư mục `am-thanh` đã tạo ở [Cảnh báo đầu tiên](../1-get-started/3-first-detection.md#bước-6-chuẩn-bị-một-thư-mục-âm-thanh-để-test).

## Bước 1. Chọn thư mục để chấm điểm

Dùng bước này khi bạn có nhiều tệp. Để có recall, precision và F1, ít nhất một tệp phải có [tệp nhãn JSON](../6-reference/3-label-files.md) đi kèm. Nếu không có nhãn, app chỉ cho biết số cảnh báo và tốc độ. App chạy cả thư mục mà không chép âm thanh vào tab **Bản ghi**. Nhấn **4** rồi nhấn **D**.

![Hộp chọn thư mục dữ liệu âm thanh](../../images/vi/add-folder.png)

1. Dán đường dẫn thư mục và nhấn **Enter**.
2. Kiểm tra thư mục đang mở.
3. Bấm **Chọn thư mục này**.

## Bước 2. Chọn mô hình cần chấm

Chọn dòng của thư mục và nhấn **Enter**.

![Danh sách mô hình cho lần đánh giá](../../images/vi/score-detector.png)

1. Chọn mô hình rồi nhấn **Enter**.

## Bước 3. Chạy trên PC

![Hộp xác nhận ghi số tệp có nhãn và nút Chạy trên PC](../../images/vi/score-run.png)

1. Số tệp có nhãn. App chỉ tính điểm trên các tệp này.
2. Bấm **Chạy trên PC**.

## Bước 4. Đọc điểm

![Bảng điểm của thư mục am-thanh](../../images/vi/score-table.png)

1. Bộ dữ liệu vừa chạy.
2. **Ctrl+D** thêm một thư mục khác.
3. Điểm của lần chạy. Xem [cách đọc điểm](#đọc-điểm-đúng-cách).
4. Tổng thời lượng, số cảnh báo, tốc độ và số tệp có nhãn.

App lưu mỗi lần chạy. Nhấn **H** để xem lại các lần chạy cũ. Tại đó, **Chạy mô hình khác** chấm lại cùng thư mục. [Trang nơi lưu kết quả](../6-reference/4-saved-files.md) ghi rõ từng tệp được lưu.

## Đọc điểm đúng cách

| Số đo | Trả lời câu hỏi | Tốt hơn khi |
|---|---|---|
| Recall | Trong các sự kiện có nhãn, mô hình tìm được bao nhiêu? | Cao |
| Precision | Trong các cảnh báo trên tệp có nhãn, bao nhiêu là đúng? | Cao |
| F1 | Recall và precision cân bằng ra sao? | Cao |
| Cảnh báo mỗi giờ | App sẽ báo bao nhiêu lần trong một giờ, tính cả báo đúng? | Thấp trên âm thanh nền |

- Một lần test ngắn không nói lên độ chính xác. Ví dụ trên có 4 cảnh báo trong 30 giây vì mỗi tệp đều chứa một âm thanh cần báo. Vì vậy số 480 cảnh báo mỗi giờ không phải là tỷ lệ báo nhầm.
- Để đo báo nhầm, dùng nhiều giờ âm thanh nền ở nơi bạn sẽ đặt thiết bị.
- So hai mô hình trên cùng thư mục và cùng nhãn.

Điểm của Strix 4.0 trên dữ liệu lớn nằm ở trang [Mô hình và điểm số](../6-reference/7-detectors-and-scores.md#kết-quả-của-strix-40).

## Chọn cách đối chiếu cảnh báo với sự kiện

Điểm phụ thuộc vào hai lựa chọn. Nhấn **C** và **T** ở tab 4 để đổi.

| Lựa chọn | Ý nghĩa |
|---|---|
| Đúng loại (class-aware) | Cảnh báo phải đúng loại âm. Đây là mặc định |
| Mọi loại (class-agnostic) | Cảnh báo với loại âm nào cũng được tính |
| @any | Cảnh báo ở thời điểm nào trong sự kiện cũng được tính. Đây là mặc định |
| @5s | Cảnh báo phải đến trong 5 giây sau khi sự kiện bắt đầu |

- Nhấn **I** để xem điểm của từng loại âm.
- Một cảnh báo có nhiều loại âm được tính một lần cho mỗi loại. RSED đối chiếu từng loại với nhãn.
- Precision còn dùng các đánh giá cảnh báo của bạn trên trang web, nếu có.
- Dấu gạch ngang nghĩa là không có dữ liệu cho số đó.

## Âm thanh RSED đọc được

RSED đọc tệp WAV, FLAC, MP3, Ogg, Opus và AIFF trong thư mục và các thư mục con. Với bộ dữ liệu CochlScene, đọc [Dùng CochlScene](../6-reference/3-label-files.md#dùng-cochlscene).

## Chấm điểm các bản ghi ở tab 3

Nhấn **E** ở tab 4 để chấm các bản ghi bạn đã thêm và gắn nhãn. Trong dự án trống, **E** chạy ba mẫu có sẵn rồi chấm điểm. Nếu dự án chỉ có bản ghi mẫu, nhấn **Shift+E** để chạy cả ba.

## Chia sẻ điểm mà không kèm âm thanh

1. Nhấn **F12** để lưu điểm vào `benchmarks/exports/`.
2. Trên máy khác hoặc trong dự án khác, nhấn **F11** và mở tệp.
3. Khi đã nhập hai tệp, nhấn **S** ở tab 7 để so sánh.

Bạn cũng có thể dùng các lệnh sau.

```sh
rsed benchmark export --model strix_4.0 --out scores.json
rsed benchmark import scores.json
rsed benchmark list
rsed real-life compare --imported --list-runs
```

Tệp chứa mô hình, thiết bị, điểm tổng, tốc độ và mã băm của âm thanh cùng nhãn. Tệp không chứa âm thanh, tên bản ghi, đường dẫn, ghi chú hoặc từng nhãn. RSED chỉ so hai tệp khi bản ghi, nhãn và cách chấm giống nhau.

## Chạy thư mục trên ESP32

1. Cắm một bo đang chạy mô hình đó, theo trang [Cài mô hình lên bo](../4-esp32/2-install-a-detector.md).
2. Ở hộp cuối trước khi chạy, chọn **Kiểm tra ESP32**. RSED đọc firmware.
3. Chọn **Chạy trên ESP32**. Nút này chỉ dùng được khi bo đang chạy đúng mô hình đã chọn.

RSED gửi âm thanh qua USB và không nạp lại bo ở bước này. Nếu bạn đã đổi bo hoặc firmware, chọn **Kiểm tra lại ESP32**. Hãy thử một thư mục nhỏ trước khi chạy thư mục lớn.

---

**Trang trước:** [Xem lại cảnh báo và chia sẻ báo cáo](2-review-and-report.md) · **Trang tiếp theo:** [So sánh hai mô hình](4-compare-detectors.md)
