# Sắp xếp dự án, hàng đợi và cài đặt

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 6 trên 6 · [English](../../en/2-app/6-workspaces-and-queue.md)

Dùng trang này khi bạn có nhiều dự án hoặc nhiều bản ghi.

## Tách riêng từng dự án

Dự án là một thư mục có bản ghi, nhãn, kết quả, báo cáo và tệp cài đặt `project.json` riêng. Nhấn **F10** để tạo hoặc đổi dự án. Dự án đầu tiên là `~/RSED/Default`.

Bạn làm được việc đó bằng lệnh. Dùng tên dự án hoặc đường dẫn tuyệt đối.

```sh
rsed workspace create "Phòng thử"
rsed workspace list
rsed workspace use Default
rsed workspace current
```

Để tách riêng một lần thử mà không đổi dự án, mở app bằng `rsed tui --lang vi --store demo`. Hai [biến môi trường](../6-reference/2-commands.md#biến-môi-trường) `RSED_HOME` và `RSED_WORKSPACE` đổi thư mục chứa mọi dự án và dự án dùng trong một phiên.

## Chạy nhiều bản ghi trong hàng đợi

1. Ở tab 3, nhấn **/** để lọc danh sách nếu bạn không muốn chạy mọi bản ghi.
2. Nhấn **F6** để mở hàng đợi.
3. Nhấn **P** để chọn **PC** hoặc **PC + ESP32** cho các tác vụ mới.
4. Nhấn **K** để thêm bản ghi đang chọn, hoặc **A** để thêm mọi bản ghi trong danh sách đã lọc.
5. Nhấn **R** để chạy. Nhấn lại để tạm dừng hoặc chạy tiếp.

Bạn mở được kết quả đã xong bằng **Enter** trong lúc các tác vụ khác chạy. Nếu một tác vụ lỗi, nhấn **D** để đọc log và **Y** để thử lại.

Hàng đợi vẫn còn sau khi bị gián đoạn. Mở lại dự án đó, nhấn **F6** rồi nhấn **R**. RSED chạy lại bước bị dừng và dùng kết quả PC đã lưu nếu có. Hàng đợi là tệp `recordings/.queue.json`. Khi bạn dọn các tác vụ đã xong, bản ghi và kết quả vẫn còn.

## Đổi cài đặt

Nhấn **F2** để đổi mô hình mặc định, ngôn ngữ và các cài đặt khác. Để trở về cài đặt gốc, chọn **Về mặc định** rồi chọn **Lưu**.

| Hệ điều hành | Thư mục cài đặt |
|---|---|
| Windows | `%APPDATA%\rsed` |
| Linux và WSL 2 | `$XDG_CONFIG_HOME/rsed`, thường là `~/.config/rsed` |

Tùy chọn trong lệnh, ví dụ `--lang vi`, thay cho cài đặt đã lưu trong một phiên. Nhấn **F4** để xem 50 thông báo gần nhất của dự án. Các thông báo có thể chứa tên tệp và chi tiết lỗi.

---

**Trang trước:** [Nghe trực tiếp bằng mic](5-live-listening.md) · **Trang tiếp theo:** [Dùng lệnh rsed](../3-commands-and-python/1-command-line.md)
