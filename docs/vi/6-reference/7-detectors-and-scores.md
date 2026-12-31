# Mô hình và điểm số

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 7 trên 10 · [English](../../en/6-reference/7-detectors-and-scores.md)

App và các lệnh dùng được các mô hình này mà không cần tải thêm gì.

## Các mô hình có sẵn

Chạy `rsed detectors` để tìm mã mô hình có sẵn dùng với `rsed real-life run --model`. Mỗi [gói](../../../src/rsed/resources/detectors) gồm mô hình trích xuất đặc trưng, cấu hình, các bộ phân loại đã huấn luyện và quy tắc cảnh báo.

```bash
rsed detectors                   # Liệt kê bộ phát hiện và cấu hình đã cài
rsed detectors strix_4.0         # Xem các loại âm thanh, đặc trưng và độ dài cửa sổ và bước trượt
rsed models                      # Liệt kê các mạng EfficientAT dùng cho rsed infer
rsed real-life run --help        # Xem các tùy chọn và ví dụ của lệnh
```

Khi viết tập lệnh, thêm `--json` vào `rsed detectors` hoặc `rsed models` để nhận kết quả dạng JSON. Dùng `rsed --help` để xem tất cả các lệnh.

| Mã gói | Backbone | Cấu hình | Khi nào nên dùng |
|---|---|---|---|
| [`strix_4.0`](../../../src/rsed/resources/detectors/strix_4.0) | MN04 | Cả hai | Bắt đầu với bản ghi mới |
| [`tyto_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/tyto_3.6/README.md) | MN02 | Cả hai | Thử mô hình nhỏ hơn với 54 đặc trưng mỗi cửa sổ |
| [`strix_3.8`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/README.md) | MN04 | Cả hai | So sánh với ngưỡng cảnh báo của phiên bản trước |
| [`strix_3.7_quiet`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) | MN04 | Quiet | So sánh khả năng phát hiện tiếng người lớn khóc trong phòng yên tĩnh |
| [`strix_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.6/README.md) | MN04 | Cả hai | Tái lập thí nghiệm phát hiện tiếng kính vỡ |

## Kết quả của Strix 4.0

Mô hình được thử trên ba loại âm thanh. Cả ba dùng cùng hai cách đếm và cùng hai giới hạn thời gian.

| Từ | Ý nghĩa |
|---|---|
| Recall | Tỷ lệ sự kiện đã gắn nhãn mà mô hình tìm được |
| Class-aware | Cảnh báo phải ghi đúng loại âm |
| Class-agnostic | Cảnh báo với loại âm nào cũng được tính, vì bạn vẫn được báo kịp lúc |
| @5s | Cảnh báo đến trong 5 giây sau khi sự kiện bắt đầu |
| @any | Cảnh báo đến bất kỳ lúc nào trong sự kiện |
| Precision | Tỷ lệ cảnh báo đúng |
| F1 | Một số gộp cả recall và precision |

Xem class-agnostic khi bạn chỉ cần biết có chuyện xảy ra. Xem class-aware khi loại âm quyết định việc bạn sẽ làm.

### Bản ghi thực tế

98 bản ghi từ YouTube, phim và chương trình truyền hình với 355 sự kiện đã gắn nhãn, tổng cộng 99,8 phút. Cùng các bản ghi đó được chạy trên PC và trên ESP32-S3.

| Môi trường | Thiết bị | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---|---:|---:|---:|---:|
| Yên tĩnh (`home`) | PC | 287/355 (80,85%) | 310/355 (87,32%) | 305/355 (85,92%) | 323/355 (90,99%) |
| Yên tĩnh | ESP32-S3 | 284/355 (80,00%) | 311/355 (87,61%) | 303/355 (85,35%) | 322/355 (90,70%) |
| Bệnh viện (`hospital`) | PC | 251/355 (70,70%) | 276/355 (77,75%) | 272/355 (76,62%) | 292/355 (82,25%) |
| Bệnh viện | ESP32-S3 | 244/355 (68,73%) | 271/355 (76,34%) | 270/355 (76,06%) | 291/355 (81,97%) |

| Môi trường | Thiết bị | Precision của cảnh báo | F1 @5s |
|---|---|---:|---:|
| Yên tĩnh (`home`) | PC | 70,09% | 75,08% |
| Yên tĩnh | ESP32-S3 | 70,81% | 75,13% |
| Bệnh viện (`hospital`) | PC | 75,58% | 73,06% |
| Bệnh viện | ESP32-S3 | 77,60% | 72,90% |

F1 dùng recall class-aware. Bộ chấm chấp nhận [hai cặp âm tương tự](../../../src/rsed/reallife/evaluate.py), chuông báo động với còi hú và tiếng hét với người lớn khóc, khi điểm của loại âm được gắn nhãn cũng rất cao.

Từng loại âm trên PC, trong 5 giây:

| Âm thanh | Sự kiện | Yên tĩnh, class-aware | Yên tĩnh, class-agnostic | Bệnh viện, class-aware | Bệnh viện, class-agnostic |
|---|---:|---:|---:|---:|---:|
| Tiếng nổ | 66 | 58 | 61 | 46 | 54 |
| Người lớn khóc | 64 | 44 | 49 | 36 | 39 |
| Trẻ khóc | 56 | 54 | 56 | 49 | 53 |
| Chó sủa | 52 | 45 | 46 | 45 | 46 |
| Tiếng hét | 51 | 41 | 45 | 40 | 43 |
| Kính vỡ | 44 | 25 | 31 | 15 | 20 |
| Còi hú | 16 | 15 | 16 | 15 | 16 |
| Chuông báo động | 6 | 5 | 6 | 5 | 5 |

Kính vỡ là âm yếu nhất. Âm này ngắn, và tiếng bát đĩa, dao nĩa nghe khá giống. Chuông báo động và còi hú có ít sự kiện, nên một sự kiện làm tỷ lệ thay đổi nhiều.

Bảng này là kết quả lúc phát hành. Với mã C tính phổ mà RSED dùng từ phiên bản 0.5.0, Yên tĩnh tìm được 289 sự kiện trong 5 giây và 306 sự kiện khi bỏ giới hạn. Kết quả của Bệnh viện giữ nguyên. Khi kiểm thử hồi quy, hãy [kiểm tra bộ nhãn và môi trường chạy](../7-development/4-tests.md#tạo-lại-kết-quả-tham-chiếu) trước khi so sánh.

### Đoạn sự kiện trộn vào âm nền thật

Phép thử này trộn các đoạn sự kiện vào âm nền ở nhiều mức âm lượng. Bảng đầu là kết quả với âm thanh lớn, tức lớn hơn âm nền 20 hoặc 30 dB. Ở các cột class-aware, sự kiện phải được báo đúng tên của nó.

| Âm nền | Nơi | Môi trường | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---|---|---:|---:|---:|---:|
| SINS Test | Nhà yên tĩnh | Yên tĩnh | 728/886 (82,17%) | 739/886 (83,41%) | 741/886 (83,63%) | 757/886 (85,44%) |
| CochlScene Val | Nơi đông người | Bệnh viện | 726/886 (81,94%) | 739/886 (83,41%) | 737/886 (83,18%) | 748/886 (84,42%) |
| CochlScene Test | Nơi đông người | Bệnh viện | 702/850 (82,59%) | 714/850 (84,00%) | 715/850 (84,12%) | 724/850 (85,18%) |

Recall cao khi âm thanh lớn và giảm khi âm thanh nhỏ hơn. Recall class-aware @5s ở từng mức:

| Mức so với âm nền | Yên tĩnh trên SINS | Bệnh viện trên CochlScene Val |
|---|---:|---:|
| Lớn, +20 và +30 dB | 728/886 (82,17%) | 726/886 (81,94%) |
| Vừa, +6, +10 và +12 dB | 466/1.017 (45,82%) | 563/1.017 (55,36%) |
| Bằng âm nền, 0 dB | 42/372 (11,29%) | 90/372 (24,19%) |

Âm thanh SINS chỉ có đến 8 kHz còn CochlScene thì không, nên chỉ so các số trên cùng một âm nền. CochlScene Test không có đoạn người lớn khóc. Mọi số ở đây đến từ mô hình INT8 chạy trên PC, với âm thanh 16 bit giống như app dùng.

### Cảnh báo trên âm nền

Ngưỡng đến từ [khoảng 24 giờ tune](../8-how-it-works/2-profiles-and-tuning.md#cách-tune). Cảnh báo được đếm trên âm nền khác, ghi ở cột đầu. Âm nền này không có sự kiện được gắn nhãn, nên mọi cảnh báo đều tính là false positive.

| Âm nền | Môi trường | Độ dài | False positive | False positive mỗi giờ |
|---|---|---:|---:|---:|
| SINS Test và các ngày sau, nhà yên tĩnh | Yên tĩnh | 21,57 giờ | 20 | 0,93 |
| CochlScene Val, nơi đông người | Bệnh viện | 6,47 giờ | 4 | 0,62 |
| CochlScene Test, nơi đông người | Bệnh viện | 6,61 giờ | 13 | 1,97 |

Người phát triển đã nghe các đoạn đáng ngờ của CochlScene Val và bỏ các đoạn có sự kiện thật hoặc chưa rõ. Hai dòng còn lại có thể chứa sự kiện thật. Trang [Hai môi trường và cách tune](../8-how-it-works/2-profiles-and-tuning.md) có cùng phép thử khi chọn sai môi trường.

Âm thanh CochlScene thay cho một bệnh viện đông người. Âm thanh này không được thu trong bệnh viện, nên hãy thử RSED tại nơi của bạn trước.

### Nguồn số liệu

[Ghi chú phát hành](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [Kết quả PC](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [Kết quả ESP32-S3](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [Bản trộn và âm nền](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/profiles/README.md) · [So sánh 16 phiên bản mô hình](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Tốc độ trên ESP32-S3

Strix 4.0 chạy kịp thời gian thực trên ESP32-S3 ở 240 MHz, với cửa sổ 2 giây và bước trượt (hop) 1 giây. [Engine riêng của RSED](../8-how-it-works/7-engine.md) chạy mạng nơ-ron. Mô hình của bạn chạy bằng engine khác, nên hãy [đo nó trên bo](../8-how-it-works/4-speed.md#mô-hình-của-bạn-cần-đo-lại).

Bảng sau là thời gian trung vị cho mỗi giây âm thanh, từ âm thanh đến luật cảnh báo của cả hai môi trường. Thời gian truyền qua USB không được tính.

| Phần đang chạy trên bo | Có PSRAM octal | Không có PSRAM |
|---|---:|---:|
| Chỉ nhận âm thanh qua USB | 115,5 ms | 113,7 ms |
| Mic, Wi-Fi và MQTT cùng lúc | 115,6 ms | 114,2 ms |

Cửa sổ đầu tiên sau khi khởi động mất 167 ms, vì chưa có giây nào trước đó để dùng lại.

| Bộ nhớ khi dùng mic, Wi-Fi và MQTT | Có PSRAM octal | Không có PSRAM |
|---|---:|---:|
| RAM trong còn trống, mức thấp nhất | 60 KiB | 42 KiB |
| PSRAM còn trống | 5,25 MiB | Không có |

Bài đo bộ nhớ dài khoảng 35 giây. Trong thời gian đó server MQTT khởi động lại ba lần, và lần nào bo cũng kết nối lại được. Bubo 3.5 là mô hình lớn nhất. Khi không có PSRAM, mức thấp nhất của nó trong cùng bài đo là 27 KiB.

Phiên bản 0.26.0 còn trống 81 KiB RAM trong ở mức thấp nhất khi có PSRAM. Phiên bản mới còn ít hơn, vì mạng nơ-ron giờ làm việc trong RAM trong.

Mọi số đo đến từ một ESP32-S3 N16R8. Ở cột thứ hai, firmware chạy khi PSRAM đã tắt. Dòng đầu là trung vị của 50 cửa sổ từ 12 bản ghi, dòng thứ hai là trung vị của 24 cửa sổ từ đầu vào mic. Với PSRAM, cả 99 bản ghi gồm 5.918 cửa sổ cũng đã chạy qua USB. Trung vị là 115,4 ms, và kết quả giống phiên bản 0.26.0 đến từng byte.

Ứng dụng của Strix 4.0 chiếm **1,82 MiB** flash khi hỗ trợ PSRAM và 1,78 MiB khi không. Mô hình dùng một lõi, lõi còn lại chạy Wi-Fi, MQTT và USB. Trang [Vì sao RSED đủ nhanh cho ESP32](../8-how-it-works/4-speed.md) có từng bước trước và sau. Trang [Engine riêng của RSED](../8-how-it-works/7-engine.md#tốc-độ-đến-từ-đâu) có thời gian của các mô hình khác.

Chưa biết tốc độ của ESP32 gốc, vì firmware của chip này mới chạy trong trình giả lập.

---

**Trang trước:** [Gói mô hình](6-detector-packages.md) · **Trang tiếp theo:** [Mic và bo mạch được hỗ trợ](8-hardware.md)
