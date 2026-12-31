# Engine riêng của RSED

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 7 trên 7 · [English](../../en/8-how-it-works/7-engine.md)

Engine là phần mã chạy mạng nơ-ron trên chip. RSED có engine riêng cho các mô hình có sẵn trên ESP32. Engine này được viết cho chính dự án, bằng C và hợp ngữ (assembly). Nó thay TensorFlow Lite Micro, engine đã chạy các mô hình cho đến phiên bản 0.26.0.

Bảng sau so hai engine với Strix 4.0 trên ESP32-S3. Cửa sổ dài 2 giây và mỗi giây có một cửa sổ mới.

| | TensorFlow Lite Micro trong 0.26.0 | Engine của RSED |
|---|---:|---:|
| Thời gian cho mỗi cửa sổ, từ âm thanh đến cảnh báo | 347,6 ms | **115,5 ms** |
| Thời gian riêng của mạng | 301,9 ms | **89,5 ms** |
| Bộ nhớ làm việc của mạng | 554.584 byte trong PSRAM | **63.712 byte trong RAM trong** |
| Kết quả | | Giống từng byte |
| Bo dùng được | ESP32-S3 có 16 MB flash và PSRAM octal | ESP32-S3 có từ 4 MB flash, có hoặc không có PSRAM |

Engine cũng có một bản cho ESP32 gốc. Đến nay bản đó mới chạy trong trình giả lập. Trình giả lập cho thấy kết quả đúng, nhưng không đo được tốc độ.

Trang này giải thích vì sao RSED cần engine riêng, engine hoạt động thế nào và làm sao dự án biết kết quả của nó đúng.

## Vì sao RSED có engine riêng

TensorFlow Lite Micro chạy được hầu hết mọi mô hình TFLite. RSED từng dùng nó cùng ESP-NN, bộ hàm của Espressif có các lớp chạy nhanh trên ESP32-S3. Một engine đa năng có hai cái giá mà một mô hình nghe trực tiếp không cần trả.

**Nó giữ trọn các tensor trong bộ nhớ.** Tensor là bảng số nằm giữa hai lớp. Các lớp đầu của Strix 4.0 có tensor lớn, vì chúng nhìn cả cửa sổ 2 giây. Cùng với các dữ liệu làm việc khác, chúng cần 554.584 byte. ESP32-S3 có 512 KB RAM trong, và hệ thống dùng một phần. Vì vậy các tensor phải nằm trong PSRAM. PSRAM chậm hơn, và nhiều bo không có.

**Nó quên hết sau mỗi cửa sổ.** Hai cửa sổ cạnh nhau có chung một giây âm thanh. TensorFlow Lite Micro không biết điều đó, nên nó tính giây chung hai lần.

Engine của RSED chỉ biết các mạng của mô hình có sẵn và chỉ biết một cách dùng: âm thanh không bao giờ dừng, cửa sổ 2 giây và bước trượt (hop) 1 giây. Đổi lại, nó tránh được cả hai cái giá đó.

## Khác nhau ở đâu

| Câu hỏi | TensorFlow Lite Micro với ESP-NN | Engine của RSED |
|---|---|---|
| Chạy được mô hình nào? | Hầu hết mọi mô hình TFLite | Các mạng của mô hình có sẵn |
| Đọc gì trên chip? | Tệp `.tflite`, vừa đọc vừa diễn giải | Tệp mạng đã chuẩn bị sẵn cho chip |
| Làm việc lúc nào? | Sau khi có đủ một cửa sổ | Phần đầu làm việc với từng 10 ms âm thanh, phần sau làm việc khi cửa sổ kết thúc |
| Giữ gì giữa hai cửa sổ? | Không giữ gì | Kết quả của giây chung |
| Tensor nằm ở đâu? | Trong PSRAM | Trong RAM trong |
| Dùng lệnh nào trên ESP32-S3? | Bộ xử lý vector, qua ESP-NN | Bộ xử lý vector, với vòng lặp viết cho đúng các lớp này |
| Có xin bộ nhớ không? | Một khối, kích thước do bạn ước lượng | Hai khối. Tệp mạng ghi sẵn cả hai kích thước |

## Mỗi engine chạy ở đâu

RSED vẫn dùng các engine khác ở những chỗ chúng phù hợp hơn.

| Nơi chạy | Engine |
|---|---|
| Mô hình có sẵn trên ESP32-S3 và ESP32 | Engine của RSED |
| [Mô hình INT8 của bạn](../5-custom-detectors/6-run-on-esp32.md) trên ESP32 | TensorFlow Lite Micro, vì mô hình của bạn có thể có các lớp khác |
| Hai ứng dụng thử [Waveform v1](../7-development/7-waveform-firmware.md) và [`bench`](../7-development/6-firmware.md#đo-tốc-độ) | TensorFlow Lite Micro |
| Mô hình có sẵn trên máy tính | LiteRT, tức TensorFlow Lite cho máy tính |

## Từ mô hình đến tệp mạng

Máy tính và bo dùng cùng một mô hình là `features_int8.tflite`. Bo không nhận tệp này. Khi cài mô hình, máy tính đổi nó thành một tệp mạng. Bộ chuyển đổi nằm trong [`network.py`](../../../src/rsed/deployment/network.py). Việc này mất chưa đến một giây và không cần trình biên dịch.

```mermaid
flowchart LR
	A["features_int8.tflite"] --> B["Ghép mỗi lớp<br/>với hàm kích hoạt"]
	B --> C["Chia mạng<br/>thành hai phần"]
	C --> D["Xếp chỗ trong bộ nhớ<br/>cho từng tensor"]
	D --> E["Sắp trọng số<br/>theo chip"]
	E --> F["Chứng minh phép làm tròn<br/>của từng kênh"]
	F --> G["Tệp mạng"]
```

Bộ chuyển đổi quyết định mọi thứ không phụ thuộc vào âm thanh. Trên chip, engine chỉ làm theo danh sách các lớp. Nếu bộ chuyển đổi gặp một lớp mà engine không biết, hoặc một số không biểu diễn được chính xác, nó dừng và báo lỗi. Tệp mạng sai không bao giờ được ghi lên bo.

Mỗi chip có cách sắp trọng số riêng, gọi là layout.

| Layout | Chip | Cách sắp |
|---|---|---|
| `vector` | ESP32-S3 | 16 giá trị 8 bit nằm cạnh nhau, tại địa chỉ chia hết cho 16. Một lệnh đọc được cả 16 |
| `words` | ESP32 | Hai giá trị trong mỗi từ 32 bit, theo thứ tự mà bộ nhân của chip này đọc |

Tệp mạng của Strix 4.0 có 865.408 byte ở layout `vector`. Mô hình gốc có 969.552 byte, vì nó còn chứa tên và các dữ liệu khác mà chip không cần.

Tệp mạng chứa SHA-256 của mô hình và một mã kiểm. Firmware đối chiếu cả hai mỗi lần khởi động. Nếu tệp không thuộc mô hình này hoặc bị hỏng, bo không bắt đầu phân tích.

## Phần đầu chạy trong lúc âm thanh đến

Cứ 10 ms lại có một cột phổ mới. Engine đưa ngay cột đó qua 13 lớp đầu, không chờ cửa sổ kết thúc.

Bộ lọc trong các lớp này nhìn 3 hoặc 5 thời điểm cạnh nhau. Vì vậy engine chỉ giữ 3 hoặc 5 hàng gần nhất ở đầu vào của mỗi lớp như vậy, trong đó một hàng là một thời điểm. Với Strix 4.0, các hàng này chiếm 24.448 byte, tính cả những kết quả mà cửa sổ sau cần dùng lại.

```mermaid
flowchart LR
	A["10 ms âm thanh"] --> B["Một cột<br/>của phổ"]
	B --> C["13 lớp đầu<br/>giữ 3 hoặc 5 hàng"]
	C --> D["Kết quả của<br/>giây này"]
	D --> E["Cửa sổ hiện tại"]
	D --> F["Giữ lại cho<br/>cửa sổ sau"]
```

Kết quả của phần đầu thuộc về âm thanh chứ không thuộc về một cửa sổ. Khi cửa sổ mới bắt đầu, engine đã có kết quả của giây thứ nhất, vì đó là giây cuối của cửa sổ trước. Chỉ vài hàng ở hai đầu cửa sổ là khác, vì tại đó phổ lấy âm thanh theo kiểu soi gương. Engine tính riêng các hàng đó trong những lượt ngắn.

Bạn thấy được lợi ích này ở cửa sổ đầu tiên sau khi khởi động. Cửa sổ đó chưa có giây nào để dùng lại, và mạng mất 118,8 ms thay vì 89,5 ms.

## Phần sau dùng chung một khối bộ nhớ

Sau 13 lớp đầu, các tensor đã nhỏ. Engine chạy các lớp còn lại khi cửa sổ kết thúc, lần lượt từng lớp, trên tensor trọn vẹn.

Mọi tensor này dùng chung một khối 39.264 byte. Bộ chuyển đổi biết mỗi tensor được tạo lúc nào và được đọc lần cuối lúc nào. Nó xếp các tensor không bao giờ tồn tại cùng lúc vào cùng một chỗ. Một số lớp ghi kết quả đè lên chính đầu vào của mình. Giữa hai cửa sổ, phần trống của khối này là chỗ làm việc của phần đầu.

Ba lớp ở giữa Strix 4.0 lẽ ra cần những tensor lớn nhất của phần sau. Engine cũng chạy ba lớp này theo từng hàng, nên các tensor đó không bao giờ tồn tại trọn vẹn.

## Vòng lặp viết riêng cho từng chip

Phần lớn thời gian nằm ở ba loại lớp. Tích chập 1x1 trộn các kênh tại một vị trí. Bộ lọc depthwise nhìn vùng 3x3 hoặc 5x5 của một kênh. Khối squeeze nhân mỗi kênh với một hệ số.

- **ESP32-S3.** Bộ xử lý vector nhân 16 cặp số 8 bit và cộng các tích trong một lệnh. Các vòng lặp trong [`rsed_net_pie.S`](../../../rsed_c/core/rsed_net_pie.S) nạp luôn các giá trị kế tiếp trong chính lệnh đó, nên bộ xử lý hiếm khi phải chờ. Bộ chuyển đổi còn đổi phép cộng hai tensor và phép nhân với hệ số thành phép nhân 16 bit. Nhờ đó chip tính 8 giá trị cùng lúc và không cần tra bảng.
- **ESP32.** Chip này không có bộ xử lý vector. Nó có một bộ nhân 16 bit vừa nhân, vừa cộng, vừa nạp một giá trị trong một lệnh. [`rsed_net_mac16.S`](../../../rsed_c/core/rsed_net_mac16.S) dùng bộ nhân này.
- **Mọi máy khác.** [`rsed_net_vector.h`](../../../rsed_c/core/rsed_net_vector.h) và [`rsed_net_kernels.h`](../../../rsed_c/core/rsed_net_kernels.h) chứa cùng các vòng lặp đó bằng C. Các bài kiểm tra trên máy tính dùng chúng.

Trọng số ở nguyên trong flash. Engine đọc chúng đúng theo thứ tự trong tệp. Firmware dùng dòng cache 64 byte, nên mỗi lần đọc flash lấy luôn các trọng số kế tiếp.

## Phần tính phổ cũng được viết lại

Firmware đến 0.26.0 tính phổ bằng FFT của ESP-DSP. Giờ [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) tính phổ, với các vòng lặp trong cùng viết bằng hợp ngữ cho bộ tính số thực. Kết quả giống bản trước đến từng byte.

Phần này nhanh hơn vì hai lý do:

- FFT làm hai bước một lượt ngay trong thanh ghi của chip, nên số lần đọc và ghi mỗi số giảm một nửa.
- Phần này không tính logarit trong lúc âm thanh đến. Một bảng chứa mức năng lượng nhỏ nhất của từng giá trị trong 256 giá trị byte, nên chỉ cần vài phép so sánh để tìm ra byte.

## Vì sao kết quả vẫn giống

Mạng dùng số nguyên làm tròn sau mỗi lớp. TensorFlow Lite làm tròn hai lần: lần đầu ở phép nhân với một hệ số 31 bit, lần sau ở phép dịch bit, và số lẻ một nửa được đẩy ra xa số 0. Cách làm tròn nhanh hơn có thể làm kết quả lệch 1. Ở đây điều đó không chấp nhận được, vì các head và ngưỡng của mô hình được tạo từ đúng những kết quả này.

Engine gộp hai lần làm tròn thành một bước với ít lệnh hơn. Bộ chuyển đổi chứng minh rằng bước đó cho ra cùng một byte:

- Với mỗi kênh, nó tính tổng nhỏ nhất và lớn nhất mà trọng số cho phép. Sau đó nó so engine với TensorFlow Lite tại mọi điểm mà kết quả thay đổi. Cả hai không bao giờ giảm khi tổng tăng, nên giữa hai điểm như vậy kết quả cũng bằng nhau.
- Với phép cộng hai tensor và các hệ số của khối squeeze, nó so đủ 65.536 cặp byte đầu vào.

Phép chứng minh này chạy lại ở mỗi lần cài. Nếu không đạt, bộ chuyển đổi dừng.

Dự án cũng so kết quả hoàn chỉnh. Các bài kiểm tra trên máy tính chạy với mỗi thay đổi của mã. Các phép kiểm tra trên bo đã chạy cho phiên bản này.

| Phép kiểm tra | Số cửa sổ | Kết quả khác |
|---|---:|---:|
| Mã C trên máy tính so với TensorFlow Lite Micro, cả 8 mô hình, cả hai layout | 19 cho mỗi mô hình và layout | 0 |
| Mạng trên ESP32-S3 so với TensorFlow Lite Micro, cả 8 mô hình | 50 cho mỗi mô hình | 0 |
| Toàn bộ mô hình trên ESP32-S3 so với phiên bản 0.26.0, Strix 4.0 | 5.918 | 0 |
| Toàn bộ mô hình trong trình giả lập ESP32 so với phiên bản 0.26.0, Strix 4.0 | 50 | 0 |

## Tốc độ đến từ đâu

Thời gian là trung vị của Strix 4.0 trên ESP32-S3 ở 240 MHz, cho mỗi giây âm thanh.

| Firmware | Tính phổ | Mạng | Head và luật | Tổng |
|---|---:|---:|---:|---:|
| TensorFlow Lite Micro với ESP-NN, phiên bản 0.26.0 | 44,0 ms | 301,9 ms | 1,7 ms | 347,6 ms |
| Engine của RSED, chưa dùng bộ xử lý vector | 23,6 ms | 209,8 ms | 1,6 ms | 235,0 ms |
| Engine của RSED | 24,3 ms | 89,5 ms | 1,7 ms | **115,5 ms** |

- **Bộ xử lý vector:** 120 ms. Dòng thứ hai của bảng dùng các vòng lặp của ESP32 gốc trên ESP32-S3.
- **Giây chung:** 29 ms. Đây là chênh lệch giữa mạng của cửa sổ đầu tiên và của các cửa sổ sau.
- **Tính phổ:** 20 ms.
- **RAM trong:** Bảng không tách riêng phần này. Engine cũ cũng dùng bộ xử lý vector, nhưng nó đọc và ghi tensor trong PSRAM.

Phiên bản 0.26.0 đã có sẵn ESP-NN, ESP-DSP và lớp đầu do RSED viết nhanh hơn. Nếu chỉ dùng TensorFlow Lite Micro và ESP-NN, bo mất 380,0 ms, và firmware mới nhanh gấp 3,3 lần. Trang [Vì sao RSED đủ nhanh cho ESP32](4-speed.md) liệt kê từng bước.

Các mô hình khác có kích thước khác.

| Mô hình | Mạng | Tổng cho mỗi giây âm thanh | Bộ nhớ làm việc của mạng |
|---|---:|---:|---:|
| Strix 4.0 | 89,5 ms | 115,5 ms | 63.712 byte |
| Strix 3.8 | 89,5 ms | 115,5 ms | 63.712 byte |
| Strix 3.7 Quiet | 89,0 ms | 114,2 ms | 63.712 byte |
| Strix 3.6 | 89,5 ms | 115,5 ms | 63.712 byte |
| Strix 3.5 | 88,9 ms | 113,9 ms | 63.712 byte |
| Tyto 3.6 | 48,3 ms | 72,2 ms | 39.904 byte |
| Tyto 3.5 | 48,3 ms | 72,6 ms | 39.904 byte |
| Bubo 3.5 | 117,2 ms | 142,6 ms | 78.176 byte |

Mỗi dòng là trung vị của 50 cửa sổ từ 12 bản ghi, trên một ESP32-S3 N16R8.

## Engine không làm được gì

- Nó chỉ chạy các loại lớp có trong những mạng có sẵn: lớp đầu với bộ lọc 3x3, tích chập 1x1, bộ lọc depthwise 3x3 và 5x5, phép cộng, phép lấy trung bình và khối squeeze.
- Cửa sổ 2 giây và bước trượt 1 giây được cố định trong [`rsed_stream.h`](../../../rsed_c/core/rsed_stream.h).
- Nó dùng một lõi. Lõi còn lại chạy Wi-Fi, MQTT và USB.
- Nó cần số nguyên 8 bit. Nó không chạy được mô hình FP32.

Nếu bạn huấn luyện mô hình với một mạng khác, hãy [cài nó như mô hình INT8 của bạn](../5-custom-detectors/6-run-on-esp32.md).

## Tìm trong mã nguồn

| Phần | Tệp |
|---|---|
| Bộ chuyển đổi, layout và các phép chứng minh | [`network.py`](../../../src/rsed/deployment/network.py) |
| Từ âm thanh đến đặc trưng, mỗi 10 ms | [`rsed_stream.c`](../../../rsed_c/core/rsed_stream.c) |
| Thứ tự các lớp, các hàng được giữ và bộ nhớ dùng chung | [`rsed_net.c`](../../../rsed_c/core/rsed_net.c) |
| Vòng lặp cho ESP32-S3 | [`rsed_net_pie.S`](../../../rsed_c/core/rsed_net_pie.S) và [`rsed_net_vector.h`](../../../rsed_c/core/rsed_net_vector.h) |
| Vòng lặp cho ESP32 | [`rsed_net_mac16.S`](../../../rsed_c/core/rsed_net_mac16.S), [`rsed_net_glue.h`](../../../rsed_c/core/rsed_net_glue.h) và [`rsed_net_kernels.h`](../../../rsed_c/core/rsed_net_kernels.h) |
| Tính phổ | [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) và [`rsed_spectrum_fpu.S`](../../../rsed_c/core/rsed_spectrum_fpu.S) |
| Chỗ nối với firmware | [`engine.h`](../../../rsed_c/firmware/main/engine.h) |
| Kiểm tra trên máy tính | [`check_net.py`](../../../rsed_c/tests/check_net.py) và [`check_stream.py`](../../../rsed_c/tests/check_stream.py) |

Trang [Build firmware ESP32](../7-development/6-firmware.md) có các lệnh để build và chạy các phép kiểm tra này.

---

**Trang trước:** [Mô hình được ghi lên ESP32 như thế nào](6-flashing.md) · **Trang tiếp theo:** [Mục lục](../README.md)
