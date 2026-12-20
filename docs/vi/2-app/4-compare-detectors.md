# So sánh hai mô hình

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 4 trên 6 · [English](../../en/2-app/4-compare-detectors.md)

## Bước 1. Chọn hai mô hình để so sánh

Tab **So sánh** cho biết mô hình B bắt thêm hoặc bỏ sót gì so với mô hình A. Bạn chỉ cần các bản ghi ở tab 3. Nếu chưa có bản ghi, app dùng ba mẫu có sẵn.

Các hình từ bước 1 đến bước 3 dùng một dự án mới với ba mẫu đó. Số liệu của bạn sẽ khác nếu tab 3 có các bản ghi khác.

Nhấn **7**.

![Tab So sánh với các nút chọn A, B, môi trường và nút So sánh](../../images/vi/compare-open.png)

1. Tab **7 So sánh**.
2. Nhấn **A** để chọn mô hình làm mốc.
3. Nhấn **B** để chọn mô hình cần thử.
4. Nhấn **P** để đổi môi trường.
5. Nhấn **R** để so sánh.
6. Dòng này cho biết dự án, số bản ghi ở tab 3 và bao nhiêu bản ghi đã có kết quả của cả A và B.

Khi nhấn **A** hoặc **B**, app mở danh sách mô hình và các kết quả đã lưu.

![Danh sách mô hình để làm mốc so sánh](../../images/vi/compare-choose.png)

1. Chọn một dòng rồi nhấn **Enter**. Ví dụ này dùng `tyto_3.6` làm A và `strix_4.0` làm B.

Nếu một mô hình chưa chạy trên các bản ghi, app hỏi trước khi chạy.

![Hộp hỏi chạy các bản ghi còn thiếu](../../images/vi/compare-run.png)

1. Hai mô hình và số bản ghi.
2. Bấm **Chạy và so sánh**.

### Chọn bản ghi

App so sánh trên mọi bản ghi mà cả hai mô hình đều có. Nếu chỉ muốn dùng một số bản ghi, nhấn **N**.

![Danh sách bản ghi với ba bản ghi đã chọn](../../images/vi/compare-recordings.png)

1. Nhấn **Space** để chọn hoặc bỏ chọn một bản ghi. Dấu **A** và **B** cho biết mô hình nào đã có kết quả của bản ghi đó.
2. Nhấn **A** để chọn mọi bản ghi, hoặc bỏ chọn tất cả.
3. Nhấn **Enter** để xong. Nếu còn thiếu kết quả, app đề nghị chạy khi bạn nhấn **R**.

Sau đó nút **N** ghi số bản ghi bạn đã chọn.

## Bước 2. Đọc kết quả so sánh

![Kết quả so sánh tyto_3.6 với strix_4.0 trên ba mẫu](../../images/vi/compare-result.png)

1. Điểm của A, điểm của B và chênh lệch. Chênh lệch là B trừ A. Số dương nghĩa là B cao hơn.
2. Số bản ghi và số thay đổi.
3. Mỗi dòng là một thay đổi. **Mới phát hiện** nghĩa là B bắt được còn A bỏ sót. **Mới bỏ sót** là ngược lại. Hai cột cuối ghi giây mà A và B báo.
4. **F Bộ lọc** chỉ hiện một loại thay đổi.
5. **X Xuất tệp** lưu kết quả thành CSV và JSON.

Nhấn **I** để xem điểm của từng loại âm thanh.

![Bảng điểm theo loại âm của hai mô hình](../../images/vi/compare-sounds.png)

1. Với kính vỡ, A tìm được 0% và B tìm được 100% số sự kiện. Dấu gạch nghĩa là không có dữ liệu để tính.

Ba mẫu này chỉ để làm quen với màn hình. Đừng kết luận về hai mô hình từ ba sự kiện.

## Bước 3. Nghe chỗ hai mô hình khác nhau

Chọn một dòng rồi nhấn **Enter**.

![Dòng thời gian với nhãn gốc, kết quả của A và kết quả của B](../../images/vi/compare-listen.png)

1. Dạng sóng, nhãn gốc, kết quả của A và kết quả của B trên cùng một trục thời gian.
2. Nhấn **Space** để nghe quanh mốc đang chọn.
3. Nhấn **A** để nghe lúc A báo. Nút này mờ khi A không báo.
4. Nhấn **B** để nghe lúc B báo.

Nhấn **→** để sang thay đổi tiếp theo. Nhấn **Esc** để đóng.

## Bước 4. So điểm của một thư mục

Dùng bước này khi bạn đã chấm hai mô hình trên cùng một thư mục, theo trang [Chấm điểm một thư mục âm thanh](3-score-a-folder.md). Ở tab 7, nhấn **F5** rồi nhấn **S**.

![Tab So sánh với hai lần chấm của thư mục am-thanh](../../images/vi/compare-folders.png)

1. **S** ghi nguồn dữ liệu. Phím này đổi giữa **Bản ghi ở tab 3** và **Điểm bộ dữ liệu**.
2. **N** ghi tên bộ dữ liệu và số tệp. Nhấn phím này để chọn một thư mục khác mà bạn đã chấm điểm.
3. Nhấn **A** để chọn lần chấm thứ nhất.
4. Nhấn **B** để chọn lần chấm thứ hai.
5. Nhấn **R** để so sánh.

Hai lần chấm phải dùng cùng âm thanh và cùng nhãn. Nếu A và B thuộc hai bộ dữ liệu khác nhau, dòng phía trên kết quả ghi tên cả hai, và app không hiện chênh lệch. Cách này chỉ so tổng điểm. Để nghe từng thay đổi, thêm tệp vào tab 3 và làm lại từ bước 1.

Các phần sau giải thích các lựa chọn khác và cách tính điểm. [Danh sách phím](../6-reference/1-app-pages-and-keys.md#7-so-sánh) có mọi phím.

## Đổi cách so sánh

- Nhấn **P** để chọn môi trường chung cho hai mô hình.
- Nhấn **C** để yêu cầu đúng loại âm hoặc chấp nhận mọi loại.
- Nhấn **T** để chỉ tính cảnh báo trong 5 giây sau khi sự kiện bắt đầu, hoặc ở mọi thời điểm.
- Để so PC với ESP32, chọn dòng **PC** làm A và dòng **ESP32** của cùng mô hình làm B.
- Nhấn **O** để xem bản ghi nào được tính, bản ghi nào thiếu và lý do. Nếu hai lần chạy đều đo thời gian và bộ nhớ, hộp này cũng hiện trung vị.

RSED so sánh trên các bản ghi mà cả hai mô hình đều có. RSED tính chênh lệch trước khi làm tròn.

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

## Đọc số đo hiệu năng

RSED đo thời gian dự đoán của từng bản ghi, gồm cả lúc đọc đặc trưng đã lưu. Hệ số thời gian thực (RTF) bằng thời gian xử lý chia cho thời lượng âm thanh. RTF 0,1 nghĩa là cứ 10 giây âm thanh cần 1 giây xử lý. Khi hai lần chạy dùng bộ nhớ đệm khác nhau, hãy chạy lại cả hai trước khi so tốc độ.

Trên Windows và Linux, RSED lấy mẫu RAM của cả tiến trình (RSS) mỗi 20 mili giây. Giá trị cao nhất có thể bỏ qua các đỉnh ngắn và không gồm tiến trình con. Với ESP32, thời gian truyền và chạy qua USB được tách khỏi thời gian tính toán trên bo mạch. Nếu firmware cung cấp số liệu, RSED hiển thị cả vùng nhớ dành cho tensor.

## Cách tính điểm

RSED chỉ tính điểm trên các bản ghi chung có nhãn và cách quy đổi tương thích, với phiên bản mô hình nhất quán ở mỗi bên. Nếu không có môi trường chung, nhấn **K** trong tab Bản ghi để xem các kết quả trên cùng dòng thời gian. Với điểm nhập từ tệp, RSED ẩn chênh lệch nếu không đối chiếu được tập bản ghi hoặc quy tắc tính điểm.

- **Theo quyết định từng cửa sổ** dùng quy tắc của bộ đánh giá Strix. Khi tính precision, RSED ưu tiên đánh giá của người nghe và suy ra các cảnh báo còn lại từ nhãn gốc. Nên nghe lại các cảnh báo bị coi là sai, nhất là khi nhãn chưa đầy đủ.
- **Trùng khoảng thời gian** áp dụng cho cả hai bên khi có kết quả theo định dạng trao đổi. Mỗi dự đoán chỉ ghép với một sự kiện có thời gian giao nhau. Giới hạn 5 giây áp dụng cho recall. Precision vẫn xét toàn bộ khoảng thời gian.

---

**Trang trước:** [Chấm điểm một thư mục âm thanh](3-score-a-folder.md) · **Trang tiếp theo:** [Nghe trực tiếp bằng mic](5-live-listening.md)
