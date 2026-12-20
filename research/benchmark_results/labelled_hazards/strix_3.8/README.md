# Strix 3.8

[Strix 3.8](../../../../src/rsed/metadata/detectors/strix_3.8) dùng **N_all gốc** với bốn head dùng chung cho Quiet (`home`) và Hospital (`hospital`). Cả bảy lớp có thể huấn luyện đều học thêm âm thanh bình thường làm mẫu âm tính. Bản phát hành giữ head kính N và bỏ qua hai phương án thay bằng B hoặc thêm head normal N1. Mỗi môi trường có cấu hình hiệu chuẩn riêng.

## So sánh với Strix 3.7 Quiet và Strix 3.6

Trên cùng 98 bản ghi, Strix 3.8 phát hiện thêm **4 sự kiện ở Quiet** so với Strix 3.7 Quiet và **12 sự kiện ở Hospital** so với Strix 3.6 trong vòng 5 giây. Vì 3.7 chỉ có Quiet, mốc Hospital là 3.6, bản gần nhất hỗ trợ cả hai môi trường.

| Cấu hình | Bản trước | Strix 3.8 | Chênh lệch | Tăng tương đối |
|---|---:|---:|---:|---:|
| Quiet so với 3.7 Quiet | 79,72% | **80,85%** | +1,13 đpt | +1,41% |
| Hospital so với 3.6 | 66,20% | **69,58%** | +3,38 đpt | +5,11% |
| Quiet so với 3.6 | 77,46% | **80,85%** | +3,38 đpt | +4,36% |

Mỗi dòng dùng 355 sự kiện. “đpt” là điểm phần trăm. Ở Hospital, số lần phát hiện tăng từ 235 lên 247. Chia 12 cho 355 cho mức tăng 3,38 điểm phần trăm. Chia 12 cho 235 cho mức tăng tương đối 5,11%.

### Recall và số cảnh báo

| Phép đo | Quiet · 3.7 → 3.8 | Hospital · 3.6 → 3.8 |
|---|---:|---:|
| Sự kiện thực tế phát hiện trong 5 giây | 283 → **287** | 235 → **247** |
| Sự kiện phối nền, mỗi bên 2.275 lượt | 1.185 → **1.198** | 1.398 → **1.369** |
| Cảnh báo trên âm nền | 7 → **12** | 6 → **4** |
| Đoạn bình thường có cảnh báo trên 26 đoạn | 8 → **9** | 2 → **1** |

**Vì sao chọn N_all?** Tiêu chí chính là khả năng phát hiện trên bản ghi thực tế ở cả hai cấu hình. Trong tám tổ hợp cuối, N_all đứng đầu Hospital và đồng hạng nhất Quiet. So với các bản trước, Quiet có thêm 5 cảnh báo nền trong 21,57 giờ và recall trên bản phối Hospital giảm 1,27 điểm phần trăm.

Đây là kết quả đánh giá kỹ thuật. Nền Hospital mô phỏng không gian đông người. Dự án chưa xác minh hiệu quả tại một bệnh viện thực tế độc lập.

## Từ 3.6 và 3.7 Quiet đến 3.8

### Hai mốc so sánh

[Strix 3.6](../strix_3.6/README.md) là bản trước có cả Quiet và Hospital. Bản này bổ sung sáu điểm AudioSet cho kính vỡ, gồm cả các âm dễ gây nhầm như bát đĩa và dao nĩa. Luật cảnh báo sớm hoạt động cùng luật xác nhận qua nhiều cửa sổ và luật tích lũy bằng chứng.

[Strix 3.7 Quiet](../strix_3.7_quiet/README.md) tập trung vào tiếng người lớn khóc trong môi trường yên tĩnh. Người phát triển thử huấn luyện lại với 29 điểm AudioSet, thêm hai điểm tiếng nói và tiếng cười, rồi thêm hai điểm nữa là tiếng nấc và tiếng hét. Bản phát hành chọn phương án thêm hai điểm, có 223 đặc trưng và chỉ có Quiet.

### Kiến trúc đã chọn

| Thành phần | Cấu hình Strix 3.8 |
|---|---|
| Tín hiệu | Mono 32 kHz, cửa sổ 2 giây, bước 1 giây |
| Trích xuất đặc trưng | EfficientAT MN04 INT8 của 3.6, 969.552 byte |
| Mỗi cửa sổ | 192 đặc trưng gộp và 29 điểm AudioSet |
| Head chung | Tiếng hét, chuông báo động, còi hú và chó sủa |
| Ba head riêng | Kính vỡ, trẻ khóc, người lớn khóc |
| Tiếng nổ | Kết hợp điểm tiếng nổ và tiếng pháo theo cấu hình |
| Quiet và Hospital | Dùng chung bốn head N_all, mỗi nơi có ngưỡng và mức dịch điểm riêng |

Mô hình trích đặc trưng nhỏ hơn bản 3.7 Quiet 1.080 byte, tương đương 0,11%. Đây là kích thước tệp TFLite. Tệp này cần đi cùng trọng số và quy tắc quyết định.

### Cách hiệu chỉnh

Quiet dùng 23,97 giờ SINS Tune, khớp 12 đợt cảnh báo hiệu chuẩn của 3.7 Quiet. Hospital dùng 23,85 giờ CochlScene Train, khớp 15 đợt của 3.6. Bốn cảnh gồm quán cà phê, sảnh đông người, thang máy và nhà hàng. Mỗi lớp học được có một mức dịch điểm trước khi chuyển sang xác suất và kiểm tra cảnh báo sớm. Quá trình này giữ nguyên trọng số.

## Rà soát nhãn và huấn luyện lại

### Kính vỡ là điểm xuất phát

Người phát triển đối chiếu 232 tệp FSD50K với thời gian kính thực sự vỡ. Trong 2.145 cửa sổ từng mang nhãn dương, người phát triển giữ 1.669, chuyển 425 thành âm tính và loại 51 cửa sổ chưa rõ. Các khoảng từ cùng một bản ghi gốc nằm cùng phía huấn luyện hoặc đối chứng.

| Thử nghiệm | Thay đổi so với bước trước |
|---|---|
| A | Tái tạo head kính gốc của 3.6 để kiểm tra quy trình |
| B | Sửa nhãn và thời điểm theo kết quả nghe lại |
| C | Thêm 72 đoạn kính vỡ từ DataSED và FSDKaggle2019, tạo 720 cửa sổ dương |
| D | Bổ sung cả 83 đoạn dễ nhầm kính và 109 đoạn bình thường vào C |
| H và N | Tách hai nhóm âm tính, lần lượt thêm vào C để đo riêng tác dụng |
| N_all | Dùng head kính N và bổ sung 1.502 cửa sổ bình thường từ 109 đoạn cho các head còn lại |

Người phát triển thử lại A và B trên nền 4 cảnh gần với Hospital và toàn bộ 13 cảnh CochlScene, tách người thu giữa train và hiệu chuẩn. Ở mức hai cảnh báo hiệu chuẩn cho kính, B trên 4 cảnh đạt 13, 13 và 19 lần trúng trên 44 sự kiện qua ba lần khởi tạo. B trên 13 cảnh đạt 14, 15 và 14. Phương án 13 cảnh ổn định hơn nên người phát triển giữ B để thử kết hợp.

### Học âm thanh bình thường bằng cách nào?

Người phát triển thử hai cách. Với **N_all**, các head nhận thêm âm bình thường làm ví dụ âm tính. Với **N1**, một head riêng ước lượng khả năng âm thanh bình thường rồi hạ điểm của bảy lớp học được. Tiếng nổ giữ nguyên.

Người phát triển thử riêng các đoạn có nhãn, nền SINS, nền CochlScene, kết hợp các nguồn, im lặng kỹ thuật số và nhiễu trắng hoặc hồng rất nhỏ. Các mức âm lượng gồm bản gốc, −6 dB và +6 dB. Mỗi mẫu gốc giữ nguyên tổng trọng số qua ba phiên bản.

N1 dành 5% trọng số mẫu bình thường cho nền cực nhỏ, 85% cho nền môi trường và 10% cho nhãn thủ công. Khi dùng B trên 13 cảnh ở Hospital, tăng giảm âm lượng giúp N1 tăng từ 241 lên 242/355 nhưng thêm một lượt nhầm kính. Kết quả này dẫn đến phép thử N1 cùng N_all.

Khi chạy trực tiếp cấu hình Hospital B + N1 trên bản phối SINS, số lượt phát hiện chỉ đạt 1.046/2.275 (45,98%). Đổi sang luật Quiet và hiệu chuẩn lại trên SINS giúp tăng lên 1.148/2.275 (50,46%), vẫn kém Strix 3.7 Quiet 37 lượt. Vì vậy các thử nghiệm tiếp theo giữ chung trọng số và hiệu chuẩn riêng cho từng môi trường.

[Nhãn kính](../glass_retrain/README.md) · [Tách nhóm âm tính](../glass_retrain/separate.md) · [4 và 13 cảnh](../glass_retrain/hospital.md) · [Head normal](../glass_retrain/normal.md) · [Âm lượng](../glass_retrain/gain.md)

## Từ các ứng viên đến quyết định cuối

### Vì sao phải tách lại dữ liệu nền?

Trong 150.000 cửa sổ nền gốc của head chung, 21.283 cửa sổ xuất hiện lại ở lần hiệu chuẩn Hospital được chọn. Khi tách người thu, quy mô train của head chung có thêm âm bình thường giảm từ 219.921 xuống 111.297 cửa sổ. Người phát triển thử bổ sung 108.624 cửa sổ thực khác cho head chung và head trẻ khóc. Với head người lớn khóc, bốn cảnh đã hết mẫu phù hợp nên người phát triển thử thêm 118.170 cửa sổ từ chín cảnh còn lại.

| Phiên bản huấn luyện tách người thu | B + N1 | B + âm tính bình thường + N1 |
|---|---:|---:|
| Sau khi tách | 229/355 | 227/355 |
| Khôi phục head chung và trẻ khóc | **240/355** | **236/355** |
| Khôi phục thêm head người lớn khóc | 236/355 | 228/355 |

Người phát triển cũng giữ các head gốc của N_all rồi thay riêng head kính bằng B. Hospital đạt 246/355, giảm một sự kiện so với N_all nhưng giảm số lượt nhầm kính từ 13 xuống 8 trên 110 lượt. Thêm N1 đạt 245/355 và 9 lần nhầm kính. Khi hiệu chỉnh Quiet, hai bản này đạt 281 và 275/355, thấp hơn 287 của N_all.

| Ứng viên | Quiet /355 | Hospital /355 | Nhầm kính ở Hospital /110 |
|---|---:|---:|---:|
| N_all gốc | **287** | **247** | 13 |
| N_all thay kính bằng B | 281 | 246 | **8** |
| N_all thay kính bằng B và thêm N1 | 275 | 245 | 9 |

B phù hợp hơn nếu mục tiêu ưu tiên là giảm nhầm kính ở Hospital. Với mục tiêu tăng recall trên cả hai cấu hình, N_all gốc giữ được thêm 6 sự kiện Quiet và 1 sự kiện Hospital so với phương án thay kính bằng B. Bản được chọn vẫn có 21.283 cửa sổ nền trùng giữa huấn luyện và hiệu chuẩn Hospital. Kết quả của các lần tách người thu ở trên chỉ áp dụng cho những bản đã huấn luyện lại.

### Tám tổ hợp cuối, cùng trọng số cho hai môi trường

G thay head kính bằng bản 3.7 Quiet. A thay head người lớn khóc bằng bản 3.7 Quiet. N thêm head N1 đã tăng giảm âm lượng. Mỗi hàng bắt đầu từ N_all. Hai cột cuối lần lượt là Quiet / Hospital.

| Thành phần | Quiet /355 | Hospital /355 | Phối nền /2.275 | Cảnh báo nền |
|---|---:|---:|---:|---:|
| **N_all** | **287** | **247** | 1.198 / 1.369 | 12 / 4 |
| G | 285 | 246 | **1.212 / 1.388** | 13 / 5 |
| A | 287 | 239 | 1.194 / 1.365 | 10 / 4 |
| N | 279 | 245 | 1.202 / 1.362 | 10 / 4 |
| G + A | 285 | 238 | 1.208 / 1.384 | 11 / 5 |
| G + N | 273 | 244 | 1.211 / 1.368 | 11 / 5 |
| A + N | 280 | 237 | 1.198 / 1.357 | 9 / 4 |
| G + A + N | 274 | 236 | 1.207 / 1.363 | 10 / 5 |

G dẫn đầu trên bản phối nhưng mất 8 lần phát hiện trên 175 lượt kính vỡ riêng ở mỗi môi trường. A làm mất 8 sự kiện thực tế ở Hospital. N giảm hai cảnh báo nền Quiet và mất 8 sự kiện thực tế ở Quiet.

[Tách người thu](../glass_retrain/combined.md) · [Khôi phục quy mô](../glass_retrain/restored.md) · [Tám tổ hợp](../glass_retrain/components.md)

## Kết quả từng loại âm thanh trên bản ghi thực tế

Người phát triển chạy cả hai cấu hình trên cùng 98 bản ghi dài tổng cộng 99,8 phút. Mỗi dòng dưới đây đếm số sự kiện phát hiện trong 5 giây. Cột Quiet lấy 3.7 Quiet làm mốc. Cột Hospital lấy 3.6 làm mốc.

| Âm thanh | Số nhãn | Quiet cũ → mới | Thay đổi | Hospital cũ → mới | Thay đổi |
|---|---:|---:|---:|---:|---:|
| Tiếng nổ | 66 | 58 → 58 | 0 | 46 → 46 | 0 |
| Kính vỡ | 44 | 23 → 25 | +2 | 14 → 15 | +1 |
| Tiếng hét | 51 | 37 → 41 | +4 | 36 → 38 | +2 |
| Chuông báo động | 6 | 5 → 5 | 0 | 5 → 5 | 0 |
| Trẻ khóc | 56 | 50 → 54 | +4 | 41 → 47 | **+6** |
| Còi hú | 16 | 15 → 15 | 0 | 15 → 15 | 0 |
| Chó sủa | 52 | 48 → 45 | −3 | 45 → 45 | 0 |
| Người lớn khóc | 64 | 47 → 44 | −3 | 33 → 36 | +3 |
| **Tổng** | **355** | **283 → 287** | **+4** | **235 → 247** | **+12** |

### Những sự kiện nào thay đổi?

Ở Quiet, 3.8 bắt được 15 sự kiện mà 3.7 bỏ lỡ và bỏ lỡ 11 sự kiện mà 3.7 bắt được. Ở Hospital, 3.8 bắt thêm 14 và mất 2 so với 3.6. Riêng trẻ khóc chiếm một nửa mức tăng ròng ở Hospital.

Khoảng tin cậy 95% cho thay đổi recall là **−2,11 đến +4,86 điểm phần trăm ở Quiet** và **+1,06 đến +6,55 ở Hospital**. Người phát triển lấy mẫu lại 10.000 lần theo 54 nguồn video có sự kiện. Chưa đủ bằng chứng để kết luận 3.8 sẽ có recall cao hơn 3.7 Quiet trên mọi tập mới.

### Cách chấm và số nhãn

Chỉ số chính theo quy tắc của dự án cho phép hai cặp dễ nhầm, chuông với còi và tiếng hét với tiếng người lớn khóc, khi điểm lớp được gán nhãn cũng đạt 0,9. Nếu bắt buộc khớp đúng lớp, Quiet tăng 278 → 280 và Hospital tăng 225 → 239. Mỗi sự kiện có tối đa 5 giây để phát hiện, với cửa sổ được phép bắt đầu muộn dưới 2 giây sau khi âm thanh kết thúc.

Các báo cáo phát hành trước có 353 nhãn. Hai nhãn bổ sung tại máy gồm một tiếng hét và một tiếng người lớn khóc. Mọi phiên bản trong bảng đều được chấm lại trên cùng 355 nhãn. Các bản ghi có nhiều bối cảnh, nên không cộng hai cột thành 710 sự kiện độc lập.

## Ảnh hưởng của âm lượng và cảnh báo nền

Mỗi môi trường có 2.275 bản phối từ 460 clip nguồn, gồm cả 90 lượt người lớn khóc. Người phát triển giữ nguyên sự kiện, thời điểm và độ lớn tương đối, rồi thay nền. Quiet dùng SINS giới hạn băng thông. Hospital dùng 2.275 đoạn CochlScene Val riêng biệt ở bốn cảnh với đầy đủ băng thông. Mỗi phép thử yêu cầu phát hiện đúng lớp trong 5 giây.

| Mức so với nền | Số lượt | 3.7 Quiet | 3.8 Quiet | 3.6 Hospital | 3.8 Hospital |
|---|---:|---:|---:|---:|---:|
| Lớn · +20, +30 dB | 886 | 81,60% | 80,59% | 84,31% | 82,05% |
| Vừa · +6, +10, +12 dB | 1.017 | 41,49% | **43,85%** | 55,95% | 54,57% |
| Ngang nền · 0 dB | 372 | 10,75% | 10,22% | 22,04% | **23,39%** |
| **Tổng hợp** | **2.275** | **52,09%** | **52,66%** | **61,45%** | **60,18%** |

Quiet tăng 13 lượt, tương đương +0,57 điểm phần trăm hay +1,10% tương đối. Hospital giảm 29 lượt, tương đương −1,27 điểm phần trăm hay −2,07% tương đối. Khoảng tin cậy 95% theo clip nguồn lần lượt là [−0,39, +1,54] và [−2,53, −0,04] điểm phần trăm. Ở Hospital, riêng kính vỡ giảm 19 lượt, chuông giảm 11 và còi giảm 10. Trẻ khóc và chó sủa cùng tăng 9 lượt.

Con số 76,2% trong báo cáo Strix 2 ngày 30/11 chỉ tính âm lớn. Gộp mọi mức theo cách chấm cũ cho 47,64%. So sánh giữa các đời cần giữ cùng mức âm và cùng quy tắc thời gian.

### Kết quả từng lớp trên bản phối

| Âm thanh | Số lượt | SINS · 3.7 Quiet → 3.8 | CochlScene Val · 3.6 → 3.8 |
|---|---:|---:|---:|
| Tiếng nổ | 380 | 130 → 130 | 114 → 114 |
| Kính vỡ | 465 | 189 → 175 | 286 → 267 |
| Tiếng hét | 455 | 329 → 328 | 366 → 356 |
| Chuông báo động | 85 | 39 → 37 | 65 → 54 |
| Trẻ khóc | 160 | 91 → 102 | 118 → 127 |
| Còi hú | 235 | 153 → 156 | 169 → 159 |
| Chó sủa | 405 | 229 → 242 | 257 → 266 |
| Người lớn khóc | 90 | 25 → 28 | 23 → 26 |
| **Tổng** | **2.275** | **1.185 → 1.198** | **1.398 → 1.369** |

Báo cáo 3.6 dùng 2.185 lượt trên CochlScene Test và chưa có nhóm người lớn khóc. Bảng này chấm lại cả hai phiên bản trên CochlScene Val với cùng 2.275 lượt, gồm 90 lượt người lớn khóc.

### Cảnh báo và các âm dễ nhầm

| Phép thử | Quiet · 3.7 → 3.8 | Hospital · 3.6 → 3.8 |
|---|---:|---:|
| Cảnh báo nền mỗi giờ | 0,32 → 0,56 | 0,93 → 0,62 |
| Đợt cảnh báo ngoài nhãn trên 98 bản ghi | 89 → 94 | 71 → 61 |
| Nhận đúng kính vỡ riêng trên 175 lượt | 105 → 115 | 100 → 108 |
| Báo kính khi âm khác trên 110 lượt | 36 → 39 | 14 → 13 |

Quiet có 7 → 12 cảnh báo trên 21,57 giờ. Hospital có 6 → 4 trên 6,47 giờ sau sàng lọc. Một phần âm nền chưa được nghe duyệt. Số đợt ngoài nhãn do chương trình suy ra và chịu ảnh hưởng của nhãn thiếu. Vì vậy các con số này chưa xác nhận từng cảnh báo là sai.

## Độ ổn định và giới hạn của kết quả

### Hiệu chuẩn Hospital

Qua năm lần chọn nền Train gần 24 giờ, Strix 3.8 đạt **247–248/355** trên bản ghi thực tế và **1.369–1.380/2.275** trên bản phối. Số cảnh báo nền sau sàng lọc dao động từ 4 đến 5. Cả năm lần lấy mẫu đều có nền trùng với train và trùng một phần với nhau.

Người phát triển kiểm tra thêm trên 70 người thu khác thuộc CochlScene Val, chia thành 5 nhóm, mỗi nhóm 14 người. Mỗi lượt dùng 4 nhóm để hiệu chỉnh mức dịch của bảy lớp và chấm trên nhóm còn lại. Mỗi đoạn nền chỉ góp kết quả một lần. Người phát triển giữ nguyên các quy tắc gốc và thiết lập tiếng nổ.

| Kiểm tra chéo | Đúng trên 2.275 bản phối | Cảnh báo nền |
|---|---:|---:|
| N_all | 1.503 | 19 |
| Thay kính bằng 3.7 | 1.497 | 17 |
| Thay người lớn khóc bằng 3.7 | 1.500 | 19 |
| Thêm N1 | 1.504 | 23 |
| Thay cả hai head và thêm N1 | 1.496 | 21 |

Mỗi lượt chỉ có 4,83–5,48 giờ hiệu chuẩn và cho phép một cảnh báo mỗi lớp học được. Tỷ lệ này cao hơn hai cảnh báo trong gần 24 giờ. Không thể dùng 1.503 lượt trúng để thay cho kết quả 1.369 của cấu hình phát hành.

### Điều cần kiểm tra trước khi lắp đặt

- Thu nền độc lập ở đúng nơi dự kiến sử dụng. Ưu tiên kiểm tra các trường hợp khiến Quiet tăng từ 7 lên 12 cảnh báo và các trường hợp kính vỡ bị bỏ lỡ trên bản phối Hospital.
- Đánh giá trên người thu và sự kiện mới. Tập 98 bản ghi đã được dùng nhiều lần để lựa chọn model. Các khoảng tin cậy phản ánh biến thiên trong tập này và chưa tính toàn bộ quá trình lựa chọn.
- Xác minh trên bo mạch thật với micro, đo độ trễ và bộ nhớ. Lần kiểm tra này đã biên dịch firmware ESP32-S3 và chạy đối chiếu C trên máy tính. Chưa nạp 3.8 lên thiết bị.

> **Phạm vi công bố.** Đây là bản đóng gói đã kiểm tra trên dữ liệu nghiên cứu. CochlScene Test được giữ riêng trong đợt chọn và xác minh 3.8. Chưa có kết quả hiệu chuẩn Hospital độc lập đủ 24 giờ.

## Đóng gói và tái lập

Gói [strix_3.8](../../../../src/rsed/metadata/detectors/strix_3.8) chứa đồ thị INT8, thông tin lượng tử hóa, bốn tệp trọng số và đặc tả có mã kiểm tra SHA-256. Đặc tả phiên bản 4 lưu mức dịch điểm cho từng lớp học được theo địa điểm. Cần dùng mã chạy hỗ trợ phiên bản 4. Tên cấu hình trong chương trình là `home` cho Quiet và `hospital` cho Hospital.

### Kết quả xác minh

- Trích xuất lại 5.909 cửa sổ từ 98 bản ghi bằng gói 3.8. Toàn bộ 221 đặc trưng trên từng cửa sổ khớp với bộ nhớ đệm dùng để nghiên cứu.
- C và Python cho kết quả giống nhau ở luật xác nhận chính, lớp phát hiện và thời điểm bắt đầu cảnh báo trên cả hai cấu hình. Kiểm tra điểm số dùng sai số tuyệt đối tối đa 0,000002.
- Firmware detect cho ESP32-S3 tạo tệp ứng dụng 1.412.912 byte. Kiểm tra nhị phân xác nhận có đúng đồ thị INT8 và mã SHA-256 của đặc tả 3.8. Kích thước có thể thay đổi theo công cụ biên dịch.

### Sử dụng

```bash
rsed real-life run <recording-slug> --model strix_3.8
rsed real-life eval --model strix_3.8
rsed build c-header strix_3.8
```

### Dựng lại gói và chạy benchmark

Chạy từ thư mục gốc với môi trường dự án. Lệnh đầu dựng lại gói và C header từ các head đã chọn. Hai lệnh tiếp theo tạo kết quả trên các bản ghi cục bộ. Lệnh cuối cần dữ liệu của [thí nghiệm tám tổ hợp](../glass_retrain/components.md), gồm các bản phối Val và bộ 355 nhãn tại lúc đánh giá.

```bash
release=research/benchmark_results/labelled_hazards/strix_3.8
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/package.py"
.venv-export/bin/python -m rsed real-life run all --model strix_3.8
.venv/bin/python -m rsed real-life eval --model strix_3.8
.venv/bin/python "$release/verify.py"
```

Khi biên dịch, ghép `features_int8.tflite` trong gói với [cấu hình C strix_3_8](../../../../rsed_c/core/models/strix_3_8.h) và mã nguồn C của cùng phiên bản.

### Dữ liệu đối chiếu

[Kết quả bản đóng gói](verification.json) · [Đánh giá 98 bản ghi](../../real_life_review/strix_3.8/results.json) · [CSV tám tổ hợp](../glass_retrain/components.csv) · [So sánh theo mức âm](../glass_retrain/quiet_transfer.md) · [Mã dựng gói](package.py) · [Mã kiểm tra](verify.py)
