import { Fragment, lazy, Suspense, useState } from "react";
import { families, stages } from "./timeline-data";
import { sourceHref } from "./library";
import Icon from "./Icon";
import { series } from "./web-reports/2026-12-16/data.json";
import TimelineOverview from "./TimelineOverview";

const SoundWave = lazy(() => import("./SoundWave"));

const comparisons = ["base-calibration", "accumulation", "calibration"];
const orderedStages = [
  ...stages.filter(stage => !comparisons.includes(stage.id)),
  ...comparisons.map(id => stages.find(stage => stage.id === id)),
];

const rateFormat = new Intl.NumberFormat("vi-VN", {
  minimumFractionDigits: 2, maximumFractionDigits: 2,
});

function ResultTable({ stage, rows }) {
  return (
    <div className="scroll" tabIndex={0} role="region" aria-label={"Kết quả · " + stage.short}>
      <table>
        <thead><tr>{stage.columns.map(column => <th key={column} scope="col">{column}</th>)}</tr></thead>
        <tbody>
          {rows.map(([family, variant, ...values]) => {
            const continued = stage.continued?.(family, variant);
            const finalChoice = stage.id === "compact" || stage.id === "selected";
            return (
              <tr key={family + variant} className={continued ? "continued" : undefined}>
                <td>
                  {families[family]} {variant}
                  {continued && <span className="selection-status">{finalChoice ? "Bản đã chọn" : "Phát triển tiếp"}</span>}
                </td>
                {values.map((value, index) => {
                  const column = stage.columns[index + 1];
                  return <td key={column}>{column === "Báo giả/giờ" ? rateFormat.format(value / 13.581072822146947) : value}</td>;
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

const modes = [
  ["class_aware_at_5s", "Class-aware @5s"], ["class_aware_any", "Class-aware @any"],
  ["class_agnostic_at_5s", "Class-agnostic @5s"], ["class_agnostic_any", "Class-agnostic @any"],
];

function StrixProgress() {
  const [mode, setMode] = useState("class_aware_any");
  return (
    <div className="strix-progress">
      <div className="filters" role="group" aria-label="Cách tính recall">
        {modes.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={mode === key} onClick={() => setMode(key)}>{label}</button>
        ))}
      </div>
      <p aria-live="polite">
        {mode.startsWith("class_aware") ? "Cần phát hiện đúng loại" : "Chỉ cần có cảnh báo"}
        {mode.endsWith("_5s") ? " trong 5 giây đầu." : " trong khoảng thời gian khớp với sự kiện, không giới hạn 5 giây."}
      </p>
      <div className="scroll">
        <table aria-label="Recall theo phiên bản Strix trên 98 bản ghi">
          <thead><tr><th scope="col">Mô hình</th><th scope="col">Bệnh viện</th><th scope="col">Yên tĩnh</th></tr></thead>
          <tbody>
            {series.map(run => (
              <tr key={run.version} className={run.version === "4.0" ? "continued" : undefined}>
                <th scope="row">{run.version}</th>
                {["hospital", "home"].map(site => {
                  const score = run[site];
                  if (!score) return <td key={site}>—</td>;
                  const recall = score[mode] / score.events;
                  return (
                    <td key={site}>
                      <div className={"timeline-score " + site} style={{ "--recall": recall * 100 + "%" }}>
                        <span>{score[mode]}/{score.events}</span>
                        <strong>{rateFormat.format(recall * 100)}%</strong>
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>MN04 là mô hình nền. Base là bản đầu tiên được huấn luyện thêm. Dấu — nghĩa là chưa có kết quả ở ngưỡng Bệnh viện.</p>
    </div>
  );
}

export default function Timeline({ family, setFamily, section, light }) {
  const from = "research/model_timeline/index.html";
  return (
    <>
      <section className="intro timeline-intro" id="timeline">
        <div className="intro-copy">
          <div className="eyebrow">Real-time sound event detection</div>
          <h1>Tiến trình<br /> phát triển <span>mô hình</span></h1>
          <p>Từ 527 nhãn âm thanh của EfficientAT đến Strix 4.0. Theo dõi cách các dòng Tyto, Strix và Bubo học nhận diện âm thanh nguy hiểm trên PC và ESP32-S3.</p>
          <a className="timeline-shortcut" href="#strix-progress">So sánh 16 mốc trên 98 bản ghi <Icon name="down" size={16} /></a>
        </div>
        <Suspense fallback={<div className="wave" aria-hidden="true" />}>
          <SoundWave light={light} />
        </Suspense>
      </section>
      <TimelineOverview section={section} />
      <div className="layout">
        <aside className="stage-nav">
          <nav aria-label="Các mốc phát triển">
            <h2><Icon name="list" size={21} />Các mốc phát triển</h2>
            <ol>{orderedStages.map(stage => <li key={stage.id}><a href={"#" + stage.id}>{stage.short}</a></li>)}</ol>
          </nav>
          <details className="methods">
            <summary>Cách đọc kết quả</summary>
            <p>Đến đời 1, benchmark dùng FP32, cửa sổ 2 giây, bước trượt 1 giây và 13,58 giờ nền SINS để đo báo giả. Recall lớn gồm +20/+30 dB. Recall vừa gồm +6/+10 dB và +12 dB cho tiếng hét. Lửa chỉ góp vào số báo giả trong kết quả tổng.</p>
            <p>0h dùng ngưỡng từ ASC. Sau mốc 24h, các phiên bản đời 1 chính dùng ngưỡng tại nhà. Các mốc INT8 ghi rõ nền, ngưỡng hoặc phần cứng tương ứng để đối chiếu số đo.</p>
            <p>Các bảng đếm trên 355 sự kiện dùng kết quả chấm lại ngày 16/12. Recall là tỉ lệ sự kiện phát hiện được. Bảng cuối cho phép đổi cách chấm và so sánh hai bộ ngưỡng.</p>
          </details>
        </aside>
        <section className="min-w-0" aria-label="Chi tiết các mốc phát triển">
          <div className="filters" role="group" aria-label="Lọc theo họ mô hình">
            <Icon name="filter" />
            {["all", ...Object.keys(families)].map(id => (
              <button key={id} aria-pressed={family === id} onClick={() => setFamily(id)}>{families[id] ?? "Tất cả"}</button>
            ))}
          </div>
          {orderedStages.map(stage => {
            const rows = stage.rows?.filter(([id]) => family === "all" || String(id) === family);
            return (
              <Fragment key={stage.id}>
                {stage.id === "base-calibration" && <h2 className="experiment-title">Đối chứng và các phương án đã thử</h2>}
                <article className="stage" id={stage.id} tabIndex={-1} aria-labelledby={stage.id + "-title"}>
                  <h3 id={stage.id + "-title"}>{stage.title}</h3>
                  <p>{stage.description}</p>
                  {rows && (rows.length ? <ResultTable stage={stage} rows={rows} /> : <p>{families[family]} chưa có kết quả được ghi nhận ở mốc này.</p>)}
                  {stage.id === "strix-progress" && (family === "all" || family === "4"
                    ? <StrixProgress />
                    : <button className="save-button" onClick={() => setFamily("4")}>Xem bảng so sánh Strix</button>)}
                  <div className="stage-sources">
                    <a className="source" href={stage.report ? "#reports/" + stage.report : sourceHref(stage.source ?? "../benchmark_results/labelled_hazards/" + stage.file, from)}>{stage.label}</a>
                    {stage.report && <a className="source" href={"#reports/" + stage.report + "#nghe-thu"}>Nghe 6 đoạn Strix 3.2 bỏ sót</a>}
                    {stage.extraSource && <a className="source" href={sourceHref(stage.extraSource, from)}>{stage.extraLabel}</a>}
                  </div>
                </article>
              </Fragment>
            );
          })}
        </section>
      </div>
    </>
  );
}
