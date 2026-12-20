# Hai môi trường và cách tune

[Tài liệu](../README.md) › Phần 8. Cách RSED hoạt động › Trang 2 trên 6 · [English](../../en/8-how-it-works/2-profiles-and-tuning.md)

Mỗi mô hình có sẵn có hai môi trường, Yên tĩnh (`home`) và Bệnh viện (`hospital`). Cả hai dùng chung mạng nơ-ron và các head đã huấn luyện. Mỗi môi trường có ngưỡng riêng, được tune trên khoảng 24 giờ âm thanh nền.

## Vì sao một bộ ngưỡng là không đủ

Mô hình phải nghe âm thanh của một nơi suốt cả ngày. Trong phòng yên tĩnh có ít âm gây nhầm, nên mô hình dùng được ngưỡng nhạy và tìm thêm nhiều sự kiện thật. Ở nơi đông người, tiếng nói, bát đĩa và máy móc có điểm cao nhiều lần mỗi giờ. Cùng các ngưỡng đó sẽ báo nhầm cả ngày, và mọi người sẽ không còn tin cảnh báo.

Tune là chỉnh các ngưỡng theo âm thanh nền của một kiểu nơi. Mục tiêu là tìm được nhiều sự kiện nhất trong khi số cảnh báo sai vẫn thấp.

## Mỗi môi trường được tune trên dữ liệu nào

| Môi trường | Dành cho | Âm thanh nền | Độ dài |
|---|---|---|---:|
| Yên tĩnh (`home`) | Phòng ngủ, nhà ở, phòng bệnh yên tĩnh | SINS: ngày đầu tiên thu trong một ngôi nhà thật | 23,97 giờ |
| Bệnh viện (`hospital`) | Không gian trong nhà đông người | CochlScene: quán cà phê, nơi đông người trong nhà, thang máy và nhà hàng, mỗi loại 6 giờ | 23,85 giờ |

Không có bộ dữ liệu công khai nào chứa 24 giờ âm thanh bệnh viện. Môi trường Bệnh viện dùng bốn bối cảnh trên để mô phỏng gần đúng. Âm thanh này không được thu trong bệnh viện.

## Cách tune

1. Chạy mô hình trên âm thanh nền. Âm thanh này không có sự kiện cần tìm, nên mọi cảnh báo đều tính là sai.
2. Với từng âm, tìm ngưỡng nhạy nhất mà số cảnh báo sai vẫn nằm trong giới hạn.
3. Làm tương tự với luật tích lũy. Đặt cảnh báo sớm và mức dịch điểm của từng âm.
4. Lưu các số vào [`spec.json`](../../../src/rsed/resources/detectors/strix_4.0/spec.json). Trọng số của mạng và của các head không đổi.

Mọi cảnh báo trên âm thanh dùng để tune đều tính là false positive. Lúc tune, âm thanh được giữ ở độ chính xác đầy đủ. App và bo dùng âm thanh 16 bit, nên điểm số lệch một chút và vài điểm vượt qua ngưỡng ở rất gần.

| Âm thanh dùng để tune | Cảnh báo lúc tune | Cảnh báo với âm thanh 16 bit |
|---|---:|---:|
| SINS, 23,97 giờ, Yên tĩnh | 12 (0,50 mỗi giờ) | 29 (1,21 mỗi giờ) |
| CochlScene, 23,85 giờ, Bệnh viện | 15 (0,63 mỗi giờ) | 21 (0,88 mỗi giờ) |

Các kết quả đo [bên dưới](#nếu-chọn-sai-môi-trường) dùng âm thanh 16 bit.

Cần đủ một ngày vì một ngôi nhà có âm thanh khác nhau vào buổi sáng, buổi trưa và ban đêm. Một phép thử trước đây tune một mô hình MN04 INT8 có cửa sổ 5 giây trên những giờ đầu của SINS, bắt đầu từ ban đêm. Sau đó phép thử đếm cảnh báo sai ở những ngày sau.

| Âm thanh dùng để tune | Cảnh báo sai mỗi giờ ở những ngày sau |
|---|---:|
| 1 giờ đầu | 61,85 |
| 6 giờ đầu | 9,13 |
| 12 giờ đầu | 6,77 |
| 24 giờ đầu | **0,66** |

[Báo cáo của phép thử này](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/site_calibration.md)

### Tìm trong mã nguồn

| Số trong `spec.json` | Mã tìm ra số đó |
|---|---|
| Ngưỡng của luật k trên n và luật tích lũy | [`calibration.py`](../../../src/rsed/detector/calibration.py) |
| Mức gốc của tiếng nổ và pháo hoa | `CalibratedOr` trong [`sources.py`](../../../src/rsed/detector/sources.py) |
| Mức điểm để đổi tên âm dễ nhầm | [`relabel.py`](../../../src/rsed/build/relabel.py) |
| Ngưỡng của kính vỡ | [`selected_early.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_full_audioset/selected_early.py) |
| Mức dịch điểm của từng âm | `shifts` trong [`separate.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/glass_retrain/separate.py) |
| Cảnh báo sớm | [`final_validation.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_score_history/final_validation.py), [`hospital_early.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/hospital_early.py) |

Ba dòng đầu nằm trong RSED, và `rsed build freeze` chạy chúng cho [công thức Strix 3.5](../7-development/5-rebuild-a-detector.md). Strix 4.0 giữ nguyên các số đó. Ba dòng cuối được thêm sau này bằng các script trên nhánh `research`. Các script này cần những tệp trung gian không có trong kho mã nguồn.

Để chạy phần tìm ngưỡng trên âm thanh của bạn, đọc [Tìm ngưỡng cho nơi của bạn](../7-development/10-tune-thresholds.md).

## Nếu chọn sai môi trường

Phép thử này chạy cả hai môi trường của Strix 4.0 trên cả hai kiểu âm nền. Ngưỡng của mỗi môi trường đến từ khoảng 24 giờ tune ở trên. Cảnh báo được đếm trên âm nền khác, ghi ở cột đầu. Âm nền này không có sự kiện được gắn nhãn, nên **mọi cảnh báo trong thời gian đó đều tính là false positive**.

| Âm nền dùng để đo | Môi trường đã chọn | False positive | False positive mỗi giờ | Recall với âm thanh lớn |
|---|---|---:|---:|---:|
| Nhà yên tĩnh, SINS, 21,57 giờ | **Yên tĩnh** | 20 | **0,93** | **82,2%** |
| | Bệnh viện | 6 | 0,28 | 68,1% |
| Nơi đông người, CochlScene Val, 6,47 giờ | Yên tĩnh | 54 | 8,35 | 91,4% |
| | **Bệnh viện** | 4 | **0,62** | **81,9%** |
| Nơi đông người, CochlScene Test, 6,61 giờ | Yên tĩnh | 109 | 16,49 | 91,2% |
| | **Bệnh viện** | 13 | **1,97** | **82,6%** |

Recall đếm các sự kiện được báo đúng tên trong 5 giây, khi sự kiện lớn hơn âm nền 20 hoặc 30 dB. Âm thanh nhỏ hơn có recall thấp hơn. Trang [Mô hình và điểm số](../6-reference/7-detectors-and-scores.md#đoạn-sự-kiện-trộn-vào-âm-nền-thật) có recall ở từng mức và kết quả trên 98 bản ghi thực tế.

- Ở nơi đông người, Yên tĩnh báo nhiều gấp 8 đến 14 lần so với Bệnh viện.
- Trong nhà yên tĩnh, Bệnh viện tìm được ít âm thanh lớn hơn khoảng 14 điểm phần trăm.
- Ít cảnh báo hơn cũng có cái giá. Ở nơi đông người, recall của Bệnh viện thấp hơn Yên tĩnh khoảng 9 điểm phần trăm.

Một số bản ghi nền có thể chứa sự kiện thật mà chưa ai gắn nhãn, nên số false positive thật có thể thấp hơn. Với CochlScene Val, người phát triển đã nghe các đoạn đáng ngờ, và phép thử bỏ các đoạn có sự kiện thật hoặc chưa rõ. CochlScene Test chưa được nghe kiểm tra hết. Hãy so hai môi trường trên cùng một âm nền. Đừng so recall của SINS với CochlScene, vì âm thanh SINS chỉ có đến 8 kHz.

[Cách đo và dữ liệu của phép thử này](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/profiles/README.md)

## Trước và sau 24 giờ tune

Các phép thử này dùng những mô hình trước đây có cùng mạng MN04, khi mạng chưa được đổi sang INT8. "Trước" là ngưỡng chung lấy từ TUT ASC, một bộ dữ liệu công khai thu ở những nơi khác. "Sau" là ngưỡng lấy từ 24 giờ âm thanh của nơi ghi ở cột đầu. Riêng Strix 4.0 chưa từng được đo với ngưỡng chung.

| Nơi | Mô hình | Cảnh báo sai mỗi giờ | Recall với sự kiện lớn tiếng |
|---|---|---:|---:|
| Nhà yên tĩnh, SINS | MN04 không có head đã huấn luyện | 0,74 → **0,07** | 65,3% → 58,8% |
| Nơi đông người, CochlScene | Một bản Strix đầu tiên, có head đã huấn luyện | 5,30 → **1,06** | 82,4% → 69,2% |

Lớn tiếng nghĩa là lớn hơn âm nền từ 20 đến 30 dB. Sự kiện nhỏ tiếng hơn bị giảm nhiều hơn: ở nơi đông người, recall với sự kiện từ 6 đến 12 dB giảm từ 60,8% xuống 35,4%. Ở dòng thứ hai, "sau" là trung vị của năm lần chọn 24 giờ. [Báo cáo nhà yên tĩnh](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/baseline_0h_to_24h.md) · [Báo cáo nơi đông người](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_hospital_calibration_fp32.md)

## Chọn môi trường

- Dùng **Yên tĩnh** trong phòng ngủ, nhà ở hoặc phòng ít người.
- Dùng **Bệnh viện** ở nơi có người nói chuyện, ăn uống hoặc qua lại gần như cả ngày.
- Nếu chưa chắc, chạy mỗi môi trường một ngày với [nghe trực tiếp](../2-app/5-live-listening.md) rồi so hai log cảnh báo.

RSED không tự tune theo phòng của bạn. Cả app và bo đều không tự đổi ngưỡng. Bạn có thể [tìm ngưỡng cho nơi của mình](../7-development/10-tune-thresholds.md) bằng một script Python. Nếu một âm hay bị báo nhầm trong phòng của bạn, bạn có thể [tắt báo cho âm đó](../2-app/5-live-listening.md).

---

**Trang trước:** [Từ âm thanh đến cảnh báo](1-architecture.md) · **Trang tiếp theo:** [Máy tính và ESP32 khác nhau thế nào](3-pc-and-esp32.md)
