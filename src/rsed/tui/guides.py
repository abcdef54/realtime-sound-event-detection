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
Cột ESP32 cho biết mô hình đang chạy, đã chạy hoặc có bản sao của bo này. F đưa mô hình đang chọn lên bo: cài mô hình tích hợp lên ESP32-S3 hoặc ESP32, nạp bản INT8 hoặc khôi phục bản sao. Ứng dụng chỉ hỏi sao lưu khi firmware đang chạy chưa có bản sao. FP32 cần đổi ở tab 8 trước.
Chọn 3 để chạy bản ghi hoặc 4 để đo thư mục.""",

        """3 · Quản lý và kiểm tra bản ghi
A nhập tệp hoặc thư mục con. / lọc, Z sắp xếp. J mở quản lý, chọn Gỡ rồi xác nhận. Ctrl+U khôi phục bản vừa gỡ. Tệp gốc vẫn còn.
R chạy PC. B chạy PC rồi ESP32 với mô hình đã nạp. V đổi nguồn, D lọc cả sai khác thời lượng. Dùng đúng bản INT8 đang chạy trên bo.
Space nghe, Enter chọn cảnh báo. N mở dòng thời gian, W mở phổ và nhãn trên web. K xem hoặc nhập kết quả, X xuất CSV, F9 xuất HTML. F6 mở hàng đợi.""",

        """4 · Đánh giá và đo tốc độ
Chọn bộ dữ liệu bằng ↑↓ rồi nhấn Enter. Ctrl+T mở bộ mẫu hai giây. Để thử âm 440 Hz, chọn rsed_demo_tone hoặc bản INT8 rồi chọn PC.
D thêm thư mục, quét cả thư mục con và lưu đường dẫn vào dự án. Chọn dòng và nhấn Delete để gỡ đường dẫn. Tệp và điểm vẫn còn.
Kiểm tra ESP32 đọc firmware. Chọn đúng bản INT8 đã nạp rồi bấm Chạy trên ESP32. Nếu bo đang dùng bản cũ, cập nhật một lần ở tab 8. Với Strix 4.0, chọn strix_4.0. Esc dừng. H mở lịch sử.
E chấm các bản ghi đã có nhãn. Khi chưa có bản ghi, E chạy mẫu trên PC nếu phù hợp. P đổi môi trường, C đổi cách ghép lớp, T đổi hạn báo. I xem từng âm. F11 nhập, F12 xuất điểm.
Recall là tỷ lệ sự kiện tìm thấy. Precision là tỷ lệ cảnh báo đúng. F1 cân bằng hai tỷ lệ. Thiếu nhãn thì chỉ đọc tốc độ và số cảnh báo. Thời gian ESP32 cần nằm trong bước xử lý.""",

        """5 · ESP32 và firmware
Cắm cáp dữ liệu vào USB Serial/JTAG. O chọn cổng, U đọc lại mô hình. Chi tiết mở thông số bộ nhớ và mã băm. Ctrl+L kết nối bo với Wi-Fi. Ctrl+O chọn server MQTT nhận cảnh báo. Đóng ứng dụng khác đang giữ cổng.
Với detect, chọn đúng mô hình ở 2, chạy R ở 3 rồi Y ở đây. B chạy cả hai. Kiểm tra cảnh báo ở 3. Với INT8, bấm Chọn mô hình trên bo nếu cần. Y chạy bản ghi trực tiếp trên ESP32. B chạy cả hai.
Sao lưu firmware đọc toàn bộ flash. Giữ kín thư mục bản sao. Bản sao và khôi phục liệt kê từng bản theo mô hình và giờ máy tính. Enter khôi phục, R đổi tên, Delete chỉ xóa bản sao trên máy tính. Xóa trắng bo xóa toàn bộ flash, sau khi kiểm tra bản sao và hỏi lại. Giữ nguồn và USB trong lúc ghi.
Với bản chạy độc lập, U đọc hai lần trên cùng kết nối. Số cửa sổ tăng cho biết bo đang tự chạy âm thanh từ flash.
Thời gian xử lý trên bo không tính USB. Kịp thời gian không bảo đảm đúng nhãn. Ứng dụng không tự nạp firmware.""",

        """6 · Thu âm trực tiếp
Chọn bộ tích hợp hoặc INT8 ở tab 2. F2 cài FFmpeg. Cấp quyền mic. Nghe từ chọn mic, F5 quét lại. Chạy ở chọn PC hoặc ESP32. ESP32 phải đang chạy đúng mô hình. Nhấn R.
Để dùng mic gắn trên bo, chọn Mic của ESP32 rồi nhấn Ctrl+B để chọn chân. Bo tự nghe khi có điện. Ctrl+E đọc các cảnh báo đó. docs/vi/6-reference/8-hardware.md ghi rõ mic và bo nào dùng được.
Ctrl+N chọn loại âm thanh cần báo và cách báo. Theo dõi mức âm và cảnh báo. Mic vẫn hoạt động khi đổi tab. Esc dừng và lưu, X ở tab này hủy. Mở 3 để nghe lại.
Để nghe nhiều giờ, đặt Lưu thành Chỉ quanh cảnh báo. Ctrl+E mở log cảnh báo. Mic bị ngắt sẽ tự được mở lại. Doctor chỉ liệt kê đầu vào.""",

        """F6 · Hàng đợi
P chọn PC hoặc PC rồi ESP32 cho tác vụ mới. N mở danh sách để chọn nhiều bản ghi. K thêm bản đang chọn ở 3, A thêm mọi bản trong danh sách đã lọc ở 3.
R chạy, tạm dừng hoặc tiếp tục. D xem log, Y thử lại, Enter xem kết quả. Delete gỡ một tác vụ, C dọn tác vụ xong. F6 quay về.""",

        """7 · So sánh hai kết quả
Phép so sánh chạy trên PC. Nhãn A và B chỉ nơi suy luận. Chọn A làm mốc, B để đối chiếu. S ghi nguồn và đổi giữa bản ghi ở 3 với điểm bộ dữ liệu từ 4. N chọn bản ghi hoặc bộ dữ liệu.
Muốn so PC với bo, chạy B ở 3 hoặc đo cùng thư mục hai lần ở 4. Chọn cùng cấu hình P, lớp C và hạn T. R so sánh. Nếu thiếu kết quả, chỉ PC có thể chạy bổ sung khi bạn xác nhận.
O xem phạm vi và thời gian. I xem từng âm. F lọc, U duyệt, Enter mở chi tiết, H xem lịch sử, X xuất. Điểm tổng hợp không kèm âm thanh.""",

        """8 · Chuyển và nạp INT8
Cài gói tin cậy bằng F7 ở tab 2. Dòng chưa đạt hiện lý do. Chọn mô hình TFLite FP32 bằng ↑↓ rồi Enter hoặc Ctrl+K. Chọn WAV đại diện. Âm mẫu chỉ để thử thao tác.
Bản mới có đuôi _int8 và thay dòng FP32 ở đây và ở 2. Bản gốc vẫn chọn được ở 4 để so điểm trên cùng dữ liệu. Delete hoặc F8 gỡ bản INT8 khi cần chuyển lại, hoặc gỡ cả hai.
Theo dõi bước xử lý và thời gian trên thanh trạng thái. Chọn dòng INT8 và nhấn Enter để chuyển sang tab 4 với đúng mô hình. Nếu hiện Đã nạp, bạn có thể chạy ngay ở các tab 3, 4, 5, 6 và F6. Tab 7 so sánh kết quả.
Chọn Nạp mô hình, chọn Âm mẫu hoặc WAV ngắn. Kiểm tra cổng và xác nhận. Chọn sao lưu nếu ứng dụng hỏi. Giữ kết nối USB. Nếu đã có mô hình, chọn Đổi âm thanh hoặc Mở tab 4. Bo sẽ lặp âm thanh lưu trên flash sau khi khởi động, không thu mic. Tab 5 khôi phục firmware cũ.""",
    ),
    "en": (
        """1 · Start and verify
F10 switches workspaces. Recordings and scores are local to a workspace. Installed detectors are shared.
S saves a PC sample run. Shift+S selects a sample. A imports files. M opens microphone controls.
Ctrl+R shows the current step and elapsed time. Doctor tests Desktop in temporary storage and checks an attached board. It never records, flashes or saves a report. ! marks differences and ○ means unverified.
Ctrl+G resets demo dataset results and demo-only comparisons. Optionally remove both demo packages to try F7 again.""",

        """2 · Select a detector
Use ↑↓ to inspect, Enter to select and I for scores by sound. F7 installs a trusted ZIP, a folder containing manifest.json or the FP32 demo. F5 refreshes. F8 removes the installed copy.
The ESP32 column shows whether a model is running, has run or has a backup of this board. F puts the highlighted model on the board. It installs built-in detectors on an ESP32-S3 or ESP32, flashes the INT8 copy or restores a backup. The app asks about a backup only when the current firmware has none. Convert FP32 on 8 first.""",

        """3 · Recordings and alerts
A imports files or folders. / filters. Z sorts. J opens management. Confirm Remove to unlist. Ctrl+U restores the latest removal. Originals stay in place.
R runs on PC. B runs on PC then ESP32 using the matching detector or installed INT8 model. V switches views. D filters differences including spans.
Space plays, Enter selects alerts, N opens the timeline. W opens web labels. K opens saved runs. X exports CSV and F9 exports HTML.""",

        """4 · Benchmark
Use ↑↓ and Enter to run a listed dataset. Ctrl+T opens the two-second demo. For the 440 Hz tone, choose rsed_demo_tone or its INT8 copy and run on PC.
D scans a folder and its subfolders. This workspace remembers the path. Delete removes a selected path and keeps files and scores.
Check ESP32 reads the firmware. Select the installed INT8 model and Run on ESP32. Update older firmware once on 8. For Strix 4.0 choose strix_4.0. Esc stops. H opens history.
E scores labeled runs or starts compatible PC samples in an empty library. P selects profile, C class matching and T deadline. I shows per-sound scores. F11 imports and F12 exports scores.
Recall counts events found. Precision measures correct alerts. F1 balances both. Unlabeled audio measures rate and speed only.""",

        """5 · ESP32 and firmware
Connect native USB Serial/JTAG. Close other serial monitors. O picks a port. U reads the active model. Details shows memory and hashes. Ctrl+L connects the board to Wi-Fi. Ctrl+O chooses the MQTT server for the alerts.
With matching detect firmware, select a detector on 2, run R on 3 then Y here. B runs both. Inspect alerts on 3. For INT8 choose Use board model if needed, then Y for ESP32 or B for both.
Back up firmware reads all flash. Keep snapshots private. Backups and restore lists each copy by model and local time. Enter restores it, R renames, Delete removes the copy from this computer only. Erase board clears the entire flash after a backup check and a confirmation. Keep power and USB connected.
For standalone firmware, U reads the window counter twice. An increasing count confirms local inference.
The measured processing deadline excludes USB. Check accuracy separately. RSED never flashes automatically.""",

        """6 · Live detection
Select a built-in or INT8 detector on 2. F2 installs FFmpeg. Allow microphone access. Listen with chooses the microphone and F5 rescans. Run on chooses the PC or the ESP32. The ESP32 must already run the selected model. Press R.
For a microphone on the board, select ESP32 microphone and press Ctrl+B to choose its pins. The board then listens whenever it has power. Ctrl+E reads those alerts. docs/en/6-reference/8-hardware.md lists the microphones and boards that work.
Ctrl+N selects the sounds that alert you and how. Watch the meter and alerts. Recording continues across pages. Esc stops and saves. X here discards. Listen on 3.
To listen for hours, set Save to Only around alerts. Ctrl+E opens the alert log. A lost microphone is opened again. Doctor only lists inputs.""",

        """F6 · Queue
P sets PC or PC then ESP32 for new tasks. N opens a list where you select several recordings. K adds the recording selected on 3 and A adds every recording in its filtered list.
R starts, pauses or resumes. D shows logs, Y retries and Enter opens results. Delete removes one task and C clears completed tasks. F6 returns.""",

        """7 · Compare
Comparison runs on the PC. A and B identify where inference ran. Select A as baseline and B as candidate. S shows the source and switches between recordings on 3 and dataset scores from 4. N chooses the recordings or the dataset.
Run B on 3 or benchmark the same folder on each device on 4. Align profile P, class C and deadline T. R compares. Missing predictions can only be generated on PC after confirmation.
O shows coverage, I sound scores, F filters and U opens review. Enter inspects, H reopens history and X exports. Aggregates contain no audio.""",

        """8 · Convert and deploy INT8
Install a trusted package with F7 on page 2. Read the reason for blocked rows. Select a float32 TFLite model with ↑↓ and press Enter or Ctrl+K. Choose representative WAV audio. The demo tone is for practice.
The separate _int8 copy replaces the FP32 row here and on 2. The original stays available on 4 to compare accuracy on identical data. Delete or F8 removes the copy before you convert again, or removes both.
The status bar shows the current step and elapsed time. Press Enter on an INT8 row to use it on page 4. After flashing, use 3 for recordings, 4 for datasets, 5 for replay, 6 for PC mic input, F6 for batches and 7 for comparison.
Select Flash model on the INT8 row for independent operation. Choose demo audio or a short WAV. Verify the port and confirm. Back up the current firmware if the app asks. Keep USB connected. If installed, open page 4 or choose Change audio. The board loops the saved audio at boot with no mic input. Restore the previous firmware on 5.""",
    ),
}
