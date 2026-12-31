# Cài mô hình lên bo

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 2 trên 6 · [English](../../en/4-esp32/2-install-a-detector.md)

Cắm bo theo trang [Chuẩn bị ESP32-S3](1-prepare-the-board.md). ESP32-S3 mới hoặc đang trống cũng dùng được. Bạn không cần ESP-IDF.

Mở app bằng lệnh sau.

```text
rsed tui --lang vi
```

Trong mỗi hình, số trong vòng tròn đỏ ứng với số trong phần giải thích. Các hình dùng một bo mô phỏng ở cổng `COM8`, nên tên cổng và số đo trên máy bạn sẽ khác.

## Bước 1. Kiểm tra kết nối

Nhấn **5** rồi nhấn **U**.

![Tab ESP32 khi bo chưa có firmware của RSED](../../images/vi/esp32-new.png)

1. Tab **5 ESP32**.
2. Cổng đang dùng. **Tự động** nghĩa là app tự tìm bo.
3. **U Kiểm tra bo mạch** đọc lại bo.
4. **O Đổi cổng** chọn bo hoặc cổng khác.
5. Trạng thái của bo. Bo mới hoặc bo có firmware khác sẽ không phản hồi. Đó là điều bình thường. Hãy làm tiếp bước 2.

## Bước 2. Chọn mô hình để cài

Nhấn **2**. Chọn một dòng rồi nhấn **F**.

![Tab Mô hình với cột ESP32 và nút Đưa lên ESP32](../../images/vi/esp32-choose.png)

1. Mô hình sẽ được cài. Nếu bạn chưa biết chọn gì, dùng `strix_4.0`.
2. Cột **ESP32** cho biết bo dùng được mô hình nào. **Có thể cài** nghĩa là app có sẵn firmware.
3. **F Đưa lên ESP32** kiểm tra bo rồi hỏi bạn trước khi ghi.

## Bước 3. Xác nhận

Bo khởi động lại để app kiểm tra chip và flash. Nếu bo còn trống, bạn sẽ thấy hộp này.

![Hộp xác nhận ghi mô hình vào bo trống](../../images/vi/esp32-confirm.png)

1. Đọc phần sẽ bị thay thế và tên cổng.
2. Bấm **Nạp mô hình**.

Nếu bo đang có chương trình mà máy tính chưa có bản sao, bạn sẽ thấy hộp sau thay cho hộp trên.

![Hộp hỏi sao lưu firmware hiện tại](../../images/vi/esp32-backup.png)

1. **Có, sao lưu** chép flash về máy rồi cài. Hãy chọn nút này nếu bạn còn cần chương trình cũ.
2. **Không sao lưu** cài ngay. Bạn sẽ không lấy lại được chương trình cũ.

## Bước 4. Chờ ghi xong

![App đang ghi firmware và hiện bước hiện tại](../../images/vi/esp32-writing.png)

1. Bước đang chạy và thời gian đã qua. Đừng rút cáp.

![Hộp báo nạp mô hình thành công](../../images/vi/esp32-done.png)

1. App đọc lại tên và mã băm của mô hình từ bo trước khi báo thành công. Nhấn **Esc** để đóng.

## Bước 5. Xem bo đang chạy gì

Nhấn **5**.

![Tab ESP32 khi bo đang chạy Strix 4.0](../../images/vi/esp32-info.png)

1. Mô hình, bộ nhớ, môi trường và các loại âm thanh, do chính bo trả lời.
2. **Chi tiết** hiện hoặc ẩn phần đầy đủ.
3. **Sao lưu firmware** chép toàn bộ flash về máy.
4. **Bản sao và khôi phục** mở danh sách bản sao. Xem [Khôi phục firmware cũ](4-backup-restore-erase.md#khôi-phục-firmware-cũ).
5. **Xóa trắng bo** xóa toàn bộ flash. Xem [Xóa trắng bo](4-backup-restore-erase.md#xóa-trắng-bo).

**Ctrl+L** kết nối bo với [Wi-Fi](5-board-commands.md#bước-6-kết-nối-bo-với-wi-fi). **Ctrl+O** chọn [server MQTT](5-board-commands.md#bước-7-gửi-cảnh-báo-tới-server-mqtt) nhận cảnh báo của bo.

## Bước 6. So bo với máy tính

Nhấn **3**, chọn một bản ghi rồi nhấn **B**. Nếu chưa có bản ghi, chọn một mẫu có sẵn.

![Tab Bản ghi với cảnh báo của PC và ESP32 khớp nhau](../../images/vi/esp32-compare.png)

1. Bản ghi được gửi qua USB. Bo không cần mic ở bước này.
2. **B Chạy PC + ESP32** chạy mô hình trên cả hai.
3. Tốc độ của bo. `167.76/1000 ms` nghĩa là cửa sổ chậm nhất mất khoảng 168 ms, còn cứ 1.000 ms mới có một cửa sổ mới. Cửa sổ đầu tiên là cửa sổ chậm nhất. Các cửa sổ sau mất khoảng 116 ms.
4. Mỗi dòng so một cảnh báo. **Khớp** nghĩa là hai bên báo cùng loại âm thanh ở cùng thời điểm.

Để biết bo có đủ nhanh không, mở **Chi tiết** ở tab 5 hoặc xem kết quả của lần chạy.

- **Kịp thời gian xử lý** nghĩa là bước chậm nhất đã đo ngắn hơn khoảng cách giữa hai cửa sổ.
- Với mô hình có sẵn, một bước gồm tạo phổ, chạy mạng nơ-ron và áp quy tắc. Với mô hình INT8 qua USB, một bước chỉ gồm mạng nơ-ron.
- Thời gian của cả tệp còn gồm phần truyền USB và phần việc của PC.

Tốc độ không nói lên độ chính xác. Hãy so cả các cảnh báo.

## RSED thay phần nào trên bo

- Nếu bo đã có bảng phân vùng của phiên bản này, RSED chỉ thay phần ứng dụng.
- Nếu bo đang chạy RSED 0.24 trở về trước, RSED ghi cả bộ khởi động và bảng phân vùng. Cài đặt mic và chân báo động được giữ nguyên.
- Nếu bo đang chạy firmware khác, RSED ghi cả bộ khởi động và bảng phân vùng, đồng thời xóa cài đặt của firmware đó.

Trang [Mô hình được ghi lên ESP32 như thế nào](../8-how-it-works/6-flashing.md) giải thích công cụ, các địa chỉ và cách kiểm tra.

Nếu không kết nối được, giữ nút **BOOT** khi cắm lại USB rồi thử lại.

## Đổi mô hình trên bo

Tab 2 cho biết bo có thể làm gì với từng mô hình. Chọn một mô hình rồi nhấn **F** để đưa lên bo.

| Cột ESP32 | Ý nghĩa | Khi nhấn **F** |
|---|---|---|
| Đang chạy | Bo đang kết nối chạy đúng mô hình này. | Không ghi lại. Mô hình riêng có thể đổi âm thanh. **F để cập nhật** nghĩa là app có firmware mới hơn |
| Đã chạy | Đúng mô hình này đã từng chạy trên chip được ghi bên cạnh. | Cài mô hình có sẵn hoặc nạp bản INT8 |
| Bản sao | Có bản sao lưu của bo đang kết nối chứa mô hình này. | Cài firmware có sẵn trong app. Nếu app không có firmware cho bo này thì khôi phục bản sao mới nhất |
| INT8 | Mô hình riêng đã sẵn sàng để nạp. | Bắt đầu các bước của trang [Chạy mô hình riêng trên ESP32](../5-custom-detectors/6-run-on-esp32.md) |
| FP32 | Mô hình riêng cần bản INT8. | Nhắc mở tab 8 |
| Có thể cài | App có sẵn firmware của mô hình này cho bo đang nối. | Bắt đầu [cài mô hình](#bước-2-chọn-mô-hình-để-cài) |
| Chưa đạt | Gói này không chạy được trên ESP32, ví dụ vì là mô hình ONNX. | Hiện lý do |
| Chỉ PC | Chưa có firmware cho chip đang kết nối và chưa có bản sao nào của bo này chứa mô hình. | Chỉ tới [cách build bằng ESP-IDF](../7-development/6-firmware.md#build-từ-kho-mã-nguồn) |

Trước mỗi lần ghi, app so flash hiện tại với các bản sao trên máy. Nếu chưa có bản nào khớp, app hỏi bạn có muốn sao lưu không. **Có, sao lưu** đọc toàn bộ flash, mất khoảng 90 giây với bo 16 MB, rồi mới ghi mô hình. **Không sao lưu** ghi ngay và bạn không khôi phục lại được firmware cũ. Mô hình đã thay đổi được tính là mô hình mới, nên dấu **Đã chạy** cũ không còn áp dụng.

---

**Trang trước:** [Chuẩn bị ESP32-S3](1-prepare-the-board.md) · **Trang tiếp theo:** [Gắn mic vào bo](3-board-microphone.md)
