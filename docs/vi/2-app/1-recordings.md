# Làm việc với bản ghi

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 1 trên 6 · [English](../../en/2-app/1-recordings.md)

Tab **3 Bản ghi** giữ âm thanh bạn thêm vào cùng kết quả của từng mô hình. Dùng tab này để xem kỹ vài tệp. Để chấm nhiều tệp cùng lúc, đọc [Chấm điểm một thư mục âm thanh](3-score-a-folder.md).

## Thêm âm thanh của bạn

Ở tab **3**, nhấn **A**.

![Hộp thêm tệp âm thanh với một tệp đã chọn](../../images/vi/add-files.png)

1. Dán đường dẫn của tệp hoặc thư mục vào đây. Bạn cũng có thể nhấn **↓** để duyệt.
2. Nhấn **Space** để chọn một hoặc nhiều tệp.
3. Nhấn **Ctrl+Enter** hoặc bấm **Thêm** để đưa các tệp đã chọn vào tab **Bản ghi**.
4. **Thêm thư mục** lấy mọi tệp trong thư mục đang mở.

Sau đó chọn bản ghi mới và nhấn **R** để chạy mô hình.

- Nếu terminal hỗ trợ, bạn có thể kéo tệp vào ô đường dẫn.
- **Backspace** đi lên thư mục cha.
- **Thêm thư mục** lấy cả các tệp trong thư mục con.
- Nếu trùng tên, RSED thêm hậu tố vào tên mới.

## Thêm một video

RSED lấy được âm thanh từ tệp MP4, MOV, MKV hoặc WebM. Việc này cần FFmpeg. Bạn có thể [cài bằng phím **F2**](../1-get-started/2-installation.md#thêm-ffmpeg-để-dùng-mic-và-nghe-âm-thanh).

1. Nhấn **A** và dán đường dẫn của video.
2. Nhấn **Y** để giữ video xem trước phát cùng âm thanh, hoặc **N** để chỉ giữ âm thanh. Lựa chọn này áp dụng cho mọi tệp bạn thêm trong cùng lần đó.

RSED dùng đường âm thanh đầu tiên. Tệp gốc của bạn không thay đổi.

### Thêm video sau

Bạn có thể thêm âm thanh trước rồi thêm video sau.

1. Chép video vào thư mục chứa tệp âm thanh gốc.
2. Đặt cùng tên với tệp âm thanh. Với `kitchen.wav`, dùng `kitchen.mp4`. MOV, MKV, WebM, M4V và AVI cũng được.
3. Chọn bản ghi ở tab 3 và nhấn **W**. Nếu trang web đang mở, tải lại trang.

Trang web hiện **Đang chuẩn bị video** trong lúc RSED chuẩn bị, sau đó video xuất hiện. Video dài cần vài phút. Trong lúc đó bạn vẫn duyệt được các cảnh báo.

RSED so âm thanh của hai tệp để tìm đúng vị trí, nên video có thể bắt đầu sớm hơn bản ghi. Video phải chứa toàn bộ bản ghi và có cùng âm thanh. Nếu không, trang web ghi lý do. Thay tệp rồi tải lại trang để thử lại.

Nếu video có tên khác hoặc nằm ở thư mục khác, dùng [`rsed real-life video`](../6-reference/2-commands.md) với tùy chọn `--folder`.

## Nghe một bản ghi

1. Chọn một bản ghi và nhấn **Space**. Bạn nghe được cả khi chưa chạy mô hình.
2. Nhấn **Enter** để mở danh sách cảnh báo. Chọn một cảnh báo rồi nhấn **Space** để nghe ba giây trước và sau cảnh báo.
3. Nhấn **Esc** để quay lại đúng bản ghi đó.

RSED phát âm thanh bằng `ffplay`, một phần của FFmpeg. Nếu không nghe thấy gì, nhấn **F3** để kiểm tra RSED có tìm thấy chương trình này không. Phím **F2** cài FFmpeg. [Danh sách phím](../6-reference/1-app-pages-and-keys.md#3-bản-ghi) ghi cách tạm dừng, phát lặp lại hoặc đổi tốc độ.

## Xem vì sao mô hình báo

1. Chọn một cảnh báo và nhấn **N**.
2. Nhấn **←** và **→** để đi qua các cảnh báo.
3. Nhấn **P** để đổi thiết bị và môi trường.

Hộp này hiện cửa sổ đầu tiên tìm thấy từng âm, các điểm gần nhất và quy tắc đã tạo cảnh báo. Điểm là đầu ra của mô hình, không phải xác suất. Kết quả cũ và kết quả từ bo có thể thiếu quy tắc. Chạy lại bản ghi trên PC để lưu đủ chi tiết.

Khi xem riêng một thiết bị, các cảnh báo cùng thời điểm và cùng loại âm hiện thành một sự kiện. Bảng so sánh và tệp CSV vẫn tách riêng từng môi trường.

## Đổi tên, sắp xếp hoặc gỡ bản ghi

- Nhấn **J** để đổi tên bản ghi, mở thư mục của nó hoặc gỡ nó.
- Nhấn **Ctrl+U** để khôi phục bản ghi vừa gỡ.
- Nhấn **Z** hoặc bấm tiêu đề cột để sắp xếp danh sách.

Khi bạn gỡ một bản ghi, RSED chuyển dữ liệu của nó vào `recordings/.removed`, và thư mục này vẫn chiếm dung lượng. Tệp gốc và nhãn của bạn vẫn còn.

Để chạy nhiều bản ghi lần lượt, dùng [hàng đợi](6-workspaces-and-queue.md).

---

**Trang trước:** [Cảnh báo đầu tiên](../1-get-started/3-first-detection.md) · **Trang tiếp theo:** [Xem lại cảnh báo và chia sẻ báo cáo](2-review-and-report.md)
