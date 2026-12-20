# RSED làm được gì

[Tài liệu](../README.md) › Phần 1. Bắt đầu › Trang 1 trên 3 · [English](../../en/1-get-started/1-introduction.md)

RSED (Real-time Sound Event Detection) tìm các âm thanh trong bản ghi hoặc từ mic và cho biết thời điểm của từng âm. Mọi xử lý diễn ra trên máy tính hoặc trên bo của bạn. RSED không gửi âm thanh lên mạng.

## Các âm thanh RSED nhận ra

Các mô hình có sẵn nhận ra tám loại âm thanh.

| Âm thanh | Gồm cả |
|---|---|
| Tiếng nổ | Pháo hoa |
| Kính vỡ | |
| Tiếng hét | |
| Chuông báo động | |
| Trẻ khóc | |
| Còi hú | |
| Chó sủa | |
| Người lớn khóc | Tiếng kêu đau |

Để nhận ra âm thanh khác, hãy [tạo mô hình riêng](../5-custom-detectors/1-choose-a-way.md).

## RSED chạy ở đâu

| Nơi chạy | Bạn làm được gì |
|---|---|
| Máy tính dùng Windows, Linux hoặc WSL 2 | Thử bản ghi, nghe bằng mic, chấm điểm và so sánh mô hình |
| ESP32-S3 N16R8 nối với máy tính | Chạy cùng mô hình trên bo và so kết quả |
| ESP32-S3 N16R8 có mic, không có máy tính | Tự nghe, bật đèn hoặc còi, và giữ danh sách cảnh báo |

## Ba cách dùng

Cả ba cách dùng chung các mô hình và các tệp đã lưu.

| Cách | Phù hợp khi |
|---|---|
| [A. Dùng app](3-first-detection.md#mở-app) | Bạn muốn xem, nghe và so sánh kết quả trên màn hình |
| [B. Dùng lệnh `rsed`](../3-commands-and-python/1-command-line.md) | Bạn muốn chạy nhiều tệp hoặc viết script |
| [C. Dùng Python API](../3-commands-and-python/2-python.md) | Bạn muốn gọi mô hình từ chương trình của mình |

## Âm thanh trở thành cảnh báo như thế nào

RSED chuyển âm thanh về một kênh (mono) ở 32 kHz. Mỗi giây, hệ thống phân tích một cửa sổ âm thanh dài 2 giây. Mạng nền (backbone) [EfficientAT](https://github.com/fschmid56/EfficientAT) 8 bit trích xuất đặc trưng. [Bộ phát hiện](../../../src/rsed/detector) tính điểm cho từng loại âm thanh, kiểm tra các cửa sổ gần nhất rồi gộp những lần phát hiện liên tiếp thành một cảnh báo.

Quy tắc ra quyết định dùng một trong hai môi trường. Cả hai dùng chung mạng nơ-ron và có ngưỡng báo khác nhau. Trang [Hai môi trường và cách tune](../8-how-it-works/2-profiles-and-tuning.md) giải thích lý do, kèm số liệu.

| Môi trường | Mã | Dùng ở |
|---|---|---|
| Yên tĩnh | `home` | Phòng yên tĩnh, ví dụ phòng ngủ |
| Bệnh viện | `hospital` | Không gian trong nhà đông người |

## Các từ dùng trong tài liệu

| Từ | Ý nghĩa |
|---|---|
| Mô hình | Mạng nơ-ron và các quy tắc để tìm âm thanh. Mô hình mặc định là `strix_4.0` |
| Cảnh báo | RSED kết luận rằng có một âm thanh. Mỗi cảnh báo có thời điểm, loại âm và môi trường |
| Bản ghi | Tệp âm thanh bạn đã thêm vào RSED |
| Nhãn | Ghi chú của bạn về âm thanh nào có trong bản ghi và ở giây nào. RSED cần nhãn để tính điểm |
| Dự án | Thư mục chứa bản ghi, nhãn và kết quả của bạn. Dự án đầu tiên là `Default` |
| Tab | Một trong tám màn hình của app. Nhấn phím từ **1** đến **8** để mở |
| Firmware | Chương trình chạy trên ESP32 |
| Flash | Bộ nhớ của ESP32, giữ firmware cả khi mất điện. Nạp nghĩa là ghi firmware vào flash |
| INT8 | Bản nhỏ hơn của mô hình, dùng số 8 bit. ESP32 cần dạng này |

## Giới hạn

RSED có lúc bỏ sót và có lúc báo nhầm. Đừng dùng RSED làm thiết bị báo cháy, báo động y tế hoặc chống trộm duy nhất. [Trang mô hình và điểm số](../6-reference/7-detectors-and-scores.md) có các kết quả đã đo.

---

**Trang trước:** [Mục lục](../README.md) · **Trang tiếp theo:** [Cài đặt RSED](2-installation.md)
