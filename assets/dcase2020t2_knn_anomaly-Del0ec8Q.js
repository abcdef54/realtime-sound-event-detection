var e=`# Phát hiện âm thanh bất thường trên DCASE 2020 Task 2: embedding EfficientAT + kNN với normal embedding bank

Thời gian: 23–25/11/2026. Báo cáo này ghi lại **toàn bộ quy trình** (từ file âm thanh tới điểm bất thường), các lựa chọn thiết kế, nơi lưu dữ liệu và kết quả. Mục đích là sau này đọc lại vẫn hiểu đã làm gì và vì sao.

---

## 1. Bài toán và ý tưởng

**Mục tiêu dự án:** phát hiện âm thanh nguy hiểm và bất thường trên **ESP32-S3 N16R8**. Vì thế mô hình chạy trên thiết bị phải là **int8**. Kết quả fp32 chỉ dùng làm đối chứng (cận trên), không dùng để kết luận.

**Bài toán ở đây:** phát hiện âm thanh bất thường của máy móc (anomalous sound detection, ASD). Đây là bài toán **không giám sát**:
- Lúc "huấn luyện" chỉ có âm thanh **bình thường**.
- Lúc kiểm tra phải phân biệt bình thường và bất thường mà chưa từng thấy mẫu bất thường nào.

**Ý tưởng:**
1. Dùng backbone **EfficientAT** (MobileNetV3 huấn luyện sẵn trên AudioSet) **đóng băng**, không huấn luyện lại, để biến mỗi clip thành một vector embedding.
2. Chuẩn hoá embedding.
3. Lưu embedding của các clip **bình thường** vào một **normal embedding bank**.
4. Với clip mới, tính khoảng cách tới **k láng giềng gần nhất** trong bank. Càng xa mọi mẫu bình thường thì càng bất thường.

Phương pháp này không có bước huấn luyện nào. Đưa lên thiết bị chỉ cần mô hình int8 đã xuất, cộng thêm bank, \`mean\` và \`std\` của từng máy.

---

## 2. Dữ liệu: DCASE 2020 Task 2, tập development

- **Nguồn:** Zenodo 3678171 (giấy phép CC-BY-NC-SA-4.0, chỉ dùng phi thương mại).
  - Giải nén vào \`data/dcase2020_task2/extracted/<loại máy>/{train,test}/\`.
  - Đọc bằng \`src/rsed/datasets/dcase2020t2.py\`.
- **6 loại máy, 23 machine ID:**
  - ToyCar: ID 01–04
  - ToyConveyor: ID 01–03
  - fan, pump, slider, valve: mỗi loại ID 00, 02, 04, 06
- **Định dạng:** 16 kHz mono. ToyCar dài 11 s, các loại còn lại 10 s.
- **Nhãn lấy từ tên file:** \`{normal|anomaly}_id_XX_NNNNNNNN.wav\`.
  - \`train/\` chỉ chứa clip normal. Code báo lỗi nếu gặp clip anomaly trong train.
  - \`test/\` có cả normal và anomaly.
- **Kích thước:**
  - Bank: 434–1.000 clip normal mỗi ID, ví dụ fan ID 00 có 911 clip, slider ID 04 và 06 chỉ có 434.
  - Test: 189–1.200 clip mỗi ID.
  - Chi tiết từng ID nằm ở mục 7.4.
- **Giao thức đánh giá (đúng như DCASE):**
  - Tính **AUC** và **pAUC** (FPR ≤ 0,1) **riêng cho từng machine ID**.
  - Lấy trung bình các ID của cùng loại máy.
  - Lấy trung bình 6 loại máy.
  - Không dùng tập "additional training" hay "evaluation" của DCASE.

---

## 3. Quy trình từ đầu vào tới đầu ra

\`\`\`
file .wav 16 kHz (10 s, ToyCar 11 s)
   │  resample lên 32 kHz mono (giữ nguyên độ dài clip)
   ▼
cắt cửa sổ 2 s, chồng nhau ~50 %  ──►  10 s: 9 cửa sổ, 11 s: 10 cửa sổ
   │
   ▼  với MỖI cửa sổ 2 s (64.000 mẫu):
front-end log-mel (fp32; trên thiết bị sẽ là code C)
   │  pre-emphasis 0,97 → STFT n_fft 1024, Hann 800, hop 320 → power
   │  → 128 mel bank kiểu Kaldi (0–15 kHz) → log(x + 1e-5) → (x + 4,5) / 5
   │  ⇒ ma trận mel 128 × 200 khung
   ├──────────────► mel_avgs = trung bình theo thời gian của mỗi bin mel (128 số)
   ▼
backbone MobileNetV3 (EfficientAT)
   │  fp32: PyTorch          (--backend torch,  đối chứng)
   │  int8: file .tflite     (--backend litert, đúng mô hình sẽ nạp lên ESP32)
   │        mel float → lượng tử hoá int8 → mô hình → giải lượng tử hoá ra float
   ▼
avg-pool đầu ra các khối b5, b11, b13, b15
   ▼
vector của cửa sổ = [ mel_avgs (128) | b5 | b11 | b13 | b15 ]   (đặc trưng "hear")
   ▼
embedding của CLIP = trung bình các vector qua mọi cửa sổ
   │  MN01: 184 chiều, MN02: 224 chiều, MN04: 320 chiều
   ▼
(lưu cache thô: cache/dcase_{model}_w2s_{fp32|int8}_{loại máy}.npz)
   ▼
với mỗi machine ID:
   chuẩn hoá z-score bằng mean/std tính trên clip normal của train thuộc ID đó
   bank = các embedding normal đã chuẩn hoá
   ▼
clip test:  chuẩn hoá bằng đúng mean/std của bank
            điểm bất thường = khoảng cách Euclid tới láng giềng gần nhất (k = 1)
            quyết định: bất thường nếu điểm > ngưỡng của bank
   ▼
AUC, pAUC (không cần ngưỡng); precision, recall, F1, tỉ lệ báo động sai (dùng ngưỡng)
\`\`\`

### 3.1 Tiền xử lý và front-end
- Âm thanh được resample từ 16 kHz lên 32 kHz, vì checkpoint EfficientAT được huấn luyện ở 32 kHz.
  - Hệ quả: các bin mel trên 8 kHz gần như rỗng. Xem cách xử lý ở mục 4.
- Front-end nằm ở \`src/rsed/models/frontend.py\`. Nó khớp với \`AugmentMelSTFT\` của EfficientAT ở chế độ eval và **không nằm trong mô hình \`.tflite\`**. Trên thiết bị, front-end sẽ là code C.
- Mỗi cửa sổ 2 s cho ra 200 khung, đúng với kích thước đầu vào \`(1, 128, 200, 1)\` của mô hình int8.

### 3.2 Cửa sổ 2 s
- Lý do: mô phỏng cách thiết bị chạy, vì ESP32 xử lý từng cửa sổ ngắn chứ không xử lý cả clip 10 s.
- Cấu hình 2 s được chọn trước đó vì arena int8 vừa SRAM nội: MN02 258 KB, MN04 388 KB. Xem \`research/my_notes/deployment_esp32_notes.md\`.
- Cửa sổ cắt bằng \`window_starts()\` trong \`src/rsed/embeddings.py\`: chồng nhau khoảng 50%, phủ hết clip, cửa sổ cuối kết thúc đúng ở cuối clip.
- Embedding của clip là **trung bình** (không phải max) của các vector cửa sổ. Code nằm ở \`src/rsed/anomaly/windowed.py\`.

### 3.3 Đặc trưng "hear"
- Đây là cấu hình \`*_all_b_mel_avgs\` của EfficientAT_HEAR: trung bình log-mel ghép với đầu ra avg-pool của 4 khối trung gian.
- Không dùng đầu phân loại AudioSet hay đặc trưng cuối (\`clf1\`/\`pooled\`). Lý do: chúng thiên về ngữ nghĩa ("đây là tiếng quạt"), trong khi phát hiện bất thường cần chi tiết âm học ("tiếng quạt này hơi khác"). Mục 7.5 cho thấy \`clf1\` kém hơn rõ rệt.

### 3.4 Mô hình int8
- **File:** \`exports/{mn01,mn02,mn04}_w2s_backbone_int8.tflite\`, kích thước 129 KB, 272 KB và 739 KB. Arena tối thiểu đo trong TFLM lần lượt là 192 KB, 258 KB và 388 KB. Báo cáo xuất nằm ở \`results/tflite_w2s*/report.md\`.
  - Xuất bằng \`src/rsed/export/tflite.py\`, dựng đồ thị TensorFlow trực tiếp từ trọng số PyTorch.
  - Full-int8: cả đầu vào lẫn đầu ra đều int8. Trọng số lượng tử hoá theo từng kênh.
- **Hiệu chuẩn:** dùng 400 cửa sổ 2 s ngẫu nhiên từ **ESC-50**, không dùng dữ liệu DCASE, nên mô hình chưa từng thấy âm thanh máy lúc hiệu chuẩn.
- **Chạy trên PC:** dùng runtime **LiteRT** (\`ai-edge-litert\`, bản kế nhiệm TFLite, không cần TensorFlow). Lớp \`LiteRTRunner\` nằm ở \`src/rsed/runtime/litert.py\`:
  - lượng tử hoá đầu vào: \`q = round(x / scale + zero_point)\`, cắt về [−128, 127], giống hệt cách thiết bị làm;
  - chạy mô hình;
  - giải lượng tử hoá đầu ra: \`(y − zero_point) × scale\`;
  - đọc đầu ra theo tên (\`b5\`, \`b11\`, \`b13\`, \`b15\`, \`pooled\`);
  - đếm tỉ lệ đầu vào bị cắt và đầu ra bị bão hoà (dính −128 hoặc 127).
- **Kết quả trên toàn bộ DCASE:**
  - Đầu vào bị cắt: **0%** ở cả 3 mô hình.
  - Đầu ra bị bão hoà: ≤ 0,04% (MN02), ≤ 0,02% (MN01), ≤ 0,01% (MN04).
  - Nghĩa là hiệu chuẩn bằng ESC-50 vẫn phủ được âm thanh máy.

---

## 4. Embedding được chuẩn hoá như thế nào

Code: lớp \`Normalizer\` trong \`src/rsed/anomaly/knn.py\`. Cấu hình được dùng là **\`--norm zscore\`**.

1. **Tính trên bank, theo từng machine ID.** \`mean\` và \`std\` của từng chiều được tính **chỉ trên các clip normal của train thuộc đúng ID đó**. Clip test và clip bất thường không bao giờ tham gia.
2. **Z-score:** \`x' = (x − mean) / std\`, áp dụng cho từng chiều.
3. **Std có ngưỡng sàn:** \`std = max(std, 0,01 × median(std))\`.
   - Lý do: DCASE thu ở 16 kHz rồi được nâng lên 32 kHz, nên các bin mel trên 8 kHz gần như hằng số.
   - Không có sàn thì phép chia cho std gần 0 sẽ biến nhiễu số thành những chiều có phương sai 1, lấn át khoảng cách.
   - Số chiều bị áp sàn được ghi lại trong kết quả (\`n_floored_dims\`).
4. **Không chuẩn hoá L2** sau z-score. Khoảng cách dùng là **Euclid**.
5. Clip test được biến đổi bằng **đúng \`mean\` và \`std\` của bank** mà nó được so sánh.

Có ba kiểu chuẩn hoá đã thử: \`none\` (Euclid trên vector thô), \`zscore\` (Euclid) và \`zscore_l2\` (z-score rồi L2, khoảng cách cosine = 1 − cos). Kiểu \`zscore\` tốt nhất (mục 7.5). Lưu ý: **mặc định của CLI là \`zscore_l2\`, nên phải truyền \`--norm zscore\`**.

---

## 5. Normal embedding bank: dựng, chấm điểm, lưu ở đâu

### 5.1 Dựng bank và chấm điểm
Code: lớp \`NormalBank\` trong \`src/rsed/anomaly/knn.py\`.
- \`fit(X_normal)\`:
  - fit \`Normalizer\` trên \`X_normal\`;
  - \`bank = transform(X_normal)\`;
  - tính ngưỡng quyết định.
- \`score(X)\`: chuẩn hoá X, tính khoảng cách tới mọi phần tử trong bank (bằng float64 để tránh sai số), rồi lấy **trung bình k khoảng cách nhỏ nhất**. Với k = 1, đó là khoảng cách tới mẫu normal gần nhất.
- **Ngưỡng quyết định (không cần nhãn bất thường):**
  - Với từng mẫu trong bank, tính điểm của nó so với các mẫu còn lại (leave-one-out).
  - Ngưỡng là **percentile 90** của các điểm đó (\`--threshold-percentile 90\`).
  - Kỳ vọng khoảng 10% báo động sai trên dữ liệu normal.
  - Ngưỡng chỉ ảnh hưởng tới precision, recall và F1. **AUC và pAUC không phụ thuộc ngưỡng.**
- **Phạm vi bank** (\`--scope\`): \`id\` dùng một bank mỗi machine ID (mặc định, tốt nhất); \`type\` dùng một bank mỗi loại máy; \`all\` dùng một bank chung cho cả 23 ID. So sánh ở mục 7.6.

### 5.2 Lưu ở đâu
Khi chạy với \`--save-banks\`:

\`\`\`
results/dcase_knn_{model}_w2s_{fp32|int8}/
├── summary.json                 trung bình theo loại máy + trung bình chung, cho mọi cấu hình trong lưới
├── per_id.csv                   AUC, pAUC, precision, recall, F1, FAR, kích thước bank cho từng machine ID
└── normal_banks/
    ├── ToyCar_id01.npz
    ├── ...                      (23 file, mỗi machine ID một file)
    └── valve_id06.npz
\`\`\`

Mỗi file \`.npz\` của bank chứa:

| Khoá | Nội dung | Ví dụ MN04 int8, fan ID 00 |
|---|---|---|
| \`bank\` | các embedding normal **đã chuẩn hoá** (float32) | 911 × 320 |
| \`mean\`, \`std\` | dùng để chuẩn hoá clip mới (std đã áp sàn) | 320, 320 |
| \`config\` | JSON: k, kiểu chuẩn hoá, metric, ngưỡng, percentile, std_floor_rel, model, đặc trưng, loại máy, ID, scope | \`k=1, zscore, euclidean, threshold=11,98\` |

- Nạp lại bằng \`NormalBank.load(path)\`, sau đó gọi \`.score()\` hoặc \`.predict()\` là dùng được ngay.
- Chỉ bank của cấu hình **đầu tiên** trong lưới mới được lưu.
- **Dung lượng trên đĩa (nén), cả 23 bank:** MN01 14 MB, MN02 16–17 MB, MN04 23 MB.
- **Trong RAM:** một bank MN04 khoảng 911 × 320 × 4 byte ≈ 1,2 MB. Mức này vừa PSRAM 8 MB của ESP32-S3. Nếu lưu bank ở dạng float16 hoặc int8 thì còn nhỏ hơn 2–4 lần.

**Phân biệt với \`cache/\`:** \`cache/dcase_{model}_w2s_{fp32|int8}_{loại máy}.npz\` chứa embedding **thô, chưa chuẩn hoá**, của cả train lẫn test, kèm nhãn và tên file. Cache chỉ để khỏi phải chạy lại mạng nơ-ron. Đổi k, kiểu chuẩn hoá hay scope chỉ cần vài giây.

Thư mục \`results/\` và \`cache/\` không nằm trong git.

---

## 6. Cách chạy lại

\`\`\`bash
# int8, cửa sổ 2 s, cấu hình chính (k = 1), lưu bank
.venv/bin/python -m rsed dcase eval --model mn04 --window-seconds 2 --backend litert \\
    --norm zscore --k 1 --save-banks --batch-size 16 --workers 4

# fp32 đối chứng trên cùng cửa sổ: đổi --backend litert thành --backend torch
# clip 10 s nguyên (fp32): bỏ --window-seconds và --backend

# quét k (dùng lại cache, vài giây):
.venv/bin/python -m rsed dcase eval --model mn04 --window-seconds 2 --backend litert \\
    --norm zscore --k 1 3 5 10 --out-dir <thư mục khác để không ghi đè>
\`\`\`

- Có thể truyền nhiều giá trị cho \`--features\`, \`--norm\`, \`--k\` và \`--scope\`. Chương trình sẽ chạy toàn bộ lưới tổ hợp; tổ hợp đầu tiên là cấu hình chính.
- Có giới hạn RAM mặc định 2,5 GB (\`--max-rss-mb\`), vì WSL từng bị sập khi chạy tác vụ nặng.
- **Thời gian chạy:**
  - Trích embedding fp32 (GPU): khoảng 2 phút mỗi mô hình.
  - Trích embedding int8 (LiteRT, CPU, 4 luồng): 7–12 phút mỗi mô hình.
  - kNN trên cache: vài giây.
  - RAM đỉnh: 1,3–1,5 GB.

---

## 7. Kết quả

Tất cả kết quả dưới đây dùng đặc trưng "hear", bank theo machine ID và AUC / pAUC trung bình theo giao thức DCASE, trừ khi ghi khác. Baseline là autoencoder chính thức của DCASE 2020 Task 2:
- 640 → … → 8 → … → 640, đầu vào là 5 khung log-mel ghép lại;
- huấn luyện một mô hình mỗi loại máy;
- điểm bất thường là MSE tái tạo;
- số liệu lấy từ bảng kết quả trên tập development đã công bố.

### 7.1 Kết quả chính: int8 so với fp32 so với baseline (z-score, k = 1)

**Trung bình 6 loại máy, AUC / pAUC:**

| Mô hình | fp32, clip 10 s | fp32, cửa sổ 2 s | **int8, cửa sổ 2 s** | Mất do int8 |
|---|---|---|---|---|
| MN01 | 0,787 / 0,652 | 0,786 / 0,655 | **0,778 / 0,646** | −0,008 |
| MN02 | 0,788 / 0,653 | 0,785 / 0,655 | **0,784 / 0,655** | −0,001 |
| MN04 | 0,788 / 0,659 | 0,791 / 0,665 | **0,790 / 0,663** | −0,001 |
| Baseline DCASE | 0,733 / 0,597 | | | |

**Theo loại máy, cửa sổ 2 s, AUC / pAUC (fp32 → int8):**

| Loại máy | Baseline | MN01 fp32 | MN01 int8 | MN02 fp32 | MN02 int8 | MN04 fp32 | MN04 int8 |
|---|---|---|---|---|---|---|---|
| ToyCar | 0,788 / 0,676 | 0,916 / 0,799 | 0,907 / 0,782 | 0,905 / 0,778 | 0,912 / 0,792 | 0,907 / 0,790 | 0,907 / 0,791 |
| ToyConveyor | 0,725 / 0,604 | 0,707 / 0,555 | 0,724 / 0,568 | 0,693 / 0,554 | 0,698 / 0,555 | 0,679 / 0,557 | 0,685 / 0,558 |
| fan | 0,658 / 0,525 | 0,782 / 0,669 | 0,805 / 0,671 | 0,764 / 0,655 | 0,770 / 0,655 | 0,746 / 0,638 | 0,753 / 0,646 |
| pump | 0,729 / 0,600 | 0,845 / 0,734 | 0,842 / 0,718 | 0,843 / 0,735 | 0,843 / 0,725 | 0,840 / 0,740 | 0,843 / 0,741 |
| slider | 0,848 / 0,665 | 0,781 / 0,660 | 0,780 / 0,636 | 0,809 / 0,694 | 0,794 / 0,683 | 0,837 / 0,721 | 0,832 / 0,713 |
| valve | 0,663 / 0,510 | 0,683 / 0,513 | **0,612 / 0,504** | 0,696 / 0,517 | 0,688 / 0,518 | 0,738 / 0,543 | 0,721 / 0,530 |
| **Trung bình** | 0,733 / 0,597 | 0,786 / 0,655 | 0,778 / 0,646 | 0,785 / 0,655 | 0,784 / 0,655 | 0,791 / 0,665 | **0,790 / 0,663** |

**Clip 10 s, fp32, theo loại máy, AUC / pAUC** (để tham chiếu):

| Loại máy | MN01 | MN02 | MN04 |
|---|---|---|---|
| ToyCar | 0,892 / 0,762 | 0,878 / 0,744 | 0,887 / 0,767 |
| ToyConveyor | 0,678 / 0,549 | 0,666 / 0,545 | 0,646 / 0,541 |
| fan | 0,787 / 0,673 | 0,763 / 0,652 | 0,735 / 0,630 |
| pump | 0,853 / 0,737 | 0,847 / 0,737 | 0,841 / 0,738 |
| slider | 0,798 / 0,662 | 0,829 / 0,704 | 0,856 / 0,723 |
| valve | 0,711 / 0,532 | 0,748 / 0,533 | 0,760 / 0,556 |

**Nhận xét:**
1. **Int8 gần như không mất gì với MN02 và MN04** (−0,001 AUC). Ở MN04 int8, mỗi loại máy lệch so với fp32 không quá 0,017.
2. **MN01 int8 mất 0,008, gần như toàn bộ do valve** (0,683 → 0,612). Ngược lại, fan và ToyConveyor còn tăng.
   - Đáng chú ý: lúc xuất mô hình (\`results/tflite_w2s*/report.md\`, ESC-50 fold 1), embedding int8 của MN01 lệch rất nhiều so với fp32. Cosine trung bình chỉ 0,53, và mAP phân loại ESC-50 sụp từ 0,632 xuống 0,270. Ở MN02 và MN04, cosine lần lượt là 0,94 và 0,92.
   - Vậy mà trên DCASE, MN01 chỉ mất 0,008 AUC. Giải thích có thể (chưa kiểm chứng): kNN chỉ so embedding int8 với một bank **cũng là int8**, và chuẩn hoá bằng mean/std tính từ chính embedding int8. Một độ lệch có hệ thống so với fp32 vì thế ít gây hại. Còn đầu phân loại AudioSet thì cần đúng embedding fp32.
   - Dù vậy, valve cho thấy MN01 int8 kém tin cậy hơn. Mô hình này cũng không dùng được cho phần phân loại âm thanh nguy hiểm.
3. **Cửa sổ 2 s không làm giảm kết quả trung bình** so với clip 10 s. MN04 còn tăng nhẹ. Tuy vậy, kết quả dịch chuyển giữa các loại máy: ToyCar tăng khoảng 0,02–0,03; valve và slider giảm.
4. **Cả 3 mô hình int8 đều vượt baseline khoảng 0,05 AUC trung bình**, nhờ thắng lớn ở ToyCar, fan và pump. Nhưng vẫn **thua ở slider** (0,78–0,83 so với 0,848) và **ToyConveyor** (0,69–0,72 so với 0,725).
5. **Mô hình nên chọn:** MN04 int8 có kết quả tốt nhất (0,790 / 0,663). MN02 int8 chỉ kém 0,006 AUC, nhưng file nhỏ bằng một phần ba (272 KB so với 739 KB) và arena nhỏ hơn (258 KB so với 388 KB).

### 7.2 So sánh các giá trị k: k càng lớn càng kém

Cửa sổ 2 s, z-score, bank theo ID. Chạy lại kNN trên cùng các embedding đã cache.

**Trung bình 6 loại máy, AUC / pAUC:**

| Mô hình | k = 1 | k = 3 | k = 5 | k = 10 |
|---|---|---|---|---|
| MN01 fp32 | **0,786 / 0,655** | 0,777 / 0,649 | 0,768 / 0,645 | 0,753 / 0,637 |
| MN01 int8 | **0,778 / 0,646** | 0,768 / 0,639 | 0,759 / 0,633 | 0,745 / 0,623 |
| MN02 fp32 | **0,785 / 0,655** | 0,777 / 0,649 | 0,770 / 0,645 | 0,755 / 0,636 |
| MN02 int8 | **0,784 / 0,655** | 0,775 / 0,649 | 0,768 / 0,643 | 0,754 / 0,635 |
| MN04 fp32 | **0,791 / 0,665** | 0,784 / 0,656 | 0,778 / 0,651 | 0,764 / 0,643 |
| MN04 int8 | **0,790 / 0,663** | 0,784 / 0,656 | 0,777 / 0,651 | 0,765 / 0,644 |

**Theo loại máy, AUC với k = 1 / 3 / 5 / 10:**

| Loại máy | MN01 int8 | MN02 int8 | MN04 int8 |
|---|---|---|---|
| ToyCar | 0,907 / 0,905 / 0,898 / 0,887 | 0,912 / 0,912 / 0,908 / 0,898 | 0,907 / 0,912 / 0,910 / 0,903 |
| ToyConveyor | 0,724 / 0,727 / 0,722 / 0,708 | 0,698 / 0,699 / 0,695 / 0,683 | 0,685 / 0,689 / 0,686 / 0,676 |
| fan | 0,805 / 0,788 / 0,776 / 0,759 | 0,770 / 0,755 / 0,747 / 0,733 | 0,753 / 0,742 / 0,733 / 0,722 |
| pump | 0,842 / 0,832 / 0,825 / 0,813 | 0,843 / 0,833 / 0,826 / 0,815 | 0,843 / 0,836 / 0,829 / 0,819 |
| slider | 0,780 / 0,762 / 0,755 / 0,738 | 0,794 / 0,786 / 0,778 / 0,763 | 0,832 / 0,825 / 0,818 / 0,804 |
| valve | 0,612 / 0,592 / 0,581 / 0,567 | 0,688 / 0,666 / 0,654 / 0,632 | 0,721 / 0,701 / 0,686 / 0,666 |

Bản fp32 có cùng xu hướng. Ví dụ MN04 fp32, valve: 0,738 / 0,714 / 0,699 / 0,674.

**Nhận xét:**
- **Ở cả 6 dòng, k càng lớn thì kết quả càng kém, và giảm đều.** So với k = 1:
  - k = 3 giảm khoảng 0,006–0,010 AUC;
  - k = 5 giảm khoảng 0,013–0,019;
  - k = 10 giảm khoảng 0,025–0,033.
- Xu hướng này cũng xuất hiện ở lần quét trước với clip 10 s fp32 (mục 7.5), và đúng với cả ba kiểu chuẩn hoá.
- **Ngoại lệ duy nhất:** ToyConveyor (cả 3 mô hình) và ToyCar (MN04, MN01 fp32) có k = 3 nhỉnh hơn k = 1 một chút (+0,001 đến +0,008). Valve, fan và slider giảm mạnh nhất khi tăng k.
- **Giả thuyết (chưa kiểm chứng):**
  - Âm thanh normal của một máy có nhiều trạng thái hoạt động (van đóng/mở, quạt và bơm ở các chế độ khác nhau).
  - Một clip normal ở trạng thái hiếm chỉ có một vài "hàng xóm" thật sự gần trong bank. Lấy trung bình k > 1 sẽ kéo thêm các mẫu ở trạng thái khác, làm điểm của clip normal tăng lên như thể bất thường.
  - Bất thường trong DCASE lại thường rất tinh tế, nên cần đúng độ nhạy cục bộ mà k = 1 giữ lại được.
- **Đánh đổi khi triển khai:**
  - k = 1 nhạy với mẫu nhiễu hoặc gán nhãn sai trong bank. Nếu bank thu thập ngoài thực tế có lẫn vài mẫu thực ra bất thường, k = 3 sẽ an toàn hơn, đổi lại mất khoảng 0,007 AUC.
  - Chi phí tính toán gần như như nhau với mọi k, vì đằng nào cũng phải tính khoảng cách tới toàn bộ bank.

### 7.3 Ngưỡng tự động: F1 trung bình (k = 1, percentile 90)

| | fp32 10 s | fp32 2 s | int8 2 s |
|---|---|---|---|
| MN01 | 0,53 | 0,54 | 0,54 |
| MN02 | 0,54 | 0,54 | 0,54 |
| MN04 | 0,54 | 0,55 | 0,56 |

- F1 thấp hơn nhiều so với mức AUC gợi ý.
- Nguyên nhân: ngưỡng percentile 90 giữ báo động sai ở khoảng 10% (đo được 3–21% tuỳ ID), nhưng recall ở các máy khó chỉ đạt 7–40%.
- Muốn tăng F1 phải chọn ngưỡng theo yêu cầu thực tế (tỉ lệ báo động sai chấp nhận được), không chỉ dựa vào AUC.

### 7.4 Chi tiết từng machine ID: MN04 int8, cửa sổ 2 s, k = 1

Ở bảng dưới, P, R, F1 và FAR (tỉ lệ báo động sai) được tính với ngưỡng percentile 90.

| Máy | ID | Bank | Test (bất thường) | AUC | pAUC | P | R | F1 | FAR |
|---|---|---|---|---|---|---|---|---|---|
| ToyCar | 01 | 1000 | 614 (264) | 0,897 | 0,760 | 0,79 | 0,74 | 0,76 | 0,15 |
| ToyCar | 02 | 1000 | 615 (265) | 0,948 | 0,854 | 0,84 | 0,86 | 0,85 | 0,13 |
| ToyCar | 03 | 1000 | 615 (265) | 0,796 | 0,613 | 0,75 | 0,48 | 0,58 | 0,12 |
| ToyCar | 04 | 1000 | 615 (265) | 0,988 | 0,939 | 0,87 | 0,99 | 0,93 | 0,11 |
| ToyConveyor | 01 | 1000 | 1200 (400) | 0,730 | 0,580 | 0,60 | 0,40 | 0,48 | 0,13 |
| ToyConveyor | 02 | 1000 | 1155 (355) | 0,603 | 0,515 | 0,43 | 0,20 | 0,28 | 0,12 |
| ToyConveyor | 03 | 1000 | 1154 (355) | 0,722 | 0,580 | 0,57 | 0,40 | 0,47 | 0,14 |
| fan | 00 | 911 | 507 (407) | 0,650 | 0,543 | 0,91 | 0,25 | 0,39 | 0,10 |
| fan | 02 | 916 | 459 (359) | 0,786 | 0,615 | 0,92 | 0,36 | 0,52 | 0,11 |
| fan | 04 | 933 | 448 (348) | 0,592 | 0,515 | 0,79 | 0,13 | 0,23 | 0,12 |
| fan | 06 | 915 | 461 (361) | 0,983 | 0,910 | 0,97 | 0,97 | 0,97 | 0,10 |
| pump | 00 | 906 | 243 (143) | 0,879 | 0,746 | 0,85 | 0,83 | 0,84 | 0,21 |
| pump | 02 | 905 | 211 (111) | 0,797 | 0,739 | 0,95 | 0,49 | 0,64 | 0,03 |
| pump | 04 | 602 | 200 (100) | 0,950 | 0,828 | 0,92 | 0,85 | 0,89 | 0,07 |
| pump | 06 | 936 | 202 (102) | 0,747 | 0,652 | 0,83 | 0,42 | 0,56 | 0,09 |
| slider | 00 | 968 | 456 (356) | 0,994 | 0,969 | 0,97 | 1,00 | 0,99 | 0,10 |
| slider | 02 | 968 | 367 (267) | 0,937 | 0,793 | 0,96 | 0,83 | 0,89 | 0,10 |
| slider | 04 | 434 | 278 (178) | 0,862 | 0,597 | 0,91 | 0,28 | 0,42 | 0,05 |
| slider | 06 | 434 | 189 (89) | 0,534 | 0,493 | 0,46 | 0,07 | 0,12 | 0,07 |
| valve | 00 | 891 | 219 (119) | 0,833 | 0,606 | 0,86 | 0,26 | 0,40 | 0,05 |
| valve | 02 | 608 | 220 (120) | 0,680 | 0,511 | 0,71 | 0,18 | 0,29 | 0,09 |
| valve | 04 | 900 | 220 (120) | 0,730 | 0,513 | 0,68 | 0,16 | 0,26 | 0,09 |
| valve | 06 | 892 | 220 (120) | 0,643 | 0,490 | 0,53 | 0,14 | 0,22 | 0,15 |

- Kết quả chênh lệch rất lớn giữa các ID của cùng một loại máy. Ví dụ fan ID 06 đạt 0,983, còn fan ID 04 chỉ 0,592; slider ID 00 đạt 0,994, còn slider ID 06 chỉ 0,534.
- Slider ID 06 gần như ngẫu nhiên, và bank của nó chỉ có 434 mẫu.
- Vì vậy, khi triển khai, cần kiểm tra trên **từng máy cụ thể** chứ không chỉ nhìn con số trung bình.

### 7.5 Chọn đặc trưng và kiểu chuẩn hoá (MN02, fp32, clip 10 s, bank theo ID)

Đây là lần quét đã dùng để chọn cấu hình. AUC / pAUC trung bình:

| Đặc trưng | Chuẩn hoá | k = 1 | k = 3 | k = 5 | k = 10 |
|---|---|---|---|---|---|
| **hear** (mel_avgs + khối) | **zscore** | **0,788 / 0,653** | 0,782 / 0,646 | 0,774 / 0,641 | 0,759 / 0,633 |
| hear | none | 0,768 / 0,631 | 0,763 / 0,625 | 0,756 / 0,621 | 0,743 / 0,615 |
| hear | zscore_l2 | 0,738 / 0,616 | 0,732 / 0,612 | 0,725 / 0,606 | 0,713 / 0,597 |
| blocks (chỉ các khối) | zscore | 0,769 / 0,643 | 0,765 / 0,638 | 0,761 / 0,634 | 0,751 / 0,626 |
| mel (chỉ mel_avgs) | zscore | 0,761 / 0,628 | 0,749 / 0,619 | 0,739 / 0,612 | 0,724 / 0,602 |
| clf1 (đặc trưng cuối) | none | 0,743 / 0,608 | 0,739 / 0,604 | 0,736 / 0,601 | 0,729 / 0,596 |
| clf1 | zscore | 0,732 / 0,592 | 0,731 / 0,587 | 0,729 / 0,585 | 0,723 / 0,582 |

- **z-score tốt hơn hẳn z-score + L2** (khoảng +0,05 AUC). Lý do có thể là độ lớn của vector (tổng năng lượng lệch khỏi mức bình thường) cũng mang thông tin bất thường, mà chuẩn hoá L2 xoá mất thông tin đó.
- **Chỉ riêng \`mel_avgs\`** (128 giá trị trung bình log-mel, không qua mạng nơ-ron) đã đạt 0,761. Backbone chỉ thêm khoảng 0,03.
  - Phần lớn tín hiệu nằm ở **phổ trung bình**.
  - Đây cũng là một phương án dự phòng rất rẻ cho thiết bị.
- **Đặc trưng cuối \`clf1\` kém nhất.** Đặc trưng càng sâu (càng ngữ nghĩa) càng ít hữu ích cho phát hiện bất thường.
- k = 1 tốt nhất ở **mọi** tổ hợp.

### 7.6 Phạm vi bank (MN02, fp32, clip 10 s, z-score)

| Phạm vi bank | k = 1: AUC / pAUC / F1 | k = 5: AUC / pAUC / F1 |
|---|---|---|
| **Theo machine ID** (23 bank, ~1.000 mẫu/bank) | **0,788 / 0,653 / 0,54** | 0,774 / 0,641 / 0,52 |
| Theo loại máy (6 bank) | 0,747 / 0,608 / 0,47 | 0,732 / 0,599 / 0,47 |
| Một bank chung (~20.000 mẫu) | 0,738 / 0,607 / 0,41 | 0,725 / 0,600 / 0,38 |

- Gộp nhiều máy vào một bank làm giảm khoảng 0,04–0,05 AUC. Fan bị ảnh hưởng nặng nhất: 0,763 (theo ID) → 0,647 (theo loại) → 0,616 (bank chung).
- Lý do:
  - Một clip bất thường có thể "gần" với âm thanh bình thường của một máy khác.
  - \`mean\` và \`std\` tính trên dữ liệu trộn nên không khớp với từng máy.
- Hệ quả cho triển khai: **mỗi máy cần bank riêng**, thu thập tại chỗ khi lắp đặt.

---

## 8. Hạn chế và lưu ý

1. **Int8 chạy trên PC bằng LiteRT** (kernel x86), chưa chạy trên ESP32.
   - Lúc xuất mô hình, embedding từ runtime TFLM thật (kernel tham chiếu) có cosine 0,98–0,99 so với LiteRT. Như vậy hai runtime gần nhau nhưng không giống hệt.
   - Trên ESP32, kernel ESP-NN có thể lệch thêm vài đơn vị int8. Cần chạy lại bank trên thiết bị, hoặc ít nhất dựng bank bằng chính embedding từ thiết bị.
   - Front-end log-mel vẫn là fp32 PyTorch. Bản C trên thiết bị cần được kiểm tra cho khớp.
2. **Embedding là trung bình của mọi cửa sổ trong clip 10 s.** Trên thiết bị chạy liên tục thì phải quyết định cách gộp: chấm điểm từng cửa sổ hay trung bình trượt. Kết quả có thể khác.
3. DCASE thu ở 16 kHz, nên một nửa số bin mel (trên 8 kHz) bị bỏ phí. Micro thật trên thiết bị sẽ có dải tần khác.
4. Chưa so sánh với các phương pháp ASD mạnh hơn (ví dụ các hệ thống top DCASE dùng huấn luyện phân loại machine ID). Mới chỉ so với baseline autoencoder.
5. Baseline là số liệu đã công bố (trung bình nhiều lần huấn luyện), không phải do ta chạy lại.

---

## 9. Bản đồ code

| File | Vai trò |
|---|---|
| \`src/rsed/datasets/dcase2020t2.py\` | Đọc DCASE (loại máy, machine ID, train/test, nhãn normal/anomaly từ tên file); lớp \`DCASE2020T2Dataset\` (một \`AnomalyDataset\`) |
| \`src/rsed/datasets/base.py\` | Lớp cơ sở \`AudioDataset\` → \`TaggingDataset\` (ESC-50, AOB) / \`AnomalyDataset\` (DCASE), registry \`DATASETS\` |
| \`src/rsed/models/frontend.py\` | Front-end log-mel (khớp EfficientAT, xuất được sang C) |
| \`src/rsed/backends.py\` | Strategy \`EmbeddingBackend\`: \`TorchBackend\` (fp32) / \`LiteRTBackend\` (int8 \`.tflite\`), registry \`BACKENDS\` |
| \`src/rsed/sources.py\` | \`ClipEmbeddings\` (clip 10 s) / \`WindowedEmbeddings\` (cửa sổ + backend): tạo bảng embedding cho một nhóm clip, quản lý cache \`cache/dcase_*.npz\`, nạp mô hình chỉ khi thiếu cache (\`LazyModel\`) |
| \`src/rsed/anomaly/windowed.py\` | \`windowed_clip_embeddings()\`: cắt cửa sổ, tính đặc trưng qua backend, lấy trung bình theo clip |
| \`src/rsed/runtime/litert.py\` | \`LiteRTRunner\`: chạy \`.tflite\` int8, lượng tử hoá/giải lượng tử hoá, đếm bão hoà |
| \`src/rsed/anomaly/base.py\` | Giao diện \`AnomalyScorer\` (fit trên normal → score) cho các phương pháp chấm điểm |
| \`src/rsed/anomaly/knn.py\` | \`Normalizer\`, \`NormalBank\` (một \`AnomalyScorer\`: fit, score, ngưỡng, save/load), \`detection_metrics\` (AUC/pAUC giống baseline DCASE) |
| \`src/rsed/anomaly/evaluator.py\` | \`AnomalyEvaluator\`: vòng lặp cấu hình → loại máy → ID → bank → chấm điểm → tổng hợp; \`AnomalyConfig\`, registry \`FEATURES\` (hear/blocks/mel/clf1) và \`SCORERS\` ("knn"); \`AnomalyResults.write()\` ghi \`summary.json\`, \`per_id.csv\` |
| \`src/rsed/cli/dcase.py\` | Lệnh \`rsed dcase extract\` / \`rsed dcase eval\`: đọc tham số, gọi các lớp trên, in bảng, lưu \`normal_banks/\` |
| \`src/rsed/export/\` | Xuất PyTorch → TFLite int8 (cần môi trường TensorFlow riêng) |
| \`tests/test_anomaly_knn.py\`, \`tests/test_architecture.py\` | Test cho kNN, evaluator (so với vòng lặp viết tay), backend, registry, cây lệnh CLI |

Ngày 25/11/2026, \`cli.py\` (một file 548 dòng) đã được refactor thành các lớp ở trên và gói \`src/rsed/cli/\` (mỗi lệnh là một lớp \`Command\` đăng ký trong registry). Lệnh, tham số, giá trị mặc định và đường dẫn cache/kết quả giữ nguyên. Để kiểm tra, các lệnh tạo kết quả cửa sổ 2 s (fp32 và int8, k = 1/3/5/10, kèm normal bank) và lệnh trích embedding đã được chạy bằng cả code cũ lẫn code mới, rồi so sánh tự động từng file: kết quả giống hệt nhau.
`;export{e as t};