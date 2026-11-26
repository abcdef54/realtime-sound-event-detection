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
đã biết, đầu tuyến tính cho mức cải thiện lớn nhất trong nhóm có ≤12 báo nhầm/giờ trên eval.
Một lần đánh giá độc lập cần cố định mục tiêu báo nhầm và cách chọn ngưỡng trước khi mở nhãn.
