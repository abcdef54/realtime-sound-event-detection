import { useEffect, useRef, useState } from "react";
import { C, Figure, Table, num, pct } from "../2026-11-30/charts";
import data from "./data.json";
import "../2026-11-30/report.css";
import "../2026-12-02/report.css";
import "./report.css";

const audio = import.meta.glob("./media/*.mp3", { eager: true, query: "?url&no-inline", import: "default" });
const modes = {
  class_aware_at_5s: "Class-aware @5s",
  class_aware_any: "Class-aware @any",
  class_agnostic_at_5s: "Class-agnostic @5s",
  class_agnostic_any: "Class-agnostic @any",
};
const sites = { hospital: "Bệnh viện", home: "Yên tĩnh" };
const names = {
  explosion: "Tiếng nổ / pháo", glass_break: "Kính vỡ", scream: "Tiếng hét",
  adult_cry: "Người lớn khóc", alarm: "Chuông báo động", siren: "Còi hú",
  baby_cry: "Trẻ khóc", dog_bark: "Chó sủa",
};
const [base, previous] = data.series;
const current = data.series.at(-1);
const count = current.hospital.events;
const delta = v => (v > 0 ? "+" : "") + num(100 * v, 2);

function Switch({ label, options, value, onChange }) {
  return (
    <div className="wr-switch wr-switch-inline" role="group" aria-label={label}>
      {Object.entries(options).map(([key, text]) => (
        <button key={key} type="button" aria-pressed={key === value} className={key === value ? "on" : ""}
          onClick={() => onChange(key)}>{text}</button>
      ))}
    </div>
  );
}

function Recall() {
  const [mode, setMode] = useState("class_aware_any");
  const rows = Object.entries(names);
  return (
    <Figure n={1} title={"Recall theo loại âm thanh · " + modes[mode]}
      caption="Thanh màu cho biết tỉ lệ Strix 4.0 phát hiện được. Vạch đen đánh dấu kết quả 3.2. Chuông báo động chỉ có 6 mẫu và còi hú có 16 mẫu."
      table={{ head: ["Âm thanh", "Ngưỡng", "3.2", "4.0", "Điểm %"],
        rows: [["all", "Tổng"], ...rows].flatMap(([key, name]) => Object.entries(sites).map(([site, label]) => {
          const [a, b] = [previous, current].map(m => key === "all" ? m[site] : m[site].classes[key]);
          return [name, label, a[mode] + "/" + a.events, b[mode] + "/" + b.events, delta((b[mode] - a[mode]) / b.events)];
        })) }}>
      <Switch label="Cách tính recall" options={modes} value={mode} onChange={setMode} />
      <div className="wr-tiles" aria-live="polite">
        {Object.entries(sites).map(([site, label]) => {
          const a = previous[site][mode], b = current[site][mode];
          const { gained, lost } = data.changes[site][mode];
          return (
            <div key={site} className={"wr-tile dec-" + site}>
              <strong><i className="dec-dot" />{label}</strong>
              <div className="dec-score">{pct(a/count, 2)} → <b>{pct(b/count, 2)}</b></div>
              <div>{a} → {b}/{count} · <strong>{delta((b-a)/count)} điểm %</strong></div>
              <div className="wr-tile-note">Bắt thêm {gained} · Bỏ sót {lost} sự kiện 3.2 từng bắt được</div>
            </div>
          );
        })}
      </div>
      <div className="wr-legend">
        <span><i style={{ background: C.s2 }} />4.0 · Bệnh viện</span>
        <span><i style={{ background: C.s1 }} />4.0 · Yên tĩnh</span>
        <span><i className="dec-marker" />3.2 · cùng môi trường</span>
      </div>
      {rows.map(([key, name]) => (
        <div className="dec-row" key={key}>
          <div>{name} <small>({current.hospital.classes[key].events})</small></div>
          <div>
            {Object.entries(sites).map(([site, label]) => {
              const a = previous[site].classes[key], b = current[site].classes[key];
              const old = a[mode]/a.events, now = b[mode]/b.events;
              const text = label + " · " + name + " · 3.2 " + pct(old) + " → 4.0 " + pct(now);
              return (
                <div key={site} className={"dec-bar dec-" + site} title={text} role="img" aria-label={text}>
                  <div><span style={{ width: now * 100 + "%" }} /><i style={{ left: old * 100 + "%" }} /></div>
                  {pct(now)}
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </Figure>
  );
}

function measures(m) {
  const r = m.class_aware_any / m.events, p = m.correct / m.alerts;
  return [r, p, 2 * r * p / (r + p)];
}

function Progress() {
  const [site, setSite] = useState("hospital");
  const initial = measures(base[site]);
  const gains = measures(current[site]).map((v, i) => v - initial[i]);
  return (
    <Figure n={3} title="Từ MN04 đến Strix 4.0 · Class-aware @any"
      caption={`So với MN04, Strix 4.0 tăng ${num(gains[0]*100, 2)} điểm phần trăm recall và ${num(gains[2]*100, 2)} điểm F1. Các thanh dùng cùng thang 0–100%.`}
      table={{ head: ["Mô hình", "Sự kiện bắt được", "Cảnh báo đúng", "F1"],
        rows: data.series.map(m => [m.version, m[site].class_aware_any + "/" + count,
          m[site].correct + "/" + m[site].alerts, pct(measures(m[site])[2], 2)]) }}>
      <Switch label="Ngưỡng trong bảng tiến bộ" options={sites} value={site} onChange={setSite} />
      <Table head={["Mô hình", "Recall", "Precision", "F1"]} highlight={r => r[0] === "4.0"}
        rows={data.series.map(m => [m.version, ...measures(m[site]).map((v, i) => (
          <div key={i} className="dec-meter" style={{ "--score": (v*100) + "%" }}>{pct(v)}</div>
        ))])} />
    </Figure>
  );
}

function Clip({ example }) {
  const { key, site, url, duration, start, end, alert, peaks } = example;
  const player = useRef(null);
  const [time, setTime] = useState(0);
  const src = audio["./media/" + key + ".mp3"];
  const x = t => (100 * t / duration) + "%";
  return (
    <>
      <p><strong>{sites[site]} · {names[key]}</strong> từ {num(start)} đến {num(end)} giây.
        Strix 3.2 không báo. Strix 4.0 báo đúng sau <strong>{num(alert-start)} giây</strong>.</p>
      <div className="dec-wave">
        <div className="dec-region" style={{ left: x(start), width: x(end-start) }} />
        <svg viewBox="0 0 640 200" preserveAspectRatio="none" role="img" aria-label={"Dạng sóng của đoạn " + names[key]}>
          <path stroke={C.accent} strokeWidth="1.6" d={peaks.map((h,i) => `M${2*i+1} ${100-h}v${2*h}`).join("")} />
        </svg>
        <span className="dec-alert" style={{ left: x(alert) }}><b>4.0 · {num(alert)} s</b></span>
        {src && <><i className="dec-cursor" style={{ left: x(time) }} />
          <input type="range" min="0" max={duration} step=".01" value={time} aria-label="Tua đoạn âm thanh"
            onChange={e => { player.current.currentTime = +e.target.value; setTime(+e.target.value); }} /></>}
      </div>
      <div className="dec-scale">{Array.from({ length: duration+1 }, (_, i) => <span key={i}>{i} s</span>)}</div>
      {src && <audio className="rl-audio" ref={player} controls preload="metadata" src={src}
        onTimeUpdate={e => setTime(Math.min(duration, e.currentTarget.currentTime))} />}
      <div className="wr-note"><a href={url} target="_blank" rel="noopener noreferrer">{src ? "Mở video gốc" : "Nghe trên YouTube"}</a>
        {key === "scream" && " · Tiếng hét này là một trong hai nhãn bổ sung sau 02/12."}</div>
    </>
  );
}

function Listening() {
  const [key, setKey] = useState(data.examples[0].key);
  return (
    <Figure n={2} title="Cùng một đoạn âm thanh, hai kết quả"
      caption="Vùng cam là khoảng người nghe đánh dấu. Vạch xanh là lúc 4.0 phát cảnh báo. Thời gian tính từ đầu đoạn trích, kết quả lấy từ lần chạy trên toàn bản ghi.">
      <Switch label="Đoạn nghe thử" options={Object.fromEntries(data.examples.map(e => [e.key, names[e.key]]))}
        value={key} onChange={setKey} />
      <Clip key={key} example={data.examples.find(e => e.key === key)} />
    </Figure>
  );
}

export default function Report() {
  useEffect(() => {
    const section = window.location.hash.split("#")[2];
    if (section) document.getElementById(section)?.scrollIntoView();
  }, []);
  return (
    <article className="web-report dec16">
      <header className="wr-header">
        <div className="wr-kicker">Báo cáo tiến độ • 16/12/2026</div>
        <h1>Strix 4.0 phát hiện thêm những âm thanh nào?</h1>
        <p className="wr-lede">So với Strix 3.2, Strix 4.0 phát hiện thêm <strong>40 sự kiện</strong> với ngưỡng Bệnh viện
          và <strong>14 sự kiện</strong> với ngưỡng Yên tĩnh theo cách chấm Class-aware @any.
          Với ngưỡng Bệnh viện, tỉ lệ phát hiện đúng loại trong 5 giây đầu tăng từ <strong>58,0% lên 70,7%</strong>.</p>
        <nav className="wr-toc" aria-label="Mục lục">
          {[["ket-qua", "1. Kết quả thực tế"], ["nghe-thu", "2. Nghe thử"], ["tien-bo", "3. Từ mô hình gốc đến 4.0"]].map(([id, label]) =>
            <a key={id} href={"#reports/2026-12-16#" + id}
              onClick={e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView(); }}>{label}</a>)}
        </nav>
      </header>

      <section className="wr-section" id="ket-qua">
        <h2>1. Kết quả trên {data.recordings} bản ghi thực tế</h2>
        <p>Nhóm chấm lại các phiên bản trên cùng <strong>{num(data.minutes)} phút</strong> âm thanh từ YouTube, phim và truyền hình.
          Sau <a href="#reports/2026-12-02">báo cáo 02/12</a>, người nghe bổ sung một tiếng hét và một tiếng người lớn khóc,
          nâng tổng số sự kiện từ 353 lên {count}.</p>
        <p className="wr-note">Một mô hình dùng hai bộ ngưỡng để quyết định khi nào phát cảnh báo.
          Bệnh viện dành cho nơi đông người, Yên tĩnh dành cho nơi ít tiếng nền.
          Cả hai cùng chạy trên {data.recordings} bản ghi đã dùng để chọn cấu hình. Hiệu quả tại bệnh viện thực tế vẫn cần được kiểm chứng.</p>
        <p><strong>Recall</strong> là tỉ lệ sự kiện phát hiện được. <strong>Class-aware</strong> yêu cầu đúng loại,
          <strong> Class-agnostic</strong> chỉ cần có cảnh báo. <strong>@5s</strong> giới hạn 5 giây từ lúc âm thanh bắt đầu.
          <strong> @any</strong> bỏ giới hạn này nhưng cảnh báo vẫn phải khớp thời gian của sự kiện.</p>
        <details className="wr-note">
          <summary>Quy tắc khớp thời gian và loại âm thanh</summary>
          <p>Mô hình xét từng đoạn dài 2 giây, dịch 1 giây mỗi lần. Đoạn phát cảnh báo phải giao với sự kiện hoặc 2 giây ngay sau đó.
            Độ trễ tính đến cuối đoạn. Có hai cặp âm dễ nhầm là chuông báo động với còi hú và tiếng hét với tiếng người lớn khóc.
            Nếu mô hình báo âm còn lại trong cặp, điểm của loại được gán nhãn phải đạt ít nhất 0,9 mới được tính đúng.</p>
        </details>
        <Recall />
        <p>Ở Class-aware @any với ngưỡng Bệnh viện, mức tăng lớn nhất đến từ <strong>trẻ khóc</strong> (38 → 52/56),
          <strong> người lớn khóc</strong> (34 → 45/64) và <strong>tiếng hét</strong> (31 → 41/51).
          Kính vỡ tăng từ 9 lên 15/44, vẫn là loại khó phát hiện nhất.</p>
      </section>

      <section className="wr-section" id="nghe-thu">
        <h2>2. Những âm thanh Strix 3.2 bỏ sót</h2>
        <Listening />
      </section>

      <section className="wr-section" id="tien-bo">
        <h2>3. Từ mô hình gốc đến Strix 4.0</h2>
        <ul className="wr-points">
          <li><strong>3.6</strong> học cách phân biệt kính vỡ với tiếng bát đĩa và dao kéo. So với 3.5, mỗi bộ ngưỡng bắt thêm 7 lần kính vỡ trong 5 giây đầu.</li>
          <li><strong>3.8</strong> dùng chung bốn bộ phân loại cho cả hai môi trường. Nhóm rà lại thời điểm kính vỡ trong 232 tệp và bổ sung 109 đoạn âm thanh bình thường để dạy mô hình khi nào nên bỏ qua.</li>
          <li><strong>4.0</strong> báo sớm hơn khi có tiếng hét và trẻ khóc ở ngưỡng Bệnh viện, nâng số sự kiện phát hiện trong 5 giây từ 247 lên 251. Ngưỡng Yên tĩnh giữ nguyên.</li>
        </ul>
        <p><strong>Precision</strong> là tỉ lệ cảnh báo đúng. Nhóm ưu tiên đánh giá của người nghe và đối chiếu với nhãn khi chưa có đánh giá.
          <strong> F1</strong> là trung bình điều hòa của precision và recall, nên một chỉ số thấp sẽ kéo F1 xuống.</p>
        <Progress />
        <p>So với 3.2, <strong>F1 ở ngưỡng Bệnh viện tăng từ 70,3% lên 76,1%</strong>.
          Ở ngưỡng Yên tĩnh, precision giảm từ 72,6% xuống 70,1% nên F1 chỉ tăng từ 77,0% lên 77,2%.</p>
        <details className="wr-note">
          <summary>Cách tính mốc gốc MN04 và phạm vi so sánh</summary>
          <p>MN04 là mô hình nhận dạng âm thanh nền tảng của Strix. Nhóm dùng trực tiếp điểm của các loại âm thanh có sẵn
            trong MN04 bản 8 bit, chưa huấn luyện thêm bộ phân loại riêng. Nhóm đặt ngưỡng với mục tiêu tối đa hai đợt cảnh báo mỗi loại
            trên một ngày âm nền của từng môi trường. Đây là mốc đối chiếu dựng lại trên cùng {count} sự kiện.</p>
          <p>Bảng chỉ gồm các phiên bản có kết quả cho cả hai ngưỡng. Bản 3.7 chỉ có Yên tĩnh.
            Mức 76,2% trong <a href="#reports/2026-11-30">báo cáo 30/11</a> đo trên âm thanh phối với nền SINS (tiếng sinh hoạt trong nhà) nên không đưa vào bảng này.</p>
        </details>
      </section>
    </article>
  );
}
