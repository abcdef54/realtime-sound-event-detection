# Huấn luyện một mô hình nhỏ

[Tài liệu](../README.md) › Phần 5. Mô hình riêng › Trang 2 trên 6 · [English](../../en/5-custom-detectors/2-train-a-model.md)

Cách này dùng [`train_waveform.py`](../../../examples/detectors/train_waveform.py). Script đọc thư mục âm thanh có nhãn, huấn luyện một mạng nhỏ bằng TensorFlow và ghi ra gói ZIP.

Nếu bạn muốn thử phần còn lại trước khi huấn luyện, dùng gói [`examples/detectors/beeps.zip`](../../../examples/detectors/beeps.zip) và chuyển đến [phần cài đặt gói](5-install-and-use.md#cài-và-kiểm-tra-gói).

## Bước 1. Cài công cụ huấn luyện

Dùng Linux hoặc WSL 2. Lệnh này tải thêm TensorFlow và PyTorch, nên cần vài GB dung lượng.

```bash
uv sync --locked --python 3.12 --extra desktop --extra export
source .venv/bin/activate
```

## Bước 2. Chuẩn bị dữ liệu

Tạo bộ dữ liệu mẫu. Script ghi 40 tệp vào `beeps/train` và 12 tệp vào `beeps/test`. Mỗi tệp dài 4 giây và có nhãn `low_beep`, nhãn `high_beep` hoặc chỉ có tiếng ồn.

```bash
python examples/detectors/make_beeps.py
```

Với dữ liệu của bạn, làm theo trang [Tệp nhãn](../6-reference/3-label-files.md) và các điểm sau.

- Tách thư mục huấn luyện và thư mục kiểm tra. Đặt các đoạn cắt từ cùng một bản thu vào cùng một thư mục.
- Đặt tên `hazard` theo âm thanh của bạn. Mỗi tên khác nhau trở thành một nhãn của mô hình.
- Thêm nhiều tệp `{"events": []}` chứa âm thanh nền ở nơi sử dụng thật. Nếu thiếu, mô hình sẽ báo sai nhiều.

## Bước 3. Huấn luyện

```bash
python examples/detectors/train_waveform.py beeps/train --id beeps --out beeps.zip
```

```text
224 training windows, 56 check windows
high_beep: found 4/4, false 0/52
low_beep: found 8/8, false 0/48
Saved beeps.zip  106 kB
```

Script giữ lại một phần năm số tệp để kiểm tra. Với mỗi nhãn, `found` là số cửa sổ có âm thanh được tìm thấy. `false` là số cửa sổ báo sai.

TensorFlow in thêm vài dòng cảnh báo về CUDA. Bạn có thể bỏ qua các dòng này.

| Tùy chọn | Ý nghĩa |
|---|---|
| `--id` | Mã của mô hình trong RSED. Dùng chữ thường, số, `_`, `-` và `.` |
| `--epochs` | Số lượt huấn luyện. Mặc định 40 |
| `--threshold` | Ngưỡng báo từ 0 đến 1. Mặc định 0.5. Tăng để giảm báo sai |

Mô hình này xử lý cửa sổ 1 giây ở 16 kHz. Để thay đổi kiến trúc, sửa hàm `network` trong script. Đây là điểm bắt đầu, chưa phải mô hình đã tối ưu. Tiếp tục ở [phần cài đặt gói](5-install-and-use.md#cài-và-kiểm-tra-gói).

---

**Trang trước:** [Chọn cách tạo mô hình](1-choose-a-way.md) · **Trang tiếp theo:** [Đóng gói mô hình có sẵn](3-package-a-model.md)
