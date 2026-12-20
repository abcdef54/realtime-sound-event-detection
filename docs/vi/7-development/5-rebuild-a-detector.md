# Tạo lại một mô hình có sẵn

[Tài liệu](../README.md) › Phần 7. Phát triển › Trang 5 trên 10 · [English](../../en/7-development/5-rebuild-a-detector.md)

Dùng Linux hoặc WSL 2 với cấu hình `full`.

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

Chạy `rsed build recipes` để xem những mô hình có thể huấn luyện và hiệu chuẩn bằng dòng lệnh. Ví dụ dưới đây tạo lại Strix 3.5. Strix 4.0 có [các tập lệnh phát hành và kiểm chứng riêng](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results/labelled_hazards/strix_4.0).

Quy trình huấn luyện cần ba tệp đánh giá trong `results/reviews/` gồm `background_review.csv`, `fsd50k_alarm_review.csv` và `fsd50k_crying_review.csv`. Dùng nhãn của bạn hoặc tải [các tệp dùng cho thí nghiệm gốc](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/src/rsed/metadata). Các mô hình có sẵn chạy độc lập với những tệp này.

Các tệp trọng số được tải vào `checkpoints/`, trừ khi bạn đặt biến môi trường `RSED_CHECKPOINT_DIR`.

- Đặt các phần của [CochlScene](https://zenodo.org/records/7080122) từ `CochlScene.z01` đến `.z05` cùng với `CochlScene.zip` trong một thư mục. RSED đọc từ `data/cochlscene/`, trừ khi bạn đặt `RSED_COCHLSCENE`.
- Lưu siêu dữ liệu của [Dataset-AOB](https://zenodo.org/records/4319802) tại `data/aob/downloads/metadata_DatasetEVAL-AOB.csv` và giải nén âm thanh đánh giá vào `data/aob/extracted/EVALUATION_dataset_AOB/`.
- Lệnh tải dữ liệu sẽ tải [SINS Node 1](https://zenodo.org/records/2546677), [FSD50K](https://zenodo.org/records/4060432) và [ESC-50](https://github.com/karolpiczak/ESC-50).

```bash
export RSED_COCHLSCENE=/path/to/cochlscene
.venv/bin/rsed data download all
.venv/bin/rsed hazards select

render_windows() {
  .venv/bin/rsed hazards extract --taggers mn04 --cache-dir cache/v6 \
    --window-seconds 2 --hop-seconds 1 "$@"
}

render_windows --conditions sins_8k --splits tune --kinds stream \
  --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
render_windows --conditions sins_8k --splits test --kinds mix stream
render_windows --conditions cochl_full --splits tune --kinds mix \
  --repeats-tune 3 --cache-suffix _r3
render_windows --conditions cochl_full --splits tune val --kinds stream

.venv/bin/rsed build mixtures
.venv/bin/rsed build export --recipe strix_3.5
.venv/bin/rsed build features --recipe strix_3.5
.venv/bin/rsed build freeze --recipe strix_3.5
```

[Quy trình đánh giá theo môi trường](../../../src/rsed/build/sites.py) dùng SINS cho phòng yên tĩnh và CochlScene cho không gian đông người. `rsed build freeze` dùng hai bộ này để [tìm ngưỡng](../8-how-it-works/2-profiles-and-tuning.md#tìm-trong-mã-nguồn). Hệ thống đo recall trên các đoạn âm thanh đã phối trộn và đo số cảnh báo sai trên các bản ghi âm nền.

---

**Trang trước:** [Kiểm thử thay đổi của mô hình](4-tests.md) · **Trang tiếp theo:** [Build firmware ESP32-S3](6-firmware.md)
