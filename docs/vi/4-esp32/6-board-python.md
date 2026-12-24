# Điều khiển bo bằng Python

[Tài liệu](../README.md) › Phần 4. ESP32-S3 › Trang 6 trên 6 · [English](../../en/4-esp32/6-board-python.md)

Mô-đun `rsed.board` làm cùng các bước với app và lệnh `rsed board`. Nếu bạn có nhiều bo, thay `"auto"` bằng tên cổng hoặc mã bo trong `rsed board list`.

## Bước 1. Cài mô hình

**Đoạn mã này ghi vào bo.** `confirm` nhận thông tin của bo trước khi ghi. Trả về `False` để dừng.

```python
from rsed import board

def ask(state):
	print("Cổng", state["port"], "· bo trống:", state["blank"], "· bản sao:", state["folder"] or "chưa có")
	return input("Ghi vào bo này? (y) ") == "y"

info = board.install("strix_4.0", "auto", confirm=ask, progress=print)
print(info["detector"], "đang chạy trên", info["serial_port"])
```

```text
Strix 4.0 đang chạy trên /dev/ttyACM0
```

Nếu `ask` trả về `False`, `board.install` báo lỗi `board.Cancelled`.

## Bước 2. Gửi âm thanh cho bo

```python
from rsed import board
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES

pcm = to_int16(load_audio(SAMPLES["glass_break"], 32000))
with board.connect() as esp32:
	info = esp32.info()
	windows = esp32.stream(pcm)

for number, window in enumerate(windows):
	for profile, onset, fired in zip(info["sites"], window.onset, window.fired):
		if onset:
			print(number + 2, "s", profile, [name for name, on in zip(info["hazards"], fired) if on])
```

```text
6 s home ['glass_break']
6 s hospital ['glass_break']
```

Bo nhận âm thanh 32 kHz, mono, số nguyên 16 bit. Cửa sổ đầu tiên kết thúc ở giây thứ 2 và mỗi cửa sổ sau cách nhau 1 giây.

## Bước 3. Cài đặt mic và đọc cảnh báo

```python
from dataclasses import replace

from rsed import board
from rsed.reallife.board_mic import level

with board.connect() as esp32:
	settings = replace(esp32.settings(), source="i2s", clk=4, ws=5, din=6, gain_db=20, alert_pin=7, hold_s=5)
	esp32.apply(settings, save=True)
	print("Mức cao nhất:", level(esp32, settings))

print(board.read_alerts(), "cảnh báo mới")
```

`level` nghe thử vài giây và trả về biên độ cao nhất. Giá trị 0 nghĩa là không có tín hiệu. `board.read_alerts()` ghi cảnh báo vào `alerts.csv` của không gian làm việc.

## Bước 4. Nhận cảnh báo trực tiếp từ mic của bo

```python
import time

from rsed import board

with board.connect() as esp32:
	sounds = esp32.info()["hazards"]
	reply = esp32.live(restart=True)
	end = time.monotonic() + 20
	while time.monotonic() < end:
		reply = esp32.live(reply.window + len(reply.windows), reply.block)
		for window in reply.windows:
			if window.onset[0]:
				print([name for name, on in zip(sounds, window.fired[0]) if on])
		time.sleep(0.5)
```

Ví dụ này nghe 20 giây. Chỉ số `0` là môi trường đầu tiên trong `info["sites"]`, tức là `home`.

## Bước 5. Sao lưu và khôi phục

**Dòng cuối ghi vào bo.**

```python
from rsed import board

board.backup(progress=print)
copies = board.backups()
for copy in copies:
	print(copy.created, copy.name, copy.folder.name)
board.restore(copies[0].folder, everything=True)
```

`copies[0]` là bản sao mới nhất. `everything=True` trả lại cả vùng khởi động và cài đặt đã lưu. `board.erase()` xóa trắng bo.

Không gọi `install`, `backup`, `restore` hay `erase` bên trong khối `with board.connect()`, vì hai bên cần cùng một cổng.

---

**Trang trước:** [Điều khiển bo bằng lệnh](5-board-commands.md) · **Trang tiếp theo:** [Chọn cách tạo mô hình](../5-custom-detectors/1-choose-a-way.md)
