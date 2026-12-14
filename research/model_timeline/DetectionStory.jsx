import { useEffect, useRef } from "react";
import Icon from "./Icon";
import "./story.css";

// Cross-section of the Strix 2 home replay in web-reports/2026-11-30/examples.json,
// 01-home-hit-glass_break. Scores are indexed by the end of each 2 s window.
const scores = [0.00676, 0.00802, 0.00773, 0.50529, 0.97873, 0.92988, 0.9789];
const threshold = 0.9421277046203613;

const chapters = [
  {
    time: "04,76 s",
    title: "Một tiếng vỡ giữa âm nền.",
    text: "Trong bản ghi kính vỡ, tiếng động đầu tiên xuất hiện ở giây 4,76. Mỗi giây, Strix 2 nghe lại hai giây gần nhất để tìm dấu hiệu của kính vỡ.",
  },
  {
    time: "06,00 s",
    title: "Một lần chưa đủ.",
    text: "Điểm nhận diện kính vỡ vượt ngưỡng ở giây thứ 6, rồi giảm xuống dưới ngưỡng ở giây thứ 7. Thiết bị chờ thêm một lần xác nhận.",
  },
  {
    time: "08,00 s",
    title: "Cảnh báo ngay trên thiết bị.",
    text: "Đến giây thứ 8, điểm nhận diện lại vượt ngưỡng. Hai trong ba lần kiểm tra gần nhất đã khớp. ESP32-S3 phát cảnh báo kính vỡ.",
  },
];

function Fragments() {
  // Irregular wedges of a fractured pane, with separate front faces, bevels
  // and reflections. The outer pieces travel farther as the reader scrolls.
  const pieces = Array.from({ length: 52 }, (_, i) => {
    const ring = i % 3;
    const length = 30 + (i * 79 % 104) - 10 * ring;
    const width = length * (0.15 + (i * 37 % 40) / 100);
    const radius = 12 + 65 * ring + i * 53 % 50;
    const angle = i * 137.508;
    const skew = (i * 43 % 57) - 26;
    return (
      <g key={i} transform={`rotate(${angle}) translate(${radius} 0) rotate(${skew})`}>
        <g className="shard" style={{ "--spin": (i % 2 ? 1 : -1) * (i % 27 + 20) + "deg", "--reach": radius + 42 + "px" }}>
          <polygon points={`0,0 ${length},${-width} ${length * 0.79},${width * 0.55}`}
            fill={`url(#glass-${i % 4})`} stroke="#befffa" strokeOpacity=".45" strokeWidth=".75" />
          <path d={`M0 0 L${length * 0.79} ${width * 0.55} l-4 1.5Z`} fill="#92fff1" opacity=".85" />
          <path d={`M${length} ${-width} L${length * 0.79} ${width * 0.55} L${length * 0.64} ${width * -0.16}Z`}
            fill="#b6ffee" opacity={i % 3 === 0 ? 0.42 : 0.1} />
        </g>
      </g>
    );
  });
  return (
    <svg className="glass-field" viewBox="0 0 620 560" aria-hidden="true">
      <defs>
        {["#75ffe5", "#5696ff", "#38d6f8", "#46daba"].map((color, i) => (
          <linearGradient key={color} id={`glass-${i}`} x1="0" y1="0" x2="1" y2={i % 2}>
            <stop stopColor={color} stopOpacity=".06" />
            <stop offset=".53" stopColor={color} stopOpacity=".52" />
            <stop offset=".56" stopColor={color} stopOpacity=".18" />
            <stop offset="1" stopColor={color} stopOpacity=".8" />
          </linearGradient>
        ))}
      </defs>
      <g transform="translate(310 280)">{pieces}</g>
    </svg>
  );
}

function ScorePlot() {
  const x = i => 34 + i * 71;
  const y = value => 250 - value * 192;
  const line = scores.map((score, i) => x(i) + "," + y(score)).join(" ");
  return (
    <figure className="score-plot">
      <figcaption>Điểm nhận diện kính vỡ</figcaption>
      <svg viewBox="0 0 496 300" role="img" aria-label="Điểm vượt ngưỡng 0,942 ở giây 6 và 8, dưới ngưỡng ở giây 7.">
        <defs>
          <linearGradient id="plot-fill" x1="0" x2="0" y1="0" y2="1">
            <stop stopColor="currentColor" stopOpacity=".32" />
            <stop offset="1" stopColor="currentColor" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 0.25, 0.5, 0.75].map(v =>
          <path key={v} d={`M34 ${y(v)}H460`} stroke="var(--color-line)" />)}
        <path d={`M34 ${y(threshold)}H460`} stroke="var(--blue)" strokeDasharray="5 5" />
        <text x="34" y="53" fill="var(--blue)">Ngưỡng 0,942</text>
        <polygon points={`34,250 ${line} 460,250`} fill="url(#plot-fill)" />
        <polyline points={line} pathLength="1" className="plot-trace" stroke="currentColor"
          strokeWidth="3" strokeLinejoin="round" fill="none" />
        {scores.map((value, i) => (
          <g key={i}>
            <circle cx={x(i)} cy={y(value)} r="5" stroke="currentColor" strokeWidth="2"
              fill={value >= threshold ? "currentColor" : "var(--color-paper)"} />
            {i >= 4 && <text textAnchor="middle" x={x(i)} y={i === 5 ? 110 : 33} fill="var(--color-ink)">
              {value.toFixed(3).replace(".", ",")}
            </text>}
            <text textAnchor="middle" x={x(i)} y="280" fill="var(--color-muted)">{i + 2} s</text>
          </g>
        ))}
      </svg>
    </figure>
  );
}

export default function DetectionStory() {
  const story = useRef(null);

  useEffect(() => {
    const root = story.current;
    const steps = [...root.querySelectorAll(".story-step")];
    const desktop = matchMedia("(min-width: 811px) and (min-height: 560px)");
    let frame;
    function sync() {
      frame = null;
      if (!desktop.matches) return;
      const { top, height } = steps[0].getBoundingClientRect();
      const position = (innerHeight / 2 - top) / height;
      const active = Math.min(steps.length - 1, Math.max(0, Math.floor(position)));
      root.dataset.phase = active;
      root.style.setProperty("--burst", Math.max(0, Math.min(1, position - 0.12)));
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(sync);
    }
    sync();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);

  return (
    <section className="detection-story" ref={story} id="process" aria-labelledby="story-title">
      <header className="chapter-heading" data-reveal>
        <div className="eyebrow">Strix 2 · ESP32-S3</div>
        <h2 id="story-title">Từ tiếng kính vỡ<br />đến <em>cảnh báo.</em></h2>
      </header>
      <div className="story-body">
        <div className="story-visual">
          <div className="story-pane fracture"><Fragments /></div>
          <div className="story-pane levels"><ScorePlot /></div>
          <div className="story-pane notification">
            <div className="alert-orbit"><Icon name="bell" size={48} /></div>
            <div className="glass-alert">
              <span>RSED · 00:08</span><strong>Phát hiện tiếng kính vỡ</strong>
            </div>
          </div>
        </div>
        {chapters.map(({ title, text, time }, i) => (
          <div key={time} className="story-step" data-reveal>
            <div>
              <span className="step-time">{time}</span>
              <h3>{title}</h3>
              <p>{text}</p>
              {i === 2 && <a href="#reports/2026-11-30" className="text-link">
                Xem thử nghiệm gốc <Icon name="right" />
              </a>}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
