var e=`# Benchmark zero-shot đầu AudioSet trên Dataset-AOB — cửa sổ 1–4 s

Ngày đo: 23/11/2026. Không huấn luyện gì: dùng nguyên đầu phân loại AudioSet (527 lớp) của checkpoint EfficientAT chính thức, ánh xạ sang 10 lớp AOB.

## Cài đặt

- **Dữ liệu:** Dataset-AOB (Zenodo 4319802, CC-BY-4.0). Tập **dev 4.831 clip** là kết quả chính (zero-shot nên dev cũng là tập kiểm tra); tập **eval 218 clip** chính thức (~20 clip/lớp, nhiễu) để tham khảo. 20 file \`alarm-siren_NIGENS_eval\` không có trong metadata eval bị loại.
- **Mô hình:** MN01 / MN02 / MN04, PyTorch **fp32** (chưa đo int8).
- **Đầu vào:** mỗi clip resample 32 kHz mono, đệm/cắt về 4 s; cửa sổ trượt W giây chồng lấn ~50 % phủ hết 4 s (W = 1/2/3/4 s → 7/3/2/1 cửa sổ); điểm clip = **max qua các cửa sổ** của từng xác suất AudioSet.
- **Ánh xạ AudioSet → AOB:** \`src/rsed/evaluation/aob_mapping.py\` (điểm lớp = max xác suất các nhãn AudioSet được ánh xạ; mỗi nhãn chỉ thuộc 1 lớp). Lớp nguy hiểm: glass_breaking (Shatter), gun_shot (họ Gunshot), screams (Screaming), alarm_siren (còi hú + còi xe + báo động, 15 nhãn).
- **Chỉ số:** AP từng lớp (xếp hạng trên mọi clip), mAP; top-1 / precision / recall / F1 theo argmax trên 10 lớp.
- **Tái lập:** \`rsed aob eval --split dev|eval --model mnXX [--window-seconds W]\` (W = 4 ≡ không truyền tham số).

## Tổng thể — tập dev (mAP / top-1 / macro-F1)

| Mô hình | 1 s | 2 s | 3 s | 4 s |
|---|---|---|---|---|
| MN01 | 0,608 / 0,468 / 0,424 | 0,669 / 0,608 / 0,560 | 0,719 / 0,648 / 0,616 | 0,756 / 0,663 / 0,644 |
| MN02 | 0,703 / 0,507 / 0,519 | 0,778 / 0,681 / 0,665 | 0,824 / 0,714 / 0,716 | 0,833 / 0,712 / 0,718 |
| MN04 | 0,710 / 0,561 / 0,552 | 0,778 / 0,676 / 0,655 | 0,827 / 0,748 / 0,744 | 0,840 / 0,757 / 0,761 |

## Tổng thể — tập eval (mAP / top-1 / macro-F1)

| Mô hình | 1 s | 2 s | 3 s | 4 s |
|---|---|---|---|---|
| MN01 | 0,649 / 0,523 / 0,437 | 0,718 / 0,624 / 0,560 | 0,765 / 0,693 / 0,655 | 0,809 / 0,748 / 0,719 |
| MN02 | 0,745 / 0,606 / 0,556 | 0,848 / 0,761 / 0,738 | 0,893 / 0,839 / 0,835 | 0,904 / 0,821 / 0,816 |
| MN04 | 0,730 / 0,569 / 0,558 | 0,848 / 0,739 / 0,712 | 0,885 / 0,821 / 0,812 | 0,902 / 0,835 / 0,832 |

## Lớp nguy hiểm — tập dev (AP / recall / precision)

| Lớp | Mô hình | 1 s | 2 s | 3 s | 4 s |
|---|---|---|---|---|---|
| **glass_breaking** | MN01 | 0,49 / 0,01 / 1,00 | 0,58 / 0,07 / 0,97 | 0,79 / 0,24 / 1,00 | 0,87 / 0,34 / 0,99 |
|  | MN02 | 0,86 / 0,26 / 1,00 | 0,72 / 0,24 / 1,00 | 0,84 / 0,42 / 0,99 | 0,82 / 0,48 / 0,99 |
|  | MN04 | 0,73 / 0,12 / 1,00 | 0,67 / 0,18 / 1,00 | 0,85 / 0,45 / 1,00 | 0,87 / 0,58 / 1,00 |
| **gun_shot** | MN01 | 0,58 / 0,71 / 0,58 | 0,56 / 0,71 / 0,71 | 0,64 / 0,92 / 0,69 | 0,65 / 0,91 / 0,69 |
|  | MN02 | 0,23 / 0,66 / 0,24 | 0,56 / 0,60 / 0,69 | 0,64 / 0,69 / 0,66 | 0,67 / 0,70 / 0,66 |
|  | MN04 | 0,55 / 0,48 / 0,64 | 0,61 / 0,65 / 0,72 | 0,65 / 0,80 / 0,70 | 0,70 / 0,85 / 0,71 |
| **screams** | MN01 | 0,46 / 0,17 / 0,61 | 0,35 / 0,17 / 0,53 | 0,44 / 0,28 / 0,52 | 0,55 / 0,40 / 0,56 |
|  | MN02 | 0,73 / 0,32 / 0,90 | 0,78 / 0,58 / 0,86 | 0,86 / 0,73 / 0,82 | 0,88 / 0,79 / 0,87 |
|  | MN04 | 0,79 / 0,49 / 0,82 | 0,81 / 0,63 / 0,86 | 0,90 / 0,82 / 0,88 | 0,92 / 0,87 / 0,88 |
| **alarm_siren** | MN01 | 0,48 / 0,89 / 0,36 | 0,65 / 0,92 / 0,30 | 0,69 / 0,92 / 0,40 | 0,73 / 0,91 / 0,45 |
|  | MN02 | 0,55 / 0,89 / 0,45 | 0,75 / 0,91 / 0,50 | 0,83 / 0,92 / 0,57 | 0,86 / 0,92 / 0,56 |
|  | MN04 | 0,45 / 0,94 / 0,24 | 0,82 / 0,93 / 0,48 | 0,84 / 0,94 / 0,64 | 0,85 / 0,94 / 0,65 |

Số liệu đầy đủ (mọi lớp, cả tập eval): \`results.csv\`.

## Nhận xét

1. **Cửa sổ dài hơn tốt hơn:** bước tăng lớn nhất 1 → 2 s; 2 → 3 s vẫn tăng rõ (MN02 dev mAP 0,778 → 0,824); 3 → 4 s gần như không thêm.
2. **MN02 ≈ MN04 ở mọi độ dài cửa sổ**; MN01 thấp hơn ~0,08–0,10 mAP và gần như không nhận ra tiếng hét.
3. **Kính vỡ ở 1–2 s gần như không được phát hiện theo argmax** (recall 12–26 %) dù AP vẫn 0,67–0,86 và precision ≈ 1: xác suất *Shatter* xếp hạng đúng nhưng không đủ cao để thắng → ngưỡng riêng hoặc đầu phân loại huấn luyện có thể lấy lại.
4. **Tiếng súng với MN02 ở 1 s gần như sụp đổ** (AP 0,23, precision 0,24); trở lại hợp lý từ 2 s.
5. **Cửa sổ ngắn làm tăng báo động sai** một phần do cách gộp max qua nhiều cửa sổ (7 cửa sổ = 7 cơ hội cho điểm cao giả); lớp nhiều nhãn như alarm_siren bị ảnh hưởng nhất.
6. **Theo nguồn (cửa sổ 4 s):** dữ liệu MIVIA (có tiếng nền, gần điều kiện thật) khó nhất — kính vỡ MIVIA recall 0,09 / 0,30 / 0,56, tiếng hét MIVIA 0,17 / 0,47 / 0,60 (MN01 / MN02 / MN04). Bất thường chưa giải thích: MN02 chỉ nhận đúng 18 % tiếng súng MIVIA (MN01 86 %, MN04 75 %).

## Giới hạn

- Chỉ fp32; int8 (cấu hình triển khai) chưa đo.
- Clip đã cắt quanh sự kiện và đệm về 4 s, không phải luồng liên tục; chưa đo cảnh báo sai mỗi giờ hay độ trễ.
- Một số nguồn có mặt ở cả dev và eval (cùng điều kiện thu âm) → eval có thể lạc quan; eval nhỏ (~20 clip/lớp).
- Argmax ưu ái lớp có nhiều nhãn AudioSet (alarm_siren, engine, metro_train); nên đọc AP trước.
- Đây là zero-shot: khoảng cách giữa cửa sổ ngắn và dài có thể thu hẹp khi huấn luyện đầu phân loại trên embedding đúng độ dài cửa sổ.
`;export{e as t};