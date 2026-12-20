# Kiểm thử thay đổi của mô hình

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 4 trên 10 · [English](../../en/7-development/4-tests.md)

Chạy các bước kiểm tra này sau khi bạn sửa một mô hình, SDK hoặc app.

## Kiểm tra một bản cài Desktop mới

Từ một bản sao sạch của kho mã nguồn, chạy các lệnh sau với Python 3.12 và trình biên dịch C. Trên Windows, dùng PowerShell với [cách cài trình biên dịch cho Windows](../1-get-started/2-installation.md#windows-10-và-11).

```sh
uv sync --locked --python 3.12 --extra desktop --no-editable
uv run --no-sync python -I tests/check_desktop_install.py
```

Bài kiểm tra chạy gói đã cài trong một thư mục tạm. Bài này mở app, chấm cả ba mẫu trên CPU, xuất báo cáo ngoại tuyến và nhập điểm vào dự án thứ hai. Khi thành công, lệnh in `Desktop check passed`. Các dự án tạm được xóa khi kiểm tra xong.

## Chạy kiểm thử trên mẫu có sẵn

Dùng [môi trường Full](../1-get-started/2-installation.md#chọn-cấu-hình-cài-đặt-khác) từ thư mục gốc của kho mã nguồn. Các kiểm thử này dùng mẫu có sẵn. Bạn không cần bản ghi nghiên cứu hoặc ESP32-S3.

```text
python -m pytest -q tests/test_detector_api.py tests/test_detector_baseline.py tests/test_builtin_adapter.py
```

[Dữ liệu mẫu](../../../tests/golden/detector_samples.npz) chứa đặc trưng int8 và tài liệu dự đoán cho một giây im lặng, mẫu kính vỡ dài mười giây và chính mẫu đó cắt ngắn 137 mẫu âm thanh. Các [kiểm thử](../../../tests/test_detector_baseline.py) phát lại đặc trưng đã lưu mà không cần bộ chạy mô hình. Khi có LiteRT và tệp mẫu, chúng cũng chạy từ âm thanh đến kết quả. Quyết định, thời điểm bắt đầu và sự kiện phải khớp chính xác. Vì lưu sáu chữ số thập phân và cộng dồn bằng `float32`, điểm được phép lệch tối đa 0,0000025 khi phát lại đặc trưng và 0,000003 khi phát lại âm thanh.

## Những gì cần kiểm tra

| Thành phần | Hành vi cần giữ |
|---|---|
| [Tìm mô hình](../../../src/rsed/detector/__init__.py) và [chạy hàng loạt](../../../src/rsed/tui/batch.py) | Tác vụ đã lưu gọi mô hình bằng tên gói. Kiểm tra mô tả và mã băm của các tệp trước khi dùng. |
| [Âm thanh](../../../src/rsed/audio.py) và [lưu trữ](../../../src/rsed/recordings/store.py) | RSED trộn các kênh và lưu âm thanh mono 32 kHz. Dùng bản ghi gốc cho mô hình cần stereo. |
| [Suy luận](../../../src/rsed/runtime/tflm.py) và [quyết định](../../../src/rsed/detector/detector.py) | So đặc trưng, điểm của từng lớp và quyết định. Mô hình có sẵn xử lý cửa sổ hai giây, cách nhau một giây. Cửa sổ cuối kết thúc ở cuối bản ghi. Đoạn ngắn hơn được thêm im lặng ở cuối cho đủ một cửa sổ. |
| [Mic](../../../src/rsed/reallife/live.py) | Bản thu mới bắt đầu với lịch sử trống. Cùng âm thanh chia thành các đoạn khác nhau phải cho cùng cảnh báo. |
| [Bộ nhớ đệm đặc trưng](../../../src/rsed/adapters/features.py) | Mỗi mục phụ thuộc vào âm thanh, tiền xử lý, mô hình đặc trưng, thông tin mô tả và cài đặt cửa sổ. |
| [Kết quả](../../../src/rsed/recordings/document.py) và [chấm điểm](../../../src/rsed/reallife/evaluate.py) | Phân biệt khoảng thời gian của sự kiện với thời điểm báo. Bộ chấm điểm cần điểm và quyết định của từng cửa sổ. |
| [App](../../../src/rsed/tui/app.py) | Kiểm tra riêng môi trường Yên tĩnh và Bệnh viện. Một số mô hình chỉ có một môi trường. |
| [Phát lại trên bo](../../../src/rsed/reallife/board.py) | Kiểm tra firmware, mã băm của mô hình, thứ tự lớp và môi trường, và đặc trưng tương ứng trên PC trước khi so hai thiết bị. |

## Tạo lại kết quả tham chiếu

Chạy `python -m pytest tests/test_detector_baseline.py tests/test_golden.py` để kiểm tra dữ liệu có sẵn. Các kiểm thử này dùng ví dụ ngắn và đặc trưng đã lưu. Bạn không cần bộ bản ghi riêng.

Bài kiểm tra đầy đủ là tùy chọn. Bài này cần các bản ghi gốc, đặc trưng đã lưu, dự đoán của Strix 4.0 trên bo và nhãn tương ứng.

1. Mở dự án chứa các bản ghi gốc. Dùng `rsed workspace import OLD_RECORDINGS --labels OLD_LABELS` để sao chép một bộ cũ.
2. Chép `real_life_digest.json` và `detector_corpus.json` từ [kho tham chiếu](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/tests/golden) vào một thư mục riêng.
3. Đưa thư mục đó và thư mục nhãn cho bài kiểm tra.

```sh
python tests/test_detector_baseline.py --reference /path/to/archive --labels /path/to/annotations
```

Bài kiểm tra đối chiếu mã băm của mô hình, điểm, quyết định, cảnh báo và số đo đánh giá. Dự đoán được ghi vào thư mục tạm. Dùng `--capture path/to/new-directory` để lưu một bộ tham chiếu riêng.

---

**Trang trước:** [Adapter Python](3-python-adapters.md) · **Trang tiếp theo:** [Tạo lại một mô hình có sẵn](5-rebuild-a-detector.md)
