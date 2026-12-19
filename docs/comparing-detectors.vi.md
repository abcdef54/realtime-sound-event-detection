# So sánh hai mô hình

[English](comparing-detectors.md) · [Cài đặt giao diện](../README.vi.md)

Để làm theo hình từng bước, đọc [bước 11 đến 14 của hướng dẫn test](huong-dan-test-local.md#bước-11-chọn-hai-mô-hình-để-so-sánh).

Mở **7 · So sánh** để thử hai mô hình có sẵn trên các bản ghi của bạn. Nếu dự án trống, RSED đề nghị chạy bộ mẫu. Bạn cũng có thể chọn kết quả đã lưu của các mô hình khác.

1. Nhấn **F5** để tìm kết quả vừa chạy. Muốn tính điểm, hãy gán nhãn sự kiện trong giao diện web.
2. Nhấn **A** chọn mô hình làm mốc, **B** chọn ứng viên. Để so sánh PC với ESP32, chọn hai dòng **PC** và **ESP32** của cùng mô hình. PC tính chênh lệch từ kết quả đã lưu.
3. Nhấn **P** chọn môi trường chung. Dùng **C** để yêu cầu đúng loại âm hoặc chấp nhận mọi loại. Dùng **T** để giới hạn trong 5 giây từ lúc âm thanh bắt đầu hoặc tính mọi thời điểm hợp lệ.
4. Nhấn **R**. Nếu hai mô hình chưa có kết quả trên cùng bản ghi, hãy xác nhận chạy phần còn thiếu trên PC. Nếu đã có, RSED so sánh trên các bản ghi chung. Chênh lệch là điểm B trừ điểm A trước khi làm tròn.

Nhấn **I** để xem recall, precision và F1 theo loại âm. Nhấn **O** để xem bản ghi đã tính điểm, bản ghi thiếu hoặc bị loại và lý do. Nếu hai bên cùng đo thời gian hoặc bộ nhớ, bảng này cũng hiển thị trung vị của từng số đo.

## Đánh giá trên một thư mục âm thanh

1. Mở **4 · Đánh giá** rồi nhấn **D**. Dán đường dẫn và nhấn **Enter**, hoặc duyệt đến thư mục rồi bấm **Chọn thư mục này**.
2. Chọn mô hình và kiểm tra số tệp. Bấm **Chạy trên PC** hoặc **Chạy trên ESP32** với firmware phù hợp. Nhấn **Esc** nếu muốn dừng.
3. Nhấn **H** để xem lại kết quả. Chọn **Chạy mô hình khác** để quét lại cùng thư mục.
4. Để so sánh kết quả đã lưu, mở **7 · So sánh** và nhấn **S**. Dùng **A** và **B** chọn hai lần chạy rồi nhấn **R**.

RSED tìm tệp WAV, FLAC, MP3, Ogg, Opus và AIFF trong cả thư mục con. Với CochlScene, chọn thư mục chứa tệp ZIP cùng các phần của nó. Chọn tập Train, Val hoặc Test. Nhãn bối cảnh chỉ mô tả môi trường nên chưa đủ để xác minh từng cảnh báo.

Để chấm điểm, đặt tệp JSON cạnh mỗi bản ghi đã gán nhãn. Ví dụ, lưu nội dung sau vào `clip.json` cạnh `clip.wav`. Dùng mã loại âm thanh của mô hình và ghi thời gian theo giây. [Trang định dạng nhãn](dinh-dang-nhan.md) ghi mọi quy tắc.

```json
{"events": [{"hazard": "dog_bark", "start": 1.2, "end": 3.5}]}
```

Dùng `{"events": []}` khi đã xác minh bản ghi không có sự kiện. Với bản ghi chưa kiểm tra, bỏ qua tệp JSON. RSED tính Recall, Precision và F1 trên các tệp có nhãn. Mọi tệp đều góp vào số cảnh báo mỗi giờ, trung vị thời gian suy luận và bộ nhớ. Số cảnh báo gồm cả những cảnh báo chưa xác minh.

Sau mỗi lần chạy hoàn tất, RSED lưu bảng tổng hợp và đường dẫn nguồn ở `benchmarks/datasets/` trong dự án. RSED kiểm tra âm thanh và nhãn trước khi tính chênh lệch điểm. Để xem từng cảnh báo, thêm bản ghi ở **3 · Bản ghi**.

## Chia sẻ điểm giữa các dự án

Trong tab **Đánh giá**, nhấn **F12** để lưu điểm vào `benchmarks/exports/`. Trong dự án nhận, nhấn **F11** để mở tệp. Khi có hai tệp, nhấn **S** trong tab **So sánh** để đổi nguồn. Bạn cũng có thể chạy các lệnh sau.

```sh
rsed benchmark export --model strix_4.0 --out scores.json
rsed benchmark import scores.json
rsed benchmark list
rsed real-life compare --imported --list-runs
```

Tệp JSON chứa mã và phiên bản mô hình, thiết bị, điểm tổng hợp, số đo hiệu năng và mã băm của âm thanh cùng nhãn. Tệp không chứa âm thanh, tên bản ghi, đường dẫn, ghi chú hay từng nhãn. RSED chỉ tính chênh lệch khi hai bên dùng cùng bộ bản ghi, nhãn và cách chấm.

## Đọc số đo hiệu năng

RSED đo thời gian dự đoán của từng bản ghi, gồm cả lúc đọc đặc trưng đã lưu. Hệ số thời gian thực (RTF) bằng thời gian xử lý chia cho thời lượng âm thanh. RTF 0,1 nghĩa là cứ 10 giây âm thanh cần 1 giây xử lý. Khi hai lần chạy dùng bộ nhớ đệm khác nhau, hãy chạy lại cả hai trước khi so tốc độ.

Trên Windows và Linux, RSED lấy mẫu RAM của cả tiến trình (RSS) mỗi 20 mili giây. Giá trị cao nhất có thể bỏ qua các đỉnh ngắn và không gồm tiến trình con. Với ESP32, thời gian truyền và chạy qua USB được tách khỏi thời gian tính toán trên bo mạch. Nếu firmware cung cấp số liệu, RSED hiển thị cả vùng nhớ dành cho tensor.

## Nghe và duyệt thay đổi

Nhấn **F** để xem số lượng và lọc các sự kiện mới phát hiện, mới bỏ sót, báo sớm hoặc muộn hơn, báo sai, chênh lệch giữa PC và bo mạch hoặc cả hai cùng bỏ sót. Một cảnh báo có thể thuộc nhiều nhóm. Nhấn **U** để duyệt tiếp các mục còn lại.

| Phím | Thao tác trên dòng thời gian |
|---|---|
| Enter từ bảng | Xem dạng sóng, nhãn gốc và kết quả A, B cùng lúc |
| Space | Nghe hoặc tạm dừng đoạn âm thanh tối đa 3 giây trước và sau mốc đã chọn |
| A / B | Nghe quanh thời điểm mô hình tương ứng phát cảnh báo |
| + / − | Phóng to hoặc thu nhỏ |
| ← / → hoặc N | Quay lại hoặc bỏ qua mà không đánh dấu đã duyệt |
| W | Mở trình xem trên web cho B, hoặc A nếu chỉ A phát hiện |
| D | Đánh dấu đã duyệt, giữ nguyên nhãn |
| E | Sửa loại âm của sự kiện gốc dùng chung cho cả hai mô hình |
| 1 / 2 / 3 | Với cảnh báo B chưa đánh giá ở chế độ từng cửa sổ, chọn đúng, sai loại âm hoặc báo sai |
| Esc | Quay lại bảng |

Ứng dụng hỏi trước khi lưu đánh giá hoặc sửa nhãn và giữ bản sao tệp nhãn ban đầu trong thư mục `original/` của lần so sánh. Nhấn **R** để tính lại điểm sau khi sửa. **H** mở kết quả cũ và tiến độ duyệt tương ứng. Bạn cần giữ bản ghi trên máy để nghe lại.

## Cách tính điểm

RSED chỉ tính điểm trên các bản ghi chung có nhãn và cách quy đổi tương thích, với phiên bản mô hình nhất quán ở mỗi bên. Nếu không có môi trường chung, nhấn **K** trong tab Bản ghi để xem các kết quả trên cùng dòng thời gian. Với điểm nhập từ tệp, RSED ẩn chênh lệch nếu không đối chiếu được tập bản ghi hoặc quy tắc tính điểm.

- **Theo quyết định từng cửa sổ** dùng quy tắc của bộ đánh giá Strix. Khi tính precision, RSED ưu tiên đánh giá của người nghe và suy ra các cảnh báo còn lại từ nhãn gốc. Nên nghe lại các cảnh báo bị coi là sai, nhất là khi nhãn chưa đầy đủ.
- **Trùng khoảng thời gian** áp dụng cho cả hai bên khi có kết quả theo định dạng trao đổi. Mỗi dự đoán chỉ ghép với một sự kiện có thời gian giao nhau. Giới hạn 5 giây áp dụng cho recall. Precision vẫn xét toàn bộ khoảng thời gian.

## Dòng lệnh và xuất kết quả

```sh
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break --model strix_3.8
rsed real-life run glass_break --model strix_4.0
rsed real-life compare --list-runs
rsed real-life compare strix_3.8 strix_4.0 --profile hospital --within-5s --export
```

Dùng `--store NAME` để chọn dự án khác, `--agnostic` để chấp nhận mọi loại âm hoặc `--json` để đọc kết quả bằng chương trình. Đặt tên có khoảng trắng trong dấu ngoặc kép. Mỗi lần so sánh được lưu ở `comparisons/<id>/`. Nhấn **X** hoặc dùng `--export` để tạo thư mục mới chứa `metrics.csv`, `events.csv` và `comparison.json`. Các tệp này chứa mã bản ghi và thông tin duyệt. Âm thanh vẫn nằm trên máy.
