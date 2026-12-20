# Strix 3.8 · Thử nghiệm cảnh báo sớm cho Hospital

**Ứng viên để kiểm tra tiếp là `both_5.6`.** Trên 98 bản ghi, recall trong 5 giây tăng từ 247/355 (69,58%) lên **251/355 (70,70%)**, tăng 1,13 điểm phần trăm. Số đợt cảnh báo trên nền hiệu chuẩn giữ ở 15 và trên nền kiểm tra ở 4. Bốn nhãn mới trúng thuộc ba bản ghi. [Strix 3.8 đã phát hành](README.md) vẫn giữ nguyên.

## Thay đổi

Giữ nguyên bộ trích đặc trưng, cả bốn head N_all, mức dịch điểm và cấu hình Quiet. Với Hospital, hạ ngưỡng cảnh báo sớm tiếng hét từ 6,226732 xuống 5,6, giữ nguyên cách tính điểm từ lịch sử tám cửa sổ. Thêm cảnh báo sớm tiếng trẻ khóc khi logit đã hiệu chỉnh vượt 5,6 trên một cửa sổ. Luật xác nhận qua nhiều cửa sổ, tích lũy bằng chứng và đổi nhãn vẫn hoạt động như trước. Các ngưỡng này áp dụng cho logit, không phải xác suất.

Trước khi so sánh, người phát triển thử thay đổi điểm từng lớp và các nhánh quyết định riêng lẻ trên chính dữ liệu này. Bảng tóm tắt các phương án liên quan đến tiếng hét và trẻ khóc. Tăng điểm tiếng hét thêm 0,25 cho recall cao nhất, nhưng vượt mức 15 đợt hiệu chuẩn của bản gốc. Chỉ thay ngưỡng cảnh báo sớm cho phép giữ mức này.

| Phương án Hospital | Đúng trong 5 giây /355 | Recall | Khớp đúng lớp /355 | Phối nền /2.275 | Hiệu chuẩn /23,85 giờ |
|---|---:|---:|---:|---:|---:|
| 3.8 đã phát hành | 247 | 69,58% | 239 | 1.369 | 15 |
| Tăng logit tiếng hét thêm 0,25 | 252 | 70,99% | 241 | 1.388 | 18 |
| Hét 6,0 | 247 | 69,58% | 239 | 1.371 | 15 |
| Hét 5,75 | 249 | 70,14% | 241 | 1.371 | 15 |
| Hét 5,6 | 249 | 70,14% | 241 | 1.371 | 15 |
| Trẻ khóc 5,75 | 248 | 69,86% | 240 | 1.372 | 15 |
| Cả hai 6,0 | 248 | 69,86% | 240 | 1.373 | 15 |
| Cả hai 5,75 | 250 | 70,42% | 242 | 1.374 | 15 |
| **Cả hai 5,6** | **251** | **70,70%** | **243** | **1.376** | **15** |

## Bốn nhãn phát hiện thêm

| Nguồn | Nhãn | Khoảng có nhãn (giây) | Cuối cửa sổ phát hiện (giây) |
|---|---|---:|---:|
| 6yvckmOuexc | Trẻ khóc | 0–1,5 | 2 |
| Or0Zv57OvYI | Trẻ khóc | 12,1–14,2 | 17 |
| -q5c3DzVRG8 | Hét | 4,3–4,8 | 6 |
| -q5c3DzVRG8 | Hét | 5,3–5,8 | 6 |

Cả bốn nhãn khớp đúng lớp và không mất nhãn cũ. Một cửa sổ phát hiện cả hai tiếng hét. Ở bản ghi thứ hai, cửa sổ 15–17 giây bắt đầu sau khi nhãn kết thúc 0,8 giây. [Quy tắc chấm](../../../../src/rsed/reallife/evaluate.py) cho phép cửa sổ bắt đầu muộn dưới hai giây và phải báo trong năm giây kể từ đầu nhãn. Nên nghe lại trường hợp này. Theo bộ 353 nhãn cũ, kết quả tăng từ 246 lên 250.

Trên 2.275 bản phối CochlScene Val, số lượt khớp đúng lớp tăng từ 1.369 (60,18%) lên 1.376 (60,48%). Có thêm năm lượt trẻ khóc và hai lượt hét. Năm lượt tăng ở mức âm vừa, hai lượt ngang nền. Số đoạn bình thường có cảnh báo giữ ở 1/26. Số đợt ngoài nhãn do chương trình suy ra giữ ở 61.

## Kiểm tra cảnh báo nền

Tất cả phương án dùng cùng cấu hình cố định khi kiểm tra lại trên năm mẫu Train. Các mẫu này trùng nhau và trùng một phần với dữ liệu huấn luyện. Mẫu số 2 có 21.283 cửa sổ trùng. Phần Train ngoài năm mẫu cũng có thể trùng với huấn luyện.

| Tập nền | 3.8 | Hét 5,75 | Cả hai 5,6 |
|---|---:|---:|---:|
| CochlScene Train, năm mẫu gần 24 giờ | 15 / 14 / 15 / 15 / 15 | 15 / 14 / 15 / 15 / 15 | 15 / 14 / 15 / 15 / 15 |
| CochlScene Val đã sàng lọc, 6,47 giờ | 4 | 4 | 4 |
| CochlScene Train ngoài năm mẫu, 26,37 giờ | 53 | 53 | 53 |

Với cả hai ngưỡng 5,6, thời điểm cảnh báo thay đổi trên Val và phần Train ngoài năm mẫu dù tổng số đợt giữ nguyên. Nếu cần giữ nguyên từng quyết định trên tất cả các tập nền đã đo, phương án chỉ đổi ngưỡng hét xuống 5,75 đạt 249/355. Toàn bộ mức tăng của phương án này đến từ một cửa sổ.

## Giới hạn và tái lập

Khoảng tin cậy 95% cho chênh lệch của `both_5.6` là 0,00 đến +2,88 điểm phần trăm trên bản ghi và +0,04 đến +0,66 trên bản phối. Phép bootstrap ghép cặp lấy mẫu lại 10.000 lần theo 54 nguồn video và 460 clip. Khoảng này chưa tính việc thử nhiều ngưỡng trên cùng tập dữ liệu. Cần cố định ứng viên rồi đánh giá trên các bản ghi mới và nền bệnh viện độc lập trước khi đổi cấu hình phát hành. CochlScene Test vẫn được giữ riêng.

C chạy trên máy tính và Python khớp về quyết định chính, lớp phát hiện và thời điểm bắt đầu cảnh báo trên 5.909 cửa sổ cho cả hai cấu hình ở các phương án hét 5,75, cả hai 5,75 và cả hai 5,6. Cấu hình Quiet giữ nguyên 287/355 (80,85%). Chưa thử trên bo mạch.

Dùng cùng dữ liệu cục bộ và 355 nhãn như [lần xác minh 3.8](verification.json). [Mã thử nghiệm](hospital_early.py) tạo gói tạm để so sánh C và Python. [Kết quả chi tiết](hospital_early.json) lưu các ID nhãn thay đổi và số quyết định khác nhau trên từng tập nền.

```bash
release=research/benchmark_results/labelled_hazards/strix_3.8
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/hospital_early.py"
diff -u "$release/hospital_early.json" results/glass_retrain/hospital_early.json
```
