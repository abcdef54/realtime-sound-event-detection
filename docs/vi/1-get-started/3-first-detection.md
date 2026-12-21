# Cảnh báo đầu tiên

[Tài liệu](../README.md) › Phần 1. Bắt đầu › Trang 3 trên 3 · [English](../../en/1-get-started/3-first-detection.md)

Trong trang này, bạn mở app, chạy mô hình trên một mẫu kính vỡ có sẵn và xem vì sao mô hình báo. Bạn không cần mic hoặc ESP32. Hãy [cài RSED](2-installation.md) trước.

## Mở app

Mở app bằng lệnh sau.

```text
rsed tui --lang vi
```

Trong mỗi hình, số trong vòng tròn đỏ ứng với số trong phần giải thích. Các hình dùng mic mô phỏng. Bạn có thể dùng phím ghi trên nút hoặc bấm chuột.

## Bước 1. Làm quen với trang chủ

![Trang chủ của app, có thanh tab, nút Chạy mẫu và nút Kiểm tra](../../images/vi/home.png)

1. Tám tab của app. Nhấn phím từ **1** đến **8** để chuyển tab.
2. **S Chạy mẫu** chạy mô hình trên mẫu kính vỡ.
3. **Ctrl+R Kiểm tra** thử các chức năng chính của app.
4. Dòng cuối màn hình luôn ghi các phím dùng được ở trang hiện tại.

## Bước 2. Kiểm tra app

Nhấn **Ctrl+R** và chờ vài giây.

![Hộp kết quả kiểm tra với dấu đạt ở từng dòng](../../images/vi/doctor.png)

1. Dòng đầu cho biết RSED có hoạt động không. Bên dưới, dấu ✓ là đạt và dấu ✗ là lỗi. Dấu ○ nghĩa là chưa kiểm tra được, ví dụ vì bạn chưa cắm bo. Dấu ! nghĩa là bo hoạt động nhưng vài cảnh báo bắt đầu khác thời điểm với máy tính.
2. Nhấn **Esc** để đóng.

## Bước 3. Chọn mô hình

Nhấn **2**. Dùng phím mũi tên để chọn một dòng rồi nhấn **Enter**.

![Tab Mô hình với tám mô hình có sẵn](../../images/vi/detectors.png)

1. Tab **2 Mô hình**.
2. Dấu ● chỉ mô hình đang dùng. Mặc định là `strix_4.0`.
3. Phần này cho biết các loại âm thanh mà mô hình nhận ra.

## Bước 4. Chạy mẫu có sẵn

Nhấn **1** rồi nhấn **S**. Sau khi chạy xong, nhấn **3** để mở tab **Bản ghi**.

![Tab Bản ghi sau khi chạy mẫu kính vỡ](../../images/vi/sample-result.png)

1. Bản ghi đang chọn. Dấu ✓ ở cột **PC** nghĩa là đã có kết quả.
2. **R Chạy trên PC** chạy mô hình cho bản ghi đang chọn.
3. Mỗi dòng là một cảnh báo, gồm thời điểm, môi trường và loại âm thanh. Với mẫu này, bạn sẽ thấy **Kính vỡ** ở 6.00s.

## Bước 5. Xem vì sao mô hình báo

Nhấn **Enter** để vào bảng cảnh báo rồi nhấn **N**.

![Dòng thời gian của một cảnh báo kính vỡ](../../images/vi/timeline.png)

1. Dạng sóng của bản ghi và vị trí của cảnh báo.
2. Môi trường và mô hình đã báo.
3. Nhấn **Space** để nghe lại đoạn âm thanh.

Phần giữa hộp ghi điểm của từng cửa sổ 2 giây và ngưỡng. Nhấn **Esc** để đóng.

## Bước 6. Chuẩn bị một thư mục âm thanh để test

Các bước bên dưới dùng thư mục `am-thanh` với ba mẫu có sẵn. Làm đúng như sau để có cùng kết quả với tài liệu.

1. Từ thư mục gốc của kho mã nguồn, tạo thư mục và chép mẫu.

Linux và WSL 2:

```bash
mkdir am-thanh
cp src/rsed/resources/samples/*.mp3 am-thanh/
```

Windows PowerShell:

```powershell
mkdir am-thanh
copy src\rsed\resources\samples\*.mp3 am-thanh
```

2. Tạo tệp `am-thanh/glass_break.json` với nội dung sau. `start` và `end` tính bằng giây.

```json
{"events": [{"hazard": "glass_break", "start": 4.5, "end": 7}]}
```

Để test âm thanh của bạn, đặt thêm tệp vào thư mục này. Để chấm điểm một tệp, tạo tệp nhãn JSON cùng tên ở bên cạnh, giống `glass_break.json` và `glass_break.mp3`.

- `hazard` là mã của loại âm thanh.
- `start` và `end` là giây bắt đầu và giây kết thúc của âm thanh đó, tính từ đầu tệp.
- Với tệp không có âm thanh cần báo, ghi `{"events": []}`.

Trang [Tệp nhãn](../6-reference/3-label-files.md) ghi mọi quy tắc, bốn cách tạo tệp nhãn và cách sửa lỗi.

Các nhãn dùng được là `explosion`, `glass_break`, `scream`, `alarm`, `baby_cry`, `siren`, `dog_bark` và `adult_cry`. Tệp không có nhãn vẫn chạy được, nhưng chỉ cho biết số cảnh báo.

## Làm gì tiếp theo

- Để chạy âm thanh của bạn, đọc [Làm việc với bản ghi](../2-app/1-recordings.md).
- Để chấm điểm thư mục `am-thanh`, đọc [Chấm điểm một thư mục âm thanh](../2-app/3-score-a-folder.md).
- Để đưa mô hình lên bo, đọc [Chuẩn bị ESP32-S3](../4-esp32/1-prepare-the-board.md).

---

**Trang trước:** [Cài đặt RSED](2-installation.md) · **Trang tiếp theo:** [Làm việc với bản ghi](../2-app/1-recordings.md)
