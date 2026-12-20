import { series } from "./web-reports/2026-12-16/data.json";

// Use the same 355-event replay for comparisons across releases, including older models.
function strixReplay(...versions) {
  return {
    columns: ["Mô hình", "Bệnh viện · 5 giây", "Yên tĩnh · 5 giây"],
    rows: versions.map(version => {
      const run = series.find(m => m.version === version);
      return [4, version, ...["hospital", "home"].map(site => {
        const score = run[site];
        return score ? score.class_aware_at_5s + "/" + score.events : "—";
      })];
    }),
  };
}

export const families = {1: "Micrathene", 2: "Tyto", 4: "Strix", 5: "Bubo"};
const scores = ["Mô hình", "Recall lớn", "Recall vừa", "Báo giả/giờ"];
const selectedVariants = {1: "Refit", 2: "Refit", 4: "Folded"};
export const stages = [
  {
    id: "backbone", short: "Backbone gốc", title: "EfficientAT học nhận diện âm thanh",
    continued: () => true,
    description: "Các backbone MobileNetV3 của EfficientAT được huấn luyện trên 527 nhãn AudioSet. Bubo 3.5 dùng checkpoint mn05_as_mAP_443.pt. Bảng ghi mAP trên AudioSet của checkpoint gốc. Dự án chưa có checkpoint AudioSet cho MN03.",
    columns: ["Backbone", "Hệ số chiều rộng", "mAP AudioSet"],
    rows: [[1,"MN01","0,1","0,298"],[2,"MN02","0,2","0,378"],[4,"MN04","0,4","0,432"],[5,"MN05","0,5","0,443"]],
    source: "../../src/rsed/config.py", label: "Thông số checkpoint",
    extraSource: "https://github.com/fschmid56/EfficientAT#pre-trained-models", extraLabel: "Kết quả AudioSet từ EfficientAT"
  },
  {
    id: "baseline", short: "Baseline · 0h", title: "Baseline với ngưỡng ban đầu",
    milestone: ["2026-11-28", "Baseline", "Gom 527 nhãn AudioSet thành chín nhóm cảnh báo và thử ngưỡng gốc trên nền SINS."],
    continued: () => true,
    description: "Scops gom điểm AudioSet thành chín nhóm nguy hiểm. Cứ mỗi giây, hệ thống xét một cửa sổ 2 giây và báo ngay nếu điểm vượt ngưỡng (one-shot). Ngưỡng được chọn trên ASC; đây là lần đầu áp dụng vào căn nhà SINS.",
    columns: scores, rows: [[1, "Baseline · one-shot · 0h", "35,2%", "8,0%", 49],
      [2, "Baseline · one-shot · 0h", "58,2%", "20,4%", 17],
      [4, "Baseline · one-shot · 0h", "58,2%", "20,7%", 14]],
    file: "baseline_0h_to_24h.md", label: "Benchmark baseline trước và sau hiệu chuẩn"
  },
  {
    id: "shots", short: "N-shots · 0h", title: "Thêm xác nhận qua nhiều cửa sổ",
    continued: (_, variant) => variant === "Baseline · n-shots · 0h",
    description: "Vẫn dùng ngưỡng được chọn trên ASC cho từng luật, chưa dùng âm thanh căn nhà. N-shots chọn số lần vượt ngưỡng cần thiết cho từng lớp. Ở Strix, recall lớn tăng từ 58,2% lên 65,3% và báo giả giảm từ 1,03 xuống 0,74 lần/giờ.",
    columns: scores, rows: [[1, "Baseline · one-shot · 0h", "35,2%", "8,0%", 49],
      [1, "Baseline · n-shots · 0h", "38,4%", "8,6%", 40],
      [2, "Baseline · one-shot · 0h", "58,2%", "20,4%", 17],
      [2, "Baseline · n-shots · 0h", "58,1%", "21,1%", 19],
      [4, "Baseline · one-shot · 0h", "58,2%", "20,7%", 14],
      [4, "Baseline · n-shots · 0h", "65,3%", "25,8%", 10]],
    file: "baseline_0h_to_24h.md", label: "Benchmark baseline trước và sau hiệu chuẩn"
  },
  {
    id: "site24", short: "N-shots · 0h và 24h", title: "Hiệu chuẩn 24h tại nhà giảm báo giả",
    continued: (_, variant) => variant === "Baseline · n-shots · 24h",
    description: "Giữ nguyên backbone, nhóm nhãn và luật N-shots. Chỉ các ngưỡng cảnh báo được đặt lại bằng 24 giờ âm thanh nền tại nhà. Với Strix, báo giả giảm từ 0,74 xuống 0,07 lần/giờ, còn recall lớn chuyển từ 65,3% xuống 58,8%. Mốc 24h này là điểm xuất phát cho các thử nghiệm linear head.",
    columns: scores, rows: [[1, "Baseline · n-shots · 0h", "38,4%", "8,6%", 40],
      [1, "Baseline · n-shots · 24h", "33,8%", "8,6%", 12],
      [2, "Baseline · n-shots · 0h", "58,1%", "21,1%", 19],
      [2, "Baseline · n-shots · 24h", "39,9%", "8,3%", 1],
      [4, "Baseline · n-shots · 0h", "65,3%", "25,8%", 10],
      [4, "Baseline · n-shots · 24h", "58,8%", "25,1%", 1]],
    file: "baseline_0h_to_24h.md", label: "Benchmark baseline trước và sau hiệu chuẩn"
  },
  {
    id: "logits", short: "Linear head", title: "Học lại ba lớp khó từ 527 điểm đầu ra",
    continued: () => true,
    description: "Một linear head được train trên CochlScene Train để chấm kính vỡ, tiếng hét và lửa. Sáu nhóm còn lại tiếp tục đọc trực tiếp điểm AudioSet. Recall lớn của MN04 tăng từ 58,8% lên 69,3%.",
    columns: scores, rows: [[2,"Logits","46,6%","9,0%",1],[4,"Logits","69,3%","31,2%",2]],
    file: "tyto_strix_mn02_vs_mn04_fp32.md", label: "So sánh các head"
  },
  {
    id: "base", short: "Head dùng embedding", title: "Bổ sung đặc trưng bên trong backbone",
    continued: () => true,
    description: "Bản Base đưa cả điểm AudioSet lẫn embedding lấy từ các khối convolution vào linear head. Cùng luật cảnh báo, recall lớn tăng lên 49,2% ở MN02 và 74,8% ở MN04. Các thử nghiệm cùng giai đoạn còn có head chỉ dùng embedding và MLP-128.",
    columns: scores, rows: [[2,"Base","49,2%","10,2%",1],[4,"Base","74,8%","38,1%",2]],
    file: "embedding_heads_v6_fp32.md", label: "Các kiến trúc head đã thử"
  },
  {
    id: "base-calibration", short: "Base · 0h, 24h, 48h", title: "Đo tác động của thời gian hiệu chuẩn trên bản Base",
    continued: (_, variant) => variant === "Base · 24h",
    description: "Giữ nguyên linear head và luật chính, chỉ đổi thời lượng nền dùng để chọn ngưỡng. Với Strix, 24h cho recall mức vừa cao nhất trong ba cấu hình và giảm báo giả từ 0,22 xuống 0,15 lần/giờ so với 0h. Với Tyto, thêm ngày thứ hai tăng recall mức vừa từ 10,2% lên 13,3%, nhưng báo giả tăng từ 0,07 lên 0,52 lần/giờ.",
    columns: scores, rows: [[2,"Base · 24h","49,2%","10,2%",1],[2,"Base · 48h","52,0%","13,3%",7],
      [4,"Base · 0h","75,2%","36,4%",3],[4,"Base · 24h","74,8%","38,1%",2],[4,"Base · 48h","72,9%","34,6%",2]],
    file: "strix_evidence_24h_48h_fp32.md", label: "Base · kết quả 24h và 48h",
    extraSource: "https://github.com/abcdef54/realtime-sound-event-detection/blob/d6d961c/src/rsed/metadata/hazard_models/strix_mn04_fp32_w2s_site24h.json", extraLabel: "Strix Base · đối chứng 0h"
  },
  {
    id: "accumulation", short: "Tích lũy thử nghiệm", title: "Cộng bằng chứng qua ba cửa sổ",
    description: "Thử thay luật chính của chuông báo, tiếng trẻ khóc và còi hú bằng tổng điểm có trọng số 1, 0,7 và 0,49, ưu tiên cửa sổ mới nhất. MN02 bắt tốt hơn ở mức vừa, còn MN04 giảm recall. Dự án giữ các bản thay luật này làm đối chứng và tiếp tục với nhánh tích lũy sau khi luật chính bỏ lỡ.",
    columns: scores, rows: [[2,"Thay luật · 24h","50,9%","13,5%",2],[2,"Thay luật · 48h","52,7%","14,1%",1],[4,"Thay luật · 24h","73,6%","36,5%",3],[4,"Thay luật · 48h","70,8%","32,2%",2]],
    file: "strix_evidence_24h_48h_fp32.md", label: "Thử nghiệm tích lũy và hiệu chuẩn"
  },
  {
    id: "fallback", short: "Đời 1", title: "Giữ luật chính, tích lũy khi bỏ lỡ",
    continued: () => true,
    description: "Đời 1 phát cảnh báo ngay khi luật chính bắt được. Sau hai lần bỏ lỡ liên tiếp, nhánh phụ có thể cảnh báo bằng điểm tích lũy. Cấu hình dùng ngân sách báo giả riêng cho nhánh phụ và hiệu chuẩn 24 giờ trở thành mốc để rút gọn. MN01 được chạy bổ sung theo cùng giao thức.",
    columns: scores, rows: [[1,"1 gốc","46,0%","16,9%",17],[2,"1 gốc","60,2%","20,3%",3],[4,"1 gốc","77,5%","41,2%",6]],
    file: "strix_compact_24h_with_mn01.md", label: "Đối chiếu ba backbone"
  },
  {
    id: "calibration", short: "Hiệu chuẩn 48h", title: "Kiểm tra thêm một ngày hiệu chuẩn",
    continued: (_, variant) => variant === "1 gốc · 24h",
    description: "Giữ trọng số đời 1 và hiệu chuẩn lại hai nhánh với 48 giờ nền. So với 24 giờ, MN02 tăng recall lớn nhưng báo giả tăng từ 0,22 lên 0,74 lần/giờ. MN04 giảm recall lớn và báo giả giữ ở 0,44 lần/giờ.",
    columns: scores, rows: [[2,"1 gốc · 24h","60,2%","20,3%",3],[2,"1 gốc · 48h","62,9%","20,9%",10],
      [4,"1 gốc · 24h","77,5%","41,2%",6],[4,"1 gốc · 48h","75,2%","37,3%",6]],
    file: "strix_sins_fallback_48h.md", label: "So sánh ngân sách chung và riêng"
  },
  {
    id: "compact", short: "Rút gọn tham số", title: "Ba cách thu nhỏ đầu ra",
    continued: (family, variant) => variant === selectedVariants[family],
    description: "Sliced giữ phần trọng số cũ sau khi cắt. Refit train lại head trên các đầu vào còn lại. Folded gộp đóng góp của 527 logits vào ba đầu ra có giám sát. Cả ba cách chỉ cần xuất trực tiếp 18 nhãn AudioSet ở MN01/MN02 hoặc 19 ở MN04.",
    columns: ["Mô hình","Tham số","Recall lớn","Báo giả/giờ"],
    rows: [[1,"Sliced","58.347","37,2%",16],[1,"Refit","58.347","48,5%",19],[1,"Folded","58.677","46,0%",17],
      [2,"Sliced","194.227","48,9%",14],[2,"Refit","194.227","62,9%",5],[2,"Folded","194.941","60,1%",3],
      [4,"Sliced","723.631","61,2%",5],[4,"Refit","723.631","75,9%",7],[4,"Folded","725.110","77,5%",6]],
    file: "strix_compact_24h_with_mn01.md", label: "Benchmark các bản rút gọn"
  },
  {
    id: "selected", short: "Đời 1 · Bản rút gọn", title: "Chọn ba cấu hình gọn cho đời 1",
    milestone: ["2026-11-28", "Đời 1", "Refit cho MN01 và MN02, Folded cho MN04. Strix giữ quyết định trên tập test với ít hơn 264.969 tham số."],
    continued: (family, variant) => variant === "1 " + selectedVariants[family],
    description: "Ngày 28/11/2026, dự án chọn Refit cho hai backbone nhỏ để ưu tiên recall mức lớn. Strix dùng Folded vì giữ được từng quyết định của MN04 gốc trên tập test với ít hơn 264.969 tham số. Thời gian CPU là trung vị trên một luồng i7-12700H.",
    columns: ["Mô hình","Tham số","Recall lớn","Recall vừa","0 dB","Báo giả/giờ","CPU"],
    rows: [[1,"1 Refit","58.347","48,5%","16,6%","4,8%",19,"3,972 ms"],[2,"1 Refit","194.227","62,9%","21,8%","5,9%",5,"4,420 ms"],[4,"1 Folded","725.110","77,5%","41,2%","17,5%",6,"5,340 ms"]],
    file: "selected_models_2026-11-28.md", label: "Bản ghi lựa chọn và trọng số"
  },
  {
    id: "board-int8", short: "INT8 trên ESP32-S3", title: "Đưa mô hình INT8 lên ESP32-S3",
    milestone: ["2026-11-29", "ESP32-S3", "Chạy INT8 trên board. Đời 2 đưa cả log-mel, mô hình và luật cảnh báo vào một luồng xử lý trên ESP32-S3."],
    description: "Đời 1 chuyển sang TFLite Micro và ESP-NN. Khi cấp cùng đầu vào INT8, Tyto 1 Refit và Strix 1 Folded khớp từng byte với PC trên 296 cửa sổ. Khi chạy từ audio thô, phép tính log-mel trên hai nền tảng có thể tạo đầu vào INT8 hơi khác nhau. Strix 2 chạy toàn bộ bộ phát hiện từ dòng âm thanh int16 qua USB với trung vị 362,4 ms xử lý mỗi giây. Bảng đo riêng backbone trên một lõi, với vùng nhớ nhanh nhất đủ chỗ cho từng model.",
    columns: ["Backbone", "Thời gian INT8", "Thời gian FP32"],
    rows: [[1, "MN01", "100,6 ms", "1.036 ms"], [2, "MN02", "166,7 ms", "1.855 ms"], [4, "MN04", "299,7 ms", "3.944 ms"]],
    source: "../benchmark_results/esp32s3_latency/README.md", label: "Benchmark trên ESP32-S3",
    extraSource: "../benchmark_results/esp32s3_parity/README.md", extraLabel: "Kiểm tra độ khớp INT8",
  },
  {
    id: "strix-21", short: "Strix 2.1 · Người lớn khóc", title: "Strix 2.1 nhận diện thêm tiếng khóc người lớn",
    milestone: ["2026-11-30", "Strix 2.1", "Strix 2.1 dùng ba giây âm thanh để phân biệt tiếng người lớn khóc với tiếng chó sủa."],
    description: "Strix 2 chưa có lớp tiếng khóc người lớn. Bản 2.1 xét cả đoạn âm thanh hiện tại và đoạn trước đó. Khi hai loại âm thanh dễ nhầm cùng đạt điểm cao, mô hình có thể đổi cảnh báo chó sủa thành tiếng khóc. Bảng đếm số sự kiện phát hiện đúng loại trong 5 giây trên cùng 355 nhãn.",
    ...strixReplay("2", "2.1"),
    file: "adult_cry/README.md", label: "Nghiên cứu tiếng khóc người lớn",
    extraSource: "https://github.com/abcdef54/realtime-sound-event-detection/commit/94e84ff", extraLabel: "Cấu hình Strix 2.1",
  },
  {
    id: "generation-31", short: "Đời 2.2–3.1 · Nhận diện tiếng khóc", title: "Phân biệt trẻ khóc, người lớn khóc và tiếng hét",
    milestone: ["2026-12-01", "Đời 2.2–3.1", "Strix 2.2 học nhận diện trẻ khóc. Đời 3 cải thiện nhận diện người lớn khóc, rồi 3.1 cộng điểm qua ba đoạn liên tiếp."],
    description: "Bản 2.2 học cách phân biệt trẻ khóc với tiếng hét. Strix 3 dùng thêm bốn điểm nhận dạng âm thanh liên quan đến tiếng khóc người lớn. Bản 3.1 kết hợp điểm của ba đoạn âm thanh liên tiếp để phát hiện các âm yếu kéo dài.",
    ...strixReplay("2.2", "3", "3.1"),
    file: "strix22/README.md", label: "Phân biệt tiếng hét và trẻ khóc",
    extraSource: "https://github.com/abcdef54/realtime-sound-event-detection/commit/2fe9082", extraLabel: "Cấu hình Strix 3.1",
  },
  {
    id: "generation-32", short: "Đời 3.2 · Ba head", title: "Ba head và kiểm tra trên 98 bản ghi thực tế",
    milestone: ["2026-12-03", "Đời 3.2", "Tách head khóc trẻ em và người lớn, thêm ngữ cảnh cho tiếng khóc người lớn rồi chạy lại 98 bản ghi trên board."],
    description: "Tyto và Strix 3.2 dùng một head chính, một head khóc trẻ em và một head khóc người lớn với ngữ cảnh hai cửa sổ. Điểm nổ và pháo hoa được gộp bằng luật OR có hiệu chuẩn. Hai bundle được chạy qua 98 bản ghi thực tế trên ESP32-S3 để đối chiếu điểm, cảnh báo và thời gian xử lý với PC. Bảng dưới là recall đúng lớp trong 5 giây trên hỗn hợp SINS test, tách theo mức âm.",
    columns: ["Mô hình", "Recall lớn", "Recall vừa", "Báo giả SINS/giờ"],
    rows: [[2, "3.2", "62,3%", "26,2%", "0,37"], [4, "3.2", "77,3%", "37,3%", "0,29"]],
    source: "../benchmark_results/esp32s3_detector/README.md#strix-32-on-the-esp32-s3--2026-12-03", label: "Kết quả 98 bản ghi trên board",
    extraSource: "../benchmark_results/labelled_hazards/strix_3.2/README.md", extraLabel: "Kiến trúc và đánh giá Strix 3.2",
  },
  {
    id: "generation-33", short: "Đời 3.3 · Vector chung", title: "Một vector đặc trưng chung cho mọi head",
    milestone: ["2026-12-04", "Đời 3.3", "Mọi head dùng chung một vector đặc trưng, bao gồm bốn logit liên quan đến tiếng khóc."],
    description: "Phiên bản 3.3 tạo một vector đặc trưng chung cho mọi head bằng cách nối rồi giải lượng tử hóa hai mảng cache INT8. Mảng int8_main chứa đặc trưng backbone và logit AudioSet trực tiếp. Mảng int8_extra chứa bốn logit liên quan đến tiếng khóc. Head khóc người lớn tiếp tục dùng ngữ cảnh hai cửa sổ. Bảng dùng recall đúng lớp trong 5 giây trên hỗn hợp SINS test.",
    columns: ["Mô hình", "Giá trị mỗi cửa sổ", "Recall lớn", "Recall vừa"],
    rows: [[2, "3.3", "118", "61,2%", "25,1%"], [4, "3.3", "215", "77,8%", "39,2%"]],
    source: "../benchmark_results/shared_head_features/results.csv", label: "So sánh các head dùng vector chung",
    extraSource: "https://github.com/abcdef54/realtime-sound-event-detection/commit/bee6edc", extraLabel: "Thay đổi kiến trúc 3.3",
  },
  {
    id: "generation-34", short: "Đời 3.4 · Weight decay", title: "Điều chỉnh weight decay cho hai head",
    milestone: ["2026-12-08", "Đời 3.4", "Chốt weight decay 0,1 cho head chính và head khóc trẻ em sau khi so các cấu hình trên SINS và CochlScene."],
    description: "Bản 3.4 huấn luyện lại head chính và head khóc trẻ em với weight decay 0,1. Backbone, head khóc người lớn và giao thức hiệu chuẩn được giữ từ 3.3. Bảng dùng recall đúng lớp trong 5 giây trên hỗn hợp SINS test. Nghiên cứu weight decay còn đo các cấu hình trên CochlScene Test.",
    columns: ["Mô hình", "Recall lớn", "Recall vừa", "Báo giả SINS/giờ"],
    rows: [[2, "3.4", "64,6%", "25,5%", "0,37"], [4, "3.4", "78,9%", "39,6%", "0,37"]],
    source: "../benchmark_results/head_weight_decay/results.csv", label: "Kết quả nghiên cứu weight decay",
    extraSource: "../benchmark_results/labelled_hazards/strix_3.4/results.json", extraLabel: "Đánh giá Strix 3.4",
  },
  {
    id: "int8-acceleration", short: "Tăng tốc INT8", title: "Tăng tốc INT8 trên PC và ESP32-S3",
    milestone: ["2026-12-08", "Tăng tốc INT8", "AVX2/VNNI tăng tốc pipeline PC. Trên ESP32-S3, gom convolution đầu và chia lớp 1×1 cho hai lõi giảm độ trễ."],
    description: "Trên PC, delegate AVX2/AVX-VNNI giúp trích xuất 4.608 cửa sổ SINS nhanh hơn 1,85× với MN04 và 2,21× với MN05 khi chạy tám worker. Trên board, tối ưu convolution đầu tiết kiệm khoảng 19 ms ở chế độ một lõi. Bảng bên dưới đo phần cải thiện tiếp theo khi chia lớp 1×1 trong chế độ hai lõi trên cùng firmware. Cả hai model khớp từng byte ở lớp được thay và đầu ra cuối trên tám đầu vào kiểm tra. Số đo MN05 dùng bản export cho benchmark tốc độ.",
    columns: ["Backbone", "Lịch ESP-NN gốc · 2 lõi", "Chia lớp 1×1 · 2 lõi", "Giảm độ trễ"],
    rows: [[4, "MN04", "271,89 ms", "262,35 ms", "3,5%"], [5, "MN05", "345,25 ms", "332,46 ms", "3,7%"]],
    source: "../benchmark_results/esp32s3_latency/README.md#pointwise-convolution-and-internal-ram-on-esp32-s3--2026-12-08",
    label: "Thử nghiệm độ trễ ESP32-S3",
    extraSource: "../../rsed_c/host/int8/README.md", extraLabel: "Benchmark delegate trên PC",
  },
  {
    id: "mn05-study", short: "MN05 · So sánh backbone", title: "Đánh giá MN05 với cùng recipe",
    description: "Các nghiên cứu MN05 so sánh với MN02 và MN04 ở nhà yên tĩnh và trên nền CochlScene giống bệnh viện. Sau khi nghe lại nền và loại clip có sự kiện thật, tác động của việc đổi backbone vẫn phụ thuộc vào mẫu hiệu chuẩn. Bảng báo recall tổng trung bình qua các lượt lấy mẫu lại nền bệnh viện, với ngân sách một báo giả mỗi ngày cho mỗi lớp. Khoảng tin cậy 95% cho chênh lệch MN05 trừ MN04 là −7,8 đến +5,8 điểm phần trăm.",
    columns: ["Backbone", "Recall tổng trung bình"],
    rows: [[4, "MN04", "56,1%"], [5, "MN05", "55,3%"]],
    source: "../benchmark_results/mn05_cochlscene/reviewed_hospital_resampling.csv", label: "Lấy mẫu lại nền CochlScene",
    extraSource: "../benchmark_results/mn05_quiet_home/results.csv", extraLabel: "Nghiên cứu nhà yên tĩnh",
  },
  {
    id: "generation-35", short: "Đời 3.5 · Thêm Bubo", title: "Lọc âm thanh nền và đóng gói Bubo 3.5",
    milestone: ["2026-12-09", "Đời 3.5", "Loại nền có sự kiện thật khỏi đối chứng bệnh viện, phát hành Bubo cùng Tyto và Strix trên một recipe."],
    description: "Dự án nghe lại nền CochlScene và loại 36 clip hiệu chuẩn cùng bốn clip Val có sự kiện thật. Bubo dùng backbone MN05 với 263 giá trị mỗi cửa sổ. Ở mức hiệu chuẩn một báo giả/ngày/lớp, Bubo có ít báo giả hơn trên nền CochlScene Val và recall tổng gần Strix. Ở lần chấm 353 sự kiện trên 98 bản ghi với ngưỡng bệnh viện, Strix có recall đúng lớp trong 5 giây cao nhất trong ba bundle. Dự án đã đóng gói bundle và header C của Bubo. Số đo ESP32-S3 ở mốc tăng tốc dùng bản xuất MN05 dành cho benchmark độ trễ backbone.",
    columns: ["Mô hình", "Giá trị mỗi cửa sổ", "Recall tổng CochlScene", "Báo giả CochlScene Val/giờ", "Recall thực tế trong 5 giây"],
    rows: [[2, "3.5", "118", "44,7%", "1,24", "40,8%"], [4, "3.5", "215", "56,9%", "1,24", "64,3%"],
      [5, "3.5", "263", "56,2%", "0,46", "50,4%"]],
    source: "../benchmark_results/mn05_cochlscene/reviewed_background.csv", label: "Kết quả sau khi nghe lại nền",
    extraSource: "../benchmark_results/real_life_review/bubo_3.5/results.json", extraLabel: "Đánh giá Bubo trên bản ghi thực tế",
  },
  {
    id: "tyto-36", short: "Tyto 3.6", title: "Tyto 3.6 dùng hai block ở cả hai môi trường",
    milestone: ["2026-12-09", "Tyto 3.6", "Bản MN02 dùng b5 và b11, với ngưỡng riêng cho nhà yên tĩnh và bệnh viện."],
    description: "Tyto 3.6 ghép b5, b11 và các logit AudioSet thành 54 giá trị mỗi cửa sổ 2 giây. Hop là 1 giây. Cả hai bộ ngưỡng được hiệu chuẩn ở mức danh nghĩa hai báo giả mỗi ngày cho mỗi lớp. Trên 98 bản ghi với 353 sự kiện lúc đó, bản mới phát hiện đúng lớp trong 5 giây được 215 sự kiện với ngưỡng nhà và 164 sự kiện với ngưỡng bệnh viện.",
    columns: ["Mô hình", "Giá trị mỗi cửa sổ", "Recall thực tế trong 5 giây · nhà", "Recall thực tế trong 5 giây · bệnh viện"],
    rows: [[2, "3.5", "118", "60,1%", "40,8%"], [2, "3.6", "54", "60,9%", "46,5%"]],
    source: "../benchmark_results/labelled_hazards/tyto_3.6/README.md", label: "Tyto 3.6 và kết quả kiểm tra",
    extraSource: "../benchmark_results/labelled_hazards/mn02_block_sweep/README.md", extraLabel: "So sánh 16 tổ hợp block",
  },
  {
    id: "strix-36", short: "Strix 3.6 · Kính vỡ", title: "Strix 3.6 phân biệt kính vỡ với tiếng bát đĩa",
    milestone: ["2026-12-10", "Strix 3.6", "Ở cả hai bộ ngưỡng, Strix 3.6 phát hiện thêm 7 lần kính vỡ trong 5 giây đầu so với 3.5."],
    description: "Người phát triển chọn sáu tín hiệu từ AudioSet, gồm tiếng kính, đồ vật vỡ, bát đĩa và dao kéo. Trong 44 lần kính vỡ, số lần phát hiện đúng trong 5 giây tăng từ 7 lên 14 ở ngưỡng Bệnh viện và từ 16 lên 23 ở ngưỡng Yên tĩnh. Bảng bên dưới tính cả tám loại âm thanh.",
    ...strixReplay("3.5", "3.6"),
    file: "strix_3.6/README.md", label: "Thử nghiệm và kết quả Strix 3.6",
    extraSource: "../benchmark_results/labelled_hazards/strix_full_audioset/selected_early.md", extraLabel: "Cách chọn sáu tín hiệu",
  },
  {
    id: "strix-37", short: "Strix 3.7 Quiet", title: "Strix 3.7 Quiet nhận biết tiếng nói và tiếng cười",
    milestone: ["2026-12-11", "3.7 Quiet", "Bản dành cho nơi yên tĩnh thêm hai tín hiệu để phân biệt tiếng khóc người lớn với lời nói và tiếng cười."],
    description: "Người phát triển chỉ thay bộ phân loại tiếng khóc người lớn và hiệu chỉnh ngưỡng trên âm nền yên tĩnh. So với 3.6, số sự kiện phát hiện đúng trong 5 giây tăng thêm 8. Phiên bản này chỉ có cấu hình Yên tĩnh.",
    ...strixReplay("3.6", "3.7"),
    file: "strix_3.7_quiet/README.md", label: "Kết quả Strix 3.7 Quiet",
    extraSource: "../benchmark_results/labelled_hazards/strix_adult_cry_logits/quiet.md", extraLabel: "Thử nghiệm nhận diện tiếng khóc",
  },
  {
    id: "strix-38", short: "Strix 3.8 · Hai bộ ngưỡng", title: "Strix 3.8 dùng chung một mô hình cho hai môi trường",
    milestone: ["2026-12-14", "Strix 3.8", "Bốn bộ phân loại dùng chung cho cả hai môi trường. Mỗi nơi có ngưỡng cảnh báo riêng."],
    description: "Người phát triển rà lại thời điểm kính vỡ trong 232 tệp và bổ sung 109 đoạn âm thanh bình thường để mô hình học khi nào nên bỏ qua. Trong 5 giây đầu, 3.8 bắt thêm 12 sự kiện so với 3.6 ở ngưỡng Bệnh viện và 4 so với 3.7 Quiet ở ngưỡng Yên tĩnh. Trên 21,57 giờ nền yên tĩnh, số đợt cảnh báo cũng tăng từ 7 lên 12.",
    ...strixReplay("3.6", "3.7", "3.8"),
    file: "strix_3.8/README.md", label: "So sánh các phương án huấn luyện",
    extraSource: "../benchmark_results/labelled_hazards/glass_retrain/README.md", extraLabel: "Rà soát nhãn kính vỡ",
  },
  {
    id: "strix-40", short: "Strix 4.0 · Cảnh báo sớm", title: "Strix 4.0 báo sớm tiếng hét và trẻ khóc",
    milestone: ["2026-12-14", "Strix 4.0", "Ở ngưỡng Bệnh viện, tỉ lệ phát hiện đúng loại trong 5 giây tăng từ 69,58% lên 70,70%. Ngưỡng Yên tĩnh giữ nguyên."],
    description: "Strix 4.0 giữ nguyên bốn bộ phân loại của 3.8, hạ ngưỡng báo sớm tiếng hét và cho phép báo tiếng trẻ khóc ngay sau một đoạn 2 giây nếu điểm đủ cao. Ba bản ghi đóng góp bốn sự kiện bắt thêm, gồm hai tiếng hét liền nhau và hai lần trẻ khóc.",
    ...strixReplay("3.8", "4.0"),
    file: "strix_4.0/README.md", label: "Mô hình và kết quả Strix 4.0",
    extraSource: "../benchmark_results/labelled_hazards/strix_3.8/hospital_early.md", extraLabel: "Thử nghiệm cảnh báo sớm",
  },
  {
    id: "strix-progress", short: "98 bản ghi · Từ MN04 đến 4.0", title: "Từ MN04 đến Strix 4.0 trên 98 bản ghi thực tế",
    milestone: ["2026-12-16", "98 bản ghi", "So với Strix 3.2, Strix 4.0 phát hiện thêm 40 sự kiện ở ngưỡng Bệnh viện và 14 ở ngưỡng Yên tĩnh theo Class-aware @any."],
    description: "Cùng 98 bản ghi từ YouTube, phim và truyền hình được chấm lại trên 355 sự kiện sau khi bổ sung hai nhãn. Bệnh viện và Yên tĩnh là hai bộ ngưỡng áp dụng cho cùng dữ liệu. Các bản ghi này đã được dùng để chọn cấu hình.",
    report: "2026-12-16", label: "Báo cáo tiến độ 16/12",
  },
];
