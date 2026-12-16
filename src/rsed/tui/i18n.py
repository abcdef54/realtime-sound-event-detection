"""Session-local display strings. Keep detector IDs, metric keys and saved data untouched."""
from __future__ import annotations

from dataclasses import dataclass
from unicodedata import combining, normalize


def search_text(value: str) -> str:
    """Allow queries such as 'thu am' and 'danh gia' on Vietnamese terminals."""
    letters = normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(c for c in letters if not combining(c))


@dataclass(frozen=True)
class Translator:
    lang: str

    def percent(self, value: float | None) -> str:
        text = f"{value:.2%}" if value is not None else "—"
        return text.replace(".", ",") if self.lang == "vi" else text

    def error(self, message: str) -> str:
        """Translate known service messages, preserving device diagnostics and file names."""
        if self.lang == "vi":
            for prefix, translated in ERROR_PREFIXES.items():
                if message.startswith(prefix):
                    return translated + self(message.removeprefix(prefix))
            suffix = " already exists. Select it or rename the input file."
            if message.startswith("Recording ID ") and message.endswith(suffix):
                slug = message.removeprefix("Recording ID ").removesuffix(suffix)
                return f"Bản ghi {slug} đã tồn tại. Chọn bản ghi đó hoặc đổi tên tệp."
        return self(message)

    def __call__(self, message: str, **values) -> str:
        text = VI.get(message, message) if self.lang == "vi" else message
        return text.format(**values) if values else text


ERROR_PREFIXES = {
    "Audio file not found: ": "Không tìm thấy tệp âm thanh  ",
    "Cannot read media streams from ": "Không đọc được dữ liệu từ ",
    "Could not extract media. ": "Không thể tách âm thanh. ",
    "Microphone stopped. ": "Mic đã dừng. ",
    "Check the board firmware. It must match ": "Kiểm tra firmware trên bo mạch. Cần dùng đúng bản ",
}


VI = {
    "Check the input device.": "Kiểm tra thiết bị đầu vào.",
    "Check the file.": "Kiểm tra lại tệp.",
    # Navigation and keyboard hints
    "Home": "Trang chủ",
    "Start": "Chính",
    "Detectors": "Mô hình",
    "Recordings": "Bản ghi",
    "Benchmark": "Đánh giá",
    "Live mic": "Thu âm",
    "Model": "Mô hình",
    "Clips": "Tệp",
    "Models": "Mô hình",
    "Audio": "Bản ghi",
    "Scores": "Điểm",
    "Tiếng Việt": "English",
    "Switch between English and Vietnamese": "Chuyển giữa tiếng Anh và tiếng Việt",
    "English   ·   Press G to switch languages": "Tiếng Việt   ·   Nhấn G để đổi ngôn ngữ",
    "Switch languages once the task finishes.": "Hãy đổi ngôn ngữ sau khi tác vụ kết thúc.",
    "1–6 Pages": "1–6 Trang",
    "Tab Focus": "Tab Chọn mục",
    "? Commands": "? Lệnh",
    "Q Quit": "Q Thoát",
    "A Add file   M Mic   S Sample": "A Thêm tệp   M Thu âm   S Mẫu",
    "↑↓ Browse   Enter Select": "↑↓ Duyệt   Enter Chọn",
    "Enter Alerts   V Switch view": "Enter Cảnh báo   V Đổi cách xem",
    "C Class   T Time   P Profile": "C Loại   T Giới hạn   P Môi trường",
    "U Read   Y Replay": "U Kiểm tra   Y Chạy lại",
    "Esc Save   X Discard": "Esc Lưu   X Hủy",
    "R Record   F5 Inputs": "R Thu âm   F5 Tìm mic",
    # Commands, tooltips and dialogs
    "Add file": "Thêm tệp",
    "Import audio or extract sound from a video": "Thêm tệp âm thanh hoặc tách tiếng từ video",
    "Record a microphone and detect sounds live on PC": "Thu từ mic và phát hiện âm thanh trực tiếp trên PC",
    "Run sample": "Chạy mẫu",
    "Try the included glass-break clip on PC": "Chạy thử đoạn kính vỡ trên PC",
    "Find": "Tìm",
    "Search recordings by title or ID": "Tìm bản ghi theo tên hoặc mã",
    "Run on PC": "Chạy trên PC",
    "Run the selected recording on this computer": "Phân tích bản ghi đã chọn trên máy này",
    "Run PC + ESP32": "Chạy PC + ESP32",
    "Run on PC, then ESP32-S3 and compare alerts": "Chạy trên PC rồi ESP32-S3 để so sánh cảnh báo",
    "Switch view": "Đổi cách xem",
    "Cycle through PC, ESP32 and side-by-side results": "Xem riêng PC, riêng ESP32 hoặc so sánh hai kết quả",
    "Show mismatched alerts": "Xem cảnh báo không khớp",
    "Toggle between all alerts and differences in time or sound":
        "Xem tất cả hoặc lọc cảnh báo bị thiếu, lệch thời điểm hay khác loại âm thanh",
    "Web review": "Xem trên web",
    "Open the spectrogram and detections. Run PC if needed": "Xem phổ âm và cảnh báo. Chạy trên PC nếu cần",
    "Export CSV": "Xuất CSV",
    "Export all alerts for the selected recording": "Xuất mọi cảnh báo của bản ghi đã chọn",
    "Profile": "Môi trường",
    "Switch Quiet and Hospital thresholds": "Đổi ngưỡng giữa phòng yên tĩnh và bệnh viện",
    "Class": "Loại âm",
    "Require the correct sound type or accept any": "Yêu cầu đúng loại âm thanh hoặc chấp nhận mọi loại",
    "Time": "Thời gian",
    "Switch between @any and @5s recall": "Đổi giới hạn thời gian giữa @any và @5s",
    "Score local": "Chấm điểm",
    "Score saved PC and ESP32 runs with your labels": "Chấm kết quả PC và ESP32 theo nhãn của bạn",
    "By sound": "Theo loại âm",
    "See recall, precision and F1 for each sound": "Xem Recall, Precision và F1 theo loại âm thanh",
    "Check board": "Kiểm tra bo mạch",
    "Check the firmware and available memory over USB": "Kiểm tra firmware và bộ nhớ trống qua USB",
    "Edit port": "Đổi cổng",
    "Change the serial port for this session": "Chọn cổng kết nối cho phiên này",
    "Run on ESP32": "Chạy trên ESP32",
    "Replay a clip after running it on PC": "Chạy lại bản ghi trên ESP32 sau khi chạy trên PC",
    "Theme": "Đổi giao diện",
    "Light": "Sáng",
    "Dark": "Tối",
    "Switch between light and dark themes": "Chuyển giữa chế độ sáng và tối",
    "Refresh": "Làm mới",
    "Rescan recordings and reset local scores": "Quét lại bản ghi và đặt lại điểm cục bộ",
    "Commands": "Lệnh",
    "Find an action or keyboard shortcut": "Tìm thao tác hoặc phím tắt",
    "Stop": "Dừng",
    "Esc  Stop": "Esc  Dừng",
    "Stop inference or USB replay": "Dừng phân tích hoặc chạy lại qua USB",
    "Quit": "Thoát",
    "Exit RSED": "Thoát RSED",
    "Enter  Confirm": "Enter  Xác nhận",
    "Esc  Cancel": "Esc  Hủy",
    "Esc  Close": "Esc  Đóng",
    "Commands   /   type to search": "Danh sách lệnh   /   nhập để tìm",
    "Try “compare”, “profile” or “USB”": "Thử “so sánh”, “môi trường” hoặc “USB”",
    "↑↓ Choose   Enter Run   Tab Move focus   Esc Close": "↑↓ Chọn   Enter Chạy   Tab Di chuyển   Esc Đóng",
    "Keep video for web playback?": "Giữ video để xem trên web?",
    "Both choices extract the audio for detection. Keep video adds a synced preview. Your original file stays untouched.":
        "Ứng dụng sẽ tách âm thanh để phân tích. Nếu giữ video, bạn có thể xem hình đồng bộ với âm thanh. Tệp gốc vẫn nguyên vẹn.",
    "Y  Keep video": "Y  Giữ video",
    "N  Audio only": "N  Chỉ âm thanh",
    # Home and detectors
    "Record from a microphone, import a file or try the 10 s sample.": "Thu âm từ mic, thêm tệp hoặc chạy thử đoạn mẫu 10 giây.",
    "Detectors   /   Choose a row and press Enter to use it for this session":
        "Mô hình   /   Chọn một dòng rồi nhấn Enter để dùng trong phiên này",
    "Detector": "Mô hình",
    "Backbone": "Mạng nền",
    "Features": "Đặc trưng",
    "Profiles": "Môi trường",
    "Quiet": "Yên tĩnh",
    "Hospital": "Bệnh viện",
    "Published recall": "Tỷ lệ phát hiện đã công bố",
    "Unavailable. Choose a detector on page 2.": "Không khả dụng. Chọn mô hình ở tab 2.",
    "Last USB check OK": "Kết nối USB tốt",
    "USB not checked": "Chưa kiểm tra USB",
    "No published scores for this detector. Press E to score your labeled runs.":
        "Mô hình này chưa có điểm công bố. Nhấn E để chấm các bản ghi đã gán nhãn.",
    "{types} sound types  ·  {width} features\n{window:g} s window  ·  {hop:g} s step":
        "{types} loại âm  ·  {width} đặc trưng\nCửa sổ {window:g} giây  ·  Bước {hop:g} giây",
    "{clips} recordings\n{models} detectors\n{device}": "{clips} bản ghi\n{models} mô hình\n{device}",
    "{name}   ·   {window:g} s window / {hop:g} s hop\nSounds   {sounds}\nHeads    {heads}":
        "{name}   ·   Cửa sổ {window:g} giây / Bước {hop:g} giây\nÂm thanh   {sounds}\nĐầu phân loại   {heads}",
    "Selected {model} for this session. Press 3 to choose a recording.":
        "Đã chọn {model}. Nhấn 3 để chọn bản ghi hoặc 6 để thu âm.",
    "Ready    /    {path}    /    {count} recordings": "Sẵn sàng    /    {path}    /    {count} bản ghi",
    "Light mode on": "Đã bật chế độ sáng",
    "Dark mode on": "Đã bật chế độ tối",
    "Explosion": "Tiếng nổ",
    "Glass break": "Kính vỡ",
    "Scream": "Tiếng hét",
    "Alarm": "Chuông báo",
    "Baby cry": "Trẻ khóc",
    "Siren": "Còi hú",
    "Dog bark": "Chó sủa",
    "Adult cry": "Người lớn khóc",
    # Recordings
    "Recording ID": "Mã bản ghi",
    "Length": "Độ dài",
    "Recordings   /   {visible} of {total}": "Bản ghi   /   {visible} trên {total}",
    "Show PC only": "Chỉ xem PC",
    "Show ESP32 only": "Chỉ xem ESP32",
    "Compare PC + ESP32": "So sánh cả 2",
    "Show all alerts": "Xem tất cả cảnh báo",
    "Neither device reported any alerts.": "Cả 2 thiết bị đều không có cảnh báo.",
    "All alerts match.": "Tất cả cảnh báo đều khớp.",
    "Differences only  ·  {count} of {total} rows": "Không khớp  ·  {count} trên {total} dòng",
    "No results yet. R runs on PC, B runs on PC + ESP32.": "Chưa chạy. Nhấn R để chạy trên PC, B để chạy PC + ESP32.",
    "No results. Clear the search with /.": "Không tìm thấy. Nhấn / để xóa bộ lọc.",
    "A  Add file   ·   S  Run sample": "A  Thêm tệp   ·   S  Chạy mẫu",
    "Run both devices with B to compare their alerts.": "Nhấn B để chạy cả hai thiết bị và so sánh cảnh báo.",
    "Match requires the same start time, profile and set of sound types.":
        "Cảnh báo khớp khi cùng thời điểm bắt đầu, môi trường và các loại âm thanh.",
    "Select a recording with results first.": "Hãy chọn một bản ghi đã có kết quả.",
    "Saved all alerts": "Đã lưu tất cả cảnh báo",
    "Find recordings": "Tìm bản ghi",
    "Search by title or ID. Leave blank to show all.": "Tìm theo tên hoặc mã. Để trống để xem tất cả.",
    "Select or import a recording first.": "Hãy chọn bản ghi hoặc thêm tệp trước.",
    "Web UI running": "Đã mở giao diện web",
    "Keep RSED open": "Giữ RSED đang chạy",
    "Open this address in your browser": "Mở địa chỉ này trong trình duyệt",
    "Opening web review": "Đang mở giao diện web",
    "Preparing audio and video": "Đang xử lý âm thanh và video",
    "Preparing audio": "Đang xử lý âm thanh",
    "Import cancelled. No files added.": "Đã hủy. Không có tệp nào được thêm.",
    "Choose whether to include a video preview.": "Chọn có giữ video để xem lại hay không.",
    "Checking media tracks": "Đang kiểm tra các luồng âm thanh và video",
    "Add an audio or video file": "Thêm tệp âm thanh hoặc video",
    "Paste a Linux or Windows path, e.g. C:\\Audio\\clip.mp4": "Dán đường dẫn Linux hoặc Windows, ví dụ C:\\Audio\\clip.mp4",
    "Ready. Press R to run on PC or B to run on PC and ESP32-S3.": "Sẵn sàng. Nhấn R để chạy PC, B để chạy cả PC và ESP32-S3.",
    "Preparing sample": "Đang chuẩn bị mẫu",
    "Press A to import a recording first.": "Nhấn A để thêm tệp trước.",
    "PC alerts": "Cảnh báo trên PC",
    "Detection adds {ms} ms of silence": "Thêm {ms} ms im lặng khi phân tích",
    "Replay complete": "Đã chạy lại",
    "Result": "Kết quả",
    "Match": "Khớp",
    "Different": "Khác",
    "PC only": "Chỉ PC",
    "ESP32 only": "Chỉ ESP32",
    "{count} alerts": "{count} cảnh báo",
    "PC {pc}  ·  ESP32 {board}  ·  Matched {matches}  ·  Unmatched {diff}":
        "PC {pc}  ·  ESP32 {board}  ·  {matches} khớp  ·  {diff} không khớp",
    # Benchmarks
    "Run": "Nguồn",
    "Found": "Phát hiện",
    "Class-aware": "Đúng loại",
    "Class-agnostic": "Mọi loại",
    "Correct sound type": "Đúng loại âm thanh",
    "Any sound type": "Mọi loại âm thanh",
    "no delay limit": "không giới hạn độ trễ",
    "within 5 s of the event start": "trong 5 giây từ lúc bắt đầu",
    "Event recall": "Tỷ lệ phát hiện",
    "Local PC": "PC cục bộ",
    "Local ESP32": "ESP32 cục bộ",
    "No scores here yet. Press E to score labeled recordings.": "Chưa có điểm. Nhấn E để chấm bản ghi đã gán nhãn.",
    "No benchmark for this detector yet.": "Mô hình này chưa có kết quả đánh giá.",
    "No breakdown by sound in this report.": "Báo cáo này chưa có điểm theo loại âm thanh.",
    "—  No compatible alert judgments for this mode.": "—  Chưa có đánh giá cảnh báo phù hợp.",
    "Precision uses reviewed and inferred alerts.": "Precision dùng cảnh báo đã duyệt và suy luận.",
    "Precision uses reviewed alerts only.": "Precision chỉ dùng cảnh báo đã duyệt.",
    "{clips} recordings   ·   {events} events   ·   {missed} missed\n{basis}  Enter shows per-sound scores.":
        "{clips} bản ghi   ·   {events} sự kiện   ·   Bỏ sót {missed}\n{basis}  Enter xem điểm từng loại.",
    "Sound            Found    Recall    Correct  Precision      F1\n":
        "Âm thanh          Thấy    Recall       Đúng  Precision      F1\n",
    "\n\nFound = events detected. Correct = valid alerts of that type.\n— = insufficient data. Only recall uses the time limit.\n":
        "\n\nThấy = số sự kiện phát hiện được. Đúng = số cảnh báo đúng loại.\n"
        "— = thiếu dữ liệu. Giới hạn thời gian chỉ áp dụng cho Recall.\n",
    "Scored {model} locally. Published reports are unchanged.": "Đã chấm {model} trên máy. Báo cáo đã công bố vẫn giữ nguyên.",
    "Scoring labeled recordings for {model}": "Đang chấm các bản ghi đã gán nhãn cho {model}",
    "No labeled results yet. Run a clip, then label it in rsed review real-life.":
        "Chưa có kết quả đã gán nhãn. Chạy bản ghi rồi gán nhãn bằng rsed review real-life.",
    # USB
    "ESP32-S3   /   USB connection": "ESP32-S3   /   Kết nối USB",
    "USB serial port": "Cổng USB nối tiếp",
    "Example   COM3": "Ví dụ   COM3",
    "Example   /dev/ttyACM0": "Ví dụ   /dev/ttyACM0",
    "Reading {port}": "Đang đọc cổng {port}",
    "Port    {port}\nClip    {clip}": "Cổng      {port}\nBản ghi   {clip}",
    "Choose on page 3": "Chọn ở tab 3",
    "Last device read    {model}    /    {cores} inference core(s)": "Lần kiểm tra gần nhất    {model}    /    {cores} lõi xử lý",
    "Unknown": "Chưa rõ",
    "Tensor arena used": "Vùng tensor đã dùng",
    "Internal heap free": "RAM trong còn trống",
    "PSRAM free": "PSRAM còn trống",
    "No device reading. Connect a board running the detect firmware.":
        "Chưa có thông tin thiết bị. Kết nối bo mạch chạy firmware detect.",
    "Select Check board to see memory and firmware details.": "Chọn Kiểm tra bo mạch để xem bộ nhớ và firmware.",
    "Read device on {port}": "Đã đọc thiết bị ở cổng {port}",
    "Select a recording on page 3 first.": "Hãy chọn bản ghi ở tab 3 trước.",
    "Replay complete    /    {windows} windows    /    {slug}": "Đã chạy lại    /    {windows} cửa sổ    /    {slug}",
    "Last replay    {model}    /    {slug}\nMedian mel {mel:.1f} ms   ·   Model {invoke:.1f} ms   ·   Rules {detector:.2f} ms\nPress 3 to inspect board alerts.":
        "Lần chạy lại gần nhất    {model}    /    {slug}\nTrung vị mel {mel:.1f} ms   ·   Mô hình {invoke:.1f} ms   ·   Quy tắc {detector:.2f} ms\nNhấn 3 để xem cảnh báo trên bo mạch.",
    "PC saved. ": "Đã lưu kết quả PC. ",
    # Live microphone
    "R  Start recording": "R  Bắt đầu thu",
    "Esc  Stop & save": "Esc  Dừng và lưu",
    "X  Discard": "X  Hủy bản thu",
    "F5  Refresh inputs": "F5  Tìm lại mic",
    "Select a detector on page 2 first.": "Hãy chọn mô hình ở tab 2 trước.",
    "{profiles}   ·   {window:g} s window   ·   {hop:g} s step":
        "{profiles}   ·   Cửa sổ {window:g} giây   ·   Bước {hop:g} giây",
    "Looking for input devices. Your microphone is off.": "Đang tìm thiết bị đầu vào. Mic chưa bật.",
    "No microphone available": "Không có mic khả dụng",
    "Connect a microphone and press F5 to retry.": "Kết nối mic và nhấn F5 để thử lại.",
    "Choose an input and press R. Audio and alerts stay on this computer.":
        "Chọn mic rồi nhấn R. Âm thanh và cảnh báo chỉ lưu trên máy này.",
    "Loading detector and opening microphone…": "Đang tải mô hình và mở mic…",
    "Save the recorded part or discard it.": "Chọn lưu hoặc hủy phần đã thu.",
    "Microphone disconnected. Open tab 6 to save or discard.": "Mic đã ngắt. Mở tab 6 để lưu hoặc hủy.",
    "Microphone off. Press R to start again.": "Đã tắt mic. Nhấn R để thu tiếp.",
    "REC": "THU",
    "Input": "Âm lượng",
    "Silent": "Im lặng",
    "First decision at {duration:g} s": "Kết quả đầu tiên khi thu đủ {duration:g} giây",
    "Window": "Cửa sổ",
    "No alert": "Không có cảnh báo",
    "Recent alerts": "Cảnh báo gần đây",
    "Listening for alerts…": "Đang theo dõi âm thanh…",
    "Discarding recording…": "Đang hủy bản thu…",
    "Stopping and saving audio and alerts…": "Đang dừng và lưu bản thu cùng cảnh báo…",
    "No recording saved.": "Không lưu bản thu.",
    "Saved {slug}   ·   {count} alerts   ·   3  Recordings   ·   W  Web UI":
        "Đã lưu {slug}   ·   {count} cảnh báo   ·   3  Bản ghi   ·   W  Mở web",
    "Default microphone · PulseAudio / PipeWire": "Mic mặc định · PulseAudio / PipeWire",
    "Default microphone · ALSA": "Mic mặc định · ALSA",
    "System microphone": "Mic hệ thống",
    "ffmpeg not found: put it on PATH or set RSED_FFMPEG": "Không tìm thấy FFmpeg. Thêm vào PATH hoặc đặt biến RSED_FFMPEG.",
    "No Windows microphone found. Check your input device and microphone permissions.":
        "Không tìm thấy mic trên Windows. Kiểm tra thiết bị và quyền truy cập mic.",
    "No audio received. Check your microphone and input permissions.": "Không nhận được âm thanh. Kiểm tra mic và quyền truy cập.",
    "Detection fell behind the microphone. Close other busy apps and retry.":
        "Xử lý không kịp tốc độ thu. Đóng bớt ứng dụng và thử lại.",
    # Background tasks
    "Esc stops a run. Open commands once the task finishes.": "Esc để dừng. Mở danh sách lệnh sau khi tác vụ kết thúc.",
    "Skipped invalid recording {slug}": "Đã bỏ qua bản ghi không hợp lệ {slug}",
    "Stopping after the current batch…": "Đang xử lý nốt nhóm hiện tại…",
    "Wait for the current task to finish before quitting.": "Chờ tác vụ hiện tại hoàn tất trước khi thoát.",
    "Esc to stop": "Esc để dừng",
    "A task is already running.": "Đang có tác vụ chạy.",
    "Stopped. No partial result saved.": "Đã dừng. Không lưu kết quả dở dang.",
    "Failed": "Lỗi",
    "Run this recording on the PC with the selected detector first.": "Chạy bản ghi này trên PC với mô hình đã chọn trước.",
    "Choose a filename with a unique recording ID other than 'all'.": "Chọn tên tệp có mã bản ghi riêng và khác 'all'.",
    "This file has no audio track. Choose a recording with sound.": "Tệp này không có âm thanh. Chọn bản ghi có tiếng.",
    "Install ffprobe alongside ffmpeg to import video.": "Cài thêm ffprobe cùng với ffmpeg để nhập video.",
}
