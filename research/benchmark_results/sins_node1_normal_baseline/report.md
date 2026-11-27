# SINS Node 1 · GMM chỉ học nền

Phép thử đo cảnh báo trên nền sinh hoạt thật của một căn nhà qua kênh đầu tiên của Node 1. SINS chú thích hoạt động và vị trí người tham gia. Các kết quả dưới đây xem phần ghi âm hợp lệ là nền âm tính. [Bộ dữ liệu SINS Node 1](https://zenodo.org/records/2546677)

## Dữ liệu và giao thức

SINS Node 1 có 8.936 FLAC mono, tương đương 148,73 giờ theo số mẫu. Phép đo phủ 146,61 giờ sau khi loại đoạn `dont use`, cửa sổ thiếu mẫu, phần trùng timestamp và cửa sổ qua nửa đêm. Dùng cửa sổ 1 giây, hop 0,5 giây. Audio 16 kHz được resample lên 32 kHz cho EfficientAT. Dải tần gốc của phép đo là 8 kHz.

| Split | Ngày năm 2017 | Giờ có cửa sổ hợp lệ | Cửa sổ |
|---|---|---:|---:|
| Train | 30–31/01 và 01/02 | 65,73 | 469.265 |
| Validation | 02/02 | 23,80 | 169.910 |
| Test | 03–05/02 | 57,08 | 407.544 |

- Giữ backbone MN02/MN04 đóng băng và trích phần `blocks` FP32, lần lượt 96 và 192 chiều. Fit `zscore` và GMM 12 thành phần với covariance đường chéo trên 24.000 cửa sổ train không chồng lấp, seed 42, `reg_covar=1e-5` và hai lần khởi tạo.
- Điểm cao tương ứng với negative log-likelihood lớn. Một chuỗi cửa sổ vượt ngưỡng liên tiếp tính một cảnh báo. Qua ranh giới file, giữ cùng đợt nếu khoảng cách giữa các cửa sổ được phủ không quá 0,75 giây. Mẫu số thời lượng chỉ gồm hợp các khoảng có cửa sổ hợp lệ.
- Chọn ngưỡng trên ngày validation riêng bằng cách đi từ điểm cao xuống đến trước lần đầu vượt ngân sách báo mỗi giờ hoặc khi số cửa sổ vượt ngưỡng hơn 1%. Quy tắc này tránh chọn ngưỡng quá thấp, khi nhiều chuỗi kích hoạt nối lại thành ít đợt kéo dài.
- Nhãn hoạt động tính ở thời điểm model có đủ cửa sổ để phát báo. Một đợt có thể nằm trong nhiều nhãn chồng nhau, ví dụ `living` và `watching tv`.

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

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_data \
  --root "$RSED_PROJECT/data/sins/Node1" --cache-dir "$RSED_PROJECT/cache/sins_node1" \
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda

"$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.sins_normal \
  --root "$RSED_PROJECT/data/sins/Node1" --cache-dir "$RSED_PROJECT/cache/sins_node1" \
  --out-dir "$RSED_PROJECT/results/sins_node1_normal_baseline"
```

Cache hiện có 14 file theo ngày và backbone, khoảng 1,2 GiB. `summary.json` giữ ngưỡng và số liệu. Hai CSV chứa thời điểm và hoạt động của từng cảnh báo.
