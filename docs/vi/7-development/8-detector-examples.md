# Ví dụ về bộ phát hiện

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 8 trên 10 · [English](../../en/7-development/8-detector-examples.md)

Dùng âm thanh có sẵn để xem cảnh báo nằm ở đâu trên dòng thời gian. Bạn có thể chỉ nhập các sự kiện tham chiếu, hoặc chạy một trong các bộ phát hiện bên dưới.

## Chuẩn bị bản ghi một lần

Cài [RSED Desktop](../1-get-started/2-installation.md). Chạy mọi lệnh từ thư mục `examples/detectors` hoặc từ một bản sao riêng của thư mục đó. Giữ nguyên thư mục làm việc để các lệnh dùng chung `results/demo`. Nếu `rsed` không nằm trong PATH, dùng đường dẫn tuyệt đối đến tệp chạy trong môi trường Desktop.

```text
rsed real-life prepare fixtures/tones.wav --store demo --parts 1
```

[Bản ghi](../../../examples/detectors/fixtures/tones.wav) có hai âm liên tiếp. Phần còn lại im lặng. Script tạo dữ liệu cung cấp [nhãn sự kiện](../../../examples/detectors/fixtures/labels.json) và [dự đoán tham chiếu](../../../examples/detectors/fixtures/expected.json). Mốc cảnh báo nằm ở cuối mỗi phép đo.

| Âm | Khoảng thời gian | Cảnh báo |
|---|---|---|
| 500 Hz | 0,25–0,50 s | 0,50 s |
| 1.000 Hz | 0,50–0,75 s | 0,75 s |

## Xem sự kiện mà không cài mô hình

```text
rsed real-life import-results tones fixtures/expected.json --store demo
rsed tui --store demo
```

Nhấn **3**, chọn **tones**, rồi nhấn **K** và **Enter**. Đối chiếu hai mốc với bảng trên. Nhấn **W** để xem phổ. Thoát app trước khi tiếp tục trong cùng terminal.

Với các bản ghi khác, xem [định dạng kết quả](../6-reference/5-result-files.md). Nếu bạn dùng bản sao riêng của thư mục, đọc [tài liệu trên GitHub](https://github.com/abcdef54/realtime-sound-event-detection/tree/main/docs).

## Chạy TFLite và Strix

Ví dụ TFLite đo đỉnh của dạng sóng. Strix nhận ra loại âm thanh. Cả hai lệnh dùng bản ghi đã chuẩn bị ở trên.

```text
rsed detectors install peaks_tflite.zip
rsed detectors peaks_tflite --test
rsed real-life run tones --model peaks_tflite --store demo
rsed real-life run tones --model strix_4.0 --store demo
```

Mô hình TFLite 16 kHz phát hiện đỉnh dương và đỉnh âm. Với bản ghi này, bạn sẽ thấy cả hai lớp. [Cách tạo các mô hình](../../../examples/detectors/build_examples.py) cũng có bản ONNX tương đương. Cài ONNX Runtime trước khi dùng `peaks_onnx.zip`.

## Chạy bộ phát hiện bằng Python

Đọc [mã](../../../examples/detectors/tone_pair/adapter.py) và [manifest](../../../examples/detectors/tone_pair/manifest.json) trước khi cho phép chạy. Adapter đo hai biên độ Fourier ở 8 kHz trong cửa sổ 250 ms. Phụ thuộc duy nhất là NumPy. Trình thông dịch riêng tách phiên bản của các gói Python. **Mã được cho phép chạy với quyền của tài khoản của bạn.**

```text
rsed detectors validate tone_pair
rsed detectors install tone_pair
```

Trên Linux hoặc WSL, dùng các lệnh sau.

```sh
python3 -m venv .tone-env
.tone-env/bin/python -m pip install "numpy>=1.24"
rsed detectors tone_pair --trust-python .tone-env/bin/python
```

Trên Windows, dùng PowerShell.

```powershell
py -3.12 -m venv .tone-env
.\.tone-env\Scripts\python.exe -m pip install "numpy>=1.24"
rsed detectors tone_pair --trust-python .\.tone-env\Scripts\python.exe
```

Sau đó chạy các lệnh này trên mọi hệ điều hành.

```text
rsed detectors tone_pair --test --json
rsed real-life run tones --model tone_pair --store demo
rsed tui --store demo --model tone_pair
```

Nhấn **3**, **K**, rồi **B** trong hộp kết quả đã lưu. Dùng phím mũi tên để chuyển giữa các sự kiện và **P** để lần lượt xem các lần chạy ở cùng một mốc. Nếu bạn đã nhập dữ liệu tham chiếu, hai mốc đó trùng với kết quả của Python. Strix báo các loại âm nguy hiểm còn mô hình dạng sóng báo các đỉnh. Hai bộ nhãn khác nhau, nên không thể so trực tiếp độ chính xác trên các nhãn này.

## Huấn luyện một bộ phát hiện nhỏ

`make_beeps.py` tạo một thư mục có nhãn để tập. [`train_waveform.py`](../../../examples/detectors/train_waveform.py) huấn luyện một mô hình TFLite nhỏ trên một thư mục có nhãn và ghi ra gói mô hình. Script cần hai cấu hình `desktop` và `export` trên Linux hoặc WSL.

```text
python make_beeps.py
python train_waveform.py beeps/train --id beeps --out my_beeps.zip
```

`beeps.zip` là kết quả của hai lệnh này. [Hướng dẫn tạo mô hình riêng](../5-custom-detectors/1-choose-a-way.md) giải thích từng bước.

## Dọn dẹp

Dùng `rsed detectors tone_pair --revoke` để thu hồi quyền chạy. `rsed detectors remove tone_pair` và `rsed detectors remove peaks_tflite` gỡ các bản đã cài và giữ mọi kết quả đã lưu.

## Chạy lại kiểm tra tương thích

Giữ môi trường Python của ví dụ trước. Chạy [verify.py](../../../examples/detectors/verify.py) bằng Python của môi trường **desktop**. Đưa trình thông dịch riêng ở trên vào `--trust-python`. Tùy chọn này cho phép chạy mã Python đi kèm trong bài kiểm tra, với một nơi lưu mô hình tạm.

```sh
python verify.py --trust-python .tone-env/bin/python
```

Trên Windows, dùng `python verify.py --trust-python .\.tone-env\Scripts\python.exe`. Script kiểm tra việc tìm mô hình, suy luận, dữ liệu xem lại, cách khớp từng khoảng một, lỗi thiếu phần mềm chạy tùy chọn, CSV và việc gỡ. Kết quả mong đợi là hai lần khớp đúng và không có cảnh báo thừa từ bộ phát hiện âm. Đây là bài kiểm tra tích hợp với âm tổng hợp. Bài này không ước lượng độ chính xác trong thực tế.

Để đổi ví dụ, sửa adapter hoặc phần tạo tín hiệu, rồi chạy [build_fixture.py](../../../examples/detectors/build_fixture.py) để cập nhật mã kiểm và tệp tham chiếu. [Trang adapter Python](3-python-adapters.md) mô tả giao diện của adapter và cách gỡ lỗi.

---

**Trang trước:** [Firmware thử Waveform v1](7-waveform-firmware.md) · **Trang tiếp theo:** [Chạy INT8 nhanh hơn trên x86](9-int8-on-x86.md)
