# Vì sao MN02 + GMM 1 s bỏ sót 567 sự kiện?

## Kết luận

**Giới hạn chính nằm ở điểm bất thường so với nền.** Có 539/567 ca bỏ sót mà điểm GMM
không vượt ngưỡng ở bất kỳ cửa sổ nào. Với 428/490 ca bỏ sót có bản đối chứng cùng nền,
việc thêm sự kiện làm điểm tăng tại mốc nhãn, song mức tăng vẫn chưa đủ để báo.

Giữ nguyên MN02, 96 đặc trưng `blocks`, cửa sổ 1 s, hop 0,5 s và GMM 12 thành phần, bỏ
bước L2 sau z-score tăng recall từ **24,4% lên 34,1%**, với **9,60 báo nhầm/giờ**.
Dùng embedding thô cho **34,3%** với **10,08 báo nhầm/giờ**. Nếu mục tiêu là ba lớp đã
biết, một đầu phân loại tuyến tính trên chính 96 chiều đạt **63,5%** với
**8,48 báo nhầm/giờ** ở ngưỡng bảo thủ hơn. Điều này cho thấy embedding chứa tín hiệu
về các sự kiện mà khoảng cách tới phân phối nền chưa khai thác hết.

Số liệu dưới đây dùng lại các tập của [benchmark gốc](report.md).
`devtrain` dùng để fit, ngưỡng lấy từ clip nền `devtest`, và số liệu chính đo trên
`evaltest`. Đây là điều tra hậu nghiệm trên benchmark đã xem kết quả. Các con số là
bằng chứng trong bộ dữ liệu này và cần một tập mới để xác nhận mức cải thiện khi triển khai.

## 1. Điểm GMM của các ca bỏ sót

Baseline phát hiện **183/750** sự kiện với **8,96 đợt báo nhầm/giờ**. Dùng đúng ngưỡng baseline
(S > -67{,}9767), kiểm tra tất cả cửa sổ giao với nhãn onset–offset.

| Kết quả trên clip có sự kiện | Số clip |
|---|---:|
| Đợt báo bắt đầu ở cửa sổ giao với nhãn | 183 |
| Có cửa sổ giao nhãn vượt ngưỡng, đợt báo đã bắt đầu trước đó | 0 |
| Chỉ có cửa sổ ngoài nhãn vượt ngưỡng | 28 |
| Không có cửa sổ nào vượt ngưỡng | 539 |
| **Tổng** | **750** |

Cả 567 ca bỏ sót đều có đỉnh điểm trong khoảng giao với nhãn thấp hơn ngưỡng. Khoảng thiếu
trung vị là **16,24 điểm GMM**. Giá trị này nằm trên thang negative log-density của GMM hiện
tại, nên chỉ dùng để mô tả khoảng cách tới ngưỡng trong cùng cấu hình. Thay quy tắc gộp đợt
báo sẽ không tự khắc phục nhóm 539 ca.

### Đối chứng cùng nền

Ghép từng clip dương tính với một clip chỉ có nền mang cùng `bg_path` trong `evaltest`.
So sánh đỉnh điểm của đúng các cửa sổ giao với sự kiện ở cả hai bản trộn. Có đối chứng cho
**650/750** sự kiện và **490/567** ca bỏ sót. Kiểm tra ngẫu nhiên 60 cặp trên một đoạn 0,5 s
nằm ngoài vùng sự kiện cho hệ số biên độ và độ tương đồng waveform bằng 1 ở độ chính xác
ba chữ số thập phân.

| Lớp | Điểm tăng sau khi ghép sự kiện | Điểm tăng trong các ca bỏ sót có đối chứng |
|---|---:|---:|
| `babycry` | 203/214 | 99/110 |
| `glassbreak` | 187/210 | 160/183 |
| `gunshot` | 198/226 | 169/197 |
| **Tổng** | **588/650 (90,5%)** | **428/490 (87,3%)** |

Tín hiệu sự kiện thường đã làm điểm tăng. Một nền có điểm rất thấp vẫn có thể giữ bản trộn
dưới ngưỡng toàn cục sau khi cộng sự kiện. Đối chứng này dùng bản chỉ có nền của chính tệp
đó, vốn không có sẵn trong luồng sử dụng thực tế. Thử dùng trung vị điểm quá khứ làm tham
chiếu cục bộ cho kết quả ở mục 4.

### Thời lượng, EBR và loại sự kiện

| Thời lượng sự kiện | Phát hiện baseline | Recall |
|---|---:|---:|
| Dưới 0,5 s | 12/161 | 7,5% |
| 0,5 đến dưới 1 s | 33/218 | 15,1% |
| 1 đến dưới 2 s | 104/281 | 37,0% |
| Từ 2 s trở lên | 34/90 | 37,8% |

Thời lượng trung vị là **0,82 s** trong nhóm bỏ sót, so với **1,30 s** trong nhóm phát hiện.
Có **149/253** sự kiện vẫn bị bỏ sót dù chiếm ít nhất 99,5% của một cửa sổ nào đó. Hiện tượng
pha với nền trong một cửa sổ 1 s là một khả năng đối với sự kiện ngắn. Số liệu theo thời lượng
chưa tách riêng tác động của lớp, mức EBR và cảnh nền. Ở EBR −6, 0 và +6 dB, baseline lần
lượt phát hiện **39/245 (15,9%)**, **58/246 (23,6%)** và **86/259 (33,2%)**.

## 2. Sửa ngay trong phương pháp chỉ học từ nền

Chọn biến thể GMM theo recall trên `devtest`, với ngân sách hiệu chỉnh 12 đợt báo nhầm/giờ.
Lưới thử ba kiểu chuẩn hoá và 4, 12, 24 thành phần. Sau khi chọn embedding thô với 12
thành phần, chạy lại đối chứng z-score ở đúng cùng số thành phần để tách tác động của L2.

| GMM 12 thành phần | Dev recall | Eval phát hiện | Eval recall | Eval trong 1 s | Eval báo nhầm/giờ |
|---|---:|---:|---:|---:|---:|
| Z-score + L2 | 25,2% | 183/750 | 24,4% | 11,6% | 8,96 |
| Z-score | 34,5% | 256/750 | 34,1% | 22,7% | 9,60 |
| Embedding thô | 34,9% | 257/750 | 34,3% | 22,8% | 10,08 |

L2 đưa vector về cùng chuẩn và bỏ phần độ lớn. Điểm chỉ dựa trên chuẩn L2 của vector
**đã z-score** tự phát hiện **134/750 (17,9%)** với **8,32 báo nhầm/giờ**. Cùng với kết
quả z-score so với z-score + L2, đây là bằng chứng độ lớn trong không gian đã z-score
có thông tin về sự kiện. Điểm độ lớn của vector thô đứng riêng chỉ phát hiện 34/750 và
báo nhầm 40,80 lần/giờ, vì vậy kết quả không đủ để xem norm thô là một bộ phát hiện hữu ích.

So với baseline, GMM thô **giữ được 138 ca, tìm thêm 119 ca và mất 45 ca**. Tăng ròng 74 ca.
Lợi ích tập trung ở tiếng trẻ khóc và kính vỡ. Gunshot giảm nhẹ từ 34 xuống 30 ca.

CLI đã thêm `--norm none` và `--norm zscore`. Mặc định `zscore_l2` vẫn tái lập lượt
quét cũ. Ví dụ chạy lại GMM thô cùng KNN và LOF trên workstation đã có cache:

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
PYTHONPATH=src "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \
  --root "$RSED_PROJECT/data/tut_rare2017" \
  --checkpoint-dir "$RSED_PROJECT/checkpoints" \
  --model mn02 --window 1 --hop 0.5 --features blocks --norm none \
  --out-dir results/tut_rare2017_mn02_diagnosis/raw_cli
```

Thay `--norm none` bằng `--norm zscore` để chạy biến thể chỉ z-score, và dùng đường dẫn
đầu ra khác để giữ cả hai kết quả.

## 3. Âm thanh mục tiêu đã biết

Hai thí nghiệm giữ nguyên backbone và sử dụng cùng cửa sổ 1 s.

- **AudioSet có sẵn.** Dùng ba logits `Baby cry, infant cry` (23), `Shatter` (443) và
  `Gunshot, gunfire` (427). Đặt mốc từng logit trên nền `devtest` ở 4 báo nhầm/giờ,
  lấy max độ lệch so với ba mốc, rồi đặt một ngưỡng cho điểm tổng trên nền `devtest`.
  AUROC chẩn đoán giữa đỉnh logit tại sự kiện và đỉnh trên toàn clip nền lần lượt là
  **0,961**, **0,814** và **0,629**. Tiếng súng khó tách bằng logit pretrained hơn
  hai lớp còn lại trong phép đo này.
- **Đầu tuyến tính có giám sát.** Fit `StandardScaler` và multinomial logistic regression
  với `class_weight="balanced"` trên các window nền đã lấy mẫu và những window dương tính
  `devtrain` giao nhãn ít nhất 0,15 s. Bốn lớp gồm ba sự kiện và nền. Điểm là log-odds gộp
  của ba lớp sự kiện so với nền. File recipe cho thấy không trùng `event_path` giữa bất kỳ
  hai split nào. Có 107, 47 và 81 định danh nguồn sự kiện khác nhau trong ba split.

| Cách chấm | Ngân sách ngưỡng trên dev | Eval phát hiện | Eval báo nhầm/giờ | Baby cry / glass break / gunshot phát hiện |
|---|---:|---:|---:|---:|
| GMM nền, embedding thô | 12/h | 257/750 (34,3%) | 10,08 | 147 / 80 / 30 |
| AudioSet ba lớp | 6/h | 312/750 (41,6%) | 7,52 | 189 / 73 / 50 |
| AudioSet ba lớp | 12/h | 350/750 (46,7%) | 19,20 | 197 / 89 / 64 |
| Đầu tuyến tính có giám sát | 3/h | **476/750 (63,5%)** | **8,48** | 204 / 191 / 81 |
| Đầu tuyến tính có giám sát | 12/h | 557/750 (74,3%) | 27,36 | 227 / 219 / 111 |

Với đầu tuyến tính, ngưỡng dev 3/h cho **410/750 (54,7%)** phát hiện trong 1 s.
Kết quả 74,3% ở ngưỡng nới hơn phải đánh đổi bằng 27,36 báo nhầm/giờ trên eval.
Đây là nhánh phát hiện **ba lớp đã biết**, với nhãn `devtrain`. Hiệu quả với
sự kiện ngoài ba lớp và trên thiết bị chưa được đo.

## 4. Các cách thử chưa giải quyết điểm nghẽn

| Thử nghiệm | Kết quả trên `evaltest` |
|---|---|
| Chỉ hạ ngưỡng GMM baseline, ngân sách dev 24/h | 228/750 (30,4%), **26,72** báo nhầm/giờ |
| Chỉ hạ ngưỡng GMM baseline, ngân sách dev 60/h | 295/750 (39,3%), **57,92** báo nhầm/giờ |
| Trừ trung vị điểm nền 4, 10 hoặc 20 cửa sổ quá khứ, bỏ cửa sổ chồng nhau | Tốt nhất 48/750 (6,4%), 6,24 báo nhầm/giờ |
| Fit GMM riêng theo scene với nhãn scene thật, 3 hoặc 6 thành phần | 76 hoặc 162/750, tương ứng 35,52 hoặc 41,44 báo nhầm/giờ |
| OR giữa GMM thô và ba logits AudioSet, hiệu chỉnh tổng ở dev 12/h | 350/750 (46,7%), 12,32 báo nhầm/giờ |

Đổi sang tham chiếu cục bộ hoặc mô hình riêng theo scene theo các cách thử trên chưa nâng
được recall tại mức báo nhầm tương đương. Điều này chỉ áp dụng cho các biến thể đã thử.
Thí nghiệm chưa kiểm tra cửa sổ dưới 1 s, hoặc kết hợp đặc trưng ở nhiều thang thời gian.

**Điểm vận hành đề xuất từ kết quả hiện có.** Với phát hiện âm thanh chưa biết, dùng
MN02 `blocks` + GMM 1 s với `--norm zscore` hoặc `--norm none` làm mốc mới. Với ba lớp TUT
đã biết, đầu tuyến tính cho mức cải thiện lớn nhất trong các thử nghiệm ở mục 3 có
≤12 báo nhầm/giờ trên eval. Mục 6 mở rộng so sánh sang MLP.
Một lần đánh giá độc lập cần cố định mục tiêu báo nhầm và cách chọn ngưỡng trước khi mở nhãn.

## 5. Đối chứng đầu tuyến tính với MN04

Cùng giao thức FP32, cửa sổ 1 s, hop 0,5 s và cùng tập train. Mỗi backbone dùng 8.192 mẫu
nền và 3.659 cửa sổ có nhãn (1.507 `babycry`, 1.074 `glassbreak`, 1.078 `gunshot`).
Đầu logistic regression có 388 tham số trên 96 chiều MN02 và 772 tham số trên 192 chiều
MN04, tính cả bias. Điểm cảnh báo là log-odds của ba lớp sự kiện gộp so với nền.

| Ngân sách trên devtest | MN02 phát hiện / báo nhầm mỗi giờ trên evaltest | MN04 phát hiện / báo nhầm mỗi giờ trên evaltest |
|---:|---:|---:|
| 3/h | 476/750 (63,5%) / 8,48 | 484/750 (64,5%) / 5,44 |
| 6/h | 528/750 (70,4%) / 16,00 | 537/750 (71,6%) / 11,20 |
| 12/h | 557/750 (74,3%) / 27,36 | 570/750 (76,0%) / 20,32 |

Ở ngân sách dev 3/h, MN04 bắt được 220, 183 và 81 sự kiện theo thứ tự trẻ khóc, kính vỡ
và tiếng súng. MN02 tương ứng là 204, 191 và 81. Tổng recall trong vòng 1 s là 57,2%
ở MN04 và 54,7% ở MN02. MN04 có tổng recall cao hơn và báo nhầm thấp hơn ở cả ba điểm
vận hành đã đo. Sự cải thiện không đồng đều theo lớp.

Backbone INT8 1 s của repo có kích thước khoảng 265 KB ở MN02 và 722 KB ở MN04, với
tensor arena TFLite Micro trên máy tính khoảng 157 KB và 236 KB. Chênh lệch bộ nhớ chủ
yếu đến từ backbone. Bảng recall phía trên dùng FP32. Recall INT8 và latency cả pipeline
trên ESP32-S3 vẫn chưa được đo. [Thông số export trong repo](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/README.md#tflite--tflite-micro-export-esp32-s3)

### Đối chiếu các hướng đã công bố

- **Sự kiện mục tiêu và nhãn thời gian.** DCASE 2017 Task 2 công bố 1D-CRNN
  đạt F1 theo sự kiện 93,1%. AdaMD-Balanced báo cáo 94,7% trên tập evaluation với một
  giao thức train dùng dữ liệu trộn thêm. Các số F1 dùng quy tắc onset của DCASE.
  [Kết quả chính thức](https://dcase.community/challenge2017/task-rare-sound-event-detection-results) · [AdaMD](https://arxiv.org/html/1911.06878)
- **Nhà ở thực tế.** ATST-F là baseline mạnh trên RealDESED, đạt 0,731 macro-PSDS1
  trên 15 lớp âm thanh sinh hoạt. DCASE 2024 có mô hình transformer đơn đạt 0,692 PSDS1
  trên bộ DESED public evaluation. Hai dataset và cách tổng hợp metric khác nhau.
  [RealDESED](https://arxiv.org/abs/2607.16736) · [DESED](https://arxiv.org/abs/2407.12997)
- **Lớp chưa học.** WOOT báo cáo unknown recall 18,3% và 14,0% ở hai giai đoạn đầu của
  giao thức open-world DESED và có khoảng 37,4 triệu tham số. Đây là mô hình phát hiện
  sự kiện open-world. Ngưỡng lệch khỏi nền tại một địa điểm là bài toán riêng.
  [WOOT](https://arxiv.org/html/2605.03934v1)
- **SED nhỏ hơn.** EfficientSED có backbone MobileNetV3 theo khung thời gian và
  checkpoint mở. fmn04 và fmn04 + HYBRID có PSDS1 lần lượt 39,52 và 41,37 trên thang
  0–100 của AudioSet Strong. Công bố lấy inference offline làm mục tiêu cho HYBRID
  hai chiều. Một hướng độc lập là FAC + biminGRU với 0,774 triệu tham số và 22,7 ms trên
  Qualcomm QCS8550. Các số này đo trên nền tảng và benchmark riêng.
  [EfficientSED](https://github.com/theMoro/EfficientSED#checkpoints-of-other-fmns--seq-model-trained-on-audioset-strong) · [FAC + biminGRU](https://research.knu.ac.kr/en/publications/a-lightweight-sound-event-detection-model-with-frequency-aware-co/)

## 6. Đối chứng độ rộng đầu dự đoán và vị trí lấy đặc trưng

EfficientAT mặc định dùng global average pooling rồi
`Linear → Hardswish → Dropout(0.2) → Linear` cho AudioSet. Đầu gốc của MN02 là
`192 → 256 → 527`, của MN04 là `384 → 512 → 527`. Ví dụ FSD50K cập nhật mô hình
trong quá trình fine-tune. EfficientAT_HEAR dùng embedding đóng băng và gọi HEAR Eval Kit.
Lưới mặc định của kit có 1 hoặc 2 tầng ẩn rộng 1.024, mỗi tầng gồm
`Linear → BatchNorm → Dropout(0.1) → ReLU`. Tổ hợp HEAR tổng quát của bài báo ghép
`mel_avgs` với `B5/B11/B13/B15`.
[Nguồn EfficientAT](https://github.com/fschmid56/EfficientAT/blob/main/models/mn/model.py#L172-L180) ·
[EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR) ·
[HEAR Eval Kit](https://github.com/hearbenchmark/hear-eval-kit/blob/main/heareval/predictions/task_predictions.py#L54-L89)

Lượt này chạy 40 cấu hình FP32 trên cùng cửa sổ 1 s, hop 0,5 s và mẫu train của mục 5.
MLP dùng seed 42, chuẩn hoá theo train, cross-entropy cân bằng lớp, Adam với learning
rate 0,001, batch 512. Chọn checkpoint giữa các epoch 5, 10, 20 và 30 theo recall
`devtest`, với ngưỡng hiệu chỉnh tối đa 3 báo nhầm/giờ trên nền `devtest`. Giữ checkpoint
và ngưỡng khi đo `evaltest`. Các MLP ReLU dùng thứ tự lớp của HEAR Eval Kit. Lượt này dùng
giao thức và dữ liệu TUT, còn kích thước 1.024 và kiến trúc mạng lấy từ lưới của kit.

Mỗi ô ghi **recall / báo nhầm mỗi giờ trên evaltest · số tham số train được trong đầu**.

| Đặc trưng | Đầu | MN02 | MN04 |
|---|---|---:|---:|
| `mel_avgs` | linear | 14,8% / 2,24 · 516 | 14,8% / 2,24 · 516 |
| `b5` | linear | 32,9% / 6,24 · 36 | 30,1% / 7,52 · 68 |
| `b11` | linear | 40,8% / 5,60 · 100 | 47,2% / 4,64 · 196 |
| `b13` | linear | 48,9% / 7,20 · 132 | 57,6% / 9,12 · 260 |
| `b15` | linear | 36,0% / 3,68 · 132 | 57,6% / 8,16 · 260 |
| `blocks` | linear | 63,5% / 8,48 · 388 | 64,5% / 5,44 · 772 |
| `blocks` | 32 | 71,2% / 15,36 · 3.300 | 76,5% / 8,80 · 6.372 |
| `blocks` | 128 | 70,1% / 17,60 · 13.188 | 75,1% / 5,28 · 25.476 |
| `blocks` | 1024 | 67,5% / 11,20 · 105.476 | 77,1% / 9,92 · 203.780 |
| `blocks` | 1024x1024 | 72,5% / 13,60 · 1.157.124 | 76,0% / 6,88 · 1.255.428 |
| `hear` | linear | 44,4% / 2,56 · 900 | 67,3% / 7,36 · 1.284 |
| `hear` | 32 | 67,3% / 13,92 · 7.396 | 77,1% / 8,64 · 10.468 |
| `hear` | 128 | 66,7% / 10,88 · 29.572 | 77,9% / 9,44 · 41.860 |
| `hear` | 1024 | 63,6% / 8,64 · 236.548 | 75,1% / 8,00 · 334.852 |
| `hear` | 1024x1024 | 60,0% / 4,16 · 1.288.196 | 76,4% / 6,72 · 1.386.500 |
| `clf1` | linear | 50,9% / 4,64 · 772 | 56,7% / 8,96 · 1.540 |
| `clf1` | 32 | 55,6% / 7,04 · 6.372 | 69,2% / 9,28 · 12.516 |
| `clf1` | 128 | 57,7% / 6,08 · 25.476 | 69,2% / 8,48 · 50.052 |
| `clf1` | Hardswish 256/512 | 56,3% / 4,80 · 50.436 | 71,5% / 6,40 · 199.172 |
| `native_projection` | linear | 42,8% / 7,84 · 1.028 | 55,3% / 7,84 · 2.052 |

`native_projection` lấy đầu ra Hardswish sau linear pretrained của AudioSet và đóng
băng phép chiếu này, rồi huấn luyện một linear mới. Số tham số ở hàng đó chỉ tính
linear mới. Đầu Hardswish 256/512 trên `clf1` có hình dạng giống phần MLP của
EfficientAT, với 4 lớp đích và cả hai lớp tuyến tính được fit lại từ đầu.

- MN04 `blocks` + MLP 128 đạt **563/750 (75,1%)** với **5,28 báo nhầm/giờ**.
  Đầu linear trên cùng embedding đạt **484/750 (64,5%)** với **5,44 báo nhầm/giờ**.
- Recall cao nhất trong lượt này là **584/750 (77,9%)** với MN04, HEAR và MLP 128,
  tại **9,44 báo nhầm/giờ**. MLP 32 trên MN04 HEAR đạt 578/750 (77,1%) tại 8,64/giờ
  với khoảng một phần tư số tham số của MLP 128.
- Tăng lên 1.024 hoặc 2 × 1.024 không tạo mức cải thiện ổn định trong giao thức này.
  Trên MN04 `blocks`, MLP 2 × 1.024 có 1.255.428 tham số và đạt 76,0% / 6,88.
  MLP 128 nhẹ hơn gần 50 lần và có báo nhầm thấp hơn.
- Khi giữ đầu linear, ghép mel vào `blocks` tăng recall trên MN04 nhưng giảm trên
  MN02. Trên cả hai model, `clf1` và phép chiếu AudioSet đóng băng cho recall
  thấp hơn tổ hợp `blocks` cùng đầu linear. Các tỷ lệ báo nhầm của những đầu này
  cũng khác nhau.
- Đây là so sánh trên TUT đã dùng trong các lượt trước, với một seed MLP. Các kích
  thước chỉ tính đầu mới. Hiệu năng INT8, RAM peak và độ trễ trên ESP32-S3 chưa đo.
