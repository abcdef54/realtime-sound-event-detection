# SINS Node 1 · Cửa sổ 1–5 giây và xác nhận N-shots

Ở 0 dB và mục tiêu 1 báo nhầm/giờ, **MN04 1 giây one-shot** bắt 21/317 sự kiện (6,6%), đo được 0,98 báo nhầm/giờ và trễ trung vị 1,75 giây. Với MN04 1 giây 2-of-2, recall tăng lên 36/317 (11,4%) và báo nhầm tăng lên 1,38/giờ. Cửa sổ 5 giây đạt recall 5,7% với one-shot và 6,3% với 2-of-2 tại ngân sách validation này.

## Giao thức

- Dùng hai backbone EfficientAT MN02 và MN04 đóng băng cùng GMM đường chéo 12 thành phần trên embedding đã chuẩn hóa z-score. Mỗi cặp backbone và độ dài cửa sổ có bộ chuẩn hóa và GMM riêng, fit trên 24.000 cửa sổ SINS không chồng lấn từ ngày 30/01 đến 01/02, seed 42. Phép thử giữ nguyên detector chỉ học nền của [baseline](fsd50k_test.md).
- Dùng cửa sổ 1, 2, 3, 4 và 5 giây với hop bằng nửa cửa sổ. Chỉ lấy các cửa sổ đủ mẫu. Cửa sổ dài hơn bỏ qua nhiều đoạn ngắn ở biên file, biên ngày hoặc khoảng `dont use`, nên thời lượng được chấm giảm dù các ngày dữ liệu giữ nguyên. Phép thử thay đổi đồng thời độ dài cửa sổ và hop.
- Hiệu chỉnh ngưỡng riêng cho từng detector và quy tắc tại ngân sách 1, 3 và 12 đợt báo/giờ trên SINS ngày 02/02. Hạ ngưỡng từ trạng thái im lặng đến trước khi vi phạm ngân sách hoặc tỷ lệ cửa sổ đang báo vượt 1%. Một chuỗi cửa sổ báo liền nhau được tính là một đợt. Đo báo nhầm thực tế trên nền SINS ngày 03–05/02 và giữ số liệu theo ngày trong JSON.
- Giữ nguyên 317 Freesound ID đã lọc từ FSD50K eval và 317 nền SINS test tương ứng của benchmark trước. Mỗi ID có một nền đối chứng và ba bản ghép tại SNR yêu cầu −6, 0 và +6 dB. Dải tần đánh giá là 8 kHz từ âm thanh lấy mẫu ở 16 kHz. Cùng cặp, thời điểm chèn và gain được dùng cho cả năm độ dài cửa sổ. Không dùng các lớp hoặc các bản ghép FSD50K để fit hay chọn ngưỡng.
- One-shot (1-of-1) báo ngay khi điểm GMM của một cửa sổ vượt ngưỡng. N-shots xác nhận khi ít nhất `k` trong `n` cửa sổ gần nhất vượt ngưỡng, với lịch sử đặt lại ở khoảng gián đoạn. Quy tắc **2-of-2** được đặt trước làm phép so sánh chính trên mọi cửa sổ. Phép đo bổ sung dùng các ứng viên từ `rsed.hazard_eval.rules("continuous", hop)`, với khoảng cách từ cửa sổ đầu đến cửa sổ xác nhận tối đa 4,5 giây. Mỗi detector phát một điểm chung cho mọi âm thanh đầu vào, nên mỗi quy tắc được áp dụng chung cho mọi nhóm sự kiện.
- Đợt báo được tính là bắt sự kiện khi cửa sổ bắt đầu đợt báo giao phần âm thanh được chèn. Với N-shots, vùng chấm kéo dài thêm `(n−1) × hop` sau đoạn chèn để chờ xác nhận. JSON cũng ghi số phát hiện khi giữ nguyên vùng chấm và số phát hiện sau khi loại các bản ghép có nền đối chứng tự báo trong vùng chấm. Độ trễ là thời gian từ lúc bắt đầu chèn đến khi cửa sổ phát báo kết thúc, tính trung vị trên các sự kiện đã bắt. Mốc chèn của phần lớn FSD50K là đầu clip, nên đây là xấp xỉ cho độ trễ từ lúc sự kiện thực sự phát ra.

Tất cả 317 ID được tính đúng một lần cho recall tổng ở mỗi SNR. Ba ID mang cả nhãn `alarm` và `siren` được tính ở cả hai nhóm khi báo theo lớp. Các mốc SNR là mức yêu cầu khi ghép. Có 4, 12 và 34 bản phải giảm gain của foreground để giữ PCM trong biên, lần lượt ở −6, 0 và +6 dB.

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
| `alarm` | 1/17 | 7/17 | 6/17 | 7/17 |
| `dog_bark` | 0/24 | 1/24 | 0/24 | 1/24 |
| `explosion` | 0/6 | 0/6 | 0/6 | 0/6 |
| `fire` | 1/48 | 3/48 | 3/48 | 7/48 |
| `fireworks` | 2/32 | 2/32 | 2/32 | 1/32 |
| `glass_break` | 1/40 | 0/40 | 0/40 | 0/40 |
| `gunshot` | 1/51 | 0/51 | 0/51 | 0/51 |
| `scream` | 13/71 | 20/71 | 5/71 | 2/71 |
| `shout_yell` | 0/23 | 1/23 | 0/23 | 0/23 |
| `siren` | 3/8 | 4/8 | 2/8 | 2/8 |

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
- Tại ngân sách 1/h và 0 dB, chuyển MN04 one-shot từ 1 sang 5 giây tăng số lần bắt `alarm` từ 1 lên 6, còn `scream` giảm từ 13 xuống 5. Đoạn FSD50K được chèn dài trung vị 3,64 giây và 185/317 đoạn ngắn hơn 5 giây. Một cửa sổ dài có thể chứa nhiều nền hơn cho các sự kiện ngắn, và hop 2,5 giây làm bước xác nhận thưa hơn. Phép thử thay đổi cả hai biến nên chưa định lượng được ảnh hưởng riêng của mỗi biến.
- Đây là kết quả của điểm mật độ GMM học nền trong một căn nhà, trên các sự kiện ghép và một dải tần. Nhánh tagging có điểm riêng theo nhãn sự kiện. Lợi ích của cửa sổ dài bên tagging cần được đo riêng khi dùng điểm novelty hoặc khi kết hợp hai nhánh.

### Tài nguyên

Lượt chạy tiếp hoàn thành cả chín bước trong 39,7 phút. RAM khả dụng của WSL thấp nhất là 4,51 GiB và RSS đỉnh của một tiến trình benchmark là 1,58 GiB.
Bộ giám sát kiểm tra RAM khả dụng mỗi giây với mốc dừng 1,5 GiB và giới hạn RSS 2.000 MiB. Lượt chạy không chạm mốc dừng.

## Tái lập

Lệnh trích embedding dùng một tiến trình, ba luồng đọc audio, hai luồng Torch và batch 64. Cache 1 giây và kết quả 1 giây của benchmark trước được dùng lại. Chạy từ worktree của nhánh benchmark.

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_data \
  --root "$RSED_PROJECT/data/sins/Node1" \
  --cache-dir "$RSED_PROJECT/cache/sins_window_sweep" \
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \
  --windows 2 3 4 5 --batch-size 64 --readers 3 --max-rss-mb 2000

"$RSED_PROJECT/.venv/bin/python" scripts/anomaly_datasets/benchmark_sins_window_sweep.py \
  --events "$RSED_PROJECT/results/hazards/events.csv" \
  --paired "$RSED_PROJECT/results/sins_fsd50k_gmm_ac" \
  --sins-root "$RSED_PROJECT/data/sins/Node1" --fsd-root "$RSED_PROJECT/data/fsd50k" \
  --base-cache "$RSED_PROJECT/cache/sins_node1" \
  --cache-dir "$RSED_PROJECT/cache/sins_window_sweep" \
  --checkpoint-dir "$RSED_PROJECT/checkpoints" \
  --out-dir "$RSED_PROJECT/results/sins_window_sweep" \
  --device cuda --batch-size 64 --max-rss-mb 2000
```

Mỗi `wN.json` chứa số liệu của một độ dài cửa sổ. Các mục `models → backbone → quy tắc → ngân sách → by_snr` có recall, độ trễ, số báo trên nền đối chứng và bảng `by_hazard` cho 10 nhóm. `test_by_day` giữ số đợt báo và số giờ phủ của từng ngày SINS test. SHA-256 của hai manifest đầu vào ghép theo thứ tự `events.csv`, `mixtures.csv` là `07c3fd03eefb3bce231b2ec0b67fa5ac041c8670cd138bb38cee24e22d809973`.
