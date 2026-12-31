# Từ âm thanh đến cảnh báo

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 1 trên 7 · [English](../../en/8-how-it-works/1-architecture.md)

Trang này giải thích từng bước bên trong Strix 4.0, mô hình mặc định. Các mô hình có sẵn khác đi qua cùng các bước, với cỡ mạng hoặc luật khác.

## Toàn bộ hệ thống

```mermaid
flowchart TB
	A["Âm thanh<br/>32 kHz, mono"] --> B["Cửa sổ 2 giây<br/>mỗi giây một cửa sổ mới"]
	B --> C["Phổ log-mel<br/>128 dải × 200 khung"]
	C --> D["EfficientAT MN04, INT8<br/>chạy một lần mỗi cửa sổ"]
	D --> E["192 đặc trưng khối<br/>khối 5, 11, 13 và 15"]
	D --> F["29 điểm AudioSet"]
	E --> G["221 đặc trưng"]
	F --> G
	G --> H1["Linear head: tiếng hét,<br/>chuông, còi hú, chó sủa"]
	G --> H2["Linear head:<br/>kính vỡ"]
	G --> H3["Linear head:<br/>trẻ khóc"]
	G --> H4["Linear head: người lớn khóc<br/>dùng 2 cửa sổ"]
	F --> H5["Tiếng nổ<br/>chỉ dùng điểm AudioSet"]
	H1 --> S["8 điểm, dịch theo<br/>từng môi trường"]
	H2 --> S
	H3 --> S
	H4 --> S
	H5 --> S
	S --> R1["Luật k trên n"]
	S --> R2["Luật tích lũy"]
	S --> R3["Cảnh báo sớm"]
	R1 --> O["Chỉ cần một luật đúng"]
	R2 --> O
	R3 --> O
	O --> N["Đổi tên âm dễ nhầm"]
	N --> Z["Cảnh báo"]
```

## Bước 1. Cắt âm thanh thành cửa sổ

RSED chuyển âm thanh về một kênh ở 32 kHz. RSED giữ 2 giây gần nhất và phân tích lại mỗi giây. Hai cửa sổ cạnh nhau chồng lên nhau 1 giây, nên một âm dài tối đa 1 giây luôn nằm trọn trong ít nhất một cửa sổ.

## Bước 2. Vẽ phổ

Mạng nơ-ron không đọc các mẫu âm thanh. Mạng đọc phổ log-mel, là một bức ảnh có một trục là thời gian và một trục là độ cao của âm. Mỗi cột gồm 25 ms âm thanh, và cứ 10 ms có một cột mới. Một cửa sổ thành 128 dải độ cao × 200 cột.

## Bước 3. Tạo đặc trưng

EfficientAT MN04 là mạng nơ-ron đã học nhận ra 527 loại âm thanh từ AudioSet, một bộ dữ liệu công khai lớn. RSED chạy bản INT8 của mạng, nặng 969.552 byte. Với mỗi cửa sổ, mạng cho ra hai nhóm số. Cả hai nhóm gọi chung là đặc trưng, hay embedding.

| Nhóm | Số lượng | Nội dung |
|---|---:|---|
| Đặc trưng khối | 192 | Trung bình của các kênh sau khối 5, 11, 13 và 15, lần lượt có 16, 48, 64 và 64 giá trị. Nhóm này mô tả âm thanh mà không gọi tên |
| Điểm AudioSet | 29 | Điểm mà mạng tự cho 29 loại, ví dụ còi hú, tiếng khóc, kính vỡ và bát đĩa |

Phần lớn phép tính nằm ở mạng này, và mạng chỉ chạy một lần cho mỗi cửa sổ. Trên ESP32, [engine riêng của RSED](7-engine.md) chạy mạng. Mọi bước sau đó mất chưa đến 2 ms trên ESP32-S3.

## Bước 4. Cho điểm từng âm thanh

Một linear head nhân từng đặc trưng với một trọng số đã học rồi cộng lại. RSED chỉ huấn luyện các head này. Mạng nơ-ron giữ nguyên.

| Head | Đầu vào | Số trọng số | Âm thanh |
|---|---:|---:|---|
| Chính | 221 | 1.554 | Tiếng hét, chuông báo động, còi hú, chó sủa. Ba đầu ra còn lại không dùng |
| Kính | 221 | 222 | Kính vỡ |
| Trẻ khóc | 221 | 222 | Trẻ khóc |
| Người lớn khóc | 442 | 443 | Người lớn khóc. Head này đọc thêm trung bình của 2 cửa sổ gần nhất |

Tiếng nổ không có head. Điểm của tiếng nổ là điểm lớn hơn giữa hai nhóm loại AudioSet, gồm tiếng nổ và pháo hoa. Mỗi nhóm có một mức gốc riêng.

Kết quả là một logit, tức một số không có giới hạn. [Môi trường](2-profiles-and-tuning.md) bạn chọn cộng thêm một mức dịch nhỏ. Sau đó hàm sigmoid đổi logit thành điểm từ 0 đến 1.

## Bước 5. Quyết định bằng ba luật

Một điểm cao có thể là ngẫu nhiên, còn một âm thật có thể luôn thấp hơn ngưỡng một chút. Ba luật xử lý các trường hợp này. RSED cảnh báo khi **bất kỳ** luật nào đúng.

### Luật k trên n

Ít nhất k trong n cửa sổ gần nhất phải đạt ngưỡng.

| Âm thanh | Luật |
|---|---|
| Tiếng nổ, còi hú | 1 trên 1 |
| Kính vỡ, tiếng hét, trẻ khóc | 2 trên 3 |
| Người lớn khóc | 2 trên 2 |
| Chuông báo động, chó sủa | 3 trên 4 |

Ví dụ với kính vỡ ở môi trường Yên tĩnh, có ngưỡng 0,921:

| Cửa sổ | Điểm | Đạt ngưỡng | Số cửa sổ đạt, trong 3 cửa sổ gần nhất | Cảnh báo |
|---:|---:|---|---:|---|
| 1 | 0,30 | Không | 0 | Không |
| 2 | 0,95 | Có | 1 | Không |
| 3 | 0,40 | Không | 1 | Không |
| 4 | 0,97 | Có | 2 | **Có** |

### Luật tích lũy

Luật này tìm các âm luôn nằm ngay dưới ngưỡng. RSED đổi từng điểm sang log-odds, `ln(điểm / (1 - điểm))`, rồi cộng 3 cửa sổ gần nhất. RSED cảnh báo khi tổng đạt một ngưỡng thứ hai.

Ví dụ với tiếng hét ở môi trường Yên tĩnh, có ngưỡng thứ nhất là 0,968 và tổng cần đạt 8,08:

| Cửa sổ | Điểm | Log-odds | Tổng | Cảnh báo |
|---:|---:|---:|---:|---|
| 1 | 0,95 | 2,94 | 2,94 | Không |
| 2 | 0,95 | 2,94 | 5,89 | Không |
| 3 | 0,95 | 2,94 | 8,83 | **Có** |

Tổng tính lại từ 0 sau khi luật k trên n đúng.

### Cảnh báo sớm

Có âm rõ đến mức chỉ cần một cửa sổ. Cảnh báo sớm so logit của cửa sổ hiện tại với một ngưỡng cao. Với hầu hết các âm, luật này xem thêm tối đa 8 cửa sổ trước đó, nên một điểm tăng đột ngột được tính khác với một điểm lúc nào cũng cao.

| Môi trường | Âm có cảnh báo sớm |
|---|---|
| Yên tĩnh | Kính vỡ, tiếng hét, chó sủa |
| Bệnh viện | Kính vỡ, tiếng hét, chó sủa, trẻ khóc |

Ở môi trường Bệnh viện, một cửa sổ có điểm trẻ khóc 0,998 tạo cảnh báo ngay. Ở môi trường Yên tĩnh, cửa sổ đó phải chờ thêm một cửa sổ nữa.

## Bước 6. Đổi tên các âm dễ nhầm

Có hai cặp âm dễ nhầm với nhau. Khi một cửa sổ báo chó sủa mà điểm người lớn khóc từ 0,99 trở lên, cảnh báo được ghi là người lớn khóc. Tiếng hét đổi thành trẻ khóc theo cùng cách. Bước này chỉ đổi tên, không bao giờ bỏ cảnh báo.

## Bước 7. Gộp thành một cảnh báo

Các cửa sổ liên tiếp có báo được gộp thành một cảnh báo có thời điểm bắt đầu. Vì vậy một âm dài 10 giây tạo một cảnh báo, không phải mười.

## Vì sao RSED dùng thiết kế này

- **Một mạng cho mọi âm.** ESP32-S3 chỉ đủ thời gian cho một mạng mỗi giây. Một linear head rất nhỏ, nên tám âm tốn gần bằng một âm.
- **Giữ nguyên mạng, chỉ học các head nhỏ.** Bạn huấn luyện lại được một âm mà không đổi các âm khác, và cần ít âm thanh hơn nhiều.
- **Luật nằm ngoài mạng.** Đổi ngưỡng không cần huấn luyện lại. Nhờ vậy hai môi trường dùng chung một mô hình.
- **Cửa sổ 2 giây.** Cửa sổ ngắn hơn có ít âm thanh để đánh giá. Cửa sổ dài hơn tốn thời gian tính và báo chậm hơn.

## Tìm trong mã nguồn

| Bước | Tệp |
|---|---|
| Luật, ngưỡng và mức dịch của Strix 4.0 | [`spec.json`](../../../src/rsed/resources/detectors/strix_4.0/spec.json) |
| Ba luật và bước đổi tên | [`decision.py`](../../../src/rsed/detector/decision.py) |
| Điểm của từng âm | [`sources.py`](../../../src/rsed/detector/sources.py) |
| Cùng các quyết định đó bằng C | [`rsed_detector.c`](../../../rsed_c/core/rsed_detector.c) |

Trang [Cấu trúc mã nguồn](../7-development/1-source-structure.md) mô tả phần còn lại của mã.

---

**Trang trước:** [Tìm ngưỡng cho nơi của bạn](../7-development/10-tune-thresholds.md) · **Trang tiếp theo:** [Hai môi trường và cách tune](2-profiles-and-tuning.md)
