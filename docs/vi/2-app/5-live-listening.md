# Nghe trực tiếp bằng mic

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 5 trên 6 · [English](../../en/2-app/5-live-listening.md)

Tab **6 Thu âm** nghe bằng mic và báo cho bạn khi có âm thanh. Trang này dùng mic của máy tính. Để dùng mic gắn trên bo, làm xong trang này rồi đọc [Gắn mic vào bo](../4-esp32/3-board-microphone.md).

Bạn cần FFmpeg. Nếu tab 6 báo không tìm thấy, [cài bằng phím **F2**](../1-get-started/2-installation.md#thêm-ffmpeg-để-dùng-mic-và-nghe-âm-thanh). Trên WSL 2, thêm thư mục chứa `ffmpeg.exe` của Windows vào PATH để dùng mic của Windows.

## Bước 1. Test trực tiếp bằng mic

Cắm mic và nhấn **6**.

![Tab Thu âm với ba lựa chọn và nút Bắt đầu thu](../../images/vi/listen-setup.png)

1. **Nghe từ** chọn mic.
2. **Chạy ở** chọn nơi chạy mô hình. Chọn **PC**.
3. **Lưu** chọn phần âm thanh cần giữ. Để nghe nhiều giờ, chọn **Chỉ quanh cảnh báo**.
4. **R Bắt đầu thu** bắt đầu nghe.
5. **Ctrl+N Báo cho tôi** chọn cách báo.

## Bước 2. Chọn cách báo

Nhấn **Ctrl+N**. Bỏ qua bước này nếu bạn giữ cài đặt mặc định.

![Hộp Báo cho tôi với môi trường, loại âm và cách báo](../../images/vi/listen-alerts.png)

1. Môi trường dùng để báo.
2. Nhấn **Space** để bật hoặc tắt từng loại âm thanh.
3. Chọn tiếng báo, thông báo trên máy tính, hoặc cả hai.
4. **Thử** phát một cảnh báo mẫu.
5. **Lưu** giữ lại lựa chọn.

## Bước 3. Nghe và xem cảnh báo

Nhấn **R**, rồi tạo một âm thanh mà mô hình nhận ra. Bạn có thể phát một tệp mẫu gần mic.

![Tab Thu âm khi đang nghe và vừa có cảnh báo kính vỡ](../../images/vi/listen-running.png)

1. Âm lượng. Nếu thanh này luôn ghi **Im lặng**, hãy kiểm tra mic.
2. Kết quả của cửa sổ 2 giây gần nhất.
3. Các cảnh báo mới nhất.
4. Nhấn **Esc** để dừng.

## Bước 4. Mở log cảnh báo

Nhấn **Ctrl+E**.

![Log cảnh báo với một dòng kính vỡ](../../images/vi/listen-log.png)

1. Mỗi dòng là một cảnh báo. Dấu ✓ nghĩa là có âm thanh đi kèm.
2. Nhấn **Enter** để mở bản ghi của cảnh báo đó.
3. **Mở thư mục** mở nơi chứa `alerts.csv`.

## Nghe nhiều giờ

1. Ở tab 6, đặt mục **Lưu** thành một trong ba lựa chọn.

| Lưu | Phần được giữ trên máy này | Khi nào dùng |
|---|---|---|
| **Toàn bộ bản thu** | Một bản ghi WAV cùng các cảnh báo. Mỗi giờ tốn khoảng 0,5 GB. | Thử trong vài phút |
| **Chỉ quanh cảnh báo** | Mỗi cảnh báo có một bản ghi, bắt đầu ít nhất 10 giây trước cảnh báo và kết thúc 5 giây sau khi hết tiếng, dài tối đa 60 giây. RSED ghi thêm log cảnh báo. | Nghe cả đêm hoặc cả ngày |
| **Không lưu âm thanh, chỉ ghi log** | Giờ, loại âm và môi trường của từng cảnh báo | Nơi không được phép ghi âm |

2. Nhấn **Ctrl+N** và tắt những âm thanh bạn đã biết trước, ví dụ tiếng chó nhà. Âm đã tắt vẫn có trong log nhưng không tạo bản ghi.
3. Nhấn **R**. Hãy tắt chế độ ngủ của máy tính. RSED không nghe được khi máy ngủ.
4. Bạn vẫn dùng được tab 1 và tab 3. Bạn có thể nghe bản ghi hoặc mở dòng thời gian trong lúc RSED đang nghe. Mic cũng nghe thấy âm thanh bạn phát.
5. Nhấn **Esc** để dừng.

**Log cảnh báo** (Ctrl+E) liệt kê mọi cảnh báo và những lúc bắt đầu nghe, dừng nghe hoặc mất mic. Nhấn **Enter** để mở bản ghi của một cảnh báo. Log là tệp `alerts.csv` trong thư mục dự án và mở được bằng Excel.

Nếu mic bị ngắt, RSED tự mở lại sau mỗi 5 giây. Nếu RSED hoặc terminal bị đóng giữa chừng, lần mở sau RSED sẽ hỏi bạn có muốn lưu phần âm thanh còn trên ổ đĩa không. Hãy chờ một phút rồi mới mở lại RSED, vì tệp mới hơn có thể thuộc về một cửa sổ khác đang chạy.

---

**Trang trước:** [So sánh hai mô hình](4-compare-detectors.md) · **Trang tiếp theo:** [Sắp xếp dự án, hàng đợi và cài đặt](6-workspaces-and-queue.md)
