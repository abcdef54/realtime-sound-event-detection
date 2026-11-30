const benchmarkDirectory = "research/benchmark_results/";
const repo = "https://github.com/abcdef54/realtime-sound-event-detection/blob/feat/labelled-hazard-detection-next/";
const markdown = import.meta.glob("../benchmark_results/**/*.md", {
  eager: true, query: "?raw", import: "default",
});
const attachments = import.meta.glob("../benchmark_results/**/*.{csv,npz,png,jpg,jpeg,webp}", {
  eager: true, query: "?url&no-inline", import: "default",
});

const categories = {
  labelled_hazards: "Cảnh báo theo nhãn",
  sins_node1_normal_baseline: "Bất thường tại nhà · SINS",
  tut_rare2017_anomaly: "Bất thường · TUT Rare 2017",
  tut_rare2017_tagger_alerts: "Cảnh báo · TUT Rare 2017",
  dcase2020t2_knn_anomaly: "Bất thường · DCASE 2020",
  aob_zero_shot_window_sweep: "Zero-shot · AOB",
  context_scene_event_matrix: "Ngữ cảnh âm thanh",
  esp32s3_latency: "Triển khai ESP32-S3",
  esp32s3_parity: "Triển khai ESP32-S3",
  esp32s3_detector: "Triển khai ESP32-S3",
};

export function searchText(text) {
  return text.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "").replace(/đ/g, "d");
}

export const reports = Object.entries(markdown).map(([file, body]) => {
  const id = file.replace("../benchmark_results/", "");
  const title = body.match(/^#\s+(.+)$/m)?.[1] ?? id;
  const category = categories[id.split("/")[0]] ?? "Tổng quan";
  return {
    id, title, category, body,
    search: searchText([title, id.replaceAll("_", " "), category, body].join(" ")),
  };
}).sort((a, b) => a.title.localeCompare(b.title, "vi"));

export const reportsById = new Map(reports.map(report => [report.id, report]));

export function reportHref(id, section = "") {
  return "#research/" + id.split("/").map(encodeURIComponent).join("/") + section;
}

export function sourceHref(href, from, currentReport) {
  if (href.startsWith("#")) return reportHref(currentReport, href);
  if (/^(https?:|mailto:)/i.test(href)) return href;
  if (/^(?:[a-z][a-z\d+.-]*:|\/\/)/i.test(href)) return "";

  const url = new URL(href, "https://repo.invalid/" + from);
  const path = decodeURIComponent(url.pathname.slice(1));
  if (path.startsWith(benchmarkDirectory)) {
    const id = path.slice(benchmarkDirectory.length);
    if (reportsById.has(id)) return reportHref(id, url.hash);
    const asset = attachments["../benchmark_results/" + id];
    if (asset) return asset;
  }
  return repo + url.pathname.slice(1) + url.hash;
}
