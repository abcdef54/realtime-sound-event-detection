var e=`# Vì sao MN02 + GMM 1 s bỏ sót 567 sự kiện?

## Kết luận

**Giới hạn chính nằm ở điểm bất thường so với nền.** Có 539/567 ca bỏ sót mà điểm GMM
không vượt ngưỡng ở bất kỳ cửa sổ nào. Với 428/490 ca bỏ sót có bản đối chứng cùng nền,
việc thêm sự kiện làm điểm tăng tại mốc nhãn, song mức tăng vẫn chưa đủ để báo.

Giữ nguyên MN02, 96 đặc trưng \`blocks\`, cửa sổ 1 s, hop 0,5 s và GMM 12 thành phần, bỏ
bước L2 sau z-score tăng recall từ **24,4% lên 34,1%**, với **9,60 báo nhầm/giờ**.
Dùng embedding thô cho **34,3%** với **10,08 báo nhầm/giờ**. Nếu mục tiêu là ba lớp đã
biết, một đầu phân loại tuyến tính trên chính 96 chiều đạt **63,5%** với
**8,48 báo nhầm/giờ** ở ngưỡng bảo thủ hơn. Điều này cho thấy embedding chứa tín hiệu
về các sự kiện mà khoảng cách tới phân phối nền chưa khai thác hết.

Số liệu dưới đây dùng lại các tập của [benchmark gốc](report.md).
\`devtrain\` dùng để fit, ngưỡng lấy từ clip nền \`devtest\`, và số liệu chính đo trên
\`evaltest\`. Đây là điều tra hậu nghiệm trên benchmark đã xem kết quả. Các con số là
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

Ghép từng clip dương tính với một clip chỉ có nền mang cùng \`bg_path\` trong \`evaltest\`.
So sánh đỉnh điểm của đúng các cửa sổ giao với sự kiện ở cả hai bản trộn. Có đối chứng cho
**650/750** sự kiện và **490/567** ca bỏ sót. Kiểm tra ngẫu nhiên 60 cặp trên một đoạn 0,5 s
nằm ngoài vùng sự kiện cho hệ số biên độ và độ tương đồng waveform bằng 1 ở độ chính xác
ba chữ số thập phân.

| Lớp | Điểm tăng sau khi ghép sự kiện | Điểm tăng trong các ca bỏ sót có đối chứng |
|---|---:|---:|
| \`babycry\` | 203/214 | 99/110 |
| \`glassbreak\` | 187/210 | 160/183 |
| \`gunshot\` | 198/226 | 169/197 |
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

Chọn biến thể GMM theo recall trên \`devtest\`, với ngân sách hiệu chỉnh 12 đợt báo nhầm/giờ.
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

CLI đã thêm \`--norm none\` và \`--norm zscore\`. Mặc định \`zscore_l2\` vẫn tái lập lượt
quét cũ. Ví dụ chạy lại GMM thô cùng KNN và LOF trên workstation đã có cache:

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
PYTHONPATH=src "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \\
  --root "$RSED_PROJECT/data/tut_rare2017" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" \\
  --model mn02 --window 1 --hop 0.5 --features blocks --norm none \\
  --out-dir results/tut_rare2017_mn02_diagnosis/raw_cli
\`\`\`

Thay \`--norm none\` bằng \`--norm zscore\` để chạy biến thể chỉ z-score, và dùng đường dẫn
đầu ra khác để giữ cả hai kết quả.

## 3. Âm thanh mục tiêu đã biết

Hai thí nghiệm giữ nguyên backbone và sử dụng cùng cửa sổ 1 s.

- **AudioSet có sẵn.** Dùng ba logits \`Baby cry, infant cry\` (23), \`Shatter\` (443) và
  \`Gunshot, gunfire\` (427). Đặt mốc từng logit trên nền \`devtest\` ở 4 báo nhầm/giờ,
  lấy max độ lệch so với ba mốc, rồi đặt một ngưỡng cho điểm tổng trên nền \`devtest\`.
  AUROC chẩn đoán giữa đỉnh logit tại sự kiện và đỉnh trên toàn clip nền lần lượt là
  **0,961**, **0,814** và **0,629**. Tiếng súng khó tách bằng logit pretrained hơn
  hai lớp còn lại trong phép đo này.
- **Đầu tuyến tính có giám sát.** Fit \`StandardScaler\` và multinomial logistic regression
  với \`class_weight="balanced"\` trên các window nền đã lấy mẫu và những window dương tính
  \`devtrain\` giao nhãn ít nhất 0,15 s. Bốn lớp gồm ba sự kiện và nền. Điểm là log-odds gộp
  của ba lớp sự kiện so với nền. File recipe cho thấy không trùng \`event_path\` giữa bất kỳ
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
Đây là nhánh phát hiện **ba lớp đã biết**, với nhãn \`devtrain\`. Hiệu quả với
sự kiện ngoài ba lớp và trên thiết bị chưa được đo.

## 4. Các cách thử chưa giải quyết điểm nghẽn

| Thử nghiệm | Kết quả trên \`evaltest\` |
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
MN02 \`blocks\` + GMM 1 s với \`--norm zscore\` hoặc \`--norm none\` làm mốc mới. Với ba lớp TUT
đã biết, đầu tuyến tính cho mức cải thiện lớn nhất trong các thử nghiệm ở mục 3 có
≤12 báo nhầm/giờ trên eval. Mục 6 mở rộng so sánh sang MLP.
Một lần đánh giá độc lập cần cố định mục tiêu báo nhầm và cách chọn ngưỡng trước khi mở nhãn.

## 5. Đối chứng đầu tuyến tính với MN04

Cùng giao thức FP32, cửa sổ 1 s, hop 0,5 s và cùng tập train. Mỗi backbone dùng 8.192 mẫu
nền và 3.659 cửa sổ có nhãn (1.507 \`babycry\`, 1.074 \`glassbreak\`, 1.078 \`gunshot\`).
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
\`Linear → Hardswish → Dropout(0.2) → Linear\` cho AudioSet. Đầu gốc của MN02 là
\`192 → 256 → 527\`, của MN04 là \`384 → 512 → 527\`. Ví dụ FSD50K cập nhật mô hình
trong quá trình fine-tune. EfficientAT_HEAR dùng embedding đóng băng và gọi HEAR Eval Kit.
Lưới mặc định của kit có 1 hoặc 2 tầng ẩn rộng 1.024, mỗi tầng gồm
\`Linear → BatchNorm → Dropout(0.1) → ReLU\`. Tổ hợp HEAR tổng quát của bài báo ghép
\`mel_avgs\` với \`B5/B11/B13/B15\`.
[Nguồn EfficientAT](https://github.com/fschmid56/EfficientAT/blob/main/models/mn/model.py#L172-L180) ·
[EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR) ·
[HEAR Eval Kit](https://github.com/hearbenchmark/hear-eval-kit/blob/main/heareval/predictions/task_predictions.py#L54-L89)

Lượt này chạy 40 cấu hình FP32 trên cùng cửa sổ 1 s, hop 0,5 s và mẫu train của mục 5.
MLP dùng seed 42, chuẩn hoá theo train, cross-entropy cân bằng lớp, Adam với learning
rate 0,001, batch 512. Chọn checkpoint giữa các epoch 5, 10, 20 và 30 theo recall
\`devtest\`, với ngưỡng hiệu chỉnh tối đa 3 báo nhầm/giờ trên nền \`devtest\`. Giữ checkpoint
và ngưỡng khi đo \`evaltest\`. Các MLP ReLU dùng thứ tự lớp của HEAR Eval Kit. Lượt này dùng
giao thức và dữ liệu TUT, còn kích thước 1.024 và kiến trúc mạng lấy từ lưới của kit.

Mỗi ô ghi **recall / báo nhầm mỗi giờ trên evaltest · số tham số train được trong đầu**.

| Đặc trưng | Đầu | MN02 | MN04 |
|---|---|---:|---:|
| \`mel_avgs\` | linear | 14,8% / 2,24 · 516 | 14,8% / 2,24 · 516 |
| \`b5\` | linear | 32,9% / 6,24 · 36 | 30,1% / 7,52 · 68 |
| \`b11\` | linear | 40,8% / 5,60 · 100 | 47,2% / 4,64 · 196 |
| \`b13\` | linear | 48,9% / 7,20 · 132 | 57,6% / 9,12 · 260 |
| \`b15\` | linear | 36,0% / 3,68 · 132 | 57,6% / 8,16 · 260 |
| \`blocks\` | linear | 63,5% / 8,48 · 388 | 64,5% / 5,44 · 772 |
| \`blocks\` | 32 | 71,2% / 15,36 · 3.300 | 76,5% / 8,80 · 6.372 |
| \`blocks\` | 128 | 70,1% / 17,60 · 13.188 | 75,1% / 5,28 · 25.476 |
| \`blocks\` | 1024 | 67,5% / 11,20 · 105.476 | 77,1% / 9,92 · 203.780 |
| \`blocks\` | 1024x1024 | 72,5% / 13,60 · 1.157.124 | 76,0% / 6,88 · 1.255.428 |
| \`hear\` | linear | 44,4% / 2,56 · 900 | 67,3% / 7,36 · 1.284 |
| \`hear\` | 32 | 67,3% / 13,92 · 7.396 | 77,1% / 8,64 · 10.468 |
| \`hear\` | 128 | 66,7% / 10,88 · 29.572 | 77,9% / 9,44 · 41.860 |
| \`hear\` | 1024 | 63,6% / 8,64 · 236.548 | 75,1% / 8,00 · 334.852 |
| \`hear\` | 1024x1024 | 60,0% / 4,16 · 1.288.196 | 76,4% / 6,72 · 1.386.500 |
| \`clf1\` | linear | 50,9% / 4,64 · 772 | 56,7% / 8,96 · 1.540 |
| \`clf1\` | 32 | 55,6% / 7,04 · 6.372 | 69,2% / 9,28 · 12.516 |
| \`clf1\` | 128 | 57,7% / 6,08 · 25.476 | 69,2% / 8,48 · 50.052 |
| \`clf1\` | Hardswish 256/512 | 56,3% / 4,80 · 50.436 | 71,5% / 6,40 · 199.172 |
| \`native_projection\` | linear | 42,8% / 7,84 · 1.028 | 55,3% / 7,84 · 2.052 |

\`native_projection\` lấy đầu ra Hardswish sau linear pretrained của AudioSet và đóng
băng phép chiếu này, rồi huấn luyện một linear mới. Số tham số ở hàng đó chỉ tính
linear mới. Đầu Hardswish 256/512 trên \`clf1\` có hình dạng giống phần MLP của
EfficientAT, với 4 lớp đích và cả hai lớp tuyến tính được fit lại từ đầu.

- MN04 \`blocks\` + MLP 128 đạt **563/750 (75,1%)** với **5,28 báo nhầm/giờ**.
  Đầu linear trên cùng embedding đạt **484/750 (64,5%)** với **5,44 báo nhầm/giờ**.
- Recall cao nhất trong lượt này là **584/750 (77,9%)** với MN04, HEAR và MLP 128,
  tại **9,44 báo nhầm/giờ**. MLP 32 trên MN04 HEAR đạt 578/750 (77,1%) tại 8,64/giờ
  với khoảng một phần tư số tham số của MLP 128.
- Tăng lên 1.024 hoặc 2 × 1.024 không tạo mức cải thiện ổn định trong giao thức này.
  Trên MN04 \`blocks\`, MLP 2 × 1.024 có 1.255.428 tham số và đạt 76,0% / 6,88.
  MLP 128 nhẹ hơn gần 50 lần và có báo nhầm thấp hơn.
- Khi giữ đầu linear, ghép mel vào \`blocks\` tăng recall trên MN04 nhưng giảm trên
  MN02. Trên cả hai model, \`clf1\` và phép chiếu AudioSet đóng băng cho recall
  thấp hơn tổ hợp \`blocks\` cùng đầu linear. Các tỷ lệ báo nhầm của những đầu này
  cũng khác nhau.
- Đây là so sánh trên TUT đã dùng trong các lượt trước, với một seed MLP. Các kích
  thước chỉ tính đầu mới. Hiệu năng INT8, RAM peak và độ trễ trên ESP32-S3 chưa đo.
`,t=`# Phát hiện âm thanh bất thường trên TUT Rare Sound Events 2017

Báo cáo ghi lại dữ liệu đã tải, cách dựng kho embedding nền, giao thức đánh giá và kết quả quét
**MN01, MN02, MN04 × 5 độ dài cửa sổ × 2 bộ đặc trưng × 3 bộ chấm điểm**, tổng cộng **90 cấu hình**.
Thí nghiệm chạy trên branch \`feat/tut-rare-anomaly-benchmark\`. Kết quả là số đo **PyTorch FP32** trên máy tính.

**Hai kết quả chính.** Trong các cấu hình có tỷ lệ báo nhầm đo được trên \`evaltest\` không quá
12 lần/giờ, **MN04 blocks + KNN, 4 s** có recall tổng cao nhất, **203/750 (27,1%)** với
**11,68 báo nhầm/giờ**. **MN02 blocks + GMM, 1 s** có recall trong vòng 1 s cao nhất,
**87/750 (11,6%)**, với **8,96 báo nhầm/giờ** và recall tổng **183/750 (24,4%)**. Cả hai
vẫn bỏ sót phần lớn sự kiện được ghép.

---

## 1. Bài toán

Mục tiêu là đo xem một hệ thống **chỉ học nền bình thường** có phát hiện được một âm thanh ngắn
xuất hiện trên nền sinh hoạt hay không. Âm thanh bình thường trải qua 15 bối cảnh. Ví dụ, một cửa
sổ im lặng trong thư viện và một cửa sổ có tiếng động cơ trong xe đều có thể thuộc phân phối nền,
dù hai embedding ở xa nhau. Vì vậy, benchmark so sánh ba cách mô tả nền đa cụm. KNN đo khoảng
cách tới các mẫu nền gần nhất, LOF đo độ lệch mật độ cục bộ, còn GMM học một hỗn hợp phân phối
Gaussian trên embedding nền.

Khoảng một nửa bản trộn của mỗi lớp có sự kiện mục tiêu. Nếu fit cả tập này, nhiều mẫu tiếng kính
vỡ có thể trở thành hàng xóm của nhau hoặc tạo một thành phần riêng trong GMM. Giao thức ở đây là
**novelty detection với kho tham chiếu cố định**. Chỉ clip có nền từ \`devtrain\` được đưa vào
huấn luyện. Mỗi cửa sổ \`devtest\` hoặc \`evaltest\` được chấm độc lập so với kho nền. Nhãn và mốc
của sự kiện dùng để tính metric.

---

## 2. Dữ liệu

### 2.1 Bản phát hành và bản đã tải

TUT Rare Sound Events 2017 là bộ dữ liệu của DCASE 2017 Task 2. Ban tổ chức trộn các mẫu sự
kiện mục tiêu với bản ghi môi trường TUT Acoustic Scenes 2016. Mỗi clip trộn có nền, và có tối
đa một sự kiện mục tiêu được ghép vào. Các bản ghi nền có thể chứa tiếng nói, tiếng xe hoặc
những âm thanh thường ngày khác. [DCASE 2017 Task 2](https://dcase.community/challenge2017/task-rare-sound-event-detection) · [Development](https://zenodo.org/records/401395) · [Evaluation](https://zenodo.org/records/1160455)

- Vị trí trong repo chính là \`data/tut_rare2017/\`. Workspace có cả ba tập đã trộn và metadata.
- Kiểm kê theo danh sách nhãn được **4.487 WAV hợp lệ**, khoảng **37 giờ 24 phút**. Header của
  toàn bộ tệp hợp lệ cho thấy audio **mono 44,1 kHz, PCM 24-bit**, dài khoảng **30 s** mỗi clip.
- Có **13 tệp \`old_dontuse\`** của \`babycry\`, gồm 9 ở \`devtrain\` và 4 ở \`devtest\`.
  Lượt chạy lấy danh sách chính thức trong CSV nên tự loại các tệp này.
- Các gói audio nguồn để tự sinh bản trộn được phát hành riêng. Điều khoản giấy phép áp dụng
  theo thành phần. Tệp sự kiện nguồn có giấy phép theo từng tệp và bản trộn có EULA riêng.
  [Thông tin giấy phép của bản phát hành](https://zenodo.org/records/401395)

### 2.2 Lớp sự kiện

| Lớp | Âm thanh | Clip có sự kiện | Clip chỉ có nền trong nhóm | Thời lượng sự kiện nhỏ nhất / trung vị / lớn nhất |
|---|---|---:|---:|---:|
| \`babycry\` | Trẻ sơ sinh khóc | 740 | 747 | 0,48 / 1,84 / 5,10 s |
| \`glassbreak\` | Kính vỡ | 750 | 750 | 0,24 / 0,79 / 4,54 s |
| \`gunshot\` | Tiếng súng | 750 | 750 | 0,20 / 0,82 / 4,40 s |
| **Tổng** | | **2.240** | **2.247** | |

Tỷ lệ gần 50% được tạo theo thiết kế benchmark. Nó không cung cấp ước lượng tần suất xảy ra
ngoài thực tế. Thời lượng trong bảng lấy từ \`offset − onset\` của nhãn.

### 2.3 Các tập và bản ghi nền

| Tập | Có sự kiện | Chỉ có nền | Tổng | Tệp nền khác nhau trong toàn tập | Vai trò |
|---|---:|---:|---:|---:|---|
| \`devtrain\` | 743 | 748 | 1.491 | 698 | Fit bằng tập con chỉ có nền |
| \`devtest\` | 747 | 749 | 1.496 | 277 | Chọn ngưỡng từ clip chỉ có nền, báo cáo recall development |
| \`evaltest\` | 750 | 750 | 1.500 | 378 | Đánh giá với mô hình và ngưỡng đã cố định |

Từ 748 clip chỉ có nền của \`devtrain\`, lọc trùng theo tên tệp nền còn **486 clip**, thuộc
**130 bản ghi gốc** và có đủ 15 loại nền. Trình chạy kiểm tra định danh bản ghi theo tập.
Đối chiếu với metadata TUT ASC cho thấy 277 tệp nền của Rare \`devtest\` đều nằm ở phía test
của **ASC fold 1**. Nếu dùng chính Rare \`devtest\` để kiểm chứng ma trận scene–event, dùng phía
train của fold 1 để xây ma trận giúp giữ các bản ghi nền đánh giá ngoài tập xây ma trận.
Ma trận scene–event và \`dymn20_as\` thuộc thí nghiệm ngữ cảnh riêng.

### 2.4 Metadata

\`\`\`text
data/tut_rare2017/
├── TUT-rare-sound-events-2017-development/data/mixture_data/
│   ├── devtrain/<hash>/{audio,meta}/
│   └── devtest/<hash>/{audio,meta}/
└── TUT-rare-sound-events-2017-evaluation/data/mixture_data/
    └── evaltest/<hash>/{audio,meta}/
\`\`\`

- \`event_list_<split>_<class>.csv\` phân cách bằng tab. Dòng dương tính có tên WAV, mốc bắt đầu,
  mốc kết thúc và nhãn lớp. Dòng chỉ có nền có tên WAV.
- \`mixture_recipes_<split>_<class>.yaml\` có \`bg_path\`, \`bg_classname\`, \`event_present\` và
  EBR (*event-to-background ratio*) của sự kiện tại **−6, 0 hoặc +6 dB**.
- Nhãn thật của 15 scene nền là \`beach\`, \`bus\`, \`cafe/restaurant\`, \`car\`, \`city_center\`,
  \`forest_path\`, \`grocery_store\`, \`home\`, \`library\`, \`metro_station\`, \`office\`, \`park\`,
  \`residential_area\`, \`train\` và \`tram\`. Scene dùng để báo cáo phân nhóm. Bộ chấm điểm dùng
  một kho nền chung cho cả 15 scene.

---

## 3. Từ WAV đến điểm bất thường

\`\`\`text
WAV mono 44,1 kHz (~30 s)
    → resample bằng soxr HQ lên 32 kHz và đưa về đúng 30 s
    → cắt cửa sổ 1–5 s với hop bằng nửa cửa sổ
    → front-end log-mel FP32
    → EfficientAT MobileNetV3 đóng băng
    → mỗi cửa sổ có một vector [mel_avgs | b5 | b11 | b13 | b15]
    → cache embedding thô theo mô hình, clip, cửa sổ
    → lấy HEAR đầy đủ hoặc chỉ lấy b5/b11/b13/b15
    → z-score và L2 bằng thống kê từ bank nền
    → KNN / LOF / GMM chấm từng cửa sổ
    → gộp các cửa sổ liên tiếp vượt ngưỡng thành một đợt báo
\`\`\`

### 3.1 Front-end và đặc trưng

Front-end EfficientAT dùng pre-emphasis 0,97, STFT với FFT 1.024 mẫu, cửa sổ Hann 800 mẫu
và hop 320 mẫu. Phổ công suất đi qua 128 mel bank kiểu Kaldi, sau đó lấy
\`log(x + 1e-5)\` và chuẩn hoá bằng \`(x + 4,5) / 5\`. Bốn đầu ra trung gian của
backbone được avg-pool. \`mel_avgs\` là trung bình theo thời gian của từng bin log-mel.

| Checkpoint AudioSet | HEAR đầy đủ | \`blocks\` |
|---|---:|---:|
| MN01 | 184 | 56 |
| MN02 | 224 | 96 |
| MN04 | 320 | 192 |

Code giữ vector của **từng cửa sổ**. Trung bình toàn clip có thể làm suy giảm tín hiệu của
sự kiện dài dưới 1 s. Điểm clip dùng cho AUROC/AP là **max điểm cửa sổ**. Nhánh chấm
bất thường không sử dụng logits của đầu phân loại AudioSet hoặc vector cuối \`clf1\`.

### 3.2 Cửa sổ, hop và số mẫu fit

Ở \`devtest\` và \`evaltest\`, cửa sổ chồng 50%. Để fit, lấy một trong hai cửa sổ liên tiếp để
các mẫu đầu vào không chồng nhau. Sau đó lấy mẫu đều không hoàn lại với seed 42 nếu vượt
trần 8.192. Tất cả phương pháp dùng cùng các vị trí lấy mẫu cho mỗi cặp model–cửa sổ.

| Cửa sổ | Hop | Cửa sổ chấm điểm/clip | Cửa sổ fit/clip | Kích thước bank |
|---:|---:|---:|---:|---:|
| 1 s | 0,5 s | 59 | 30 | 8.192 |
| 2 s | 1,0 s | 29 | 15 | 7.290 |
| 3 s | 1,5 s | 19 | 10 | 4.860 |
| 4 s | 2,0 s | 14 | 7 | 3.402 |
| 5 s | 2,5 s | 11 | 6 | 2.916 |

### 3.3 Chuẩn hoá và các bộ chấm điểm

1. Tính mean và std theo từng chiều từ bank nền đã lấy mẫu. Sàn std là 1% trung vị các std
   dương. Nếu mọi chiều có std bằng 0, dùng 1 làm giá trị tham chiếu trước khi nhân 1%.
2. Chuẩn hoá z-score rồi chuẩn hoá L2, dùng chính các thống kê đó khi suy luận.
   Trên các vector có chuẩn 1, Euclid và cosine cho cùng thứ tự láng giềng.
3. Fit từng phương pháp trên bank đã chuẩn hoá.

| Phương pháp | Cách chấm | Thiết lập |
|---|---|---|
| KNN | Trung bình khoảng cách Euclid tới các láng giềng gần nhất | \`k=20\`, brute force |
| LOF | Đảo dấu \`score_samples\` để điểm lớn ứng với mật độ tương đối thấp | \`k=20\`, Euclid, brute force, \`novelty=True\` |
| GMM | Đảo dấu log-density \`score_samples\` dưới hỗn hợp đã fit | 12 thành phần, covariance đường chéo, \`reg_covar=1e-5\`, 2 khởi tạo, tối đa 500 vòng EM |

Lượt thử đầu giới hạn GMM ở 100 vòng. MN04 \`blocks\` 1 s chạm giới hạn, nên lượt quét cuối
dùng 500 vòng và chạy lại các cấu hình 1 s đã chấm trước đó. Bảng chính dùng lượt quét cuối.

---

## 4. Chọn ngưỡng và đo kết quả

**Chọn ngưỡng theo báo nhầm trên nền.** Với từng cấu hình, quét các ngưỡng ứng viên từ
quantile của điểm cửa sổ ở 749 clip nền \`devtest\`. Chọn ngưỡng thấp nhất trong lưới ứng viên
có không quá **12 đợt báo/giờ**. Một đợt báo bắt đầu ở cửa sổ đầu tiên vượt ngưỡng và kết
thúc khi chuỗi vượt ngưỡng bị ngắt. Chấm \`evaltest\` với cùng ngưỡng.

**Phát hiện sự kiện.** Tính một sự kiện là phát hiện được nếu một đợt báo **bắt đầu** trên cửa
sổ giao với khoảng nhãn. Đợt báo đã bắt đầu ở một cửa sổ trước, nằm ngoài mốc sự kiện, không
được tính thêm điểm chỉ vì kéo dài đến lúc sự kiện xảy ra. Hệ thống chỉ có đầy đủ dữ liệu cửa
sổ tại **cuối cửa sổ**, nên độ trễ đo từ onset đến thời điểm đó.

| Metric | Cách đọc |
|---|---|
| Recall tổng | Số sự kiện được phát hiện chia tổng số sự kiện. \`evaltest\` có 750. |
| Recall trong 1 / 2 / 5 s | Số sự kiện được báo trong thời hạn tính từ onset chia cho **toàn bộ** số sự kiện. |
| Độ trễ trung vị | Tính trên các sự kiện đã phát hiện. Không bao gồm sự kiện bỏ sót. |
| Báo nhầm/giờ | Số đợt báo trên clip chỉ có nền chia cho số giờ của các clip đó. \`evaltest\` có 6,25 giờ nền theo thời lượng danh nghĩa. |
| Clip AUROC và AP | Rank clip theo giá trị max điểm qua các cửa sổ. Một clip có max cao vẫn có thể bị bỏ sót khi xét đúng vị trí sự kiện. |

Báo nhầm/giờ tính trên các bản trộn chính thức, bao gồm nền được tái sử dụng. Trạng thái đợt báo
được reset giữa các clip. Chỉ số này chưa bao gồm cảnh báo ngoài mốc sự kiện trên clip dương
tính, và chưa phải số đo trên một luồng audio liên tục. Giao thức DCASE chính thức tính
event-based error rate/F1 với dung sai onset 500 ms. Benchmark này dùng quy tắc giao cửa sổ
nêu trên, nên hai bộ số liệu dùng các tiêu chí khớp khác nhau.
[Quy tắc đánh giá chính thức](https://dcase.community/challenge2017/task-rare-sound-event-detection#evaluation)

---

## 5. Kết quả

### 5.1 Cấu hình chọn theo development

Mỗi hàng chọn phương pháp và bộ đặc trưng có recall cao nhất trên \`devtest\` cho đúng cặp
model–cửa sổ. Cột \`evaltest\` phản ánh việc chuyển nguyên ngưỡng sang tập đánh giá.
Số liệu của cả 90 cấu hình nằm trong [window_sweep.csv](window_sweep.csv).

| Model | Cửa sổ (s) | Đặc trưng / phương pháp | Dev recall | Eval recall | Eval báo nhầm/giờ | Eval recall ≤1 s | Eval trễ trung vị (s) |
|---|---:|---|---:|---:|---:|---:|---:|
| MN01 | 1 | blocks / GMM | 11.4% | 9.9% | 10.56 | 5.7% | 0.88 |
| MN02 | 1 | blocks / GMM | 25.2% | 24.4% | 8.96 | 11.6% | 1.00 |
| MN04 | 1 | hear / KNN | 24.1% | 21.9% | 30.56 | 16.7% | 0.55 |
| MN01 | 2 | hear / KNN | 16.5% | 13.2% | 20.16 | 6.8% | 0.97 |
| MN02 | 2 | blocks / KNN | 25.2% | 21.1% | 14.72 | 9.1% | 1.12 |
| MN04 | 2 | hear / KNN | 27.4% | 24.0% | 21.92 | 13.7% | 0.95 |
| MN01 | 3 | hear / KNN | 18.9% | 16.1% | 25.28 | 7.5% | 1.11 |
| MN02 | 3 | blocks / KNN | 30.0% | 24.1% | 14.24 | 8.7% | 1.33 |
| MN04 | 3 | blocks / KNN | 31.5% | 27.9% | 16.48 | 9.9% | 1.32 |
| MN01 | 4 | blocks / GMM | 20.2% | 15.5% | 15.84 | 2.8% | 1.90 |
| MN02 | 4 | hear / KNN | 26.6% | 24.0% | 24.16 | 6.9% | 1.59 |
| MN04 | 4 | blocks / KNN | 31.6% | 27.1% | 11.68 | 6.7% | 1.74 |
| MN01 | 5 | blocks / KNN | 19.1% | 16.8% | 6.72 | 3.5% | 1.87 |
| MN02 | 5 | blocks / KNN | 30.1% | 24.1% | 14.56 | 4.4% | 2.11 |
| MN04 | 5 | blocks / KNN | 32.1% | 26.4% | 11.52 | 3.9% | 2.07 |

### 5.2 So sánh trong nhóm giữ được ngân sách trên evaluation

Các ô dưới đây ghi **recall và báo nhầm/giờ**, lấy cấu hình có recall cao nhất trong các lượt
cùng model–cửa sổ có báo nhầm đo được trên \`evaltest\` ≤ 12/giờ. Đây là thống kê sau đánh giá.
Trong tổng số 90 cấu hình, 31 cấu hình giữ được giới hạn này trên \`evaltest\`.

| Cửa sổ | MN01 | MN02 | MN04 |
|---:|---|---|---|
| 1 s | 9,9% / 10,56 (\`blocks\` GMM) | **24,4% / 8,96** (\`blocks\` GMM) | 10,3% / 6,08 (\`blocks\` GMM) |
| 2 s | 8,7% / 9,60 (\`blocks\` GMM) | 13,7% / 2,88 (\`blocks\` GMM) | 16,4% / 9,76 (\`blocks\` KNN) |
| 3 s | 10,0% / 10,08 (\`blocks\` GMM) | 14,7% / 11,20 (\`blocks\` GMM) | 2,3% / 10,24 (HEAR LOF) |
| 4 s | 13,1% / 7,84 (\`blocks\` KNN) | 19,7% / 10,24 (\`blocks\` KNN) | **27,1% / 11,68** (\`blocks\` KNN) |
| 5 s | 16,8% / 6,72 (\`blocks\` KNN) | 7,3% / 7,04 (\`blocks\` GMM) | 26,4% / 11,52 (\`blocks\` KNN) |

MN04 \`blocks\` KNN ở 3 s đạt **27,9%**, recall tổng cao nhất trong cả lượt quét. Mức **16,48 báo
nhầm/giờ** đặt cấu hình đó ngoài bảng này. Ở cùng bộ đặc trưng và phương pháp, từ 4 lên 5 s,
recall MN04 giảm nhẹ từ 27,1% xuống 26,4% và trễ trung vị tăng từ 1,74 s lên 2,07 s.

### 5.3 Đối chiếu ba điểm vận hành

| Cấu hình | Phát hiện tổng | Recall ≤1 s | Recall ≤2 s | Recall ≤5 s | Trễ trung vị | Báo nhầm/giờ | Clip AUROC / AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| MN02 \`blocks\` GMM, 1 s | 183/750 | **11,6%** | **22,0%** | 24,4% | **1,00 s** | **8,96** | 0,682 / 0,709 |
| MN04 \`blocks\` KNN, 3 s | **209/750** | 9,9% | 19,9% | **27,7%** | 1,32 s | 16,48 | 0,680 / 0,688 |
| MN04 \`blocks\` KNN, 4 s | 203/750 | 6,7% | 18,0% | 26,8% | 1,74 s | 11,68 | 0,676 / 0,704 |

Trễ trung vị của MN02 1 s là khoảng 1,005 s trước khi làm tròn. Tỷ lệ 11,6% tính theo
ngưỡng đúng 1 s. LOF tốt nhất về recall tổng là MN04 HEAR 5 s, đạt **97/750 (12,9%)** với
**15,36 báo nhầm/giờ**. Trong lượt quét này, việc so mật độ cục bộ bằng LOF chưa cho kết quả
cạnh tranh với hai cấu hình KNN và GMM trên.

### 5.4 Theo lớp sự kiện và EBR

| Lớp | MN02 GMM 1 s | MN04 KNN 3 s | MN04 KNN 4 s |
|---|---:|---:|---:|
| \`babycry\` | 117/250 (46,8%) | 97/250 (38,8%) | 98/250 (39,2%) |
| \`glassbreak\` | 32/250 (12,8%) | 75/250 (30,0%) | 65/250 (26,0%) |
| \`gunshot\` | 34/250 (13,6%) | 37/250 (14,8%) | 40/250 (16,0%) |

| EBR | Số sự kiện | MN02 GMM 1 s | MN04 KNN 3 s | MN04 KNN 4 s |
|---:|---:|---:|---:|---:|
| −6 dB | 245 | 39 (15,9%) | 54 (22,0%) | 52 (21,2%) |
| 0 dB | 246 | 58 (23,6%) | 60 (24,4%) | 58 (23,6%) |
| +6 dB | 259 | 86 (33,2%) | 95 (36,7%) | 93 (35,9%) |

Trong ba cấu hình này, recall tổng tăng khi EBR cao hơn. MN02 1 s có mức recall cao nhất
trong nhóm \`babycry\`, còn MN04 3–4 s bắt được nhiều \`glassbreak\` hơn ở các điểm vận hành
trong bảng. Các điểm vận hành có số báo nhầm khác nhau.

### 5.5 Theo scene nền

Bảng ghi **số phát hiện/tổng sự kiện và báo nhầm/giờ** cho hai cấu hình giữ được giới hạn
chung 12 báo nhầm/giờ. Mỗi scene có tập nền ngắn hơn, vì vậy một vài đợt báo có thể làm
tỷ lệ theo scene thay đổi rõ rệt.

| Scene | MN02 \`blocks\` GMM 1 s | MN04 \`blocks\` KNN 4 s |
|---|---:|---:|
| \`beach\` | 19/60 · 2,14 | 10/60 · 0,00 |
| \`bus\` | 28/55 · 4,80 | 21/55 · 0,00 |
| \`cafe/restaurant\` | 4/45 · 0,00 | 0/45 · 0,00 |
| \`car\` | 16/50 · 7,62 | 30/50 · 9,52 |
| \`city_center\` | 19/49 · 2,18 | 12/49 · 0,00 |
| \`forest_path\` | 3/47 · 35,00 | 12/47 · 32,50 |
| \`grocery_store\` | 4/36 · 4,53 | 1/36 · 4,53 |
| \`home\` | 6/50 · 45,33 | 14/50 · 29,33 |
| \`library\` | 10/47 · 0,00 | 6/47 · 0,00 |
| \`metro_station\` | 12/45 · 5,33 | 9/45 · 13,33 |
| \`office\` | 5/61 · 0,00 | 5/61 · 0,00 |
| \`park\` | 14/50 · 16,00 | 22/50 · 5,33 |
| \`residential_area\` | 11/47 · 12,77 | 23/47 · 12,77 |
| \`train\` | 12/57 · 4,44 | 23/57 · 64,44 |
| \`tram\` | 20/51 · 0,00 | 15/51 · 3,00 |

Hai ví dụ cho thấy giới hạn của ngưỡng dùng chung. MN02 GMM ở \`home\` có **45,33 báo
nhầm/giờ** dù trung bình chung là 8,96. MN04 KNN 4 s có **64,44 báo nhầm/giờ** ở
\`train\`. Các số này mô tả bản trộn và nền đã có trong \`evaltest\`. Thí nghiệm chưa
đo hiệu quả của bank riêng theo từng scene.

---

## 6. Hạn chế và ý nghĩa đối với dự án

1. **Đây là bài toán phát hiện sự kiện ghép có kiểm soát.** Recall và báo nhầm phản ánh khả năng
   phát hiện \`babycry\`, \`glassbreak\`, \`gunshot\` trên nền TUT. Chúng chưa xác nhận hệ thống phân
   biệt được một sự kiện hiếm với một sự kiện đáng cảnh báo trong ngữ cảnh thực tế.
2. **Ba yếu tố thay đổi cùng lúc khi đổi cửa sổ.** Độ dài cửa sổ, hop và kích thước bank cùng thay
   đổi. Ngoài ra, cửa sổ dài có nhiều thời gian để giao với nhãn và thường phải chờ lâu hơn để phát
   điểm. Recall theo hạn 1, 2 và 5 s giúp đọc ảnh hưởng của độ trễ.
3. **Ngưỡng có thể dịch khi đổi nền.** MN01 HEAR KNN 1 s cho 11,86 báo nhầm/giờ trên \`devtest\`
   và 27,52 trên \`evaltest\`. Cấu hình giữ được trung bình chung vẫn có thể báo dày trong một scene.
4. **Mốc triển khai hiện tại là FP32 trên máy tính.** MN01 1 s dùng cache CPU từ lượt đầu. Các
   cặp model–cửa sổ còn lại trích embedding trên RTX 4050 bằng cùng extractor FP32. Chưa đo int8,
   RAM đỉnh, thời gian inference hoặc độ trễ thực trên ESP32-S3. Độ trễ trong bảng chỉ tính từ vị
   trí onset đến cuối cửa sổ và chưa cộng thời gian tính toán.
5. **Chi phí bank cần được tính khi triển khai.** Riêng ma trận FP32 của KNN MN04 4 s có
   (3.402 × 192 × 4) byte, khoảng **2,49 MiB**, chưa tính chỉ mục, runtime và bộ nhớ backbone.
   GMM đường chéo MN02 1 s cần lưu 12 trọng số hỗn hợp, 12 vector mean và 12 vector phương sai
   96 chiều. Dạng lưu FP32 của riêng các tham số này khoảng **9,05 KiB**. Đây là tính toán
   kích thước lý thuyết, còn code hiện tại fit lại từ cache và không xuất mô hình cho thiết bị.

---

## 7. Chạy lại và đọc đầu ra

Chạy từ worktree benchmark. Đặt \`RSED_PROJECT\` trỏ đến checkout chứa dữ liệu, checkpoint
và môi trường Python. Lệnh dưới chạy cấu hình MN04 4 s và vẫn in kết quả cả KNN, LOF và GMM.

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src
"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \\
  --root "$RSED_PROJECT/data/tut_rare2017" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \\
  --model mn04 --window 4 --hop 2 --features blocks \\
  --out-dir results/tut_rare2017_sweep/mn04_w4_blocks
\`\`\`

Quét đủ 30 lượt gọi CLI. Mỗi lượt gọi tự fit và chấm cả ba phương pháp.
Dùng \`--device cpu\` nếu chạy trích đặc trưng trên CPU.

\`\`\`bash
for window in 1 2 3 4 5; do
  hop="$((window / 2)).$((5 * (window % 2)))"
  for model in mn01 mn02 mn04; do
    for features in hear blocks; do
      "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \\
        --root "$RSED_PROJECT/data/tut_rare2017" \\
        --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \\
        --model "$model" --window "$window" --hop "$hop" --features "$features" \\
        --out-dir "results/tut_rare2017_sweep/\${model}_w\${window}_\${features}"
    done
  done
done
\`\`\`

| Đường dẫn | Nội dung |
|---|---|
| \`cache/tut_rare2017/<model>_<hash>.npy\` | Mảng FP32 chưa chuẩn hoá dạng \`(clip, cửa sổ, chiều HEAR)\`, mở bằng memory map. Khóa cache gồm model, hash checkpoint, cửa sổ và dấu vết tệp WAV. |
| \`results/tut_rare2017_sweep/<model>_w<seconds>_<features>/summary.json\` | Một lượt gọi CLI. Có cấu hình, ngưỡng từng phương pháp, số liệu hai tập, breakdown theo lớp, EBR và scene. |
| [\`window_sweep.csv\`](window_sweep.csv) | 90 hàng, một hàng cho mỗi tổ hợp model, cửa sổ, đặc trưng và phương pháp. |
| [\`window_sweep.md\`](window_sweep.md) | Bảng tra nhanh của lượt quét. |

Cache được dùng chung cho HEAR và \`blocks\`. Lần chạy \`blocks\` đọc phần đặc trưng backbone
của mảng đã có. Các thư mục \`results/\` và \`cache/\` của worktree chứa đầu ra cục bộ, còn báo
cáo và CSV được theo dõi trong Git.

---

## 8. Bản đồ code và kiểm tra

| File | Vai trò |
|---|---|
| [\`src/rsed/anomaly/rare2017_data.py\`](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/src/rsed/anomaly/rare2017_data.py) | Đọc CSV/YAML, lọc nền trùng, chuẩn bị và lưu cache embedding từng cửa sổ. |
| [\`src/rsed/anomaly/rare2017.py\`](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/src/rsed/anomaly/rare2017.py) | CLI benchmark, kiểm tra tách tập, fit KNN/LOF/GMM, hiệu chỉnh ngưỡng và tính metric. |
| [\`src/rsed/anomaly/knn.py\`](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/src/rsed/anomaly/knn.py) | Lớp \`Normalizer\` dùng chung với các benchmark khác. |
| [\`src/rsed/models/extractor.py\`](../../../src/rsed/models/extractor.py) và [\`src/rsed/models/frontend.py\`](../../../src/rsed/models/frontend.py) | Trích HEAR bằng EfficientAT và front-end log-mel. |
| [\`tests/test_rare2017_anomaly.py\`](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/tests/test_rare2017_anomaly.py) | Kiểm tra bank chỉ có nền, ghép cảnh báo với sự kiện, giới hạn độ trễ và cách đếm đợt báo. |

Kiểm kê kết quả xác nhận đủ **30 JSON**, mỗi JSON có đủ ba phương pháp và đủ số sự kiện của
\`devtest\` và \`evaltest\`. Test suite ở lượt quét hoàn tất với **38 đạt, 2 bỏ qua**.
Code benchmark đầu tiên nằm ở commit \`bf98446\`, lượt quét đầy đủ ở commit \`64533fc\`.

---

## 9. Bổ sung ngày 26/11/2026. Đầu có giám sát và đối chứng đã công bố

Lượt quét ở mục 5 đo độ lạ so với nền và dùng \`zscore_l2\`. Phần bên dưới bổ sung hai kết quả.
**Với phương pháp chỉ học nền**, bỏ L2 đưa MN02 GMM từ 183/750 lên 256/750 sự kiện ở cùng cửa
sổ 1 s. **Với ba lớp có nhãn**, dùng MN04 \`blocks\` và MLP 128 đưa recall từ 64,5% lên 75,1%
so với đầu tuyến tính trên cùng backbone, với khoảng 5,3 báo nhầm/giờ.
[Phân tích chi tiết và bảng đủ 40 cấu hình](mn02_failure_analysis.md)

### 9.1 Vì sao MN02 + GMM chỉ đạt 24,4%?

Ở ngưỡng của benchmark gốc, 539 trong 567 ca bỏ sót có điểm dưới ngưỡng suốt clip, còn 28 ca
chỉ vượt ngưỡng ngoài khoảng sự kiện. Trong 490 ca bỏ sót có bản đối chứng cùng nền, phép
ghép sự kiện làm điểm tăng tại vùng nhãn ở 428 ca. GMM thấy thay đổi, nhưng mức tăng chưa
đủ để tạo cảnh báo trong các ca đó.

| MN02 \`blocks\`, 1 s, GMM 12 thành phần | Recall \`evaltest\` | Báo nhầm/giờ |
|---|---:|---:|
| Z-score + L2 | 24,4% | 8,96 |
| Z-score | 34,1% | 9,60 |
| Embedding thô | 34,3% | 10,08 |

L2 bỏ độ lớn của vector sau z-score. Kết quả đối chứng cho thấy đại lượng này mang thông
tin có ích trên TUT. Có thể chạy lại bằng \`--model mn02 --window 1 --hop 0.5 --features blocks
--norm zscore\` với CLI ở mục 7. [Chi tiết các ca bỏ sót và lệnh tái lập](mn02_failure_analysis.md)

### 9.2 Kiến trúc upstream và đầu tuyến tính đã thử

| Đầu dự đoán | Kiến trúc |
|---|---|
| **EfficientAT AudioSet** | Global average pooling → \`Linear → Hardswish → Dropout(0.2) → Linear\`. MN02 có kích thước \`192 → 256 → 527\`, MN04 là \`384 → 512 → 527\`. [Mã EfficientAT](https://github.com/fschmid56/EfficientAT/blob/main/models/mn/model.py#L172-L180) |
| **EfficientAT_HEAR** | Đóng băng embedding rồi train đầu MLP theo từng bài toán qua HEAR Eval Kit. Lưới mặc định có 1 hoặc 2 tầng ẩn, rộng 1.024 chiều, với \`Linear → BatchNorm → Dropout(0.1) → ReLU\`. Embedding tổng quát ghép \`mel_avgs\` với \`B5/B11/B13/B15\`. [EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR) · [HEAR Eval Kit](https://github.com/hearbenchmark/hear-eval-kit/blob/main/heareval/predictions/task_predictions.py#L54-L89) |
| **Đầu tuyến tính trên TUT** | \`StandardScaler → Linear(D, 4)\`, với tiếng nền, trẻ khóc, kính vỡ và tiếng súng. \`blocks\` của MN02 có 96 chiều và đầu 388 tham số. MN04 có 192 chiều và đầu 772 tham số. |

Mỗi đầu TUT dùng 8.192 cửa sổ nền và 3.659 cửa sổ dương tính từ \`devtrain\`. Cửa sổ dài
1 s, hop 0,5 s. Một cửa sổ được gán nhãn sự kiện khi giao với vùng chú thích ít nhất 0,15 s.
Logistic regression dùng trọng số cân bằng lớp. Điểm cảnh báo là log-odds của ba lớp sự
kiện gộp so với nền. Ngưỡng lấy từ các clip nền \`devtest\` rồi giữ nguyên trên \`evaltest\`.

| Ngân sách hiệu chỉnh trên \`devtest\` | MN02 linear, recall / báo nhầm mỗi giờ | MN04 linear, recall / báo nhầm mỗi giờ |
|---:|---:|---:|
| 3/h | 63,5% / 8,48 | 64,5% / 5,44 |
| 6/h | 70,4% / 16,00 | 71,6% / 11,20 |
| 12/h | 74,3% / 27,36 | 76,0% / 20,32 |

Mức 3/h cho 476/750 sự kiện ở MN02 và 484/750 ở MN04. MN04 bắt thêm 16 ca trẻ khóc,
bỏ sót thêm 8 ca kính vỡ và ngang MN02 ở tiếng súng. Mức báo nhầm trên eval cao hơn
ngân sách hiệu chỉnh ở cả hai backbone.

### 9.3 Quét vị trí lấy embedding và độ rộng MLP

Quét 40 cấu hình trên MN02 và MN04. Các nhóm đầu vào gồm từng block, hợp bốn block,
\`mel_avgs\`, HEAR đầy đủ, \`clf1\` và đầu ra phép chiếu pretrained của AudioSet. Với
\`blocks\` và HEAR, thử linear và các MLP 32, 128, 1.024 hoặc hai tầng 1.024. Các lượt
dùng FP32, cùng split và cửa sổ như mục 9.2, với ngân sách hiệu chỉnh 3 báo nhầm/giờ.
Mỗi MLP dùng một seed, với checkpoint được chọn theo recall \`devtest\`.

Mỗi ô ghi **recall / báo nhầm mỗi giờ trên evaltest · số tham số của đầu**.

| Đặc trưng → đầu | MN02 | MN04 |
|---|---:|---:|
| \`blocks\` → Linear | 63,5% / 8,48 · 388 | 64,5% / 5,44 · 772 |
| \`blocks\` → MLP 32 | 71,2% / 15,36 · 3.300 | 76,5% / 8,80 · 6.372 |
| \`blocks\` → MLP 128 | 70,1% / 17,60 · 13.188 | 75,1% / 5,28 · 25.476 |
| \`blocks\` → MLP 1.024 | 67,5% / 11,20 · 105.476 | 77,1% / 9,92 · 203.780 |
| \`blocks\` → MLP 1.024 × 2 | 72,5% / 13,60 · 1.157.124 | 76,0% / 6,88 · 1.255.428 |
| HEAR → Linear | 44,4% / 2,56 · 900 | 67,3% / 7,36 · 1.284 |
| HEAR → MLP 128 | 66,7% / 10,88 · 29.572 | 77,9% / 9,44 · 41.860 |
| \`clf1\` → MLP 128 | 57,7% / 6,08 · 25.476 | 69,2% / 8,48 · 50.052 |

- **MN02.** Trong các cấu hình đã đo có không quá 12 báo nhầm/giờ trên \`evaltest\`,
  \`blocks\` + MLP 1.024 đạt recall cao nhất, 67,5%. So với linear, cấu hình này phát
  hiện thêm 30/750 sự kiện, báo nhầm tăng từ 8,48 lên 11,20/giờ và đầu lớn hơn khoảng
  272 lần. MLP 32 gọn hơn nhưng có 15,36 báo nhầm/giờ.
- **MN04.** MLP 128 trên \`blocks\` đạt 563/750, hơn linear 79 ca, với báo nhầm giảm
  nhẹ từ 5,44 xuống 5,28/giờ. Recall cao nhất là 77,9% với HEAR + MLP 128, tại 9,44
  báo nhầm/giờ. MLP 1.024 × 2 có chi phí tham số cao hơn đáng kể.
- **Ảnh hưởng của đặc trưng.** Thêm \`mel_avgs\` vào linear làm recall giảm từ 63,5% xuống
  44,4% trên MN02, và tăng từ 64,5% lên 67,3% trên MN04. Mức báo nhầm cũng thay đổi
  theo cấu hình. \`B13\` và \`B15\` riêng đều đạt 57,6% với linear trên MN04. Bảng đầy đủ
  chứa kết quả từng block, \`clf1\`, phép chiếu pretrained và đầu Hardswish.
  [Đủ 40 cấu hình và thiết lập huấn luyện](mn02_failure_analysis.md)

### 9.4 1D-CRNN và AdaMD-Balanced trên TUT Rare 2017

DCASE chấm **F1 theo sự kiện** với dung sai onset **±500 ms**. Trên tập evaluation chính
thức 1.500 clip, hai công bố báo cáo kết quả dưới đây. Metric F1 bao gồm cả precision
và recall. Benchmark nội bộ báo cáo recall và báo nhầm/giờ ở ngưỡng đã chọn, với tiêu
chí giao cửa sổ ở mục 4. [Giao thức DCASE](https://dcase.community/challenge2017/task-rare-sound-event-detection#evaluation)

| Tập và lớp | 1D-CRNN của Lim | AdaMD-Balanced |
|---|---:|---:|
| Evaluation, trẻ khóc | 92,2% | 94,0% |
| Evaluation, kính vỡ | 97,6% | 96,1% |
| Evaluation, tiếng súng | 89,6% | 94,2% |
| **Evaluation, F1 tổng** | **93,1%** | **94,7%** |
| Evaluation, error rate | 0,13 | 0,08 |
| Devtest, F1 tổng | 96,3% | 97,6% |

- **1D-CRNN của Lim.** Conv1D theo trục tần số → hai LSTM 128 đơn vị chạy ngược →
  dense → sigmoid. Kiến trúc cho ước tính khoảng **285 nghìn tham số mỗi mạng**.
  Submission 93,1% dùng 4 mạng trẻ khóc, 2 mạng kính vỡ và 5 mạng tiếng súng,
  tổng khoảng **3,13 triệu tham số** nếu đếm cả 11 mạng. Tác giả tạo bốn bộ trộn,
  mỗi bộ 15.000 clip. Hệ thống gộp dự đoán từ cửa sổ trượt với hop khoảng 23 ms.
  [Báo cáo gốc, mục 2–3 và bảng 1](https://dcase.community/documents/challenge2017/technical_reports/DCASE2017_Lim_204.pdf)
- **AdaMD-Balanced.** Mỗi lớp dùng một CNN hourglass với bốn nhánh BiGRU. Mỗi nhánh
  có ba tầng. Theo kích thước công bố và cách đếm GRU hai chiều thông dụng, riêng
  các nhánh BiGRU khoảng **520 nghìn tham số mỗi lớp**, **1,56 triệu cho ba lớp**.
  Tổng toàn hệ thống chưa xác minh vì phần CNN và các đầu ra chưa được tính. Tác giả
  tạo 5.000 clip train mỗi lớp, chạy BiGRU trên cả clip khi test và hiệu chỉnh ngưỡng
  riêng theo lớp. Trong cùng bài, đổi ngưỡng chung 0,5 sang ngưỡng riêng nâng F1 eval
  từ 93,7% lên 94,7%. Phần cải thiện lớn nhất so với 1D-CRNN là tiếng súng, +4,6 điểm.
  [AdaMD, mục V–VII và bảng III](https://arxiv.org/html/1911.06878)

### 9.5 Hàm ý cho hệ thống âm thanh sinh hoạt và ESP32-S3

| Bài toán | Đối chứng phù hợp |
|---|---|
| Nhiều sự kiện chồng lấp trong nhà | ATST-F trên RealDESED đạt 0,731 macro-PSDS1 trên 15 lớp âm thanh sinh hoạt. [RealDESED](https://arxiv.org/html/2607.16736v1) |
| Sự kiện thuộc lớp chưa học | WOOT có khoảng 37,4 triệu tham số. Unknown recall trên hai giai đoạn DESED là 18,3% và 14,0% theo giao thức open-world của bài báo. [WOOT](https://arxiv.org/html/2605.03934v1) |
| Phát hiện theo khung với mô hình gọn hơn | EfficientSED fmn04 dùng MobileNetV3 theo khung và có checkpoint mở. Bản HYBRID dùng ngữ cảnh hai chiều khi suy luận offline. [EfficientSED](https://arxiv.org/html/2503.11373v2) |

Với phần cứng hiện tại, **MN02 \`blocks\` + linear** là mốc nhỏ gọn, còn **MN04 \`blocks\` +
MLP 128** cho recall cao hơn ở mức báo nhầm thấp trong các điểm vận hành đã thử.
Backbone INT8 1 s sẵn có lần lượt khoảng **265 KB** và **722 KB**, với tensor arena
TFLite Micro đo trên máy tính khoảng **157 KB** và **236 KB**. Các bảng recall dùng FP32.
Hiệu năng khi lượng tử hoá đầu dự đoán và độ trễ toàn pipeline trên ESP32-S3 chưa đo.
[Thông số export của repo](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/README.md#tflite--tflite-micro-export-esp32-s3)

Các đầu có nhãn đã thử học ba lớp TUT. Khả năng chấm **âm thanh lạ chưa định danh** được
đo riêng bởi nhánh chỉ học nền. Những số F1 và PSDS từ các công bố trên dùng giao thức
riêng và cần được đọc cùng tập dữ liệu, cách chấm và yêu cầu độ trễ tương ứng.

---

## 10. Chỉ huấn luyện và đánh giá trong môi trường \`home\`

Phép thử này giữ một bối cảnh duy nhất là **nhà ở**. Các cửa sổ dùng để fit, hiệu chỉnh
ngưỡng và chấm đều đến từ clip TUT Rare có \`bg_classname=home\`. EfficientAT lấy từ
checkpoint AudioSet có sẵn và được đóng băng. Phần học trong thí nghiệm chỉ dùng dữ liệu
\`home\`. Các sự kiện mục tiêu được ghép vào nền ghi âm nhà ở. Scene \`home\` gồm nhiều bản
ghi, nên kết quả mô tả khả năng chuyển giữa các bản ghi thuộc cùng bối cảnh trong TUT.

### 10.1 Dữ liệu và giao thức

| Split | Chỉ có nền | Có sự kiện | Tệp nền âm tính riêng | Định danh bản ghi nền | Định danh nguồn sự kiện |
|---|---:|---:|---:|---:|---:|
| \`devtrain\` | 46 | 49 | 32 | 8 | 35 |
| \`devtest\` | 47 | 70 | 19 | 3 | 29 |
| \`evaltest\` | 45 | 50 | 23 | 25 | 29 |

Kiểm tra metadata xác nhận các tập tách theo định danh bản ghi và theo đường dẫn nguồn
sự kiện. Kho train có **960 cửa sổ nền không chồng lấp** từ 32 tệp nền riêng. Số cửa
sổ dương tính giao chú thích ít nhất 0,15 s là **60 trẻ khóc, 52 kính vỡ và 99 tiếng
súng**. Tập eval có **19, 11 và 20 sự kiện** theo cùng thứ tự.

- Sử dụng \`blocks\` của MN02 (96 chiều) và MN04 (192 chiều). Cửa sổ 1 s, hop 0,5 s.
- **Binary linear:** chuẩn hoá bằng \`StandardScaler\` fit từ train, logistic regression
  với trọng số cân bằng lớp. **Binary MLP32:** cùng chuẩn hoá, \`Linear(D,32) → ReLU →
  Linear(32,1)\`, BCE có trọng số dương tính, Adam 0,001, 30 epoch, seed 42.
- **GMM chỉ học nền:** z-score, 12 thành phần đường chéo, dùng cùng 960 cửa sổ nền.
- Đầu binary được fit một lần với cả ba loại, rồi fit lại ba lượt. Mỗi lượt loại toàn
  bộ cửa sổ dương tính của một loại trước khi fit cả scaler lẫn bộ phân loại.
- Chọn ngưỡng từ **19 clip nền devtest không trùng tệp nền**. Ngân sách 3/h chỉ cho
  phép 0 đợt báo trên 9,5 phút này. Ngân sách 12/h cho phép tối đa 1 đợt báo.
  Với nền eval đã loại trùng, **1 đợt báo trên 23 clip tương đương 5,22 báo nhầm/giờ**.
  Báo cáo theo cả số đợt báo và rate để thể hiện độ phân giải phép đo.

### 10.2 Khi binary đã học cả ba loại

Mỗi ô ghi **sự kiện bắt được trên 50 sự kiện eval / số đợt báo trên 23 tệp nền eval**.

| Backbone · bộ chấm | Ngân sách dev 3/h | Ngân sách dev 12/h |
|---|---:|---:|
| MN02 · GMM chỉ nền | 10/50 / 5 | 15/50 / 12 |
| MN02 · Binary linear | 25/50 / 5 | 27/50 / 5 |
| MN02 · Binary MLP32 | 27/50 / 6 | 30/50 / 6 |
| MN04 · GMM chỉ nền | 13/50 / 8 | 13/50 / 7 |
| MN04 · Binary linear | 21/50 / 1 | 23/50 / 1 |
| **MN04 · Binary MLP32** | **25/50 / 1** | **26/50 / 1** |

Ở mức dev 3/h, MN04 MLP32 phát hiện **15/19 trẻ khóc, 2/11 kính vỡ và 8/20 tiếng súng**,
gồm 21/50 sự kiện phát hiện trong vòng 1 s. Nó báo nhầm một đợt trên 11,5 phút nền
riêng (**5,22/giờ**). Nếu đếm toàn bộ 45 clip nền eval kể cả bản lặp, kết quả này vẫn có
một đợt báo, tương đương **2,67/giờ** vì mẫu số dài hơn. Các bảng chính dùng tệp nền
đã loại trùng.

### 10.3 Khi giữ một loại sự kiện ngoài tập train

Mỗi ô ghi **phát hiện trên lớp bị giữ lại / số đợt báo trên 23 clip nền eval**, ở ngân
sách dev 3/h. Ba hàng là ba lần fit riêng với một lớp bị loại trong mỗi lần.

| Lớp giữ lại | MN02 linear | MN02 MLP32 | MN04 linear | MN04 MLP32 |
|---|---:|---:|---:|---:|
| Trẻ khóc | 11/19 / 8 | 3/19 / 8 | 2/19 / 6 | 2/19 / 10 |
| Kính vỡ | 0/11 / 2 | 0/11 / 3 | 0/11 / 0 | 0/11 / 1 |
| Tiếng súng | 0/20 / 0 | 0/20 / 1 | 0/20 / 1 | 1/20 / 0 |

Các binary bắt được một số mẫu trẻ khóc đã giữ lại, song ở cấu hình có recall cao
nhất cho lớp đó, MN02 linear báo nhầm 8 đợt trên 23 clip nền. Kính vỡ giữ lại bị bỏ
sót trong cả bốn binary ở ngân sách này. Với GMM không học sự kiện, MN04 bắt được
11/19 trẻ khóc, 0/11 kính vỡ và 2/20 tiếng súng, với 8 đợt báo nhầm.

Kết quả binary trên các lớp đã học cao hơn rõ rệt so với recall lớp giữ lại. Lớp giữ
lại chỉ vắng mặt khi fit **đầu dự đoán và scaler**. Checkpoint EfficientAT đã được
pretrain trên AudioSet, nên phép thử chưa xác định mức mới lạ so với dữ liệu pretrain.
Quy mô nền nhỏ và nguồn sự kiện được tái sử dụng trong bản trộn. Chưa đo được tỷ lệ
báo nhầm dài hạn trong một căn nhà cụ thể.

### 10.4 Tái lập

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
PYTHONPATH=src "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017_home \\
  --root "$RSED_PROJECT/data/tut_rare2017" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --models mn02 mn04
\`\`\`

Script lưu ngưỡng và số liệu theo lớp tại \`results/tut_rare2017_home/{mn02,mn04}.json\`.
[Code benchmark home](https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047/src/rsed/anomaly/rare2017_home.py)
`,n=`# TUT Rare 2017 window sweep

EfficientAT MN01, MN02 and MN04 were evaluated with 1, 2, 3, 4 and 5 s windows. Each window
length uses a hop of half the window length. Both full HEAR vectors and the pooled backbone
blocks are evaluated with KNN, LOF and GMM.

All configurations fit on background-only \`devtrain\` data and set their threshold on the
background-only clips of \`devtest\` with a budget of 12 alerts/hour. \`evaltest\` uses the fixed
thresholds. An alert is credited when it begins on a window overlapping the annotated event.
The alert can be issued only at the end of the window. Recall within 1, 2 and 5 s of the
annotated onset helps compare configurations with different window lengths and hops.
Each cutoff uses all 750 evaluation events as its denominator.

The training bank uses up to 8,192 nonoverlapping windows. The number available decreases
as the window gets longer, so window length and training sample count vary together.
All methods use training-only z-score and L2 normalization. KNN and LOF use 20 Euclidean
neighbors. GMM uses 12 diagonal-covariance components, two initializations and up to 500 EM
iterations with covariance regularization of 1e-5.

## Reproduction

Run from the worktree with the extracted dataset and checkpoint directory in the main checkout.
The original MN01 1 s embeddings were cached from the CPU run. The other model/window pairs
used an RTX 4050 with the same FP32 extractor.

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src
for window in 1 2 3 4 5; do
  for model in mn01 mn02 mn04; do
    for features in hear blocks; do
      "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \\
        --root "$RSED_PROJECT/data/tut_rare2017" \\
        --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \\
        --model "$model" --window "$window" --hop "$((window / 2)).$((5 * (window % 2)))" \\
        --features "$features" --out-dir "results/tut_rare2017_sweep/\${model}_w\${window}_\${features}"
    done
  done
done
\`\`\`

## Evaluation results

The table uses the feature set and detector with the highest development recall for each
backbone and window length. The [full CSV](window_sweep.csv) contains all 90 configurations.
Evaluation alert rates can exceed the development budget because thresholds are fixed.

| Backbone | Window (s) | Selected features / detector | Dev recall | Eval recall | Eval alerts/h | Eval recall ≤1 s | Eval median delay (s) |
|---|---:|---|---:|---:|---:|---:|---:|
| MN01 | 1 | blocks / GMM | 11.4% | 9.9% | 10.56 | 5.7% | 0.88 |
| MN02 | 1 | blocks / GMM | 25.2% | 24.4% | 8.96 | 11.6% | 1.00 |
| MN04 | 1 | hear / KNN | 24.1% | 21.9% | 30.56 | 16.7% | 0.55 |
| MN01 | 2 | hear / KNN | 16.5% | 13.2% | 20.16 | 6.8% | 0.97 |
| MN02 | 2 | blocks / KNN | 25.2% | 21.1% | 14.72 | 9.1% | 1.12 |
| MN04 | 2 | hear / KNN | 27.4% | 24.0% | 21.92 | 13.7% | 0.95 |
| MN01 | 3 | hear / KNN | 18.9% | 16.1% | 25.28 | 7.5% | 1.11 |
| MN02 | 3 | blocks / KNN | 30.0% | 24.1% | 14.24 | 8.7% | 1.33 |
| MN04 | 3 | blocks / KNN | 31.5% | 27.9% | 16.48 | 9.9% | 1.32 |
| MN01 | 4 | blocks / GMM | 20.2% | 15.5% | 15.84 | 2.8% | 1.90 |
| MN02 | 4 | hear / KNN | 26.6% | 24.0% | 24.16 | 6.9% | 1.59 |
| MN04 | 4 | blocks / KNN | 31.6% | 27.1% | 11.68 | 6.7% | 1.74 |
| MN01 | 5 | blocks / KNN | 19.1% | 16.8% | 6.72 | 3.5% | 1.87 |
| MN02 | 5 | blocks / KNN | 30.1% | 24.1% | 14.56 | 4.4% | 2.11 |
| MN04 | 5 | blocks / KNN | 32.1% | 26.4% | 11.52 | 3.9% | 2.07 |

MN04 with backbone features and KNN achieved the highest overall recall at 3 s
(209/750, 27.9%), with 16.48 background alerts/hour. Among configurations whose measured
evaluation alert rate remained at or below 12/hour, MN04 backbone KNN at 4 s achieved the
highest recall (203/750, 27.1%, 11.68 alerts/hour, 1.74 s median delay among detections).
Going from 4 to 5 s with that model reduced recall to 26.4% and increased the median delay
to 2.07 s.

MN02 backbone GMM at 1 s had the highest recall within one second among runs at or below
12 alerts/hour. It detected 87/750 events within one second (11.6%) and 183/750 overall
(24.4%), at 8.96 alerts/hour. Its median delay among detections was 1.00 s. The MN04
4 s configuration found 50/750 events within one second (6.7%).

The strongest LOF run detected 97/750 events (12.9%) at 15.36 alerts/hour with MN04, HEAR
features and a 5 s window.
`;export{t as n,e as r,n as t};