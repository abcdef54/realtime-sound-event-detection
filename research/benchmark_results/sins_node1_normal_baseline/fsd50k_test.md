# SINS Node 1 · GMM với sự kiện FSD50K đã lọc

Phép thử đo recall tại các ngưỡng đã chọn bằng nền SINS, dùng GMM chỉ học nền và backbone EfficientAT đóng băng. Đây là bài kiểm tra sự kiện ghép vào bản ghi sinh hoạt của một căn nhà, dải tần gốc 8 kHz.

Phép thử tiếp theo dùng lại các cặp đã ghép để [so sánh cửa sổ 1–5 giây và quy tắc xác nhận N-shots](window_sweep.md).

## Dữ liệu và cách chấm

- Đọc `results/hazards/events.csv` và lấy riêng các dòng FSD50K `test`. Có 320 dòng, tương ứng 317 Freesound ID và 10 nhóm. Ba bản ghi cùng nhãn `alarm` và `siren` được chèn một lần mỗi mức SNR và được tính ở cả hai hàng khi báo theo nhóm.
- Chọn 317 file nền khác nhau từ các ngày SINS test 03–05/02, mỗi file lấy một đoạn 45 giây. Vị trí ghép cách hai đầu ít nhất 5 giây. Cùng sự kiện, nền và thời điểm ghép được dùng tại −6, 0 và +6 dB. Mỗi nền gốc còn là đối chứng cho cả ba lượt.
- Cắt theo `start/end` khi manifest đã có đoạn được người dùng nghe xác nhận. Đọc WAV thẳng từ ZIP, lọc foreground xuống 16 kHz, trừ DC của foreground và làm mượt 5 ms ở hai đầu. Giữ nguyên mẫu nền. Giới hạn gain của riêng foreground khi cần tránh vượt biên PCM. Manifest giữ cả SNR yêu cầu lẫn SNR đạt được.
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

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4

"$RSED_PROJECT/.venv/bin/python" scripts/anomaly_datasets/benchmark_sins_fsd50k.py \
  --events "$RSED_PROJECT/results/hazards/events.csv" \
  --baseline "$RSED_PROJECT/results/sins_node1_normal_baseline/summary.json" \
  --sins-root "$RSED_PROJECT/data/sins/Node1" --fsd-root "$RSED_PROJECT/data/fsd50k" \
  --cache-dir "$RSED_PROJECT/cache/sins_node1" --checkpoint-dir "$RSED_PROJECT/checkpoints" \
  --out-dir "$RSED_PROJECT/results/sins_fsd50k_gmm_ac" --device cuda
```

`--limit-events 12` dùng cho lượt thử với thư mục đầu ra riêng. Lượt thử dùng 1,41 GiB RAM đỉnh. Trước lượt chạy đủ, WSL có 9.915 MiB RAM khả dụng và CPU/GPU đang rảnh. Lượt đủ chạy trong 86,48 giây, dùng 1,42 GiB RAM đỉnh. Đọc theo từng cặp, chạy một tiến trình với batch 64, hai thread Torch, tối đa bốn thread BLAS và `memguard` 2.000 MiB.

Thư mục `results/sins_fsd50k_gmm_ac/` chứa `mixtures.csv`, `summary.json` và hai CSV điểm `(clip, start_s, score)`. Mỗi CSV điểm có 112.852 dòng, gồm 951 bản ghép và 317 bản nền đối chứng. Đã tính lại độc lập số phát hiện, số đối chứng và độ trễ trung vị từ CSV. SHA-256 của manifest sự kiện là `b0f697a9c3b270adf570f8e756312edee2a78766fffe35a80ac54544d51cabc5`.
