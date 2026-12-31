"""Vietnamese text of the command help. Command names, options, IDs and metavars stay in English.

The keys are the English texts in the command classes. `tests/test_cli_language.py` fails when a text has no
translation or when a key is no longer used.
"""
from __future__ import annotations

import argparse
import re

from ..detector import DEFAULT_BUNDLE
from .base import install_command

VI = {
    # Shared
    "positional arguments": "tham số",
    "options": "tùy chọn",
    "commands": "các lệnh",
    "show this help message and exit": "Hiện phần trợ giúp này rồi thoát",
    "ID from 'rsed board list', or a USB port such as COM8 or /dev/ttyACM0 (default: find the ESP32, ask when there are "
    "several)":
        "Mã bo trong 'rsed board list', hoặc cổng USB, ví dụ COM8 hoặc /dev/ttyACM0 (mặc định: tự tìm ESP32, hỏi khi có "
        "nhiều bo)",
    "List the connected ESP32 boards": "Liệt kê các bo ESP32 đang cắm",
    "Use the ID with --port. It stays the same when the port changes.\n"
    "In WSL, the list also has the boards that are still on Windows. RSED attaches a shared one when you choose it.":
        "Dùng mã bo với --port. Mã này không đổi khi cổng thay đổi.\n"
        "Trong WSL, danh sách có cả các bo còn ở Windows. Khi bạn chọn một bo đã chia sẻ, RSED tự nối bo đó.",
    "Named workspace": "Tên dự án",
    "Named workspace (default: active workspace)": "Tên dự án (mặc định: dự án đang dùng)",
    "Prepared recording ID": "Mã của bản ghi đã chuẩn bị",
    "Detector from 'rsed detectors' (default: %(default)s)":
        "Mô hình trong danh sách 'rsed detectors' (mặc định: %(default)s)",
    "Detector ID from 'rsed detectors' (default: %(default)s)":
        "Mã mô hình trong 'rsed detectors' (mặc định: %(default)s)",
    "Output directory (default: %(default)s)": "Thư mục kết quả (mặc định: %(default)s)",
    "CochlScene ZIP directory (default: %(default)s)": "Thư mục chứa tệp ZIP của CochlScene (mặc định: %(default)s)",

    # rsed
    f"RSED - Real-time Sound Event Detection\nDetect and timestamp sounds on a PC or ESP32-S3.\n"
    f"Default detector: {DEFAULT_BUNDLE}":
        f"RSED - Phát hiện âm thanh theo thời gian thực\nNhận ra âm thanh và thời điểm xảy ra, trên máy tính hoặc "
        f"ESP32-S3.\nMô hình mặc định: {DEFAULT_BUNDLE}",
    "Show the RSED package version and exit": "Hiện phiên bản RSED rồi thoát",

    # tui
    "Open the interactive terminal dashboard": "Mở app trong terminal",
    "Detect live microphone audio (6 or M, FFmpeg), run recordings, compare benchmarks and inspect an ESP32-S3.\n"
    f"Install with {install_command('desktop')} from the repository root.":
        "Nghe trực tiếp bằng mic (phím 6 hoặc M, cần FFmpeg), chạy bản ghi, so sánh điểm và xem ESP32-S3.\n"
        f"Để cài, chạy {install_command('desktop')} ở thư mục gốc của mã nguồn.",
    "Initial detector from 'rsed detectors' (overrides saved setting)":
        "Mô hình khi mở app, lấy trong 'rsed detectors' (thay cho cài đặt đã lưu)",
    "Interface language, English or Vietnamese (press G to switch)":
        "Ngôn ngữ của app, tiếng Anh hoặc tiếng Việt (nhấn G để đổi)",
    "Light or dark appearance (press L to switch)": "Giao diện sáng hoặc tối (nhấn L để đổi)",
    "auto discovers the ESP32-S3, or specify a serial port to override saved settings":
        "auto sẽ tự tìm ESP32-S3. Nhập một cổng để thay cho cài đặt đã lưu",

    # language
    "Choose English or Vietnamese for the command help and the app":
        "Chọn tiếng Anh hoặc tiếng Việt cho phần trợ giúp và app",
    "Without a language, show the saved choice. Command names and results stay in English.":
        "Nếu không ghi ngôn ngữ, lệnh cho biết ngôn ngữ đã lưu. Tên lệnh và kết quả vẫn là tiếng Anh.",
    "Language to save: en or vi": "Ngôn ngữ cần lưu: en hoặc vi",

    # workspace, benchmark
    "Create, switch, list or inspect recording workspaces": "Tạo, chuyển, liệt kê hoặc xem các dự án",
    "Workspace name or absolute path. For import, the old recording folder":
        "Tên dự án hoặc đường dẫn tuyệt đối. Với import, đây là thư mục bản ghi cũ",
    "Also copy matching JSON annotations from this folder": "Chép thêm các tệp nhãn JSON tương ứng từ thư mục này",
    "Score a folder of audio, or share scores without audio and names":
        "Chấm điểm một thư mục âm thanh, hoặc chia sẻ điểm mà không kèm âm thanh và tên tệp",
    "Run one detector over every audio file in a folder. Name the labels clip.json beside clip.wav:\n"
    '  {"events": [{"hazard": "alarm", "start": 0.1, "end": 0.9}]}\n'
    "Without a folder, 'run' uses a two-second demo. Export and import share scores only.":
        "Chạy một mô hình trên mọi tệp âm thanh trong thư mục. Đặt nhãn trong clip.json, cạnh clip.wav:\n"
        '  {"events": [{"hazard": "alarm", "start": 0.1, "end": 0.9}]}\n'
        "Nếu không ghi thư mục, 'run' dùng một mẫu dài hai giây. Export và import chỉ chia sẻ điểm.",
    "Folder to run, or benchmark JSON to import": "Thư mục cần chạy, hoặc tệp điểm JSON cần nhập",
    "Run on the ESP32, or export its results": "Chạy trên ESP32, hoặc xuất kết quả của ESP32",
    "New JSON file to create": "Tệp JSON mới sẽ được tạo",
    "Part of a CochlScene archive: Train, Val or Test": "Một phần của bộ CochlScene: Train, Val hoặc Test",

    # detectors, detect, models, download-model, infer
    "List, inspect, install, convert or remove detector packages": "Liệt kê, xem, cài, đổi sang INT8 hoặc gỡ mô hình",
    "Run built-in, ONNX, TFLite or explicitly trusted Python detectors on CPU.\n"
    "Validate checks the manifest and SHA-256 hashes without running the model.\n"
    "Convert makes an INT8 copy of a float32 TFLite package for the ESP32.\n"
    "'install demo' adds a small model that detects a 440 Hz tone.":
        "Chạy mô hình có sẵn, ONNX, TFLite hoặc mô hình Python mà bạn đã cho phép, trên CPU.\n"
        "Validate kiểm tra manifest và mã SHA-256 mà không chạy mô hình.\n"
        "Convert tạo một bản INT8 của gói TFLite float32 để dùng trên ESP32.\n"
        "'install demo' thêm một mô hình nhỏ nhận ra âm 440 Hz.",
    "Detector ID, validate, install, convert or remove": "Mã mô hình, hoặc validate, install, convert, remove",
    "ZIP or folder for validate/install, ID for convert/remove":
        "Tệp ZIP hoặc thư mục cho validate và install, mã mô hình cho convert và remove",
    "Typical recording for convert (default: the demo tone)":
        "Bản ghi tiêu biểu để dùng cho convert (mặc định: âm thử có sẵn)",
    "Print a JSON array or a single object for ID": "In một mảng JSON, hoặc một đối tượng nếu có mã mô hình",
    "Execute SDK checks and measure file inference for ID": "Chạy các bước kiểm tra của SDK và đo tốc độ của mô hình",
    "Allow this installed revision to run code with your permissions using a dedicated venv Python":
        "Cho phép bản đã cài này chạy mã với quyền của bạn, bằng Python trong một venv riêng",
    "Withdraw Python execution permission for ID": "Thu hồi quyền chạy mã Python của mô hình",
    "Detect events in one audio file without saving a recording":
        "Phát hiện âm thanh trong một tệp mà không lưu bản ghi",
    "Audio file, e.g. WAV, FLAC or MP3": "Tệp âm thanh, ví dụ WAV, FLAC hoặc MP3",
    "Try a bundled recording": "Thử một bản ghi có sẵn",
    "Include scores and decisions for every window": "Kèm điểm và quyết định của từng cửa sổ",
    "List EfficientAT backbones for AudioSet tagging": "Liệt kê các mạng EfficientAT để gán nhãn AudioSet",
    "List pretrained backbones for 'rsed infer' and 'rsed download-model'.\n"
    "For event detection on recordings, use 'rsed detectors'.":
        "Liệt kê các mạng đã huấn luyện cho 'rsed infer' và 'rsed download-model'.\n"
        "Để phát hiện âm thanh trong bản ghi, dùng 'rsed detectors'.",
    "Print backbone metadata as a JSON array": "In thông tin của các mạng thành một mảng JSON",
    "Download and verify an EfficientAT checkpoint": "Tải và kiểm tra trọng số của một mạng EfficientAT",
    "EfficientAT ID from 'rsed models' (default: %(default)s)":
        "Mã mạng EfficientAT trong 'rsed models' (mặc định: %(default)s)",
    "Checkpoint directory (default: $RSED_CHECKPOINT_DIR or ./checkpoints)":
        "Thư mục trọng số (mặc định: $RSED_CHECKPOINT_DIR hoặc ./checkpoints)",
    "Predict AudioSet labels for audio files or directories": "Đoán nhãn AudioSet cho tệp hoặc thư mục âm thanh",
    "Rank AudioSet labels for each recording as a whole.\nFor timestamped alerts, use 'rsed detect clip.wav'.":
        "Xếp hạng nhãn AudioSet cho toàn bộ từng bản ghi.\nĐể có cảnh báo kèm thời điểm, dùng 'rsed detect clip.wav'.",
    "Audio files or directories to scan recursively": "Các tệp âm thanh, hoặc thư mục (gồm cả thư mục con)",
    "Compute device (auto, cpu, cuda or cuda:N, default: %(default)s)":
        "Thiết bị tính toán (auto, cpu, cuda hoặc cuda:N, mặc định: %(default)s)",
    "Use fp16 for CUDA autocast (default: %(default)s)": "Dùng fp16 cho autocast trên CUDA (mặc định: %(default)s)",
    "Labels per file (default: %(default)s)": "Số nhãn cho mỗi tệp (mặc định: %(default)s)",
    "Print predictions as a JSON array": "In kết quả thành một mảng JSON",

    # listen
    "Detect sounds live from a microphone": "Nghe trực tiếp bằng mic và báo khi có âm thanh",
    "Print each alert at once. Press Ctrl+C to stop.\n"
    "A microphone of this computer needs FFmpeg. F2 in 'rsed tui' installs it. "
    "'--mic board' uses the microphone on the ESP32.\n"
    "By default RSED saves no audio. It writes the alerts to the alert log of the workspace.":
        "In từng cảnh báo ngay khi có. Nhấn Ctrl+C để dừng.\n"
        "Mic của máy tính cần FFmpeg. Phím F2 trong 'rsed tui' cài FFmpeg. "
        "'--mic board' dùng mic gắn trên ESP32.\n"
        "Mặc định RSED không lưu âm thanh, chỉ ghi cảnh báo vào log cảnh báo của dự án.",
    "List the inputs of this computer without opening one": "Liệt kê các mic của máy tính mà không mở mic nào",
    "Number or part of a name from --list, or 'board' (default: the first)":
        "Số hoặc một phần tên trong --list, hoặc 'board' (mặc định: mic đầu tiên)",
    "Where the detector runs (default: %(default)s)": "Nơi chạy mô hình (mặc định: %(default)s)",
    "Profile for the alerts, home or hospital (default: %(default)s)":
        "Môi trường để cảnh báo, home hoặc hospital (mặc định: %(default)s)",
    "Sounds that do not alert, such as dog_bark": "Các âm thanh không cần báo, ví dụ dog_bark",
    "Audio to keep: nothing, the seconds around each alert, or everything (default: %(default)s)":
        "Âm thanh cần giữ: không giữ, vài giây quanh mỗi cảnh báo, hoặc tất cả (mặc định: %(default)s)",
    "Stop after N seconds": "Dừng sau N giây",

    # board
    "Install, back up and set up an ESP32": "Cài mô hình, sao lưu và cài đặt ESP32",
    "Show what the ESP32 runs": "Cho biết ESP32 đang chạy gì",
    "Print every value that the firmware reports": "In mọi giá trị mà firmware báo về",
    "Put a detector on the ESP32": "Cài một mô hình lên ESP32",
    "Built-in detectors need an ESP32-S3 or an ESP32 with two cores, and at least 4 MB of flash. It can be blank.\n"
    "An INT8 package from 'rsed detectors convert' runs on more chips. The board must already start an\n"
    "ESP-IDF app. It repeats a short recording when no computer is connected.\n"
    "RSED saves the current firmware first when this computer has no copy of it.":
        "Mô hình có sẵn cần ESP32-S3 hoặc ESP32 hai nhân, với flash từ 4 MB. Bo có thể đang trống.\n"
        "Gói INT8 tạo bằng 'rsed detectors convert' chạy được trên nhiều chip hơn. Bo phải đang chạy được một\n"
        "ứng dụng ESP-IDF. Gói này lặp lại một bản ghi ngắn khi không có máy tính.\n"
        "RSED lưu firmware hiện tại trước, nếu máy tính chưa có bản sao.",
    "Detector from 'rsed detectors'": "Mô hình trong danh sách 'rsed detectors'",
    "Recording for an INT8 package (default: a demo tone)": "Bản ghi cho gói INT8 (mặc định: âm thử có sẵn)",
    "Do not save the current firmware first. You cannot return to it":
        "Không lưu firmware hiện tại. Bạn sẽ không khôi phục lại được",
    "Write without a question": "Ghi ngay mà không hỏi lại",
    "Copy the whole flash of the ESP32 to this computer": "Chép toàn bộ flash của ESP32 về máy tính",
    "The board restarts. A 16 MB flash takes about 90 seconds. Keep the copy private.":
        "Bo sẽ khởi động lại. Flash 16 MB mất khoảng 90 giây. Đừng chia sẻ bản sao này.",
    "List the firmware copies on this computer": "Liệt kê các bản sao firmware trên máy tính",
    "Return a saved firmware to the ESP32": "Khôi phục một firmware đã lưu vào ESP32",
    "A copy can only go back to the board it came from. RSED checks the board and every byte.":
        "Bản sao chỉ khôi phục được vào đúng bo đã sao lưu. RSED kiểm tra bo và từng byte.",
    "Folder, or the start of its name from 'rsed board backups'":
        "Thư mục, hoặc phần đầu của tên trong 'rsed board backups'",
    "Also return the boot area and the saved settings": "Khôi phục cả vùng khởi động và các cài đặt đã lưu",
    "Clear the whole flash of the ESP32": "Xóa toàn bộ flash của ESP32",
    "This removes the bootloader, the app and the saved settings.":
        "Lệnh này xóa bộ khởi động, ứng dụng và các cài đặt đã lưu.",
    "Set up the microphone and the alert pin of the ESP32": "Cài đặt mic và chân báo động của ESP32",
    "Without options, show the saved settings. Each option that you give is saved on the board.\n"
    "The suggested pins are I2S 4, 5, 6 and PDM 42, 41. Connect the microphone with the power off.":
        "Nếu không có tùy chọn, lệnh hiện cài đặt đã lưu. Bo lưu mỗi tùy chọn mà bạn ghi.\n"
        "Các chân gợi ý là 4, 5, 6 cho I2S và 42, 41 cho PDM. Hãy ngắt điện trước khi nối mic.",
    "Microphone type": "Loại mic",
    "Clock (SCK, BCLK or CLK)": "Chân xung nhịp (SCK, BCLK hoặc CLK)",
    "Word select of an I2S microphone (WS or LRCL)": "Chân chọn kênh của mic I2S (WS hoặc LRCL)",
    "Data (SD, DOUT or DAT)": "Chân dữ liệu (SD, DOUT hoặc DAT)",
    "Left when the L/R pin is on GND": "Chọn left khi chân L/R nối GND",
    "Amplification in dB": "Độ khuếch đại, tính bằng dB",
    "GPIO that is active during an alert, -1 for none": "GPIO bật khi có cảnh báo, -1 nếu không dùng",
    "Level of the pin during an alert": "Mức của chân khi có cảnh báo",
    "How long the pin stays active": "Thời gian chân báo động bật",
    "Listen for 3 seconds and print the highest level": "Nghe 3 giây và in mức âm lớn nhất",
    "Activate the alert pin for 2 seconds": "Bật chân báo động trong 2 giây",
    "Connect the ESP32 to a Wi-Fi network": "Kết nối ESP32 với một mạng Wi-Fi",
    "Without options, show the network and its state. With --name, the command asks for the password and saves\n"
    "both on the board. A script can send the password on the standard input. The ESP32 only uses 2.4 GHz.\n"
    "The board never sends the password back, but a firmware backup of the board contains it.":
        "Nếu không có tùy chọn, lệnh hiện mạng và trạng thái của nó. Với --name, lệnh hỏi mật khẩu rồi lưu cả hai\n"
        "vào bo. Script có thể gửi mật khẩu qua đầu vào chuẩn. ESP32 chỉ dùng được Wi-Fi 2,4 GHz.\n"
        "Bo không bao giờ gửi lại mật khẩu, nhưng bản sao lưu firmware của bo có chứa mật khẩu.",
    "Name of the network (SSID)": "Tên mạng (SSID)",
    "Remove the saved network from the board": "Xóa mạng đã lưu khỏi bo",
    "The network has no password": "Mạng không có mật khẩu",
    "Choose the MQTT server that gets the alerts of the ESP32": "Chọn server MQTT nhận cảnh báo của ESP32",
    "Without options, show the server and its state. With --server, save a server on the board. The connection always\n"
    "uses TLS. With --user, the command asks for the password. A script can send it on the standard input.\n"
    "The board never sends the password back, but a firmware backup of the board contains it.":
        "Nếu không có tùy chọn, lệnh hiện server và trạng thái của nó. Với --server, lệnh lưu một server vào bo. Kết nối\n"
        "luôn dùng TLS. Với --user, lệnh hỏi mật khẩu. Script có thể gửi mật khẩu qua đầu vào chuẩn.\n"
        "Bo không bao giờ gửi lại mật khẩu, nhưng bản sao lưu firmware của bo có chứa mật khẩu.",
    "Name or IPv4 address of the server. The usual port is 8883": "Tên hoặc địa chỉ IPv4 của server. Cổng thường dùng là 8883",
    "Remove the saved server from the board": "Xóa server đã lưu khỏi bo",
    "Send a test message to the server and wait for its confirmation": "Gửi một tin thử tới server rồi chờ server xác nhận",
    "User name on the server": "Tên tài khoản trên server",
    "Certificate of your own authority (PEM or DER). A public one needs no file":
        "Chứng chỉ của CA riêng (PEM hoặc DER). Chứng chỉ công khai không cần file",
    "Read the alerts that the ESP32 heard without the computer":
        "Đọc các cảnh báo mà ESP32 tự nghe được khi không có máy tính",
    "Move the alerts from the board into the alert log of the active workspace, then show the newest rows.":
        "Chuyển cảnh báo từ bo vào log cảnh báo của dự án đang dùng, rồi hiện các dòng mới nhất.",

    # real-life
    "Prepare recordings, detect events and evaluate alerts": "Chuẩn bị bản ghi, phát hiện âm thanh và chấm điểm cảnh báo",
    "Prepare recordings for detection and review": "Chuẩn bị bản ghi để chạy mô hình và nghe lại",
    "Decode audio to 32 kHz mono and save playback clips and spectrograms.\n"
    "Use the folder name printed for each recording as its ID.":
        "Đổi âm thanh sang 32 kHz mono, rồi lưu các đoạn nghe và ảnh phổ.\n"
        "Dùng tên thư mục được in ra làm mã của bản ghi.",
    "One or more audio files": "Một hoặc nhiều tệp âm thanh",
    "Prepare a bundled recording": "Chuẩn bị một bản ghi có sẵn",
    "Playback segments per recording (default: %(default)s)": "Số đoạn nghe cho mỗi bản ghi (mặc định: %(default)s)",
    "Attach portable JSON predictions to a recording without loading a detector":
        "Gắn kết quả JSON vào một bản ghi mà không cần chạy mô hình",
    "RSED result v1 file": "Tệp kết quả RSED v1",
    "Export events from a saved native or imported run to a new CSV":
        "Xuất các sự kiện của một lần chạy đã lưu hoặc đã nhập ra tệp CSV mới",
    "Saved JSON file name or path printed by import-results":
        "Tên tệp JSON đã lưu, hoặc đường dẫn mà import-results in ra",
    "New CSV file": "Tệp CSV mới",
    "Detect events in prepared recordings on the PC": "Chạy mô hình trên máy tính với các bản ghi đã chuẩn bị",
    "Run every profile of the selected detector on each recording.\n"
    "Built-in results use model_<detector>.json. External results appear in Saved runs.\n"
    "Open 'rsed review real-life' to listen and inspect alerts.":
        "Chạy mọi môi trường của mô hình đã chọn trên từng bản ghi.\n"
        "Kết quả của mô hình có sẵn nằm trong model_<detector>.json. Kết quả của mô hình riêng nằm trong "
        "các lần chạy đã lưu.\n"
        "Mở 'rsed review real-life' để nghe và xem các cảnh báo.",
    "Recording ID from 'prepare' or 'all'": "Mã bản ghi mà 'prepare' in ra, hoặc 'all'",
    "Fail if cached features are missing or stale": "Báo lỗi nếu đặc trưng đã lưu bị thiếu hoặc đã cũ",
    "Measure event recall and alert precision against your labels":
        "Tính recall của sự kiện và precision của cảnh báo theo nhãn của bạn",
    "Score the alerts saved by 'rsed real-life run' or 'rsed real-life board'.\n"
    "Label events and judge alerts in 'rsed review real-life' first.":
        "Chấm điểm các cảnh báo do 'rsed real-life run' hoặc 'rsed real-life board' lưu lại.\n"
        "Trước đó, hãy gắn nhãn sự kiện và đánh giá cảnh báo trong 'rsed review real-life'.",
    "Results to score (default: %(default)s)": "Kết quả cần chấm điểm (mặc định: %(default)s)",
    "Write results.json here (default: <workspace>/benchmarks/<model>[_board])":
        "Nơi ghi results.json (mặc định: <workspace>/benchmarks/<model>[_board])",
    "Compare manual alert judgments with those inferred from labels":
        "So đánh giá cảnh báo của bạn với đánh giá suy ra từ nhãn",
    "Detector IDs from 'rsed detectors' (default: all)": "Các mã mô hình trong 'rsed detectors' (mặc định: tất cả)",
    "Write comparison JSON (default: <workspace>/benchmarks/auto_verdicts.json)":
        "Nơi ghi tệp so sánh JSON (mặc định: <workspace>/benchmarks/auto_verdicts.json)",
    "Align a video with a recording for playback in the review app":
        "Khớp video với bản ghi để xem trên trang nghe và gắn nhãn",
    "Match videos to recordings by their sound. A video with the same name comes first.\n"
    "The review page does this without a command for a video with the same name.\nRequires FFmpeg.":
        "Tìm video của bản ghi dựa vào âm thanh. Video cùng tên được thử trước.\n"
        "Với video cùng tên, trang web tự làm việc này mà không cần lệnh.\nCần FFmpeg.",
    "Recording ID from 'prepare' (default: all)": "Mã bản ghi mà 'prepare' in ra (mặc định: tất cả)",
    "Replace existing aligned videos": "Thay các video đã khớp trước đó",
    "Folder with the videos (default: the folder of each original audio file)":
        "Thư mục chứa video (mặc định: thư mục của từng tệp âm thanh gốc)",
    "Minimum correlation for accepting a match": "Độ tương quan thấp nhất để chấp nhận video",
    "Compare isolated events with the original recording": "So các sự kiện cắt riêng với bản ghi gốc",
    "Prepared recording with labeled events": "Bản ghi đã chuẩn bị và đã có nhãn sự kiện",
    "Replay recordings on an ESP32-S3 and compare with the PC": "Phát lại bản ghi trên ESP32-S3 và so với máy tính",
    "Install the same detector with 'rsed board install' and connect the board over USB.\n"
    "Run 'rsed real-life run' first to cache PC features for comparison.":
        "Cài cùng mô hình bằng 'rsed board install' và nối bo qua USB.\n"
        "Chạy 'rsed real-life run' trước để lưu đặc trưng của máy tính dùng khi so sánh.",
    "Replay JSON for target 'all' (default: <workspace>/benchmarks/replay_<model>.json)":
        "Tệp JSON kết quả khi chạy 'all' (mặc định: <workspace>/benchmarks/replay_<model>.json)",
    "Compare two saved detector runs or imported benchmarks": "So hai kết quả đã lưu hoặc hai bảng điểm đã nhập",
    "Shared profile ID, e.g. home or hospital": "Môi trường mà cả hai mô hình đều có, ví dụ home hoặc hospital",
    "List IDs and profile choices": "Liệt kê các mã và môi trường có thể chọn",
    "Compare imported benchmarks in this workspace": "So các bảng điểm đã nhập vào dự án này",
    "Accept any detected class": "Chấp nhận cảnh báo của mọi loại âm thanh",
    "Limit recall to five seconds from label onset": "Chỉ tính recall trong 5 giây từ khi sự kiện bắt đầu",
    "Write CSV and JSON beside the saved snapshot": "Ghi thêm CSV và JSON cạnh kết quả đã lưu",
    "Print the full comparison as JSON": "In toàn bộ kết quả so sánh thành JSON",
    "Create an offline HTML report from saved detections": "Tạo báo cáo HTML xem được khi không có mạng",
    "Include saved PC and ESP32 results for this detector (default: %(default)s)":
        "Đưa kết quả đã lưu của mô hình này trên máy tính và ESP32 vào báo cáo (mặc định: %(default)s)",
    "One saved result filename, including an imported JSON result":
        "Tên một tệp kết quả đã lưu, kể cả kết quả JSON đã nhập",
    "New .html file (default: workspace reports folder)": "Tệp .html mới (mặc định: thư mục reports của dự án)",
    "Embed the full listening audio for recipients": "Đưa toàn bộ âm thanh vào báo cáo để người nhận nghe được",
    "Initial report language": "Ngôn ngữ khi mở báo cáo",

    # review
    "Open local web apps to listen, label and review alerts":
        "Mở trang web trên máy để nghe, gắn nhãn và duyệt cảnh báo",
    "Listen to recordings, label events and judge detector alerts":
        "Nghe bản ghi, gắn nhãn sự kiện và đánh giá cảnh báo",
    "Review the output of 'rsed real-life prepare' and 'rsed real-life run'.\n"
    "Open the printed address in a browser. Press Ctrl+C to stop the server.":
        "Xem kết quả của 'rsed real-life prepare' và 'rsed real-life run'.\n"
        "Mở địa chỉ được in ra trong trình duyệt. Nhấn Ctrl+C để dừng.",
    "Local web server port (default: %(default)s)": "Cổng của trang web trên máy (mặc định: %(default)s)",
    "Listen to clips created by 'rsed build false-alarms'": "Nghe các đoạn do 'rsed build false-alarms' tạo",
    "Detector used to generate the clips (default: %(default)s)":
        "Mô hình đã dùng để tạo các đoạn (mặc định: %(default)s)",
    "Classify training clips as positives, hard negatives or exclusions":
        "Phân loại các đoạn huấn luyện: đúng loại, dễ nhầm hoặc loại bỏ",
    "Sound class from 'rsed hazards list'": "Loại âm thanh trong 'rsed hazards list'",
    "Clip directory (default: %(default)s)": "Thư mục các đoạn âm thanh (mặc định: %(default)s)",
    "Rebuild audio, images and manifest": "Tạo lại âm thanh, hình ảnh và manifest",
    "Check background clips for real sound events": "Tìm sự kiện thật trong các đoạn âm thanh nền",
    "Directory with manifest.json and clips (default: %(default)s)":
        "Thư mục chứa manifest.json và các đoạn âm thanh (mặc định: %(default)s)",

    # build
    "Train, calibrate and export detectors for PC and ESP32-S3":
        "Huấn luyện, chọn ngưỡng và xuất mô hình cho máy tính và ESP32-S3",
    "Training recipe from 'rsed build recipes' (%(choices)s)": "Công thức trong 'rsed build recipes' (%(choices)s)",
    "List available training recipes": "Liệt kê các công thức huấn luyện",
    "List recipes accepted by --recipe. Some releases have separate build scripts.\n"
    "Use 'rsed detectors' to list installed detectors.":
        "Liệt kê các công thức dùng được với --recipe. Một số phiên bản có script build riêng.\n"
        "Dùng 'rsed detectors' để xem các mô hình đã cài.",
    "Export an INT8 TFLite feature model and metadata with TensorFlow":
        "Dùng TensorFlow để xuất mạng tạo đặc trưng INT8 dạng TFLite và thông tin đi kèm",
    "Prepare mixture lists for crying, laughter and baby cries":
        "Tạo danh sách trộn cho tiếng khóc, tiếng cười và tiếng trẻ khóc",
    "Choose from %(choices)s (default: all)": "Chọn trong %(choices)s (mặc định: tất cả)",
    "Extract or verify cached INT8 features for a recipe": "Tạo hoặc kiểm tra đặc trưng INT8 đã lưu của một công thức",
    "Limit extraction to named parts (default: all)": "Chỉ xử lý các phần được ghi tên (mặc định: tất cả)",
    "Worker processes (default: %(default)s)": "Số tiến trình chạy song song (mặc định: %(default)s)",
    "Check the first ROWS of every cached part with TFLite Micro (default: %(const)s)":
        "Kiểm tra ROWS dòng đầu của từng phần đã lưu bằng TFLite Micro (mặc định: %(const)s)",
    "Train classifiers and reuse unchanged ones from the cache":
        "Huấn luyện các bộ phân loại và dùng lại những bộ không thay đổi",
    "Train even if the cached heads are up to date": "Huấn luyện lại dù các bộ phân loại đã lưu vẫn còn mới",
    "Calibrate a detector, save the bundle and evaluate it": "Chọn ngưỡng cho mô hình, lưu thành gói và chấm điểm",
    "Retrain the classifier heads": "Huấn luyện lại các bộ phân loại",
    "Date saved in the spec (default: today)": "Ngày ghi trong spec (mặc định: hôm nay)",
    "Cut background alerts into clips for 'rsed review false-alarms'":
        "Cắt các cảnh báo trên âm thanh nền thành đoạn cho 'rsed review false-alarms'",
    "Generate ESP32-S3 detector headers in rsed_c/core/models/":
        "Tạo tệp header của mô hình cho ESP32-S3 trong rsed_c/core/models/",
    "One or more detector IDs from 'rsed detectors'": "Một hoặc nhiều mã mô hình trong 'rsed detectors'",

    # data
    "Download and verify SINS, FSD50K and ESC-50 datasets": "Tải và kiểm tra các bộ dữ liệu SINS, FSD50K và ESC-50",
    "Download one dataset or all three": "Tải một hoặc cả ba bộ dữ liệu",
    "Download SINS Node 1, FSD50K or ESC-50. SINS and FSD50K support resuming.\n"
    "Choose esc50 for the ESP32-S3 firmware test clip.":
        "Tải SINS Node 1, FSD50K hoặc ESC-50. SINS và FSD50K có thể tải tiếp khi bị ngắt.\n"
        "Chọn esc50 để có đoạn âm thanh thử của firmware ESP32-S3.",
    "Dataset to fetch (default: %(default)s)": "Bộ dữ liệu cần tải (mặc định: %(default)s)",
    "Dataset directory (default: %(default)s)": "Thư mục dữ liệu (mặc định: %(default)s)",
    "Verify downloaded SINS Node 1 and FSD50K files": "Kiểm tra các tệp SINS Node 1 và FSD50K đã tải",
    "Wait for both download manifests": "Chờ đến khi có đủ manifest của cả hai lần tải",

    # hazards
    "Inspect sound classes and prepare training audio": "Xem các loại âm thanh và chuẩn bị âm thanh huấn luyện",
    "List hazard classes, training tiers and AudioSet labels": "Liệt kê loại âm thanh, nhóm huấn luyện và nhãn AudioSet",
    "Select isolated examples and split them into tuning and test sets":
        "Chọn các mẫu âm thanh riêng lẻ và chia thành bộ tune và bộ test",
    "FSD50K directory (default: %(default)s)": "Thư mục FSD50K (mặc định: %(default)s)",
    "ESC50 directory (default: %(default)s)": "Thư mục ESC50 (mặc định: %(default)s)",
    "AOB directory (default: %(default)s)": "Thư mục AOB (mặc định: %(default)s)",
    "SINS directory (default: %(default)s)": "Thư mục SINS (mặc định: %(default)s)",
    "Output CSV with a Markdown summary alongside it (default: %(default)s)":
        "Tệp CSV kết quả, kèm một bản tóm tắt Markdown (mặc định: %(default)s)",
    "Render mixtures and background streams and cache model outputs":
        "Tạo âm thanh trộn và âm thanh nền, rồi lưu đầu ra của mạng",
    "Build audio from the event CSV and background datasets.\n"
    "Run 'rsed hazards select' first. Use --limit for a short trial.":
        "Tạo âm thanh từ tệp CSV sự kiện và các bộ dữ liệu nền.\n"
        "Chạy 'rsed hazards select' trước. Dùng --limit để thử nhanh.",
    "selection": "chọn dữ liệu",
    "audio sources": "nguồn âm thanh",
    "windows and cache": "cửa sổ và dữ liệu lưu tạm",
    "runtime": "khi chạy",
    "Taggers from %(choices)s (default: mn02 mn04)": "Các mạng, chọn trong %(choices)s (mặc định: mn02 mn04)",
    "Audio conditions from %(choices)s (default: all)": "Điều kiện âm thanh, chọn trong %(choices)s (mặc định: tất cả)",
    "tune and test by default. val is for CochlScene only": "Mặc định là tune và test. val chỉ dành cho CochlScene",
    "mix for events, stream for background (default: both)": "mix cho sự kiện, stream cho âm thanh nền (mặc định: cả hai)",
    "Use only the first N rows of each set": "Chỉ dùng N dòng đầu của mỗi bộ",
    "Output of 'rsed hazards select' (default: %(default)s)": "Kết quả của 'rsed hazards select' (mặc định: %(default)s)",
    "Sample every Nth SINS minute (default: %(default)s)": "Cứ N phút của SINS thì lấy một phút (mặc định: %(default)s)",
    "Use the first N contiguous hours of each SINS split": "Dùng N giờ liền nhau đầu tiên của mỗi phần SINS",
    "Scene group (default: all). Options include hospital_approx, home_approx, outdoor, hard_negative":
        "Nhóm địa điểm (mặc định: tất cả). Gồm hospital_approx, home_approx, outdoor, hard_negative",
    "Window duration in seconds (default: %(default)s)": "Độ dài cửa sổ, tính bằng giây (mặc định: %(default)s)",
    "Time between windows in seconds (default: %(default)s)":
        "Khoảng cách giữa hai cửa sổ, tính bằng giây (mặc định: %(default)s)",
    "Random mixtures per tune or val event (default: %(default)s)":
        "Số bản trộn ngẫu nhiên cho mỗi sự kiện tune hoặc val (mặc định: %(default)s)",
    "Append text to cache names": "Thêm chữ này vào cuối tên tệp lưu tạm",
    "Save FP32 backbone embeddings for each window": "Lưu embedding FP32 của mạng cho từng cửa sổ",
    "Replace existing cached tables": "Ghi đè các bảng đã lưu",
    "Compute device (default: %(default)s)": "Thiết bị tính toán (mặc định: %(default)s)",
    "Directory with pretrained checkpoints": "Thư mục chứa trọng số của các mạng",
    "Recordings per batch (default: %(default)s)": "Số bản ghi trong mỗi lượt (mặc định: %(default)s)",
    "Windows per tagger call (default: %(default)s)": "Số cửa sổ cho mỗi lần chạy mạng (mặc định: %(default)s)",
    "Data loader workers (default: %(default)s)": "Số tiến trình đọc dữ liệu (mặc định: %(default)s)",
    "Hide progress bars": "Ẩn thanh tiến độ",
}


class VietnameseHelp(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, "cách dùng: " if prefix is None else prefix)


def translate(parser: argparse.ArgumentParser) -> None:
    """Translate the help of a parser and its commands. A text without a translation stays in English."""
    parser.formatter_class = VietnameseHelp
    parser.description = VI.get(parser.description, parser.description)
    if parser.epilog:
        parser.epilog = re.sub(r"Run ('rsed .+ --help') for command details\.", r"Chạy \1 để xem chi tiết của từng lệnh.",
                               re.sub(r"\AExamples$", "Ví dụ", parser.epilog, flags=re.M))
    for group in parser._action_groups:
        group.title = VI.get(group.title, group.title)
    for action in parser._actions:
        action.help = VI.get(action.help, action.help)
        if isinstance(action, argparse._SubParsersAction):
            for choice in action._choices_actions:
                choice.help = VI.get(choice.help, choice.help)
            for command in action.choices.values():
                translate(command)
