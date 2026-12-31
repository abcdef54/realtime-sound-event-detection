# Các tab và phím của app

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 1 trên 10 · [English](../../en/6-reference/1-app-pages-and-keys.md)

Trang này mô tả tám tab, hàng đợi và các phím. Để làm theo từng bước, đọc [Phần 2](../2-app/1-recordings.md).

## Phím dùng ở mọi tab

Nhấn số từ **1** đến **8** để mở một tab.

| Thao tác | Phím |
|---|---|
| Di chuyển giữa các mục | `Tab`, `Shift+Tab` |
| Tìm lệnh hoặc xem trợ giúp theo tab | `?` hoặc `Ctrl+P` để tìm lệnh, `F1` để xem trợ giúp |
| Đổi ngôn ngữ hoặc giao diện sáng tối | `G` đổi ngôn ngữ, `L` đổi giao diện |
| Mở cài đặt, cài FFmpeg hoặc kiểm tra công cụ và cổng kết nối | `F2` mở cài đặt và tính năng thêm, `F3` kiểm tra |
| Xem hoặc xóa 50 thông báo tác vụ gần nhất | `F4` |
| Sao chép dòng đang chọn hoặc trạng thái nếu terminal hỗ trợ | `Ctrl+Y` |
| Sắp xếp bảng đánh giá | Bấm tiêu đề cột hoặc nhấn `Z` để chuyển giữa Recall, Precision và F1 |
| Dừng tác vụ hoặc thoát | `Esc` để dừng, `Q` để thoát |

## Các dấu trong kết quả Kiểm tra

**Ctrl+R** ở tab 1 kiểm tra app bằng các tệp tạm. Bước này không thu âm và không ghi lên bo.

| Dấu | Ý nghĩa |
|---|---|
| ✓ | Đạt |
| ! | Chạy được, có sai khác đã đo |
| ○ | Chưa kiểm tra, ví dụ ESP32 khi không cắm bo |
| ✗ | Lỗi |

## Phím của từng tab

### 1 Trang chủ

| Phím | Thao tác |
|---|---|
| **S** | Chạy mẫu kính vỡ có sẵn |
| **Shift+S** | Chọn mẫu có sẵn khác |
| **Ctrl+R** | Chạy Kiểm tra |
| **Ctrl+G** | Đặt lại mẫu |
| **F10** | Tạo hoặc đổi dự án |

### 2 Mô hình

| Phím | Thao tác |
|---|---|
| **↑**, **↓** | Xem thông tin của một mô hình |
| **Enter** | Chọn mô hình |
| **I** | Xem điểm của từng loại âm |
| **F** | Đưa mô hình lên ESP32 |
| **F5** | Đọc lại danh sách |
| **F7** | Cài một gói mô hình |
| **F8** | Gỡ gói đã cài. Kết quả cũ vẫn còn |

Mô hình đã chuyển đổi chỉ có một dòng, là bản INT8. Bản FP32 gốc vẫn còn trên máy, và dòng của nó hiện lại khi bạn đang chọn nó. Phần [Cột ESP32](../4-esp32/2-install-a-detector.md#đổi-mô-hình-trên-bo) giải thích các dấu.

### 3 Bản ghi

| Phím | Thao tác |
|---|---|
| **A** | Thêm tệp hoặc thư mục |
| **R** | Chạy trên PC |
| **B** | Chạy trên PC rồi trên ESP32 |
| **Space** | Nghe bản ghi hoặc cảnh báo đang chọn |
| **Enter** | Mở danh sách cảnh báo của bản ghi, hoặc dòng thời gian của cảnh báo |
| **N** | Mở dòng thời gian |
| **V** | Đổi giữa kết quả PC, ESP32 và cả hai |
| **D** | Chỉ hiện các cảnh báo khác nhau |
| **W** | Mở trang web để xem lại và gắn nhãn |
| **K** | Mở hoặc nhập kết quả đã lưu |
| **X** | Xuất cảnh báo ra CSV |
| **F9** | Xuất báo cáo HTML |
| **J** | Đổi tên, mở hoặc gỡ bản ghi |
| **Ctrl+U** | Khôi phục bản ghi vừa gỡ |
| **/**, **Z** | Lọc và sắp xếp danh sách |

Trình phát mở ra khi bạn nghe một bản ghi.

| Phím trong trình phát | Thao tác |
|---|---|
| **Space** | Tạm dừng hoặc phát tiếp |
| **←**, **→** | Tua lùi hoặc tua tới |
| **[**, **]** | Đến cảnh báo trước hoặc sau |
| **L** | Phát lặp lại |
| **S** | Đổi tốc độ |
| **+**, **-** | Chỉnh âm lượng |
| **F** | Phát cả bản ghi |
| **Esc** | Đóng |

| Phím trong dòng thời gian | Thao tác |
|---|---|
| **←**, **→** | Chọn cảnh báo trước hoặc sau |
| **+**, **-** | Phóng to hoặc thu nhỏ |
| **P** | Đổi thiết bị và môi trường |
| **Space** | Phát hoặc tạm dừng |
| **Shift+←**, **Shift+→** | Tua hai giây |
| **,**, **.** | Chỉnh âm lượng |
| **F** | Đổi giữa đoạn trích và cả bản ghi |
| **W** | Mở kết quả đang chọn trong trình duyệt |
| **Esc** | Dừng và đóng |

### 4 Đánh giá

| Phím | Thao tác |
|---|---|
| **Enter** | Chạy bộ dữ liệu đang chọn |
| **D** hoặc **Ctrl+D** | Thêm một thư mục |
| **Ctrl+T** | Mở bộ mẫu |
| **Delete** | Gỡ thư mục khỏi danh sách. Tệp và điểm vẫn còn |
| **E** | Chấm các bản ghi có nhãn ở tab 3 |
| **Shift+E** | Chạy và chấm các mẫu có sẵn |
| **P** | Đổi môi trường |
| **C** | Yêu cầu đúng loại âm hoặc chấp nhận mọi loại |
| **T** | Đổi giới hạn thời gian |
| **I** | Xem điểm của từng loại âm |
| **Z** | Sắp xếp điểm |
| **H** | Mở các lần chạy cũ |
| **F11**, **F12** | Nhập hoặc xuất điểm tổng hợp |
| **Esc** | Dừng. RSED không lưu điểm dở dang |

### 5 ESP32

| Phím hoặc nút | Thao tác |
|---|---|
| **O** | Chọn bo hoặc cổng |
| **U** | Đọc lại mô hình, firmware và bộ nhớ của bo |
| **Y** | Chạy bản ghi đang chọn trên bo |
| **Chọn mô hình trên bo** | Chọn mô hình mà bo đang chạy |
| **Chi tiết** | Xem bộ nhớ, mã băm và các bộ đếm |
| **Ctrl+L** | Kết nối bo với mạng Wi-Fi |
| **Ctrl+O** | Chọn server MQTT nhận cảnh báo của bo |
| **Sao lưu firmware** | Chép toàn bộ flash về máy tính |
| **Bản sao và khôi phục** | Khôi phục, đổi tên, xem hoặc xóa bản sao |
| **Xóa trắng bo** | Xóa toàn bộ flash |

### 6 Thu âm

| Phím | Thao tác |
|---|---|
| **R** | Bắt đầu |
| **Esc** | Dừng và lưu |
| **X** | Dừng và bỏ phần âm thanh |
| **F5** | Đọc lại danh sách mic |
| **Ctrl+N** | Chọn loại âm cần báo, môi trường và cách báo |
| **Ctrl+E** | Mở log cảnh báo |
| **Ctrl+B** | Cài đặt mic của ESP32 |

Khi mô hình có sẵn chạy trên ESP32, PC cũng chạy cùng âm thanh đó. Nhấn **V** ở tab 3 để so hai kết quả. Với mô hình INT8 riêng, app chạy lại bản thu trên thiết bị đã chọn khi lưu. Nếu ESP32 mất kết nối, PC chạy tiếp và bản ghi vẫn có kết quả PC.

### 7 So sánh

| Phím | Thao tác |
|---|---|
| **A**, **B** | Chọn lần chạy thứ nhất và thứ hai |
| **R** | So sánh |
| **S** | Đổi giữa bản ghi ở tab 3 và điểm đã lưu của bộ dữ liệu |
| **N** | Chọn bản ghi hoặc bộ dữ liệu để so sánh |
| **P**, **C**, **T** | Đổi môi trường, cách khớp loại âm và giới hạn thời gian |
| **O** | Xem những bản ghi được tính |
| **I** | Xem điểm của từng loại âm |
| **F** | Lọc các thay đổi |
| **U** | Duyệt các thay đổi chưa đánh giá |
| **Enter** | Mở một thay đổi |
| **H** | Mở các lần so sánh cũ |
| **X** | Xuất JSON và CSV |
| **F5** | Tìm các lần chạy mới |

### 8 INT8

| Phím hoặc nút | Thao tác |
|---|---|
| **Enter** hoặc **Ctrl+K** | Đổi mô hình FP32 đang chọn sang INT8 |
| **Enter** trên dòng INT8 | Mở tab 4 với mô hình này |
| **Nạp mô hình** | Ghi mô hình INT8 và một đoạn âm thanh ngắn lên bo |
| **Đổi âm thanh** | Ghi đoạn âm thanh khác |
| **Cập nhật ESP32** | Cập nhật firmware cũ và giữ nguyên mô hình cùng âm thanh |
| **Delete** hoặc **F8** | Gỡ bản INT8 hoặc gỡ cả hai bản |

Phần chuyển đổi đọc tối đa 20 giây đầu, hai triệu khung nguồn và 32 cửa sổ của mỗi tệp. Hãy gỡ bản INT8 trước khi chuyển đổi lại.

### F6 Hàng đợi

| Phím | Thao tác |
|---|---|
| **P** | Chọn PC hoặc PC + ESP32 cho tác vụ mới |
| **N** | Chọn nhiều bản ghi từ danh sách |
| **K**, **A** | Thêm bản ghi đang chọn hoặc mọi bản ghi đang hiện |
| **R** | Chạy, tạm dừng hoặc tiếp tục |
| **Enter** | Mở kết quả |
| **D** | Xem log |
| **Y** | Thử lại tác vụ lỗi |
| **Delete** | Gỡ một tác vụ |
| **C** | Dọn các tác vụ đã xong |
| **F6** | Quay lại |

---

**Trang trước:** [Chạy mô hình riêng trên ESP32](../5-custom-detectors/6-run-on-esp32.md) · **Trang tiếp theo:** [Lệnh và biến môi trường](2-commands.md)
