var e=`# SINS Node 1 · GMM với sự kiện FSD50K đã lọc

Phép thử đo recall tại các ngưỡng đã chọn bằng nền SINS, dùng GMM chỉ học nền và backbone EfficientAT đóng băng. Đây là bài kiểm tra sự kiện ghép vào bản ghi sinh hoạt của một căn nhà, dải tần gốc 8 kHz.

Phép thử tiếp theo dùng lại các cặp đã ghép để [so sánh cửa sổ 1–5 giây và quy tắc xác nhận N-shots](window_sweep.md).

## Dữ liệu và cách chấm

- Đọc \`results/hazards/events.csv\` và lấy riêng các dòng FSD50K \`test\`. Có 320 dòng, tương ứng 317 Freesound ID và 10 nhóm. Ba bản ghi cùng nhãn \`alarm\` và \`siren\` được chèn một lần mỗi mức SNR và được tính ở cả hai hàng khi báo theo nhóm.
- Chọn 317 file nền khác nhau từ các ngày SINS test 03–05/02, mỗi file lấy một đoạn 45 giây. Vị trí ghép cách hai đầu ít nhất 5 giây. Cùng sự kiện, nền và thời điểm ghép được dùng tại −6, 0 và +6 dB. Mỗi nền gốc còn là đối chứng cho cả ba lượt.
- Cắt theo \`start/end\` khi manifest đã có đoạn được người dùng nghe xác nhận. Đọc WAV thẳng từ ZIP, lọc foreground xuống 16 kHz, trừ DC của foreground và làm mượt 5 ms ở hai đầu. Giữ nguyên mẫu nền. Giới hạn gain của riêng foreground khi cần tránh vượt biên PCM. Manifest giữ cả SNR yêu cầu lẫn SNR đạt được.
- Tính SNR bằng tỷ số phương sai của foreground và nền trên khoảng chèn. Nền SINS có DC xấp xỉ 0,518 trên thang PCM chuẩn hóa. Trong một mẫu kiểm tra các khoảng chèn, RMS quanh giá trị trung bình khoảng 0,00255. Tính RMS mà gồm cả DC làm âm ghép bị khuếch đại quá mạnh. Chỉ sử dụng lượt chạy đã sửa cách tính SNR trong bảng kết quả.
- Khôi phục GMM từ cache embedding, cùng kho train, số thành phần và seed. Kiểm tra lại số đợt trên validation tại cả ba ngưỡng. Giữ ngưỡng 1, 3 và 12 báo/giờ của baseline SINS. Đo báo nhầm trên 57,08 giờ SINS test gốc.
- Dùng cửa sổ 1 giây, hop 0,5 giây. Chỉ tính phát hiện khi cửa sổ bắt đầu đợt báo giao với đoạn chèn. Recall có đối chứng giữ các phát hiện ở những cặp mà nền gốc không tự báo trong cùng vùng chấm. Mẫu số của cả hai recall là toàn bộ 317 sự kiện mỗi SNR.

Đa số mốc của FSD50K là mốc cả clip. Độ trễ tính từ đầu đoạn chèn đến khi cửa sổ phát hiện kết thúc. Mốc kích hoạt âm thực tế có thể nằm sau đầu đoạn chèn, nên độ trễ là xấp xỉ theo giao thức ghép. Ba SNR lặp cùng bộ sự kiện và nền, vì vậy các kết quả giữa SNR có tương quan.

## Kết quả

Mỗi ô recall dùng 317 sự kiện. Các cột SNR chỉ mức yêu cầu khi trộn. Ở mức −6, 0 và +6 dB, lần lượt có 4, 12 và 34 bản ghép phải hạ gain của foreground để giữ mẫu PCM trong biên.

| Backbone | Ngân sách validation | Báo nhầm trên SINS test | Recall −6 dB | Recall 0 dB | Recall +6 dB |
|---|---:|---:|---:|---:|---:|
| MN02 | 1/h | 1,70/h | 1,9% (6) | 5,0% (16) | 12,9% (41) |
| MN04 | 1/h | 0,98/h | 2,2% (7) | 6,6% (21) | 16,4% (52) |
| MN02 | 3/h | 4,96/h | 4,7% (15) | 11,7% (37) | 25,2% (80) |
| MN04 | 3/h | 4,19/h | 10,1% (32) | 21,5% (68) | 32,8% (104) |
| MN02 | 12/h | 20,53/h | 13,2% (42) | 26,8% (85) | 41,3% (131) |
| MN04 | 12/h | 18,97/h | 23,7% (75) | 40,4% (128) | 53,0% (168) |

Tại ngân sách 1/h và 3/h, cả hai backbone có 0 trường hợp nền đối chứng tự phát báo trong vùng chấm. Tại ngân sách 12/h, loại các phát hiện trùng vùng báo của nền đối chứng làm số lượt bắt MN02 còn **36, 80, 126** theo ba SNR. MN04 còn **66, 118, 158**. Trong riêng 283 bản ghép đạt đúng +6 dB, MN04 ở ngân sách 1/h bắt 46/283 (16,3%).

### Độ trễ trung vị theo mốc chèn

Tính trên các sự kiện đã phát hiện, theo giây. Tỷ lệ phát hiện trong giây đầu dùng toàn bộ 317 sự kiện làm mẫu số.

| Backbone | Ngân sách | −6 dB | 0 dB | +6 dB | Trong giây đầu ở 0 dB |
|---|---:|---:|---:|---:|---:|
| MN02 | 1/h | 3,71 | 1,80 | 1,61 | 0,6% |
| MN04 | 1/h | 2,05 | 1,75 | 1,83 | 0,6% |
| MN02 | 3/h | 1,64 | 1,72 | 1,39 | 1,6% |
| MN04 | 3/h | 2,32 | 1,70 | 1,45 | 2,8% |
| MN02 | 12/h | 2,17 | 1,39 | 1,14 | 7,6% |
| MN04 | 12/h | 1,75 | 1,40 | 1,23 | 10,7% |

### MN04 tại ngưỡng 1 báo/giờ trên validation

| Nhóm sự kiện | 0 dB | +6 dB |
|---|---:|---:|
| Alarm | 1/17 | 7/17 |
| Chó sủa | 0/24 | 0/24 |
| Vụ nổ | 0/6 | 0/6 |
| Lửa | 1/48 | 3/48 |
| Pháo hoa | 2/32 | 2/32 |
| Kính vỡ | 1/40 | 3/40 |
| Tiếng súng | 1/51 | 2/51 |
| Tiếng hét | 13/71 | 31/71 |
| Tiếng la/gọi lớn | 0/23 | 2/23 |
| Còi hú | 3/8 | 4/8 |

MN04 có recall cao hơn MN02 tại cả chín cặp ngân sách và SNR, với ít báo nhầm hơn tại từng mức validation. Tuy vậy, tại điểm 0,98 báo nhầm/giờ, recall ở 0 dB chỉ 6,6%. Tiếng hét chiếm 13 trong 21 lượt bắt. Ở ngân sách cao nhất, tăng recall lên 40,4% tại 0 dB đi kèm 18,97 báo nhầm/giờ. Đây là số liệu cho GMM trên một căn nhà với foreground ghép và 8 kHz gốc. Đầu linear và tổ hợp với nhánh tagging cần được đánh giá trên các lượt tương ứng.

## Tái lập và kiểm tra tài nguyên

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4

"$RSED_PROJECT/.venv/bin/python" scripts/anomaly_datasets/benchmark_sins_fsd50k.py \\
  --events "$RSED_PROJECT/results/hazards/events.csv" \\
  --baseline "$RSED_PROJECT/results/sins_node1_normal_baseline/summary.json" \\
  --sins-root "$RSED_PROJECT/data/sins/Node1" --fsd-root "$RSED_PROJECT/data/fsd50k" \\
  --cache-dir "$RSED_PROJECT/cache/sins_node1" --checkpoint-dir "$RSED_PROJECT/checkpoints" \\
  --out-dir "$RSED_PROJECT/results/sins_fsd50k_gmm_ac" --device cuda
\`\`\`

\`--limit-events 12\` dùng cho lượt thử với thư mục đầu ra riêng. Lượt thử dùng 1,41 GiB RAM đỉnh. Trước lượt chạy đủ, WSL có 9.915 MiB RAM khả dụng và CPU/GPU đang rảnh. Lượt đủ chạy trong 86,48 giây, dùng 1,42 GiB RAM đỉnh. Đọc theo từng cặp, chạy một tiến trình với batch 64, hai thread Torch, tối đa bốn thread BLAS và \`memguard\` 2.000 MiB.

Thư mục \`results/sins_fsd50k_gmm_ac/\` chứa \`mixtures.csv\`, \`summary.json\` và hai CSV điểm \`(clip, start_s, score)\`. Mỗi CSV điểm có 112.852 dòng, gồm 951 bản ghép và 317 bản nền đối chứng. Đã tính lại độc lập số phát hiện, số đối chứng và độ trễ trung vị từ CSV. SHA-256 của manifest sự kiện là \`b0f697a9c3b270adf570f8e756312edee2a78766fffe35a80ac54544d51cabc5\`.
`,t=`# SINS Node 1 · GMM chỉ học nền

Phép thử đo cảnh báo trên nền sinh hoạt thật của một căn nhà qua kênh đầu tiên của Node 1. SINS chú thích hoạt động và vị trí người tham gia. Các kết quả dưới đây xem phần ghi âm hợp lệ là nền âm tính. [Bộ dữ liệu SINS Node 1](https://zenodo.org/records/2546677)

## Dữ liệu và giao thức

SINS Node 1 có 8.936 FLAC mono, tương đương 148,73 giờ theo số mẫu. Phép đo phủ 146,61 giờ sau khi loại đoạn \`dont use\`, cửa sổ thiếu mẫu, phần trùng timestamp và cửa sổ qua nửa đêm. Dùng cửa sổ 1 giây, hop 0,5 giây. Audio 16 kHz được resample lên 32 kHz cho EfficientAT. Dải tần gốc của phép đo là 8 kHz.

| Split | Ngày năm 2017 | Giờ có cửa sổ hợp lệ | Cửa sổ |
|---|---|---:|---:|
| Train | 30–31/01 và 01/02 | 65,73 | 469.265 |
| Validation | 02/02 | 23,80 | 169.910 |
| Test | 03–05/02 | 57,08 | 407.544 |

- Giữ backbone MN02/MN04 đóng băng và trích phần \`blocks\` FP32, lần lượt 96 và 192 chiều. Fit \`zscore\` và GMM 12 thành phần với covariance đường chéo trên 24.000 cửa sổ train không chồng lấp, seed 42, \`reg_covar=1e-5\` và hai lần khởi tạo.
- Điểm cao tương ứng với negative log-likelihood lớn. Một chuỗi cửa sổ vượt ngưỡng liên tiếp tính một cảnh báo. Qua ranh giới file, giữ cùng đợt nếu khoảng cách giữa các cửa sổ được phủ không quá 0,75 giây. Mẫu số thời lượng chỉ gồm hợp các khoảng có cửa sổ hợp lệ.
- Chọn ngưỡng trên ngày validation riêng bằng cách đi từ điểm cao xuống đến trước lần đầu vượt ngân sách báo mỗi giờ hoặc khi số cửa sổ vượt ngưỡng hơn 1%. Quy tắc này tránh chọn ngưỡng quá thấp, khi nhiều chuỗi kích hoạt nối lại thành ít đợt kéo dài.
- Nhãn hoạt động tính ở thời điểm model có đủ cửa sổ để phát báo. Một đợt có thể nằm trong nhiều nhãn chồng nhau, ví dụ \`living\` và \`watching tv\`.

Ngày 02/02 là validation của phép thử này. Nếu dùng chung ngưỡng với nhánh tagging, tập đối chiếu độc lập của B là ba ngày 03–05/02.

## Kết quả

Mỗi ô là số đợt báo mỗi giờ, kèm số đợt trong ngoặc. Cả hai model cùng có ngày test tệ nhất là 04/02 với 23,80 giờ hợp lệ.

| Backbone | Ngân sách validation | Validation | Test | Ngày test tệ nhất |
|---|---:|---:|---:|---:|
| MN02 | 1/h | 0,97 (23) | 1,70 (97) | 2,06 (49) |
| MN04 | 1/h | 0,97 (23) | 0,98 (56) | 1,43 (34) |
| MN02 | 3/h | 2,98 (71) | 4,96 (283) | 5,92 (141) |
| MN04 | 3/h | 2,98 (71) | 4,19 (239) | 5,21 (124) |
| MN02 | 12/h | 11,98 (285) | 20,53 (1.172) | 25,30 (602) |
| MN04 | 12/h | 11,98 (285) | 18,97 (1.083) | 21,09 (502) |

Ở ngân sách 1/h, ngày 05/02 có ít báo nhất với 9,49 giờ test. MN04 phát 3 đợt (0,32/h), MN02 phát 10 đợt (1,05/h). Ở ngân sách 3/h, chênh lệch giữa validation và test xuất hiện ngay trong cùng căn nhà.

### Hoạt động tại ngân sách validation 3/h

| Hoạt động | Giờ test | MN02 | MN04 |
|---|---:|---:|---:|
| Ăn uống | 0,85 | 89,40 (76) | 82,34 (70) |
| Rửa bát | 0,61 | 75,57 (46) | 68,99 (42) |
| Hút bụi | 0,52 | 80,65 (42) | 46,09 (24) |
| Gọi điện | 0,43 | 30,06 (13) | 18,50 (8) |
| Nấu ăn | 2,02 | 11,90 (24) | 13,88 (28) |
| Xem TV | 17,17 | 2,91 (50) | 2,33 (40) |
| Làm việc | 11,33 | 1,50 (17) | 1,59 (18) |
| Vắng người | 4,42 | 0,23 (1) | 0,23 (1) |
| Ngủ | 16,69 | 0,06 (1) | 0,00 (0) |

Ăn uống, rửa bát và hút bụi chiếm khoảng 2 giờ chú thích nhưng có 136/239 đợt của MN04 và 164/283 đợt của MN02. Riêng 15:00–16:00 ngày 04/02, MN04 phát 29 đợt, gồm 22 trong đoạn ăn uống và 7 trong đoạn rửa bát. Mức báo trung bình ngày che đi những cụm báo kiểu này.

## Tái lập

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_data \\
  --root "$RSED_PROJECT/data/sins/Node1" --cache-dir "$RSED_PROJECT/cache/sins_node1" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_normal \\
  --root "$RSED_PROJECT/data/sins/Node1" --cache-dir "$RSED_PROJECT/cache/sins_node1" \\
  --out-dir "$RSED_PROJECT/results/sins_node1_normal_baseline"
\`\`\`

Cache hiện có 14 file theo ngày và backbone, khoảng 1,2 GiB. \`summary.json\` giữ ngưỡng và số liệu. Hai CSV chứa thời điểm và hoạt động của từng cảnh báo.
`,n=`# SINS Node 1 · Cửa sổ 1–5 giây và xác nhận N-shots

Ở 0 dB và mục tiêu 1 báo nhầm/giờ, **MN04 1 giây one-shot** bắt 21/317 sự kiện (6,6%), đo được 0,98 báo nhầm/giờ và trễ trung vị 1,75 giây. Với MN04 1 giây 2-of-2, recall tăng lên 36/317 (11,4%) và báo nhầm tăng lên 1,38/giờ. Cửa sổ 5 giây đạt recall 5,7% với one-shot và 6,3% với 2-of-2 tại ngân sách validation này.

## Giao thức

- Dùng hai backbone EfficientAT MN02 và MN04 đóng băng cùng GMM đường chéo 12 thành phần trên embedding đã chuẩn hóa z-score. Mỗi cặp backbone và độ dài cửa sổ có bộ chuẩn hóa và GMM riêng, fit trên 24.000 cửa sổ SINS không chồng lấn từ ngày 30/01 đến 01/02, seed 42. Phép thử giữ nguyên detector chỉ học nền của [baseline](fsd50k_test.md).
- Dùng cửa sổ 1, 2, 3, 4 và 5 giây với hop bằng nửa cửa sổ. Chỉ lấy các cửa sổ đủ mẫu. Cửa sổ dài hơn bỏ qua nhiều đoạn ngắn ở biên file, biên ngày hoặc khoảng \`dont use\`, nên thời lượng được chấm giảm dù các ngày dữ liệu giữ nguyên. Phép thử thay đổi đồng thời độ dài cửa sổ và hop.
- Hiệu chỉnh ngưỡng riêng cho từng detector và quy tắc tại ngân sách 1, 3 và 12 đợt báo/giờ trên SINS ngày 02/02. Hạ ngưỡng từ trạng thái im lặng đến trước khi vi phạm ngân sách hoặc tỷ lệ cửa sổ đang báo vượt 1%. Một chuỗi cửa sổ báo liền nhau được tính là một đợt. Đo báo nhầm thực tế trên nền SINS ngày 03–05/02 và giữ số liệu theo ngày trong JSON.
- Giữ nguyên 317 Freesound ID đã lọc từ FSD50K eval và 317 nền SINS test tương ứng của benchmark trước. Mỗi ID có một nền đối chứng và ba bản ghép tại SNR yêu cầu −6, 0 và +6 dB. Dải tần đánh giá là 8 kHz từ âm thanh lấy mẫu ở 16 kHz. Cùng cặp, thời điểm chèn và gain được dùng cho cả năm độ dài cửa sổ. Không dùng các lớp hoặc các bản ghép FSD50K để fit hay chọn ngưỡng.
- One-shot (1-of-1) báo ngay khi điểm GMM của một cửa sổ vượt ngưỡng. N-shots xác nhận khi ít nhất \`k\` trong \`n\` cửa sổ gần nhất vượt ngưỡng, với lịch sử đặt lại ở khoảng gián đoạn. Quy tắc **2-of-2** được đặt trước làm phép so sánh chính trên mọi cửa sổ. Phép đo bổ sung dùng các ứng viên từ \`rsed.hazard_eval.rules("continuous", hop)\`, với khoảng cách từ cửa sổ đầu đến cửa sổ xác nhận tối đa 4,5 giây. Mỗi detector phát một điểm chung cho mọi âm thanh đầu vào, nên mỗi quy tắc được áp dụng chung cho mọi nhóm sự kiện.
- Đợt báo được tính là bắt sự kiện khi cửa sổ bắt đầu đợt báo giao phần âm thanh được chèn. Với N-shots, vùng chấm kéo dài thêm \`(n−1) × hop\` sau đoạn chèn để chờ xác nhận. JSON cũng ghi số phát hiện khi giữ nguyên vùng chấm và số phát hiện sau khi loại các bản ghép có nền đối chứng tự báo trong vùng chấm. Độ trễ là thời gian từ lúc bắt đầu chèn đến khi cửa sổ phát báo kết thúc, tính trung vị trên các sự kiện đã bắt. Mốc chèn của phần lớn FSD50K là đầu clip, nên đây là xấp xỉ cho độ trễ từ lúc sự kiện thực sự phát ra.

Tất cả 317 ID được tính đúng một lần cho recall tổng ở mỗi SNR. Ba ID mang cả nhãn \`alarm\` và \`siren\` được tính ở cả hai nhóm khi báo theo lớp. Các mốc SNR là mức yêu cầu khi ghép. Có 4, 12 và 34 bản phải giảm gain của foreground để giữ PCM trong biên, lần lượt ở −6, 0 và +6 dB.

## Kết quả

Ngân sách dùng trên validation. Cột báo nhầm ghi số đo thực tế trên các ngày test riêng. Mỗi ô recall có mẫu số 317 và kèm số sự kiện bắt được. Ở 0 dB, cột có đối chứng đếm số sự kiện bắt được mà nền gốc không phát báo trong vùng chấm. Độ trễ tính trung vị trên các sự kiện bắt được ở 0 dB.

| Cửa sổ (s) | Hop (s) | Giờ train đủ cửa sổ | Giờ validation | Giờ test |
|---:|---:|---:|---:|---:|
| 1 | 0,5 | 65,73 | 23,80 | 57,08 |
| 2 | 1,0 | 65,18 | 23,60 | 56,60 |
| 3 | 1,5 | 64,62 | 23,40 | 56,12 |
| 4 | 2,0 | 64,06 | 23,20 | 55,64 |
| 5 | 2,5 | 63,50 | 22,99 | 55,15 |

### Ngân sách 1 báo/giờ

| Backbone | Cửa sổ (s) | Quy tắc | Báo nhầm test (/h) | Recall −6 dB | Recall 0 dB | Recall +6 dB | Có đối chứng 0 dB | Trễ 0 dB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MN02 | 1 | 1-of-1 | 1,70 | 1,9% (6) | 5,0% (16) | 12,9% (41) | 16/317 | 1,80 |
| MN02 | 1 | 2-of-2 | 1,84 | 2,2% (7) | 5,7% (18) | 14,2% (45) | 17/317 | 2,21 |
| MN02 | 2 | 1-of-1 | 1,40 | 0,9% (3) | 4,1% (13) | 7,6% (24) | 13/317 | 3,22 |
| MN02 | 2 | 2-of-2 | 1,27 | 0,6% (2) | 4,1% (13) | 8,2% (26) | 13/317 | 4,22 |
| MN02 | 3 | 1-of-1 | 1,41 | 1,3% (4) | 2,5% (8) | 6,3% (20) | 8/317 | 4,42 |
| MN02 | 3 | 2-of-2 | 1,30 | 1,6% (5) | 4,4% (14) | 7,3% (23) | 14/317 | 5,16 |
| MN02 | 4 | 1-of-1 | 1,73 | 3,5% (11) | 6,6% (21) | 10,1% (32) | 21/317 | 4,61 |
| MN02 | 4 | 2-of-2 | 1,83 | 3,5% (11) | 6,9% (22) | 9,1% (29) | 22/317 | 6,10 |
| MN02 | 5 | 1-of-1 | 1,36 | 1,6% (5) | 4,1% (13) | 7,3% (23) | 13/317 | 5,70 |
| MN02 | 5 | 2-of-2 | 1,56 | 1,9% (6) | 5,0% (16) | 8,2% (26) | 15/317 | 7,88 |
| MN04 | 1 | 1-of-1 | 0,98 | 2,2% (7) | 6,6% (21) | 16,4% (52) | 21/317 | 1,75 |
| MN04 | 1 | 2-of-2 | 1,38 | 4,1% (13) | 11,4% (36) | 21,5% (68) | 36/317 | 2,33 |
| MN04 | 2 | 1-of-1 | 1,64 | 2,2% (7) | 6,3% (20) | 13,2% (42) | 20/317 | 3,49 |
| MN04 | 2 | 2-of-2 | 1,18 | 2,8% (9) | 7,3% (23) | 11,7% (37) | 23/317 | 3,88 |
| MN04 | 3 | 1-of-1 | 0,96 | 1,6% (5) | 3,5% (11) | 8,2% (26) | 11/317 | 3,55 |
| MN04 | 3 | 2-of-2 | 1,30 | 4,4% (14) | 7,3% (23) | 12,0% (38) | 23/317 | 5,03 |
| MN04 | 4 | 1-of-1 | 1,65 | 3,8% (12) | 6,6% (21) | 10,4% (33) | 21/317 | 5,03 |
| MN04 | 4 | 2-of-2 | 1,78 | 3,8% (12) | 7,3% (23) | 10,7% (34) | 23/317 | 5,70 |
| MN04 | 5 | 1-of-1 | 1,14 | 2,8% (9) | 5,7% (18) | 10,4% (33) | 17/317 | 5,40 |
| MN04 | 5 | 2-of-2 | 1,49 | 2,5% (8) | 6,3% (20) | 8,8% (28) | 19/317 | 7,66 |

### Ngân sách 3 báo/giờ

| Backbone | Cửa sổ (s) | Quy tắc | Báo nhầm test (/h) | Recall −6 dB | Recall 0 dB | Recall +6 dB | Có đối chứng 0 dB | Trễ 0 dB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MN02 | 1 | 1-of-1 | 4,96 | 4,7% (15) | 11,7% (37) | 25,2% (80) | 37/317 | 1,72 |
| MN02 | 1 | 2-of-2 | 4,78 | 4,4% (14) | 12,6% (40) | 22,1% (70) | 38/317 | 1,78 |
| MN02 | 2 | 1-of-1 | 3,39 | 2,2% (7) | 7,6% (24) | 17,4% (55) | 24/317 | 2,82 |
| MN02 | 2 | 2-of-2 | 5,02 | 4,4% (14) | 8,8% (28) | 18,0% (57) | 27/317 | 2,97 |
| MN02 | 3 | 1-of-1 | 4,70 | 4,1% (13) | 8,2% (26) | 16,1% (51) | 26/317 | 3,54 |
| MN02 | 3 | 2-of-2 | 4,33 | 4,1% (13) | 8,5% (27) | 14,2% (45) | 25/317 | 4,96 |
| MN02 | 4 | 1-of-1 | 4,30 | 6,0% (19) | 8,8% (28) | 16,4% (52) | 28/317 | 3,85 |
| MN02 | 4 | 2-of-2 | 4,76 | 6,9% (22) | 10,7% (34) | 17,4% (55) | 32/317 | 4,97 |
| MN02 | 5 | 1-of-1 | 4,08 | 4,7% (15) | 7,6% (24) | 12,9% (41) | 24/317 | 5,62 |
| MN02 | 5 | 2-of-2 | 4,21 | 7,9% (25) | 10,7% (34) | 17,4% (55) | 29/317 | 7,08 |
| MN04 | 1 | 1-of-1 | 4,19 | 10,1% (32) | 21,5% (68) | 32,8% (104) | 68/317 | 1,70 |
| MN04 | 1 | 2-of-2 | 3,96 | 11,7% (37) | 22,4% (71) | 33,1% (105) | 71/317 | 2,14 |
| MN04 | 2 | 1-of-1 | 4,35 | 8,5% (27) | 18,9% (60) | 27,8% (88) | 58/317 | 2,44 |
| MN04 | 2 | 2-of-2 | 4,38 | 9,5% (30) | 18,0% (57) | 25,2% (80) | 57/317 | 3,35 |
| MN04 | 3 | 1-of-1 | 3,80 | 10,1% (32) | 17,0% (54) | 23,3% (74) | 53/317 | 3,36 |
| MN04 | 3 | 2-of-2 | 3,74 | 8,8% (28) | 16,1% (51) | 21,8% (69) | 50/317 | 4,59 |
| MN04 | 4 | 1-of-1 | 3,88 | 8,2% (26) | 13,2% (42) | 17,7% (56) | 40/317 | 4,09 |
| MN04 | 4 | 2-of-2 | 3,65 | 8,8% (28) | 12,9% (41) | 17,4% (55) | 37/317 | 5,70 |
| MN04 | 5 | 1-of-1 | 3,74 | 7,3% (23) | 11,7% (37) | 16,1% (51) | 34/317 | 5,24 |
| MN04 | 5 | 2-of-2 | 2,79 | 7,9% (25) | 12,0% (38) | 18,9% (60) | 33/317 | 6,95 |

### Ngân sách 12 báo/giờ

| Backbone | Cửa sổ (s) | Quy tắc | Báo nhầm test (/h) | Recall −6 dB | Recall 0 dB | Recall +6 dB | Có đối chứng 0 dB | Trễ 0 dB (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MN02 | 1 | 1-of-1 | 20,53 | 13,2% (42) | 26,8% (85) | 41,3% (131) | 80/317 | 1,39 |
| MN02 | 1 | 2-of-2 | 16,71 | 13,6% (43) | 24,3% (77) | 39,1% (124) | 74/317 | 1,61 |
| MN02 | 2 | 1-of-1 | 18,00 | 16,1% (51) | 29,7% (94) | 47,9% (152) | 87/317 | 1,89 |
| MN02 | 2 | 2-of-2 | 9,81 | 11,4% (36) | 23,7% (75) | 40,1% (127) | 74/317 | 2,63 |
| MN02 | 3 | 1-of-1 | 12,35 | 10,4% (33) | 21,5% (68) | 33,4% (106) | 64/317 | 3,11 |
| MN02 | 3 | 2-of-2 | 7,41 | 8,8% (28) | 13,9% (44) | 25,6% (81) | 42/317 | 4,39 |
| MN02 | 4 | 1-of-1 | 10,68 | 10,4% (33) | 19,2% (61) | 31,5% (100) | 56/317 | 3,47 |
| MN02 | 4 | 2-of-2 | 6,18 | 8,2% (26) | 15,1% (48) | 24,0% (76) | 44/317 | 5,00 |
| MN02 | 5 | 1-of-1 | 6,93 | 7,9% (25) | 11,4% (36) | 19,9% (63) | 34/317 | 5,10 |
| MN02 | 5 | 2-of-2 | 4,21 | 7,9% (25) | 10,7% (34) | 17,4% (55) | 29/317 | 7,08 |
| MN04 | 1 | 1-of-1 | 18,97 | 23,7% (75) | 40,4% (128) | 53,0% (168) | 118/317 | 1,40 |
| MN04 | 1 | 2-of-2 | 17,31 | 24,6% (78) | 38,8% (123) | 51,1% (162) | 118/317 | 1,57 |
| MN04 | 2 | 1-of-1 | 17,31 | 26,5% (84) | 36,9% (117) | 48,6% (154) | 110/317 | 2,11 |
| MN04 | 2 | 2-of-2 | 14,24 | 24,3% (77) | 35,3% (112) | 46,7% (148) | 107/317 | 2,77 |
| MN04 | 3 | 1-of-1 | 14,68 | 24,3% (77) | 34,4% (109) | 42,6% (135) | 99/317 | 3,11 |
| MN04 | 3 | 2-of-2 | 8,96 | 18,9% (60) | 25,2% (80) | 36,3% (115) | 75/317 | 4,10 |
| MN04 | 4 | 1-of-1 | 7,21 | 12,6% (40) | 20,2% (64) | 30,3% (96) | 59/317 | 4,07 |
| MN04 | 4 | 2-of-2 | 4,55 | 11,0% (35) | 17,0% (54) | 24,0% (76) | 50/317 | 5,54 |
| MN04 | 5 | 1-of-1 | 4,71 | 10,1% (32) | 15,1% (48) | 23,3% (74) | 44/317 | 5,23 |
| MN04 | 5 | 2-of-2 | 2,79 | 7,9% (25) | 12,0% (38) | 18,9% (60) | 33/317 | 6,95 |

### Recall từng nhóm của MN04 ở 0 dB, ngân sách 1 báo/giờ

Bảng đối chiếu hai đầu của sweep. Các độ dài 2–4 giây có bảng theo nhóm trong JSON.

| Nhóm | 1 s one-shot | 1 s 2-of-2 | 5 s one-shot | 5 s 2-of-2 |
| --- | ---: | ---: | ---: | ---: |
| \`alarm\` | 1/17 | 7/17 | 6/17 | 7/17 |
| \`dog_bark\` | 0/24 | 1/24 | 0/24 | 1/24 |
| \`explosion\` | 0/6 | 0/6 | 0/6 | 0/6 |
| \`fire\` | 1/48 | 3/48 | 3/48 | 7/48 |
| \`fireworks\` | 2/32 | 2/32 | 2/32 | 1/32 |
| \`glass_break\` | 1/40 | 0/40 | 0/40 | 0/40 |
| \`gunshot\` | 1/51 | 0/51 | 0/51 | 0/51 |
| \`scream\` | 13/71 | 20/71 | 5/71 | 2/71 |
| \`shout_yell\` | 0/23 | 1/23 | 0/23 | 0/23 |
| \`siren\` | 3/8 | 4/8 | 2/8 | 2/8 |

### Các cấu hình thực đo không quá 1 báo nhầm/giờ

Đây là các điểm có số đo trên ba ngày test đạt mục tiêu, sau khi ngưỡng đã được chọn bằng validation. Mỗi hàng ghi recall ở 0 dB.

| Backbone | Cửa sổ (s) | Quy tắc | Ngân sách validation | Báo nhầm test (/h) | Ngày tệ nhất (/h) | Recall 0 dB | Trễ trung vị (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MN04 | 1 | 1-of-1 | 1 | 0,98 | 1,43 | 6,6% (21) | 1,75 |
| MN04 | 1 | 8-of-10 | 1 | 0,93 | 1,27 | 6,9% (22) | 4,72 |
| MN04 | 3 | 1-of-1 | 1 | 0,96 | 1,54 | 3,5% (11) | 3,55 |

### Diễn giải

- Trong ba cấu hình có trung bình test không quá 1 báo nhầm/giờ, 8-of-10 ở 1 giây chỉ bắt thêm một sự kiện 0 dB so với one-shot và tăng trễ trung vị từ 1,75 lên 4,72 giây. Cả ba cấu hình vượt 1 báo nhầm/giờ ở ngày test tệ nhất.
- Ở ngân sách validation 3/h, MN04 1 giây 2-of-2 đạt 22,4% recall ở 0 dB với 3,96 báo nhầm/giờ. MN04 5 giây 2-of-2 đạt 12,0% với 2,79 báo nhầm/giờ. Trung vị độ trễ lần lượt là 2,14 và 6,95 giây. Khi loại bản ghép có nền đối chứng tự báo, số phát hiện lần lượt là 71/317 và 33/317.
- Tại ngân sách 1/h và 0 dB, chuyển MN04 one-shot từ 1 sang 5 giây tăng số lần bắt \`alarm\` từ 1 lên 6, còn \`scream\` giảm từ 13 xuống 5. Đoạn FSD50K được chèn dài trung vị 3,64 giây và 185/317 đoạn ngắn hơn 5 giây. Một cửa sổ dài có thể chứa nhiều nền hơn cho các sự kiện ngắn, và hop 2,5 giây làm bước xác nhận thưa hơn. Phép thử thay đổi cả hai biến nên chưa định lượng được ảnh hưởng riêng của mỗi biến.
- Đây là kết quả của điểm mật độ GMM học nền trong một căn nhà, trên các sự kiện ghép và một dải tần. Nhánh tagging có điểm riêng theo nhãn sự kiện. Lợi ích của cửa sổ dài bên tagging cần được đo riêng khi dùng điểm novelty hoặc khi kết hợp hai nhánh.

### Tài nguyên

Lượt chạy tiếp hoàn thành cả chín bước trong 39,7 phút. RAM khả dụng của WSL thấp nhất là 4,51 GiB và RSS đỉnh của một tiến trình benchmark là 1,58 GiB.
Bộ giám sát kiểm tra RAM khả dụng mỗi giây với mốc dừng 1,5 GiB và giới hạn RSS 2.000 MiB. Lượt chạy không chạm mốc dừng.

## Tái lập

Lệnh trích embedding dùng một tiến trình, ba luồng đọc audio, hai luồng Torch và batch 64. Cache 1 giây và kết quả 1 giây của benchmark trước được dùng lại. Chạy từ worktree của nhánh benchmark.

\`\`\`bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_data \\
  --root "$RSED_PROJECT/data/sins/Node1" \\
  --cache-dir "$RSED_PROJECT/cache/sins_window_sweep" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \\
  --windows 2 3 4 5 --batch-size 64 --readers 3 --max-rss-mb 2000

"$RSED_PROJECT/.venv/bin/python" scripts/anomaly_datasets/benchmark_sins_window_sweep.py \\
  --events "$RSED_PROJECT/results/hazards/events.csv" \\
  --paired "$RSED_PROJECT/results/sins_fsd50k_gmm_ac" \\
  --sins-root "$RSED_PROJECT/data/sins/Node1" --fsd-root "$RSED_PROJECT/data/fsd50k" \\
  --base-cache "$RSED_PROJECT/cache/sins_node1" \\
  --cache-dir "$RSED_PROJECT/cache/sins_window_sweep" \\
  --checkpoint-dir "$RSED_PROJECT/checkpoints" \\
  --out-dir "$RSED_PROJECT/results/sins_window_sweep" \\
  --device cuda --batch-size 64 --max-rss-mb 2000
\`\`\`

Mỗi \`wN.json\` chứa số liệu của một độ dài cửa sổ. Các mục \`models → backbone → quy tắc → ngân sách → by_snr\` có recall, độ trễ, số báo trên nền đối chứng và bảng \`by_hazard\` cho 10 nhóm. \`test_by_day\` giữ số đợt báo và số giờ phủ của từng ngày SINS test. SHA-256 của hai manifest đầu vào ghép theo thứ tự \`events.csv\`, \`mixtures.csv\` là \`07c3fd03eefb3bce231b2ec0b67fa5ac041c8670cd138bb38cee24e22d809973\`.
`;export{t as n,e as r,n as t};