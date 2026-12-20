# Xem lại cảnh báo và chia sẻ báo cáo

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 2 trên 6 · [English](../../en/2-app/2-review-and-report.md)

Sau khi mô hình chạy trên một bản ghi, bạn có thể kiểm tra từng cảnh báo trong trình duyệt, gắn nhãn các sự kiện thật và chia sẻ kết quả.

## Xem trong trình duyệt

1. Ở tab **3**, chọn một bản ghi hoặc một cảnh báo của nó. Nhấn **V** để chọn kết quả PC hoặc ESP32.
2. Nhấn **W**. Trình duyệt mở đúng thời điểm và môi trường của cảnh báo. Nếu bản ghi chưa có kết quả, RSED chạy mô hình trên PC trước.
3. Nhấn **[** và **]** để đi qua các cửa sổ. Xem điểm và phổ âm thanh.

Giữ app mở trong lúc dùng trang web. Khi bạn đang xem cả hai thiết bị, trang web hiện kết quả PC, trừ khi chỉ có bo báo.

Với mô hình riêng, chọn **Xem mọi mô hình** trên trang web. Tại đó bạn chọn lần chạy và môi trường, xem điểm từng cửa sổ và sửa nhãn sự kiện.

Strix cần một cửa sổ 2 giây. Nếu bản ghi ngắn hơn, RSED thêm khoảng lặng vào cuối cho mô hình, cả trên PC và trên ESP32. Tab 3 cho biết đã thêm bao nhiêu. Tệp và phần phát lại không thay đổi.

## Gắn nhãn sự kiện

RSED cần nhãn để tính recall và precision. Làm theo [Gắn nhãn trên trang web của RSED](../6-reference/3-label-files.md#gán-nhãn-trên-trang-web-của-rsed) để đánh dấu lúc bắt đầu và kết thúc của từng âm. Sau đó nhấn **E** ở tab **4** để [chấm điểm các bản ghi](3-score-a-folder.md#chấm-điểm-các-bản-ghi-ở-tab-3).

## So PC và ESP32 trên một bản ghi

1. Cắm một bo đang chạy [cùng mô hình](../4-esp32/2-install-a-detector.md).
2. Chọn bản ghi và nhấn **B**. RSED chạy mô hình trên PC rồi gửi cùng âm thanh đó đến bo.
3. Nhấn **V** để xem kết quả PC, kết quả ESP32 hoặc cả hai.
4. Nhấn **D** để chỉ hiện các cảnh báo khác nhau. Nhấn lại để hiện tất cả.
5. Nhấn **X** để lưu mọi cảnh báo ra tệp CSV trong thư mục của bản ghi.

Hai cảnh báo khớp khi có cùng thời điểm, môi trường và loại âm, và cùng khoảng thời gian nếu hai bên đều ghi. Nếu USB bị lỗi, kết quả PC vẫn còn. [Hướng dẫn ESP32](../4-esp32/2-install-a-detector.md#bước-6-so-bo-với-máy-tính) có hình cho bước này.

## Mở hoặc nhập kết quả khác

1. Chọn bản ghi và nhấn **K** để mở **Kết quả đã lưu**. Tiêu đề ghi mã bản ghi, là mã mà tệp kết quả cần có.
2. Nhấn **A** và dán đường dẫn của [tệp kết quả](../6-reference/5-result-files.md) từ chương trình khác.
3. Nhấn **Enter** để xem lần chạy đang chọn, hoặc **B** để xem mọi lần chạy trên cùng trục thời gian.

| Phím | Thao tác |
|---|---|
| **←**, **→** | Đến cảnh báo trước hoặc sau |
| **P** | Đổi giữa các kết quả có cùng thời điểm và loại âm |
| **Space** | Nghe quanh cảnh báo |
| **W** | Mở phổ âm thanh và danh sách sự kiện |
| **X** | Xuất mỗi sự kiện thành một dòng CSV |
| **E** | Chấm lần chạy theo nhãn của bạn |

Kết quả của các mô hình có sẵn đã nằm trong danh sách. Việc nhập không thay đổi tệp của bạn và mô hình đang chọn.

## Chia sẻ báo cáo

1. Chọn một bản ghi đã có kết quả và nhấn **F9**. Báo cáo gồm kết quả PC và ESP32 của mô hình đang chọn. Để báo cáo một lần chạy đã lưu hoặc đã nhập, nhấn **K**, chọn lần chạy rồi nhấn **F9**.
2. Chọn **Không kèm âm thanh** để chia sẻ tiêu đề, phổ âm thanh và cảnh báo. Chỉ chọn **Kèm cả bản ghi** khi mọi người nhận tệp đều được phép nghe cả bản ghi.
3. Chọn **Mở báo cáo** và kiểm tra tệp trước khi chia sẻ.

Báo cáo là một tệp HTML. Tệp mở được trong trình duyệt mà không cần RSED hoặc internet. Lệnh sau ghi cùng báo cáo đó. Thêm `--include-audio` để kèm âm thanh.

```text
rsed real-life report glass_break --lang vi --out report.html
```

---

**Trang trước:** [Làm việc với bản ghi](1-recordings.md) · **Trang tiếp theo:** [Chấm điểm một thư mục âm thanh](3-score-a-folder.md)
