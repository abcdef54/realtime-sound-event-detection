# Nơi lưu kết quả

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 4 trên 10 · [English](../../en/6-reference/4-saved-files.md)

Trang này cho biết mỗi thao tác của RSED lưu gì và lưu ở đâu. App và lệnh `rsed` dùng chung một nơi lưu, nên kết quả của lệnh cũng hiện trong app.

## Thư mục dự án

Mỗi dự án có một thư mục riêng. Dự án đầu tiên tên là `Default`. Xem đường dẫn bằng lệnh sau.

```text
rsed workspace current
```

| Hệ điều hành | Đường dẫn mặc định |
|---|---|
| Linux và WSL 2 | `~/RSED/Default` |
| Windows | `C:\Users\TÊN\RSED\Default` |

- Để đổi nơi chứa mọi dự án, đặt biến môi trường `RSED_HOME`.
- Để lưu vào dự án khác trong một lần chạy, thêm `--store TÊN` nếu lệnh có tùy chọn này.

Mọi đường dẫn trong các bảng sau tính từ thư mục dự án, trừ khi có ghi chú khác. `ID` là mã bản ghi, ví dụ `glass_break`.

## Kết quả của từng thao tác

| Thao tác | Lệnh | Trong app | Nơi lưu |
|---|---|---|---|
| Phát hiện trên một tệp | `rsed detect` | | **Không lưu**. Xem [cách giữ lại](#giữ-kết-quả-của-rsed-detect) |
| Thêm bản ghi | `rsed real-life prepare` | Tab 3, **A** | `recordings/ID/` |
| Chạy mô hình trên bản ghi | `rsed real-life run` | Tab 3, **R** | `predictions/ID/model_MÔ_HÌNH.json` |
| Gán nhãn | `rsed review real-life` | Tab 3, **W** | `annotations/ID.json` |
| Chấm điểm một thư mục | `rsed benchmark run` | Tab 4, **D** | `benchmarks/datasets/THỜI_GIAN-MÃ.json` |
| Chấm điểm các bản ghi | `rsed real-life eval` | Tab 4, **E** | Lệnh: `benchmarks/MÔ_HÌNH/results.json`. App: không lưu, nhấn **F12** để xuất |
| So sánh hai mô hình | `rsed real-life compare` | Tab 7, **R** | `comparisons/THỜI_GIAN-MÃ/snapshot.json` |
| Nghe bằng mic | `rsed listen` | Tab 6, **R** | `alerts.csv`, và `recordings/` nếu bạn chọn lưu âm thanh |

- Chạy lại cùng mô hình trên cùng bản ghi sẽ thay kết quả cũ trong `predictions/`.
- Mỗi lần chấm điểm thư mục hoặc so sánh tạo một mục mới. Kết quả cũ vẫn còn.
- Kết quả của mô hình riêng có tên là một mã băm, ví dụ `predictions/glass_break/ddab92bc….json`. Mã này đổi khi bạn đổi mô hình.
- Khi chấm điểm một thư mục, RSED chỉ lưu điểm và đường dẫn. RSED không chép âm thanh và không lưu từng cảnh báo.

### Âm thanh từ mic

| Lựa chọn **Lưu** ở tab 6 | Tùy chọn của lệnh | RSED lưu |
|---|---|---|
| **Không lưu âm thanh, chỉ ghi log** | `--save none`, mặc định của lệnh | `alerts.csv` |
| **Chỉ quanh cảnh báo** | `--save alerts` | `alerts.csv` và `recordings/alert_THỜI_GIAN/` |
| **Toàn bộ bản thu** | `--save all` | `recordings/mic_THỜI_GIAN/` |

## Tệp xuất ra để mở bằng chương trình khác

| Tệp | Lệnh | Trong app | Nơi lưu |
|---|---|---|---|
| Cảnh báo của một bản ghi, CSV | `rsed real-life export-results ID model_MÔ_HÌNH.json --out alerts.csv` | Tab 3, **X** | Lệnh: tệp bạn chọn. App: `recordings/ID/` |
| Báo cáo HTML | `rsed real-life report ID` | Tab 3, **F9** | `reports/ID/` |
| Điểm để chia sẻ, JSON | `rsed benchmark export --out scores.json` | Tab 4, **F12** | Lệnh: tệp bạn chọn. App: `benchmarks/exports/` |
| Bảng so sánh, CSV và JSON | `rsed real-life compare A B --export` | Tab 7, **X** | `comparisons/THỜI_GIAN-MÃ/export-MÃ/` |

Thư mục `export-MÃ` có ba tệp. `metrics.csv` chứa điểm, `events.csv` chứa từng thay đổi và `comparison.json` chứa toàn bộ kết quả. Tệp CSV mở được bằng Excel.

### Giữ kết quả của `rsed detect`

`rsed detect` chỉ in ra màn hình. Để giữ kết quả, chuyển phần in ra vào một tệp.

```bash
rsed detect am-thanh/glass_break.mp3 --json > ket-qua.json
```

Để kết quả hiện trong app, dùng `rsed real-life prepare` rồi `rsed real-life run`.

## Xem lại kết quả cũ

| Kết quả | Trong app | Lệnh |
|---|---|---|
| Cảnh báo của một bản ghi | Tab 3, **K** | `rsed review real-life` |
| Điểm của các thư mục | Tab 4, **H** | `rsed benchmark list` |
| Các lần so sánh | Tab 7, **H** | Mở `comparisons/` |
| Log cảnh báo | Tab 6, **Ctrl+E** | Mở `alerts.csv` |

## Dữ liệu dùng chung cho mọi dự án

| Dữ liệu | Nơi lưu |
|---|---|
| Bản sao firmware của bo | `firmware-backups/` trong `RSED_HOME`, mặc định `~/RSED/firmware-backups` |
| Mô hình riêng đã cài | Linux và WSL 2: `~/.local/share/rsed/detectors`. Windows: `%LOCALAPPDATA%\rsed\detectors`. Đổi bằng `RSED_DETECTOR_DIR` |

## Xóa để lấy lại dung lượng

- Xóa `cache/` bất cứ lúc nào khi RSED không chạy. RSED tạo lại khi cần.
- Bản ghi đã gỡ trong app nằm ở `recordings/.removed`. Xóa thư mục này nếu bạn không cần khôi phục bản ghi.
- `recordings/` và `annotations/` chứa dữ liệu của bạn. Sao lưu hai thư mục này trước khi xóa dự án.

---

**Trang trước:** [Tệp nhãn và thư mục dữ liệu](3-label-files.md) · **Trang tiếp theo:** [Định dạng tệp kết quả](5-result-files.md)
