# Tin nhắn MQTT của ESP32

[Tài liệu](../README.md) › Phần 6. Tra cứu › Trang 10 trên 10 · [English](../../en/6-reference/10-mqtt-messages.md)

Trang này mô tả những gì ESP32-S3 chạy mô hình có sẵn gửi tới server MQTT. Để kết nối bo, đọc [Gửi cảnh báo tới server MQTT](../4-esp32/5-board-commands.md#bước-7-gửi-cảnh-báo-tới-server-mqtt).

## Kết nối

| Đặc điểm | Giá trị |
|---|---|
| Giao thức | MQTT 3.1.1 qua TLS. Bo không kết nối nếu không có TLS |
| Cổng | 8883, hoặc cổng bạn chọn |
| Đăng nhập | Không cần, hoặc dùng tên tài khoản và mật khẩu. Bo không có chứng chỉ riêng |
| Chứng chỉ của server | Do CA công khai cấp, hoặc do CA riêng của bạn cấp. Với CA riêng, bạn lưu chứng chỉ của CA vào bo. Bo kiểm tra tên server và ngày hiệu lực |
| Client ID | `rsed-<device>` |
| Keep alive | 30 giây |
| Chiều gửi | Bo chỉ gửi. Bo không nhận tin từ topic nào |

`<device>` là một mã ngẫu nhiên gồm 8 ký tự, ví dụ `0a1b2c3d`. Bo tạo mã này khi bạn lưu server đầu tiên. Đây không phải địa chỉ MAC. Lệnh `rsed board mqtt` hiện mã này ở dòng `Topic`. Mã không đổi cho đến khi bạn xóa trắng bo.

## Topic

| Topic | Nội dung | QoS | Retained |
|---|---|---|---|
| `rsed/<device>/alerts` | Một cảnh báo | 1 | Không |
| `rsed/<device>/status` | Trạng thái của bo | 0. Tin của server khi mất bo dùng QoS 1 | Có |

Tài khoản của bo cần quyền gửi vào cả hai topic.

**Hãy thử quyền này một lần.** Server MQTT 3.1.1 có thể xác nhận cả tin mà quy tắc truy cập của nó từ chối. Khi đó bo coi cảnh báo là đã gửi. Dùng một chương trình khác để nhận tin từ `rsed/<device>/alerts`. Sau đó chạy `rsed board mqtt --test` hoặc bấm **Gửi thử** trong app. [Tin thử](#tin-thử) phải tới chương trình của bạn.

## Cảnh báo

```json
{"id":"0a1b2c3d-5e6f7a8b-127","device":"0a1b2c3d","time":"2026-12-31T01:15:42Z","sounds":["glass_break"],"silenced":[],"profile":"hospital","detector":"Strix 4.0","uptime_s":86412}
```

| Trường | Ý nghĩa |
|---|---|
| `id` | Mã bo, lần bật nguồn và số thứ tự của cảnh báo. Khi bo gửi lại một cảnh báo, `id` không đổi |
| `device` | Mã của bo |
| `time` | Lúc bo nghe thấy âm, theo giờ UTC. Là `null` khi bo mất điện trước lúc biết giờ |
| `sounds` | Mọi âm bắt đầu cảnh báo này |
| `silenced` | Các âm trong `sounds` mà người dùng đã tắt. Các âm này không bật chân báo động |
| `profile` | Môi trường bo đang dùng, ví dụ `home` hoặc `hospital` |
| `detector` | Tên mô hình |
| `uptime_s` | Số giây từ lúc có điện đến lúc cảnh báo |

Mỗi cảnh báo nằm trọn trong một tin. Bo không gửi tin khi âm thanh kết thúc.

## Tin thử

Tin thử dùng chung topic với cảnh báo. Tin có các trường giống cảnh báo, `sounds` rỗng và thêm trường `test`. Cảnh báo thật không có trường này. Bo không ghi tin thử vào log cảnh báo.

```json
{"id":"0a1b2c3d-5e6f7a8b-test1","device":"0a1b2c3d","time":"2026-12-31T03:38:51Z","sounds":[],"silenced":[],"profile":"home","detector":"Strix 4.0","uptime_s":18,"test":true}
```

## Trạng thái

```json
{"online":true,"device":"0a1b2c3d","time":"2026-12-31T02:01:33Z","uptime_s":85,"last_start":"power","detector":"Strix 4.0","profile":"home","microphone":"i2s","alert_log":"ok","unsent":0,"lost":0,"wifi_dbm":-54}
```

Bo gửi tin này sau khi kết nối, rồi gửi lại mỗi 60 giây.

| Trường | Ý nghĩa |
|---|---|
| `online` | `true` khi bo gửi. `false` khi kết nối đã kết thúc |
| `time` | Lúc bo gửi tin, theo giờ UTC |
| `uptime_s` | Số giây từ lúc có điện |
| `last_start` | Nguyên nhân của lần khởi động gần nhất: `power`, `usb`, `watchdog`, `crash`, `voltage`, `software` hoặc `other` |
| `microphone` | `i2s`, `pdm`, `none` hoặc `error` |
| `alert_log` | `ok`, hoặc `error` khi bo không lưu được cảnh báo |
| `unsent` | Số cảnh báo còn chờ trong flash |
| `lost` | Số cảnh báo chưa gửi bị cảnh báo mới thay, tính từ lúc có điện |
| `wifi_dbm` | Độ mạnh của sóng Wi-Fi |

Khi bo biến mất, khoảng 45 giây sau server gửi tin ngắn này.

```json
{"online":false,"device":"0a1b2c3d"}
```

## Quy tắc cho chương trình của bạn

- **Bỏ qua `id` đã có.** Bo gửi lại cảnh báo khi kết nối kết thúc trước lúc nhận được xác nhận.
- **Chấp nhận `null` ở `time`.** Khi đó, hãy coi giờ nhận tin là thời điểm muộn nhất có thể.
- **Không báo động với tin có `test`.** Hãy hiện tin này là tin thử.
- **Coi trạng thái là cũ sau 3 phút.** Server giữ lại trạng thái cuối cùng. `online` vẫn là `true` cho đến khi server nhận ra đã mất bo.
- **Chấp nhận trường mới.** Bản sau có thể thêm trường.
- **Dùng phiên lưu lâu dài với QoS 1.** Nếu không, server không giữ cảnh báo cho chương trình của bạn khi nó mất kết nối.

---

**Trang trước:** [Xử lý lỗi](9-troubleshooting.md) · **Trang tiếp theo:** [Cấu trúc mã nguồn](../7-development/1-source-structure.md)
