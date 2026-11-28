import { Fragment } from "react";
import { families, stages } from "./timeline-data";
import { sourceHref } from "./library";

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

export default function Timeline({ family, setFamily }) {
  const from = "research/model_timeline/index.html";
  return (
    <>
      <section className="intro">
        <h1>Tiến trình phát triển mô hình</h1>
        <p>Từ 527 nhãn âm thanh của EfficientAT đến ba mô hình cảnh báo theo kích thước backbone. Timeline bắt đầu với ngưỡng gốc (0h), sau đó thêm N-shots, hiệu chuẩn tại nhà 24h và các head học từ dữ liệu.</p>
        <a href="#selected" className="mt-3 inline-block text-sm">Xem mô hình đã chọn</a>
      </section>
      <div className="layout">
        <aside className="stage-nav">
          <nav aria-label="Các mốc phát triển">
            <h2>Các mốc phát triển</h2>
            <ol>{orderedStages.map(stage => <li key={stage.id}><a href={"#" + stage.id}>{stage.short}</a></li>)}</ol>
          </nav>
          <details className="methods">
            <summary>Cách đọc kết quả</summary>
            <p>FP32, cửa sổ 2 giây, bước trượt 1 giây. Recall lớn gồm +20/+30 dB. Recall vừa gồm +6/+10 dB và +12 dB cho tiếng hét. Lửa chỉ góp vào số báo giả trong kết quả tổng.</p>
            <p>Báo giả/giờ tính trên 13,58 giờ nền SINS. 0h dùng ngưỡng từ ASC. Sau mốc 24h, các phiên bản chính dùng ngưỡng tại nhà. mAP của backbone đo trên AudioSet.</p>
          </details>
        </aside>
        <section id="timeline" className="min-w-0" aria-label="Timeline">
          <div className="filters" role="group" aria-label="Lọc theo họ mô hình">
            {["all", "1", "2", "4"].map(id => (
              <button key={id} aria-pressed={family === id} onClick={() => setFamily(id)}>{families[id] ?? "Tất cả"}</button>
            ))}
          </div>
          {orderedStages.map(stage => {
            const rows = stage.rows.filter(([id]) => family === "all" || String(id) === family);
            return (
              <Fragment key={stage.id}>
                {stage.id === "base-calibration" && <h2 className="experiment-title">Đối chứng và các phương án đã thử</h2>}
                <article className="stage" id={stage.id}>
                  <h3>{stage.title}</h3>
                  <p>{stage.description}</p>
                  {rows.length ? <ResultTable stage={stage} rows={rows} /> : <p>{families[family]} chưa có kết quả được ghi nhận ở mốc này.</p>}
                  <div className="stage-sources">
                    <a className="source" href={sourceHref(stage.source ?? "../benchmark_results/labelled_hazards/" + stage.file, from)}>{stage.label}</a>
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
