# Hướng dẫn test mô hình trên máy tính

[English](../en/test-on-computer.md)

Làm theo trang này để chạy mô hình phát hiện âm thanh trên máy tính của bạn, kiểm tra kết quả và chấm điểm trên âm thanh của bạn. Bạn không cần ESP32.

Có ba cách làm. Cả ba dùng chung một mô hình và cho cùng kết quả.

| Cách | Phù hợp khi |
|---|---|
| [A. Dùng app](#a-dùng-app) | Bạn muốn xem, nghe và so sánh kết quả trên màn hình |
| [B. Dùng lệnh `rsed`](#b-dùng-lệnh-rsed) | Bạn muốn chạy nhiều tệp hoặc viết script |
| [C. Dùng Python API](#c-dùng-python-api) | Bạn muốn gọi mô hình từ chương trình của mình |

Để chạy mô hình trên bo mạch, đọc [hướng dẫn ESP32-S3](esp32-s3.md). Để hiểu mã nguồn, đọc [cấu trúc mã nguồn](source-structure.md).

## Cài đặt

Mô hình đã nằm sẵn trong kho mã nguồn. Bạn không cần GPU.

### Windows 10 và 11

1. Cài [Git](https://git-scm.com/downloads) và [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Cài [MSYS2](https://www.msys2.org/). Mở cửa sổ **MSYS2 UCRT64** và chạy `pacman -S mingw-w64-ucrt-x86_64-gcc`.
3. Để nghe lại âm thanh và dùng mic, cài [FFmpeg](https://ffmpeg.org/download.html). Thêm thư mục chứa `ffmpeg.exe`, `ffprobe.exe` và `ffplay.exe` vào PATH.
4. Mở PowerShell và chạy các lệnh sau.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\Activate.ps1
```

Nếu PowerShell chặn `Activate.ps1`, bỏ qua dòng đó và gõ `.\.venv\Scripts\rsed.exe` thay cho `rsed` trong mọi lệnh bên dưới.

### Linux và WSL 2

1. Cài [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Trên Ubuntu, chạy `sudo apt install git build-essential ffmpeg`.
3. Chạy các lệnh sau.

```bash
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
```

### Kiểm tra bản cài

Chạy mô hình trên mẫu kính vỡ dài 10 giây có sẵn.

```text
rsed detect --sample glass_break
```

Bạn sẽ thấy một cảnh báo kính vỡ ở giây thứ 6 cho mỗi môi trường. Thời gian chạy và bộ nhớ ở dòng đầu khác nhau trên từng máy.

```text
181.6 ms  ·  RTF 0.018  ·  RSS 50.7 MiB
Strix 4.0 (int8)  10.00 s
home  1 alert(s)
  6.00 s  glass_break
hospital  1 alert(s)
  6.00 s  glass_break
```

`home` là môi trường yên tĩnh. `hospital` là nơi đông người. Hai môi trường dùng chung mô hình và khác nhau ở ngưỡng cảnh báo. RTF là thời gian xử lý chia cho độ dài âm thanh. RTF dưới 1 nghĩa là máy xử lý nhanh hơn thời gian thực.

### Chuẩn bị một thư mục âm thanh để test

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

[Trang định dạng nhãn](label-format.md) ghi mọi quy tắc, bốn cách tạo tệp nhãn và cách sửa lỗi.

Các nhãn dùng được là `explosion`, `glass_break`, `scream`, `alarm`, `baby_cry`, `siren`, `dog_bark` và `adult_cry`. Tệp không có nhãn vẫn chạy được, nhưng chỉ cho biết số cảnh báo.

## A. Dùng app

Mở app bằng lệnh sau.

```text
rsed tui --lang vi
```

Trong mỗi hình, số trong vòng tròn đỏ ứng với số trong phần giải thích. Các hình dùng mic mô phỏng. Bạn có thể dùng phím ghi trên nút hoặc bấm chuột.

### Bước 1. Làm quen với trang chủ

![Trang chủ của app, có thanh tab, nút Chạy mẫu và nút Kiểm tra](../images/vi/home.png)

1. Tám tab của app. Nhấn phím từ **1** đến **8** để chuyển tab.
2. **S Chạy mẫu** chạy mô hình trên mẫu kính vỡ.
3. **Ctrl+R Kiểm tra** thử các chức năng chính của app.
4. Dòng cuối màn hình luôn ghi các phím dùng được ở trang hiện tại.

### Bước 2. Kiểm tra app

Nhấn **Ctrl+R** và chờ vài giây.

![Hộp kết quả kiểm tra với dấu đạt ở từng dòng](../images/vi/doctor.png)

1. Dấu ✓ là đạt. Dấu ✗ là lỗi. Dòng ESP32 có dấu ○ nếu bạn chưa cắm bo.
2. Nhấn **Esc** để đóng.

### Bước 3. Chọn mô hình

Nhấn **2**. Dùng phím mũi tên để chọn một dòng rồi nhấn **Enter**.

![Tab Mô hình với tám mô hình có sẵn](../images/vi/detectors.png)

1. Tab **2 Mô hình**.
2. Dấu ● chỉ mô hình đang dùng. Mặc định là `strix_4.0`.
3. Phần này cho biết các loại âm thanh mà mô hình nhận ra.

### Bước 4. Chạy mẫu có sẵn

Nhấn **1** rồi nhấn **S**. Sau khi chạy xong, nhấn **3** để mở tab **Bản ghi**.

![Tab Bản ghi sau khi chạy mẫu kính vỡ](../images/vi/sample-result.png)

1. Bản ghi đang chọn. Dấu ✓ ở cột **PC** nghĩa là đã có kết quả.
2. **R Chạy trên PC** chạy mô hình cho bản ghi đang chọn.
3. Mỗi dòng là một cảnh báo, gồm thời điểm, môi trường và loại âm thanh. Với mẫu này, bạn sẽ thấy **Kính vỡ** ở 6.00s.

### Bước 5. Xem vì sao mô hình báo

Nhấn **Enter** để vào bảng cảnh báo rồi nhấn **N**.

![Dòng thời gian của một cảnh báo kính vỡ](../images/vi/timeline.png)

1. Dạng sóng của bản ghi và vị trí của cảnh báo.
2. Môi trường và mô hình đã báo.
3. Nhấn **Space** để nghe lại đoạn âm thanh.

Phần giữa hộp ghi điểm của từng cửa sổ 2 giây và ngưỡng. Nhấn **Esc** để đóng.

### Bước 6. Thêm âm thanh của bạn

Ở tab **3**, nhấn **A**.

![Hộp thêm tệp âm thanh với một tệp đã chọn](../images/vi/add-files.png)

1. Dán đường dẫn của tệp hoặc thư mục vào đây. Bạn cũng có thể nhấn **↓** để duyệt.
2. Nhấn **Space** để chọn một hoặc nhiều tệp.
3. Nhấn **Ctrl+Enter** hoặc bấm **Thêm** để đưa các tệp đã chọn vào tab **Bản ghi**.
4. **Thêm thư mục** lấy mọi tệp trong thư mục đang mở.

Sau đó chọn bản ghi mới và nhấn **R** để chạy, giống bước 4.

### Bước 7. Chọn thư mục để chấm điểm

Dùng bước này khi bạn có nhiều tệp. Để có recall, precision và F1, ít nhất một tệp phải có [tệp nhãn JSON](label-format.md) đi kèm. Nếu không có nhãn, app chỉ cho biết số cảnh báo và tốc độ. App chạy cả thư mục mà không chép âm thanh vào tab **Bản ghi**. Nhấn **4** rồi nhấn **D**.

![Hộp chọn thư mục dữ liệu âm thanh](../images/vi/add-folder.png)

1. Dán đường dẫn thư mục và nhấn **Enter**.
2. Kiểm tra thư mục đang mở.
3. Bấm **Chọn thư mục này**.

### Bước 8. Chọn mô hình cần chấm

Chọn dòng của thư mục và nhấn **Enter**.

![Danh sách mô hình cho lần đánh giá](../images/vi/score-detector.png)

1. Chọn mô hình rồi nhấn **Enter**.

### Bước 9. Chạy trên PC

![Hộp xác nhận ghi số tệp có nhãn và nút Chạy trên PC](../images/vi/score-run.png)

1. Số tệp có nhãn. App chỉ tính điểm trên các tệp này.
2. Bấm **Chạy trên PC**.

### Bước 10. Đọc điểm

![Bảng điểm của thư mục am-thanh](../images/vi/score-table.png)

1. Bộ dữ liệu vừa chạy.
2. **Ctrl+D** thêm một thư mục khác.
3. Điểm của lần chạy. Xem [cách đọc điểm](#đọc-điểm-đúng-cách).
4. Tổng thời lượng, số cảnh báo, tốc độ và số tệp có nhãn.

App lưu mỗi lần chạy. Nhấn **H** để xem lại các lần chạy cũ. [Trang nơi lưu kết quả](saved-files.md) ghi rõ từng tệp được lưu.

### Bước 11. Chọn hai mô hình để so sánh

Tab **So sánh** cho biết mô hình B bắt thêm hoặc bỏ sót gì so với mô hình A. Bạn chỉ cần các bản ghi ở tab 3. Nếu chưa có bản ghi, app dùng ba mẫu có sẵn.

Các hình từ bước 11 đến bước 13 dùng một dự án mới với ba mẫu đó. Số liệu của bạn sẽ khác nếu tab 3 có các bản ghi khác.

Nhấn **7**.

![Tab So sánh với các nút chọn A, B, môi trường và nút So sánh](../images/vi/compare-open.png)

1. Tab **7 So sánh**.
2. Nhấn **A** để chọn mô hình làm mốc.
3. Nhấn **B** để chọn mô hình cần thử.
4. Nhấn **P** để đổi môi trường.
5. Nhấn **R** để so sánh.

Khi nhấn **A** hoặc **B**, app mở danh sách mô hình và các kết quả đã lưu.

![Danh sách mô hình để làm mốc so sánh](../images/vi/compare-choose.png)

1. Chọn một dòng rồi nhấn **Enter**. Ví dụ này dùng `tyto_3.6` làm A và `strix_4.0` làm B.

Nếu một mô hình chưa chạy trên các bản ghi, app hỏi trước khi chạy.

![Hộp hỏi chạy các bản ghi còn thiếu](../images/vi/compare-run.png)

1. Hai mô hình và số bản ghi.
2. Bấm **Chạy và so sánh**.

### Bước 12. Đọc kết quả so sánh

![Kết quả so sánh tyto_3.6 với strix_4.0 trên ba mẫu](../images/vi/compare-result.png)

1. Điểm của A, điểm của B và chênh lệch. Chênh lệch là B trừ A. Số dương nghĩa là B cao hơn.
2. Số bản ghi và số thay đổi.
3. Mỗi dòng là một thay đổi. **Mới phát hiện** nghĩa là B bắt được còn A bỏ sót. **Mới bỏ sót** là ngược lại. Hai cột cuối ghi giây mà A và B báo.
4. **F Bộ lọc** chỉ hiện một loại thay đổi.
5. **X Xuất tệp** lưu kết quả thành CSV và JSON.

Nhấn **I** để xem điểm của từng loại âm thanh.

![Bảng điểm theo loại âm của hai mô hình](../images/vi/compare-sounds.png)

1. Với kính vỡ, A tìm được 0% và B tìm được 100% số sự kiện. Dấu gạch nghĩa là không có dữ liệu để tính.

Ba mẫu này chỉ để làm quen với màn hình. Đừng kết luận về hai mô hình từ ba sự kiện.

### Bước 13. Nghe chỗ hai mô hình khác nhau

Chọn một dòng rồi nhấn **Enter**.

![Dòng thời gian với nhãn gốc, kết quả của A và kết quả của B](../images/vi/compare-listen.png)

1. Dạng sóng, nhãn gốc, kết quả của A và kết quả của B trên cùng một trục thời gian.
2. Nhấn **Space** để nghe quanh mốc đang chọn.
3. Nhấn **A** để nghe lúc A báo. Nút này mờ khi A không báo.
4. Nhấn **B** để nghe lúc B báo.

Nhấn **→** để sang thay đổi tiếp theo. Nhấn **Esc** để đóng.

### Bước 14. So điểm của một thư mục

Dùng bước này khi bạn đã chấm hai mô hình trên cùng một thư mục, theo các bước 7 đến 10. Ở tab 7, nhấn **F5** rồi nhấn **S**.

![Tab So sánh với hai lần chấm của thư mục am-thanh](../images/vi/compare-folders.png)

1. **S** đổi giữa bản ghi và điểm đã lưu. Khi nút ghi **Dùng bản ghi**, bạn đang so điểm đã lưu.
2. Nhấn **A** để chọn lần chấm thứ nhất.
3. Nhấn **B** để chọn lần chấm thứ hai.
4. Nhấn **R** để so sánh.

Hai lần chấm phải dùng cùng âm thanh và cùng nhãn. Cách này chỉ so tổng điểm. Để nghe từng thay đổi, thêm tệp vào tab 3 và làm theo bước 11.

[Trang so sánh mô hình](comparing-detectors.md) giải thích các phím còn lại và cách tính điểm.

### Bước 15. Test trực tiếp bằng mic

Cắm mic và nhấn **6**.

![Tab Thu âm với ba lựa chọn và nút Bắt đầu thu](../images/vi/listen-setup.png)

1. **Nghe từ** chọn mic.
2. **Chạy ở** chọn nơi chạy mô hình. Chọn **PC**.
3. **Lưu** chọn phần âm thanh cần giữ. Để nghe nhiều giờ, chọn **Chỉ quanh cảnh báo**.
4. **R Bắt đầu thu** bắt đầu nghe.
5. **Ctrl+N Báo cho tôi** chọn cách báo.

### Bước 16. Chọn cách báo

Nhấn **Ctrl+N**. Bỏ qua bước này nếu bạn giữ cài đặt mặc định.

![Hộp Báo cho tôi với môi trường, loại âm và cách báo](../images/vi/listen-alerts.png)

1. Môi trường dùng để báo.
2. Nhấn **Space** để bật hoặc tắt từng loại âm thanh.
3. Chọn tiếng báo, thông báo trên máy tính, hoặc cả hai.
4. **Thử** phát một cảnh báo mẫu.
5. **Lưu** giữ lại lựa chọn.

### Bước 17. Nghe và xem cảnh báo

Nhấn **R**, rồi tạo một âm thanh mà mô hình nhận ra. Bạn có thể phát một tệp mẫu gần mic.

![Tab Thu âm khi đang nghe và vừa có cảnh báo kính vỡ](../images/vi/listen-running.png)

1. Âm lượng. Nếu thanh này luôn ghi **Im lặng**, hãy kiểm tra mic.
2. Kết quả của cửa sổ 2 giây gần nhất.
3. Các cảnh báo mới nhất.
4. Nhấn **Esc** để dừng.

### Bước 18. Mở log cảnh báo

Nhấn **Ctrl+E**.

![Log cảnh báo với một dòng kính vỡ](../images/vi/listen-log.png)

1. Mỗi dòng là một cảnh báo. Dấu ✓ nghĩa là có âm thanh đi kèm.
2. Nhấn **Enter** để mở bản ghi của cảnh báo đó.
3. **Mở thư mục** mở nơi chứa `alerts.csv`.

## B. Dùng lệnh `rsed`

Chạy các lệnh trong terminal đã kích hoạt môi trường ở phần cài đặt. Thêm `--help` sau một lệnh để xem mọi tùy chọn.

### Bước 1. Xem các mô hình

```text
rsed detectors
```

```text
Detector ID          Backbone  Features  Profiles
bubo_3.5             mn05           263  home, hospital
strix_3.5            mn04           215  home, hospital
strix_3.6            mn04           221  home, hospital
strix_3.7_quiet      mn04           223  home
strix_3.8            mn04           221  home, hospital
strix_4.0            mn04           221  home, hospital  (default)
tyto_3.5             mn02           118  home, hospital
tyto_3.6             mn02            54  home, hospital
```

### Bước 2. Test một tệp

```text
rsed detect am-thanh/glass_break.mp3
rsed detect am-thanh/glass_break.mp3 --model tyto_3.6
```

Lệnh này không lưu gì. Thêm `--json` để lấy điểm của từng cửa sổ. Để giữ kết quả, ghi phần in ra vào một tệp.

```bash
rsed detect am-thanh/glass_break.mp3 --json > ket-qua.json
```

### Bước 3. Chấm điểm một thư mục

```text
rsed benchmark run am-thanh
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  5 alerts, 600.0 per hour  ·  found 1/1 events  ·  precision 100%
```

`found 1/1 events` nghĩa là mô hình tìm được 1 trên 1 sự kiện có nhãn. Kết quả cũng hiện ở tab 4 của app. Chạy `rsed benchmark list` để xem lại các lần chạy. RSED lưu mỗi lần chạy thành một tệp trong `benchmarks/datasets/` của [thư mục dự án](saved-files.md).

### Bước 4. Lưu bản ghi và xem trên trình duyệt

1. Đưa mẫu kính vỡ và nhãn của mẫu vào RSED.

```text
rsed real-life prepare --sample glass_break --parts 1
```

Với tệp của bạn, thay `--sample glass_break` bằng đường dẫn tệp. Lệnh in ra thư mục của bản ghi. Tên thư mục cuối là mã bản ghi, dùng trong các lệnh sau.

2. Chạy mô hình và lưu kết quả.

```text
rsed real-life run glass_break
```

```text
glass_break: home 1 alerts, hospital 1 alerts
```

3. Mở trang nghe và gắn nhãn. Mở địa chỉ mà lệnh in ra trong trình duyệt. Nhấn **Ctrl+C** trong terminal để dừng.

```text
rsed review real-life
```

### Bước 5. Chấm điểm và so sánh trên các bản ghi đã lưu

Mẫu có sẵn đã có nhãn. Với tệp của bạn, gắn nhãn các sự kiện ở bước 4 trước khi chấm điểm.

```text
rsed real-life eval
rsed real-life run glass_break --model tyto_3.6
rsed real-life compare strix_4.0 tyto_3.6
```

Lệnh `compare` lấy mô hình đầu làm A và mô hình sau làm B, giống [tab So sánh](#bước-11-chọn-hai-mô-hình-để-so-sánh). Lệnh in recall, precision và F1 của hai mô hình trên cùng bản ghi. Dòng cuối là thư mục chứa kết quả.

```text
rsed real-life compare --list-runs
rsed real-life compare strix_4.0 tyto_3.6 --profile hospital --export
```

Lệnh đầu liệt kê các kết quả so sánh được. `--export` ghi thêm tệp CSV và JSON.

### Bước 6. Test trực tiếp bằng mic

```text
rsed listen --list
rsed listen --mic 1 --save alerts
```

Lệnh đầu in danh sách mic. Lệnh sau nghe từ mic số 1 và giữ âm thanh quanh mỗi cảnh báo. Mỗi cảnh báo hiện thành một dòng.

```text
21:41:41  glass_break  (3 s)
```

Nhấn **Ctrl+C** để dừng. Để dừng sau 60 giây, thêm `--seconds 60`. Để tắt báo chó sủa, thêm `--mute dog_bark`.

## C. Dùng Python API

Lưu mỗi ví dụ thành một tệp `.py` và chạy bằng `python` trong môi trường đã kích hoạt.

### Bước 1. Chạy mô hình trên một tệp

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("am-thanh/glass_break.mp3", rate))
	result = detector.predict(Audio(pcm, rate))

for event in result.events:
	print(event.profile, event.label, event.alert_s)
```

```text
home glass_break 6.0
hospital glass_break 6.0
```

`load_audio` đổi tệp sang mono ở tần số mà mô hình cần. `alert_s` là giây mà cảnh báo xuất hiện. `start_s` và `end_s` là khoảng thời gian của sự kiện.

### Bước 2. Xử lý âm thanh đến từng đoạn

Dùng cách này khi chương trình của bạn nhận âm thanh liên tục. Ví dụ gửi từng đoạn nửa giây.

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector, closing(detector.open_stream()) as stream:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("am-thanh/glass_break.mp3", rate))
	for start in range(0, len(pcm), rate // 2):
		update = stream.push(Audio(pcm[start:start + rate // 2], rate))
		for window in update.windows:
			if window.onset:
				print(window.profile, f"{window.end_s:.0f} s", window.fired)
	stream.finish()
```

```text
home 6 s ('glass_break',)
hospital 6 s ('glass_break',)
```

`window.onset` là `True` khi một cảnh báo mới bắt đầu. `window.fired` chứa các âm thanh đang được báo.

### Bước 3. Chấm điểm một thư mục

```python
from pathlib import Path

from rsed.recordings import RecordingStore
from rsed.recordings.benchmarks import METRICS, unpack
from rsed.recordings.dataset import scan
from rsed.recordings.dataset_runs import run_dataset

store = RecordingStore.named("thu_nghiem")
dataset = scan(Path("am-thanh"))[0]
run = run_dataset(store, dataset, "strix_4.0")
for profile, score in unpack(run.benchmark)[METRICS[0]].items():
	print(profile, f"{score.hits}/{score.events}", score.precision, f"{run.rate(profile):.1f} cảnh báo mỗi giờ")
```

```text
home 1/1 1.0 480.0 cảnh báo mỗi giờ
hospital 1/1 1.0 600.0 cảnh báo mỗi giờ
```

Kết quả nằm trong không gian làm việc `thu_nghiem`. Để xem trong app, chạy `rsed tui --store thu_nghiem`.

### Bước 4. Nghe từ mic

```python
from threading import Event

from rsed.reallife import live
from rsed.reallife.microphone import microphones
from rsed.recordings import RecordingStore

stop, new = Event(), live.NewSounds()

def update(seconds, peak, windows):
	for window in windows:
		if sounds := new(window, "home"):
			print(f"{window.end:.0f} s", ", ".join(sounds))
	if seconds >= 20:
		stop.set()
	return []

mic = microphones()[0]
live.record(RecordingStore.named(), "strix_4.0", mic, stop, Event(), update, print, keep="none")
```

Chương trình nghe 20 giây và in mỗi âm thanh mới. `keep="none"` nghĩa là không lưu âm thanh.

`rsed.sdk` là phần API ổn định. Các phần còn lại, ví dụ `rsed.reallife`, có thể đổi giữa các phiên bản. Để tạo mô hình của bạn, đọc [hướng dẫn tạo mô hình riêng](custom-detector.md). [Trang SDK](detector-api.md) mô tả đầy đủ các kiểu dữ liệu.

## Kết quả được lưu ở đâu

Cả ba cách lưu vào thư mục dự án. Mặc định là `RSED/Default` trong thư mục người dùng. Chạy `rsed workspace current` để xem đường dẫn.

| Thao tác | Nơi lưu trong thư mục dự án |
|---|---|
| `rsed detect` | Không lưu |
| Chạy mô hình trên bản ghi | `predictions/` |
| Chấm điểm thư mục | `benchmarks/datasets/` |
| So sánh | `comparisons/` |
| Nghe bằng mic | `alerts.csv` và `recordings/` |

[Trang nơi lưu kết quả](saved-files.md) có danh sách đầy đủ, gồm tệp xuất ra, cách xem lại và cách xóa.

## Đọc điểm đúng cách

| Số đo | Trả lời câu hỏi | Tốt hơn khi |
|---|---|---|
| Recall | Trong các sự kiện có nhãn, mô hình tìm được bao nhiêu? | Cao |
| Precision | Trong các cảnh báo trên tệp có nhãn, bao nhiêu là đúng? | Cao |
| F1 | Recall và precision cân bằng ra sao? | Cao |
| Cảnh báo mỗi giờ | App sẽ báo bao nhiêu lần trong một giờ, tính cả báo đúng? | Thấp trên âm thanh nền |

- Một lần test ngắn không nói lên độ chính xác. Ví dụ trên có 4 cảnh báo trong 30 giây vì mỗi tệp đều chứa một âm thanh cần báo. Vì vậy số 480 cảnh báo mỗi giờ không phải là tỷ lệ báo nhầm.
- Để đo báo nhầm, dùng nhiều giờ âm thanh nền ở nơi bạn sẽ đặt thiết bị.
- So hai mô hình trên cùng thư mục và cùng nhãn.

Điểm của Strix 4.0 trên dữ liệu lớn nằm ở [phần kết quả trong README](README.md#kết-quả-của-strix-40).

## Khi gặp lỗi

| Bạn thấy | Cách xử lý |
|---|---|
| Không tìm thấy lệnh `rsed` | Kích hoạt môi trường lại, hoặc gọi `.venv/bin/rsed` trên Linux và `.\.venv\Scripts\rsed.exe` trên Windows |
| Lỗi biên dịch `_mel` khi cài | Cài trình biên dịch C ở phần cài đặt. Trên Windows, đặt lại `$env:Path` rồi chạy lại `uv sync` |
| Không có mic trong danh sách | Cài FFmpeg và cấp quyền mic cho ứng dụng desktop. Sau đó nhấn **F5** ở tab 6 |
| Không nghe được âm thanh trong app | Kiểm tra `ffplay` bằng lệnh `ffplay -version` |
| `No labeled runs to score` | Bản ghi chưa có nhãn. Gắn nhãn bằng `rsed review real-life` |
| `Unknown annotation class` | Nhãn trong tệp JSON không thuộc mô hình. Dùng đúng [mã nhãn](label-format.md#mã-nhãn) |

## Phần đã thử và chưa thử

Các lệnh và ví dụ Python trong phần B và C đã chạy trên WSL 2 ngày 19 tháng 12 năm 2026. Phần nghe từ mic đã chạy với mic mô phỏng. Các lệnh dành cho Windows chưa được chạy lại trên Windows cho hướng dẫn này.
