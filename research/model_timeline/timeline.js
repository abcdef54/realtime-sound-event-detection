const families = {1: "Micrathene", 2: "Tyto", 4: "Strix"};
const reports = "../benchmark_results/labelled_hazards/";
const scores = ["Mô hình", "Recall lớn", "Recall vừa", "Báo giả/giờ"];
const selectedVariants = {1: "Refit", 2: "Refit", 4: "Folded"};
const stages = [
  {
    id: "backbone", short: "Backbone gốc", title: "EfficientAT học nhận diện âm thanh",
    continued: () => true,
    description: "Các backbone đã học 527 nhãn AudioSet. Tên họ hiện tại phản ánh kích thước backbone. MN03 chưa được đo vì dự án chưa có checkpoint AudioSet tương ứng.",
    columns: ["Backbone", "Hệ số chiều rộng", "mAP AudioSet"],
    rows: [[1,"MN01","0,1","0,298"],[2,"MN02","0,2","0,378"],[4,"MN04","0,4","0,432"]],
    source: "../../src/rsed/config.py", label: "Thông số checkpoint"
  },
  {
    id: "baseline", short: "Baseline · 0h", title: "Baseline ban đầu: chưa hiệu chuẩn tại nhà",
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
    extraSource: "../../src/rsed/metadata/hazard_models/strix_mn04_fp32_w2s_site24h.json", extraLabel: "Strix Base · đối chứng 0h"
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
    id: "selected", short: "Mô hình đã chọn", title: "Ba mô hình được chọn",
    continued: (family, variant) => variant === "1 " + selectedVariants[family],
    description: "Ngày 28/11/2026, dự án chọn Refit cho hai backbone nhỏ để ưu tiên recall mức lớn. Strix dùng Folded vì giữ được từng quyết định của MN04 gốc trên tập test với ít hơn 264.969 tham số. Thời gian CPU là trung vị trên một luồng i7-12700H.",
    columns: ["Mô hình","Tham số","Recall lớn","Recall vừa","0 dB","Báo giả/giờ","CPU"],
    rows: [[1,"1 Refit","58.347","48,5%","16,6%","4,8%",19,"3,972 ms"],[2,"1 Refit","194.227","62,9%","21,8%","5,9%",5,"4,420 ms"],[4,"1 Folded","725.110","77,5%","41,2%","17,5%",6,"5,340 ms"]],
    file: "selected_models_2026-11-28.md", label: "Bản ghi lựa chọn và trọng số"
  }
];

const list = document.querySelector("#stages");
const contents = document.querySelector("#contents");
const buttons = document.querySelectorAll("[data-family]");

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function resultTable(stage, rows) {
  const container = document.createElement("div");
  container.className = "scroll";
  container.tabIndex = 0;
  container.setAttribute("role", "region");
  container.setAttribute("aria-label", "Kết quả · " + stage.short);
  const table = document.createElement("table");
  const header = table.createTHead().insertRow();
  for (const text of stage.columns) {
    const cell = element("th", text);
    cell.scope = "col";
    header.append(cell);
  }
  const body = table.createTBody();
  for (const [family, variant, ...values] of rows) {
    const row = body.insertRow();
    const label = element("td", families[family] + " " + variant);
    if (stage.continued?.(family, variant)) {
      row.className = "continued";
      const finalChoice = stage.id === "compact" || stage.id === "selected";
      const status = element("span", finalChoice ? "Bản đã chọn" : "Phát triển tiếp");
      status.className = "selection-status";
      label.append(status);
    }
    row.append(label);
    values.forEach((value, index) => {
      // The stored episode counts all refer to the same held-out SINS stream.
      const display = stage.columns[index + 1] === "Báo giả/giờ"
        ? (value / 13.581072822146947).toLocaleString("vi-VN", {minimumFractionDigits: 2, maximumFractionDigits: 2})
        : value;
      row.append(element("td", display));
    });
  }
  container.append(table);
  return container;
}

function render(family) {
  list.replaceChildren();
  for (const stage of orderedStages) {
    if (stage.id === "base-calibration") list.append(element("h2", "Đối chứng và các phương án đã thử"));
    const article = document.createElement("article");
    article.className = "stage";
    article.id = stage.id;
    article.append(element("h3", stage.title), element("p", stage.description));
    const rows = stage.rows.filter(([id]) => family === "all" || String(id) === family);
    if (rows.length) article.append(resultTable(stage, rows));
    else article.append(element("p", families[family] + " chưa có kết quả được ghi nhận ở mốc này."));
    const source = element("a", stage.label);
    source.className = "source";
    source.href = stage.source || reports + stage.file;
    article.append(source);
    if (stage.extraSource) {
      const extra = element("a", stage.extraLabel);
      extra.href = stage.extraSource;
      extra.className = "source";
      article.append(" · ", extra);
    }
    list.append(article);
  }
  for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.family === family));
}

const comparisons = ["base-calibration", "accumulation", "calibration"];
const orderedStages = [
  ...stages.filter(stage => !comparisons.includes(stage.id)),
  ...comparisons.map(id => stages.find(stage => stage.id === id))
];
for (const stage of orderedStages) {
  const link = element("a", stage.short);
  link.href = "#" + stage.id;
  const item = document.createElement("li");
  item.append(link);
  contents.append(item);
}
for (const button of buttons) button.addEventListener("click", () => render(button.dataset.family));
render("all");
