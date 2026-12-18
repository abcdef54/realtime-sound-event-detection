"""Task-oriented help in internal screen order. Queue is F6, Compare is 7."""
GUIDES = {
    "vi": (
        """1 · Bắt đầu và kiểm tra
F10 tạo hoặc đổi dự án. Từng dự án giữ bản ghi và điểm riêng. Các gói mô hình dùng chung.
S chạy mẫu kính vỡ trên PC và lưu vào dự án. Shift+S chọn mẫu khác. A thêm tệp. M mở mic.
Ctrl+R hiện bước đang chạy và thời gian đã qua. Doctor kiểm tra các chức năng trong thư mục tạm, kể cả bo nếu có. Không ghi âm, không nạp firmware và không lưu báo cáo. Dấu ! báo sai khác. Dấu ○ là chưa xác minh.
Ctrl+G xóa kết quả của bộ mẫu ở tab 4 và các so sánh chỉ dùng bộ đó. Chọn gỡ cả gói mẫu nếu muốn thử lại F7.""",

        """2 · Chọn bộ phát hiện
↑↓ xem thông tin. Enter chọn mô hình cho những lần chạy tiếp theo. I xem điểm theo âm thanh.
F7 cài ZIP hoặc thư mục chứa manifest.json. Nút Cài mẫu đưa mô hình FP32 vào danh sách này. Chỉ dùng gói tin cậy. F5 tải lại, F8 gỡ bản đã cài.
Cột ESP32 cho biết định dạng. detect cần firmware khớp với bộ tích hợp. Chọn 8 để xem lý do bị chặn hoặc đổi FP32. INT8 vẫn cần thử trên Waveform v1.
Chọn 3 để chạy bản ghi hoặc 4 để đo thư mục.""",

        """3 · Quản lý và kiểm tra bản ghi
A nhập tệp hoặc thư mục con. / lọc, Z sắp xếp. J mở quản lý, chọn Gỡ rồi xác nhận. Ctrl+U khôi phục bản vừa gỡ. Tệp gốc vẫn còn.
R chạy PC. B chạy PC rồi ESP32 với firmware detect khớp. V đổi nguồn, D lọc cả sai khác thời lượng. Mô hình ngoài chạy trên bo qua tab 4.
Space nghe, Enter chọn cảnh báo. N mở dòng thời gian, W mở phổ và nhãn trên web. K xem hoặc nhập kết quả, X xuất CSV, F9 xuất HTML. F6 mở hàng đợi.""",

        """4 · Đánh giá và đo tốc độ
Chọn bộ dữ liệu bằng ↑↓ rồi nhấn Enter. Ctrl+T mở bộ mẫu hai giây. Để thử âm 440 Hz, chọn rsed_demo_tone hoặc bản INT8 rồi chọn PC.
D thêm thư mục, quét cả thư mục con và lưu đường dẫn vào dự án. Chọn dòng và nhấn Delete để gỡ đường dẫn. Tệp và điểm vẫn còn.
Kiểm tra ESP32 đọc firmware. Chỉ bo có Waveform v1 nhận được gói INT8 tùy chỉnh. Với Strix 4.0, chọn strix_4.0. Esc dừng. H mở lịch sử.
E chấm các bản ghi đã có nhãn. Khi thư viện trống, E chạy mẫu trên PC nếu phù hợp. P đổi môi trường, C đổi cách ghép lớp, T đổi hạn báo. I xem từng âm. F11 nhập, F12 xuất điểm.
Recall là tỷ lệ sự kiện tìm thấy. Precision là tỷ lệ cảnh báo đúng. F1 cân bằng hai tỷ lệ. Thiếu nhãn thì chỉ đọc tốc độ và số cảnh báo. Thời gian ESP32 cần nằm trong bước xử lý.""",

        """5 · Xác minh ESP32-S3
Cắm cáp dữ liệu vào USB Serial/JTAG. O chọn cổng, U đọc lại firmware, số lõi suy luận, bộ nhớ và mã băm. Đóng ứng dụng khác đang giữ cổng.
Với detect, chọn đúng mô hình ở 2, chạy R ở 3 rồi Y ở đây. B chạy cả hai. Kiểm tra cảnh báo ở 3. Với Waveform v1, chạy INT8 ở 4.
Thời gian xử lý trên bo không tính USB. Kịp thời gian không bảo đảm đúng nhãn. Ứng dụng không tự nạp firmware.""",

        """6 · Thu âm trực tiếp trên PC
Chọn bộ tích hợp ở 2. Cài FFmpeg và cấp quyền mic. F5 quét lại, Tab đến danh sách, chọn đầu vào rồi nhấn R.
Theo dõi mức âm và cảnh báo. Mic vẫn hoạt động khi đổi tab. Esc dừng và lưu, X ở tab này hủy. Mở 3 để nghe lại. Doctor chỉ liệt kê đầu vào.""",

        """F6 · Hàng đợi
Lọc ở 3 trước khi mở hàng đợi. P chọn PC hoặc PC rồi ESP32 cho tác vụ mới. K thêm bản đã chọn, A thêm tất cả bản đang hiện.
R chạy, tạm dừng hoặc tiếp tục. D xem nhật ký, Y thử lại, Enter xem kết quả. Delete gỡ một tác vụ, C dọn tác vụ xong. F6 quay về.""",

        """7 · So sánh hai kết quả
Phép so sánh chạy trên PC. Nhãn A và B chỉ nơi suy luận. Chọn A làm mốc, B để đối chiếu. S đổi giữa bản ghi và điểm đã lưu khi có hai bộ điểm.
Muốn so PC với bo, chạy B ở 3 hoặc đo cùng thư mục hai lần ở 4. Chọn cùng cấu hình P, lớp C và hạn T. R so sánh. Nếu thiếu kết quả, chỉ PC có thể chạy bổ sung khi bạn xác nhận.
O xem phạm vi và thời gian. I xem từng âm. F lọc, U duyệt, Enter mở chi tiết, H xem lịch sử, X xuất. Điểm tổng hợp không kèm âm thanh.""",

        """8 · Kiểm tra và chuyển INT8
Cài gói tin cậy bằng F7 ở tab 2. Dòng chưa đạt hiện lý do. Chọn mô hình TFLite FP32 bằng ↑↓ rồi Enter hoặc Ctrl+K. Chọn WAV đại diện. Âm mẫu chỉ để thử thao tác.
Bản mới có đuôi _int8. F8 ở 2 gỡ bản cũ nếu cần chuyển lại. So sánh điểm trước và sau trên cùng dữ liệu.
Theo dõi bước xử lý và thời gian trên thanh trạng thái. Chọn dòng INT8 và nhấn Enter để chuyển sang tab 4 với đúng mô hình. INT8 mới qua kiểm tra định dạng. Ở 4 chọn bản INT8 và ESP32 với Waveform v1 để thử trên bo. PC chuẩn bị đầu vào và đếm điểm lệch. Strix không nhận gói này.""",
    ),
    "en": (
        """1 · Start and verify
F10 switches workspaces. Recordings and scores are local to a workspace. Installed detectors are shared.
S saves a PC sample run. Shift+S selects a sample. A imports files. M opens microphone controls.
Ctrl+R shows the current step and elapsed time. Doctor tests Desktop in temporary storage and checks an attached board. It never records, flashes or saves a report. ! marks differences and ○ means unverified.
Ctrl+G resets demo dataset results and demo-only comparisons. Optionally remove both demo packages to try F7 again.""",

        """2 · Select a detector
Use ↑↓ to inspect, Enter to select and I for scores by sound. F7 installs a trusted ZIP, a folder containing manifest.json or the FP32 demo. F5 refreshes. F8 removes the installed copy.
The ESP32 column distinguishes built-in detect firmware, FP32, INT8 and blocked packages. Open 8 for reasons and conversion. Test INT8 on Waveform v1 from 4.""",

        """3 · Recordings and alerts
A imports files or folders. / filters. Z sorts. J opens management. Confirm Remove to unlist. Ctrl+U restores the latest removal. Originals stay in place.
R runs on PC. B adds ESP32 replay with matching detect firmware. V switches views. D filters differences including spans. Use 4 for external models on ESP32.
Space plays, Enter selects alerts, N opens the timeline. W opens web labels. K opens saved runs. X exports CSV and F9 exports HTML.""",

        """4 · Benchmark
Use ↑↓ and Enter to run a listed dataset. Ctrl+T opens the two-second demo. For the 440 Hz tone, choose rsed_demo_tone or its INT8 copy and run on PC.
D scans a folder and its subfolders. This workspace remembers the path. Delete removes a selected path and keeps files and scores.
Check ESP32 reads the firmware. Custom INT8 needs Waveform v1. For Strix 4.0 choose strix_4.0. Esc stops. H opens history.
E scores labeled runs or starts compatible PC samples in an empty library. P selects profile, C class matching and T deadline. I shows per-sound scores. F11 imports and F12 exports scores.
Recall counts events found. Precision measures correct alerts. F1 balances both. Unlabeled audio measures rate and speed only.""",

        """5 · Verify an ESP32-S3
Connect native USB Serial/JTAG. Close other serial monitors. O picks a port. U reads firmware, memory, inference cores and hashes.
With matching detect firmware, select a detector on 2, run R on 3 then Y here. B runs both. Inspect alerts on 3. For Waveform v1 use 4.
The measured processing deadline excludes USB. Check accuracy separately. RSED never flashes automatically.""",

        """6 · Live PC recording
Select a built-in detector on 2. Install FFmpeg and allow microphone access. F5 rescans. Tab to the input list, choose an input and press R.
Watch the meter and alerts. Recording continues across pages. Esc stops and saves. X here discards. Listen on 3. Doctor only lists inputs.""",

        """F6 · Queue
Filter on 3 first. P sets PC or PC then ESP32 for new tasks. K adds the selected clip and A adds all visible clips.
R starts, pauses or resumes. D shows logs, Y retries and Enter opens results. Delete removes one task and C clears completed tasks. F6 returns.""",

        """7 · Compare
Comparison runs on the PC. A and B identify where inference ran. Select A as baseline and B as candidate. S switches to aggregates when at least two exist.
Run B on 3 or benchmark the same folder on each device on 4. Align profile P, class C and deadline T. R compares. Missing predictions can only be generated on PC after confirmation.
O shows coverage, I sound scores, F filters and U opens review. Enter inspects, H reopens history and X exports. Aggregates contain no audio.""",

        """8 · Check and convert
Install a trusted package with F7 on page 2. Read the reason for blocked rows. Select a float32 TFLite model with ↑↓ and press Enter or Ctrl+K. Choose representative WAV audio. The demo tone is for practice.
Select the separate _int8 copy on 2. F8 removes a previous copy before repeating conversion. Compare accuracy on identical data.
The status bar shows the current step and elapsed time. Press Enter on an INT8 row to use it on page 4. INT8 is a format check. Test on 4 with Waveform v1. The PC prepares input and counts differences. Strix cannot accept these packages.""",
    ),
}
