# Sắp xếp dự án, hàng đợi và cài đặt

[Tài liệu](../README.md) › Phần 2. Dùng app › Trang 6 trên 6 · [English](../../en/2-app/6-workspaces-and-queue.md)

Dùng trang này khi bạn có nhiều dự án hoặc nhiều bản ghi.

## Tách riêng từng dự án

Dự án là một thư mục có bản ghi, nhãn, kết quả, báo cáo và tệp cài đặt `project.json` riêng. Dự án đầu tiên là `~/RSED/Default`.

Nhấn **F10** để tạo hoặc đổi dự án. Bạn cũng có thể bấm vào tên dự án ở trên cùng cửa sổ.

![Danh sách dự án](../../images/vi/workspace.png)

1. Dự án đang mở. Bấm vào đây để mở danh sách này.
2. Tạo dự án mới, hoặc mở một thư mục đã là dự án.
3. Các dự án bạn từng dùng. Nhấn **Enter** để đổi.

Khi cửa sổ hẹp, dùng **F10** hoặc nút ở tab 1.

Bạn làm được việc đó bằng lệnh. Dùng tên dự án hoặc đường dẫn tuyệt đối.

```sh
rsed workspace create "Phòng thử"
rsed workspace list
rsed workspace use Default
rsed workspace current
```

Để tách riêng một lần thử mà không đổi dự án, mở app bằng `rsed tui --lang vi --store demo`. Hai [biến môi trường](../6-reference/2-commands.md#biến-môi-trường) `RSED_HOME` và `RSED_WORKSPACE` đổi thư mục chứa mọi dự án và dự án dùng trong một phiên.

## Chạy nhiều bản ghi trong hàng đợi

1. Ở tab 2, chọn mô hình.
2. Nhấn **F6** để mở hàng đợi.
3. Nhấn **P** để chọn **PC** hoặc **PC + ESP32** cho các tác vụ mới.
4. Nhấn **N** để chọn bản ghi từ danh sách.
5. Nhấn **R** để chạy. Nhấn lại để tạm dừng hoặc chạy tiếp.

![Danh sách bản ghi cho hàng đợi](../../images/vi/queue-recordings.png)

1. Nhấn **Space** để chọn một bản ghi.
2. Nhấn **/** để tìm bản ghi theo tên. Sau đó **A** chọn mọi bản ghi đang hiện trong danh sách.
3. Nhấn **Enter** để thêm vào hàng đợi.

Có hai phím nhanh hơn cho việc thường làm. **K** thêm bản ghi đang chọn ở tab 3. **A** thêm mọi bản ghi trong danh sách của tab 3, sau khi lọc.

Bạn mở được kết quả đã xong bằng **Enter** trong lúc các tác vụ khác chạy. Nếu một tác vụ lỗi, nhấn **D** để đọc log và **Y** để thử lại.

Hàng đợi vẫn còn sau khi bị gián đoạn. Mở lại dự án đó, nhấn **F6** rồi nhấn **R**. RSED chạy lại bước bị dừng và dùng kết quả PC đã lưu nếu có. Hàng đợi là tệp `recordings/.queue.json`. Khi bạn dọn các tác vụ đã xong, bản ghi và kết quả vẫn còn.

## Đổi cài đặt

Nhấn **F2** để đổi mô hình mặc định, ngôn ngữ và các cài đặt khác. Để trở về cài đặt gốc, chọn **Về mặc định** rồi chọn **Lưu**. Ngôn ngữ đã chọn cũng dùng cho phần trợ giúp của lệnh, ví dụ `rsed --help`.

| Hệ điều hành | Thư mục cài đặt |
|---|---|
| Windows | `%APPDATA%\rsed` |
| Linux và WSL 2 | `$XDG_CONFIG_HOME/rsed`, thường là `~/.config/rsed` |

Tùy chọn trong lệnh, ví dụ `--lang vi`, thay cho cài đặt đã lưu trong một phiên. Nhấn **F4** để xem 50 thông báo gần nhất của dự án. Các thông báo có thể chứa tên tệp và chi tiết lỗi.

---

**Trang trước:** [Nghe trực tiếp bằng mic](5-live-listening.md) · **Trang tiếp theo:** [Dùng lệnh rsed](../3-commands-and-python/1-command-line.md)
