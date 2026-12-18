# Rà soát tài liệu RSED 0.18.0

Mốc đánh giá là `50ed0b6` trên `main`, ngày 17/12/2026. Đã kiểm tra đường dẫn tương đối trong 120 tệp Markdown thuộc Git và đọc các hướng dẫn sử dụng, tích hợp, kiểm thử và triển khai. Chưa chạy suy luận hoặc nạp firmware.

## Nên sửa gì trước?

### 1. Đưa ví dụ chạy được lên đầu hai README

Trong [README tiếng Việt](../README.vi.md) và [README tiếng Anh](../README.md), khối lệnh Windows chạy luôn mẫu kính vỡ, còn Linux và WSL dừng ở `rsed --version`. Đưa lệnh dưới đây vào cuối khối Linux và WSL khi môi trường đã kích hoạt.

```sh
rsed detect research/model_timeline/web-reports/2026-11-30/audio/01-home-hit-glass_break.mp3
```

Ghi ngay bên dưới rằng cả Quiet và Hospital đều có một cảnh báo kính vỡ ở giây thứ 6. Đưa bảng phím tắt, hàng đợi và hướng dẫn USB chi tiết sang trang giao diện terminal song ngữ. Giữ phím chạy mẫu và đường dẫn đến hướng dẫn đầy đủ ở đầu README.

Tiếp theo, giúp người đọc chọn theo mục tiêu. Đưa liên kết đến ví dụ hai giây ra khỏi mục kết quả Strix vì ví dụ này kiểm tra cách tích hợp mô hình.

| Tôi muốn… | Bắt đầu từ |
|---|---|
| Xem dự đoán đã có, không cài mô hình | [Nhập kết quả mẫu](../examples/detectors/README.md#review-events-without-installing-a-detector) |
| Chạy mô hình nhận tín hiệu âm thanh trực tiếp | [Gói TFLite hoặc ONNX](detector-packages.md#run-a-waveform-detector) |
| Gọi bộ phát hiện từ chương trình Python | [SDK Python](detector-api.md) |
| Thêm mã xử lý riêng vào CLI hoặc giao diện terminal | [Adapter Python](python-adapters.md) |
| So sánh kết quả PC và bo mạch | [Phát lại qua USB](../rsed_c/README.md#replay-a-recording) |

### 2. Sửa những chỗ người đọc dễ làm sai

| Tài liệu | Vấn đề và cách sửa |
|---|---|
| [Ví dụ độc lập](../examples/detectors/README.md) | Các mục TFLite và Python dùng lại bản ghi `tones` được tạo trong mục nhập JSON. Đưa lệnh chuẩn bị bản ghi thành bước chung, nêu rõ thư mục làm việc và `--store demo`. Khi chỉ sao chép thư mục ví dụ, các liên kết `../../docs/` không đi tới tài liệu. Bổ sung liên kết xem trên GitHub theo phiên bản. |
| [Kết quả JSON](results.md#file-example) | Người dùng nhập `birds.json` rồi được hướng dẫn xuất `model_strix_4.0.json` dù chưa chạy Strix. Dùng đường dẫn do [lệnh nhập](../src/rsed/cli/reallife.py) in ra cho bước xuất. Tách ví dụ Strix và giải thích việc chấm theo khoảng thời gian bằng một trường hợp cụ thể. |
| [Gói mô hình](detector-packages.md) | Tách đoạn hướng dẫn F7 thành các bước chọn ZIP hoặc thư mục, kiểm tra trạng thái “Chỉ xem” và chạy một bản ghi. Đưa `run all` sang mục xử lý hàng loạt để tránh chạy cả thư viện khi thử mẫu. |
| [ESP32-S3](../rsed_c/README.md) | Đưa lựa chọn “đã có firmware phù hợp” và “cần nạp lần đầu” lên trước sơ đồ mã nguồn. Giữ cảnh báo ghi đè ở bước nạp và nói rõ nguồn âm thanh là USB. |

Có thể kiểm tra hướng dẫn nhập kết quả bằng [dữ liệu mẫu](../examples/detectors/fixtures/expected.json). Sau khi nhập, người đọc cần thấy hai mốc 0,50 và 0,75 giây và xuất đúng hai sự kiện. Hai âm tổng hợp chỉ kiểm tra quy trình tích hợp. Không dùng chúng để so sánh độ chính xác của Strix và bộ phát hiện âm đơn.

### 3. Giúp người đọc đối chiếu số liệu

[Trang benchmark](../research/benchmark_results/README.md) chỉ hướng dẫn lưu tệp. Thêm mục lục dẫn tới [Strix 4.0](../research/benchmark_results/labelled_hazards/strix_4.0/README.md), [đo trên bo mạch](../research/benchmark_results/esp32s3_detector/strix_4.0/README.md) và [kiểm thử hồi quy](detector-testing.md). Gắn liên kết đến bảng bộ nhãn ngay cạnh kết quả trong README. Cùng dự đoán PC Quiet cho 304/353 hoặc 305/355 tùy bộ nhãn. Kết quả 306/355 thuộc lần chạy lại với mã C tính phổ.

Có 11 lượt liên kết tới đường dẫn vắng mặt trong Git, tính cả đích lặp lại. Kiểm tra [độ trễ ESP32-S3](../research/benchmark_results/esp32s3_latency/README.md) dòng 21, [chọn mô hình](../research/benchmark_results/labelled_hazards/selected_models_2026-11-28.md) dòng 23–27 và [TUT Rare 2017](../research/benchmark_results/tut_rare2017_anomaly/report.md) dòng 372–376 và 602. Với tệp được sinh cục bộ, ghi cách tạo lại. Với mã cũ, liên kết đến phiên bản đã dùng cho thí nghiệm.

## Tài liệu nào cần tiếng Việt?

[README.vi.md](../README.vi.md) dẫn đến sáu hướng dẫn và bảy báo cáo tiếng Anh, không tính liên kết đổi ngôn ngữ. Nên dịch đầy đủ sáu hướng dẫn theo hai đợt. Việc dịch và viết lại có mức ưu tiên khác nhau. Chẳng hạn, hướng dẫn adapter đã có cấu trúc rõ và có thể dịch ngay.

| Đợt | Tệp cần tạo | Nội dung cần giữ rõ |
|---|---|---|
| 1 | `examples/detectors/README.vi.md` | Các bước dùng chung, hai mốc tham chiếu và cách chạy từ bản sao độc lập. |
| 1 | `docs/results.vi.md` | Bản ghi → K → Kết quả đã lưu, nhập JSON, xuất CSV và quy tắc chấm điểm. |
| 1 | `docs/detector-packages.vi.md` | Cài, kiểm tra, chạy và gỡ gói bằng giao diện hoặc dòng lệnh. |
| 1 | `rsed_c/README.vi.md` | Chọn cổng Windows, Linux hoặc WSL, nạp firmware và phát lại. |
| 2 | `docs/detector-api.vi.md` | Cách gọi SDK, xử lý từng khối và phân biệt thời điểm cảnh báo với thời điểm kết thúc sự kiện. |
| 2 | `docs/python-adapters.vi.md` | Kiểm tra mã trước khi cấp quyền, phạm vi quyền của tiến trình, môi trường Python riêng, kiểm thử và thu hồi quyền. |

**Hai nơi dễ bỏ sót** gồm hướng dẫn trong ZIP ESP32-S3 do [công cụ đóng gói](../rsed_c/host/package_embedded.py) tạo riêng và trang phím tắt nếu tách khỏi README. Kèm hướng dẫn tiếng Việt ngắn trong ZIP và xuất bản trang phím tắt bằng cả hai ngôn ngữ.

**Chỉ cần tóm tắt bằng tiếng Việt** phần chạy kiểm thử nhanh và mục lục benchmark. Giữ bảng số liệu chi tiết, báo cáo lịch sử, [đo INT8 trên x86](../rsed_c/host/int8/README.md) và bàn giao kỹ thuật theo ngày ở bản gốc.

**Kiểm tra khi xuất bản** bằng cách đi từ README tiếng Việt tới từng tác vụ. Đối chiếu tên nút với [giao diện tiếng Việt](../src/rsed/tui/i18n.py), giữ nguyên lệnh và trường JSON, kiểm tra liên kết tới từng mục sau khi dịch tiêu đề và thêm liên kết đổi ngôn ngữ hai chiều.
