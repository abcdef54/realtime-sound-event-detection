# Dùng mô hình từ bên ngoài

[English](../en/detector-packages.md)

Một gói mô tả âm thanh đầu vào, các tệp mô hình và các nhãn âm thanh trong tệp `manifest.json`. RSED chạy [mô hình ONNX và TFLite](#chạy-mô-hình-nhận-dạng-sóng) phù hợp trên CPU. Nếu cần bước xử lý riêng, đọc [trang adapter Python](python-adapters.md). Nếu bạn đã có kết quả dự đoán, hãy [nhập tệp JSON](results.md).

Nếu bạn tạo gói lần đầu, hãy theo [hướng dẫn tạo mô hình riêng](custom-detector.md). Trang này ghi đầy đủ các quy tắc.

## Dùng trong app

1. [Cài RSED Desktop](README.md#bắt-đầu-nhanh), mở `rsed tui` rồi nhấn **2** để mở **Mô hình**.
2. Nhấn **F7**. Dán đường dẫn của tệp ZIP hoặc thư mục rồi nhấn **Enter**, hoặc nhấn **↓** để duyệt. **Enter** mở thư mục và **Backspace** lên thư mục cha.
3. Với tệp ZIP, nhấn **Space** hoặc bấm chuột để chọn, rồi nhấn **Ctrl+Enter** hoặc bấm **Cài ZIP đã chọn**. Với thư mục, mở thư mục chứa `manifest.json` rồi chọn **Cài từ thư mục này**.
4. Chọn mô hình vừa cài và nhấn **Enter**. Nếu dòng đó ghi **Chỉ xem**, gói đã cài nhưng chưa chạy được. Nhấn **Enter** để xem lý do.
5. Nhấn **3**, chọn một bản ghi và nhấn **R**. Chọn một cảnh báo để xem chi tiết. **W** mở trang web và **X** xuất CSV.

Dùng **F6** để chạy hàng loạt. **F5** đọc lại danh sách mô hình sau khi bạn thay đổi bên ngoài app. **F8** hỏi trước khi gỡ một bản đã cài. Kết quả đã lưu vẫn nằm ở **Bản ghi → K**.

Gói nhận dạng sóng xử lý bản ghi trên PC. Dùng [tab 8](desktop.md#8--chuyển-mô-hình) để đổi sang INT8 và tab 4 để thử trên bo với [Waveform v1](esp32-firmware.md#waveform-v1). Để nghe trực tiếp trong app, mô hình phải là bản INT8. Để phát lại trên ESP32, bo phải có firmware phù hợp.

### Chấm điểm các kết quả đã lưu

Ở tab **4**, nhấn **E** rồi nhấn **Enter** để xem điểm theo từng loại âm. Bản ghi cần ít nhất một sự kiện có nhãn khác `other`. Mọi nhãn đó phải thuộc mô hình đang chọn. Khi so sánh, dùng cùng bản ghi và cùng [quy tắc khớp khoảng thời gian](results.md#cách-tính-điểm).

## Dùng lệnh

Dùng tệp ZIP và mã mô hình của bạn, hoặc [tạo gói mẫu chỉ để xem](#tạo-gói-mẫu) trước. Chạy các lệnh trong thư mục chứa `birds.zip`.

```text
rsed detectors validate birds.zip
rsed detectors install birds.zip
rsed detectors
rsed detectors birds --json
```

Lệnh `validate` kiểm tra cấu trúc của gói và mã SHA-256 của từng tệp. Mã này cho biết tệp có khớp với mô tả trong gói hay không. Mã không cho biết ai đã tạo gói và không chứng minh rằng mô hình hoạt động. Lệnh `install` lưu tệp ZIP mà không giải nén, không chạy mã và không cài phụ thuộc. Lệnh liệt kê chỉ đọc manifest.

Chạy `rsed detectors remove birds` để gỡ gói. Tệp ZIP gốc, bản ghi và kết quả đã lưu không thay đổi. Để thay một gói, kiểm tra tệp mới, gỡ mã cũ rồi cài tệp mới. RSED từ chối mã trùng và mã dành cho mô hình có sẵn.

## Chạy mô hình nhận dạng sóng

Kho mã nguồn có [hai gói nhỏ](../../examples/detectors). Hai gói này đo mẫu âm thanh dương lớn nhất và âm lớn nhất trong mỗi cửa sổ. Đây là phép đo tín hiệu, không phải mô hình đã huấn luyện. Cả hai dùng một môi trường tên `studio`. Từ thư mục gốc của kho mã nguồn, chạy ví dụ TFLite bằng bản Desktop. Chỉ chạy mô hình từ nguồn bạn tin cậy.

```text
rsed detectors install examples/detectors/peaks_tflite.zip
rsed detect --sample glass_break --model peaks_tflite --json
```

Phần JSON in ra chứa điểm đỉnh của mẫu. Để lưu kết quả, [chuẩn bị một bản ghi](README.md#chạy-thử-trên-bản-ghi-mẫu) rồi chạy `rsed real-life run glass_break --model peaks_tflite`. Mở **Bản ghi → K** để xem. Mỗi phiên bản của gói có tệp riêng trong `predictions/`. Chạy lại cùng phiên bản sẽ thay tệp đó.

Để chạy trên mọi bản ghi đã chuẩn bị, dùng `rsed real-life run all --model peaks_tflite`. Để chấm điểm một thư mục âm thanh, dùng `rsed benchmark run FOLDER --model peaks_tflite`.

Để chạy gói TFLite `float32` trên ESP32, tạo bản INT8 bằng `rsed detectors convert ID --audio clip.wav`. Sau đó chạy `rsed board install ID_int8`.

Với ví dụ ONNX, thêm `--extra onnx` vào [lệnh cài Desktop](README.md#bắt-đầu-nhanh) và thay `peaks_tflite` bằng `peaks_onnx` trong các lệnh trên. Nếu dùng pip, cài `onnxruntime` vào môi trường của RSED. Phần TFLite dùng `ai-edge-litert` trong cấu hình `lite`. RSED chỉ nạp mô hình khi cần.

### Yêu cầu với mô hình

- Đặt `runtime` là `onnx` hoặc `tflite`. Mô hình phải nằm trọn trong một tệp, có một đầu vào kích thước cố định và một đầu ra. Đặt `preprocessing.type` là `waveform`. Dùng `layout` là `NT` cho [1, số mẫu] hoặc `NTC` cho [1, số mẫu, 1].
- RSED đổi bản ghi sang PCM mono 32 kHz, đổi tần số bằng SoXR HQ sang tần số đã khai báo, rồi áp dụng [cài đặt cửa sổ và phần cuối](detector-api.md#cửa-sổ-và-xử-lý-từng-đoạn). Mỗi mẫu 16 bit có dấu trở thành `(sample / 32768 - mean) / std`. Hai trường tùy chọn `mean` và `std` trong `preprocessing` mặc định là 0 và 1.
- ONNX nhận `float32` và trả về `float32`. TFLite còn nhận `int8` hoặc `uint8` lượng tử hóa theo tensor ở cả hai đầu. RSED dùng scale và zero point của tensor để làm tròn và giới hạn đầu vào, rồi đổi đầu ra số nguyên về điểm.
- Trả về [1, số nhãn] theo thứ tự nhãn trong manifest. Đặt `outputs.type` là `window_scores`, ghi `outputs.score_kind` và đặt một số trong `outputs.thresholds` cho mỗi nhãn, cùng đơn vị với đầu ra. RSED không tự thêm sigmoid hoặc softmax.
- Khai báo `window_scores` trong `capabilities`. Bạn có thể thêm `evidence` và một môi trường. Một sự kiện gồm các cửa sổ liên tiếp đạt ngưỡng của lớp đó. Thời điểm báo là lúc kết thúc cửa sổ đạt ngưỡng đầu tiên. Điểm của sự kiện là giá trị lớn nhất. Nhiều lớp có thể chồng lên nhau.
- [Script tạo ví dụ](../../examples/detectors/build_examples.py) có cấu hình đầy đủ. Ví dụ ONNX dùng `float32` và ví dụ TFLite dùng `int8`. Bạn chỉ cần TensorFlow và ONNX khi muốn tạo lại các ví dụ.

## Tạo gói mẫu

Trong một thư mục trống, lưu đoạn mã sau thành `make_package.py`. Chạy tệp bằng Python của bản cài RSED. Đoạn mã tạo một gói nhỏ với dữ liệu giả, để bạn thử các lệnh trên mà không cần huấn luyện mô hình.

```python
import hashlib
import json
from zipfile import ZipFile

model = b"Example data for testing package installation"
manifest = {
    "manifest_version": 1,
    "api_version": 1,
    "id": "birds",
    "name": "Bird calls",
    "version": "1.0",
    "runtime": "custom",
    "model": "model.bin",
    "artifacts": {"model.bin": hashlib.sha256(model).hexdigest()},
    "audio": {"sample_rate": 16000, "channels": 1},
    "labels": ["chirp", "whistle"],
    "preprocessing": {"type": "none"},
    "outputs": {"type": "events", "score_kind": "raw"},
    "capabilities": [],
}
with ZipFile("birds.zip", "x") as package:
    package.writestr("manifest.json", json.dumps(manifest))
    package.writestr("model.bin", model)
```

## Định dạng của gói

- Đặt `manifest.json` mã hóa UTF-8 ở gốc của gói. Dùng phiên bản 1 cho cả định dạng manifest và API mô hình. Ghi phiên bản riêng cho mô hình của bạn. Mã mô hình bắt đầu bằng chữ thường ASCII hoặc chữ số, gồm chữ thường, chữ số, dấu gạch dưới, dấu gạch ngang và dấu chấm, tối đa 64 ký tự.
- Ghi mọi tệp khác của gói trong `artifacts` kèm mã SHA-256 viết thường. `model` phải là một trong các đường dẫn đó. Dùng đường dẫn tương đối với dấu gạch chéo xuôi và tên tệp ASCII. RSED từ chối liên kết, mục đã mã hóa, đường dẫn trùng và tệp chưa khai báo.
- Ghi `runtime`, tần số lấy mẫu theo Hz, số kênh, các mã lớp theo thứ tự và bước tiền xử lý. Dùng `profiles` nếu mô hình có môi trường. Các mã lớp không được trùng nhau. Các môi trường cũng vậy.
- Với khoảng thời gian của sự kiện, đặt `outputs.type` là `events`. Với điểm của từng cửa sổ, dùng `window_scores`, khai báo khả năng tương ứng và thêm `windowing` với `window_frames`, `hop_frames` và `tail`. Xem [quy ước về cửa sổ](detector-api.md#cửa-sổ-và-xử-lý-từng-đoạn). `score_kind` cho biết điểm là giá trị thô, logit hay xác suất.
- Các khả năng có thể khai báo là `streaming`, `window_scores`, `evidence`, `calibration` và `embedded`. Chúng mô tả những gì mô hình dự định hỗ trợ.
- Các mục trong ZIP phải ở dạng không nén hoặc nén deflate. Tệp ZIP và nội dung sau khi giải nén đều phải trong giới hạn 512 MiB. Gói có tối đa 256 mục và manifest tối đa 256 KiB.

## Nơi lưu

Windows dùng `%LOCALAPPDATA%\rsed\detectors`. Linux và WSL dùng `$XDG_DATA_HOME/rsed/detectors` hoặc `~/.local/share/rsed/detectors`. Đặt `RSED_DETECTOR_DIR` thành một thư mục riêng ghi được để đổi nơi lưu. Hệ thống tệp phải hỗ trợ liên kết cứng, để việc cài đặt tạo ra gói hoàn chỉnh mà không ghi đè gói đã có.
