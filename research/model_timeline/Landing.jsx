import { lazy, Suspense, useEffect, useLayoutEffect, useRef, useState } from "react";
import { animate, stagger } from "animejs";
import Icon from "./Icon";
import DetectionStory from "./DetectionStory";
import { reportHref } from "./library";
import { variants } from "../benchmark_results/labelled_hazards/strix_3.6/results.json";
// The four Strix 2 clips come from the 30/11 embedded report. Each marker
// is the end (t + 2 s) of the first matching board alert in examples.json.
// Heights use the square root of each of 128 normalized MP3 peak amplitudes.
import samples from "./samples.json";
import "./landing.css";

const SignalScene = lazy(() => import("./SignalScene"));
const Processor = lazy(() => import("./Processor"));
const audioFiles = import.meta.glob("./web-reports/2026-11-30/audio/{01,03,05,07}-home-hit-*.mp3", {
  eager: true, query: "?url&no-inline", import: "default",
});

function SamplePlayer({ sample }) {
  const audio = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [failed, setFailed] = useState(false);
  const { id, name, peaks, alert, duration } = sample;

  useEffect(() => {
    const el = audio.current;
    el.volume = 0.55;
    return () => el.pause();
  }, []);

  async function toggle() {
    const el = audio.current;
    if (!el.paused) return el.pause();
    setFailed(false);
    try {
      await el.play();
    } catch (error) {
      if (error.name !== "AbortError") setFailed(true);
    }
  }

  return (
    <div className="demo-player">
      <audio ref={audio} preload="none" src={audioFiles[`./web-reports/2026-11-30/audio/${id}.mp3`]}
        onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)}
        onTimeUpdate={event => setTime(Math.min(duration, event.currentTarget.currentTime))}
        onEnded={() => setTime(duration)} />
      <div className="demo-track">
        <button className="demo-play" aria-label={playing ? "Tạm dừng" : "Phát " + name} onClick={toggle}>
          <Icon name={playing ? "pause" : "play"} size={24} />
        </button>
        <div>
          <h3>{name}</h3>
          <span className="demo-time">0:{String(Math.floor(time)).padStart(2, "0")} / 0:{duration}</span>
        </div>
        <span className="demo-model">Strix 2 · ESP32-S3</span>
      </div>
      <div className="sample-wave">
        <svg viewBox={`0 0 ${peaks.length * 5} 100`} preserveAspectRatio="none" aria-hidden="true">
          {peaks.map((height, i) => (
            <rect key={i} x={5 * i} y={50 - height / 2} width="3" height={height} rx="1.5"
              fill={i / peaks.length < time / duration ? "var(--color-accent)" : "var(--signal)"} />
          ))}
        </svg>
        <span className="alert-pin" data-fired={time >= alert} style={{ left: alert / duration * 100 + "%" }}>
          <span><Icon name="bell" size={15} />Cảnh báo · {alert} s</span>
        </span>
        <input type="range" min="0" max={duration} step="0.05" aria-label="Vị trí phát" value={time}
          onChange={event => {
            audio.current.currentTime = event.target.valueAsNumber;
            setTime(event.target.valueAsNumber);
          }} />
      </div>
      {failed && <p role="alert">Không phát được âm thanh. Vui lòng thử lại.</p>}
    </div>
  );
}

function Demo() {
  const [sample, setSample] = useState(samples[0]);
  return (
    <section className="product-section demo" id="listen" aria-labelledby="demo-title" data-reveal>
      <div className="product-copy">
        <div className="eyebrow">Nghe thử</div>
        <h2 id="demo-title">Khi nào RSED<br /> phát cảnh báo?</h2>
        <p>Chọn một bản ghi và nghe thử. Vạch xanh đánh dấu cảnh báo đầu tiên của Strix 2 trên ESP32-S3 cho âm thanh bạn chọn.</p>
        <div className="sample-options" role="group" aria-label="Bản ghi mẫu">
          {samples.map(item => (
            <button key={item.id} aria-pressed={sample === item} onClick={() => setSample(item)}>
              {item.name}
            </button>
          ))}
        </div>
      </div>
      <div><SamplePlayer key={sample.id} sample={sample} /></div>
    </section>
  );
}

const models = { "Tyto 3.2": 224.2, "Strix 3.2": 363.2 };

function Benchmark() {
  const [model, setModel] = useState("Tyto 3.2");
  const ms = models[model].toLocaleString("vi-VN");
  return (
    <section className="product-section benchmark" id="edge" aria-labelledby="edge-title" data-reveal>
      <div className="product-copy">
        <div className="eyebrow">Xử lý trên thiết bị</div>
        <h2 id="edge-title">Một giây âm thanh.<br />Chỉ cần một lõi.</h2>
        <p>Mỗi giây, RSED phân tích hai giây âm thanh gần nhất. Một lõi của ESP32-S3 đảm nhiệm toàn bộ quá trình mà không cần kết nối đám mây.</p>
        <div className="sample-options" role="group" aria-label="Mô hình trên ESP32-S3">
          {Object.keys(models).map(name => (
            <button key={name} aria-pressed={model === name} onClick={() => setModel(name)}>{name}</button>
          ))}
        </div>
        <p>Trong thử nghiệm phát lại qua USB, {model} xử lý mỗi bước trong {ms} ms tính theo trung vị.</p>
        <a className="text-link" href={reportHref("esp32s3_detector/README.md")}>Xem kết quả trên ESP32-S3 <Icon name="right" /></a>
      </div>
      <figure className="timing">
        <svg viewBox="0 0 320 320" aria-hidden="true">
          <circle cx="160" cy="160" r="151" pathLength="100" strokeDasharray=".16 .84" strokeWidth="8" />
          <circle cx="160" cy="160" r="132" strokeWidth="12" />
          <circle className="time-arc" cx="160" cy="160" r="132" pathLength="100"
            strokeDasharray={models[model] / 10 + " 100"} strokeWidth="12" strokeLinecap="round" transform="rotate(-90 160 160)" />
        </svg>
        <figcaption aria-live="polite"><strong>{ms} <span>ms</span></strong>trên mỗi giây âm thanh</figcaption>
      </figure>
    </section>
  );
}

const categories = {
  glass_break: "Kính vỡ", scream: "Tiếng hét", alarm: "Chuông báo động", siren: "Còi hú",
  baby_cry: "Trẻ khóc", adult_cry: "Người lớn khóc", dog_bark: "Chó sủa", explosion: "Tiếng nổ",
};

function Profiles() {
  const [profile, setProfile] = useState("home");
  const { overall, classes } = variants["3.6"][profile].real;
  return (
    <section className="product-section profiles" id="profiles" aria-labelledby="profile-title" data-reveal>
      <div className="product-copy">
        <div className="eyebrow">Strix 3.6 · 98 bản ghi</div>
        <h2 id="profile-title">Tám loại âm thanh.<br />Hai môi trường.</h2>
        <p>Một căn nhà yên tĩnh và một hành lang bệnh viện có mức ồn khác nhau. Đổi bộ ngưỡng để xem Strix 3.6 nhận ra bao nhiêu sự kiện trong 5 giây đầu trên cùng 98 bản ghi.</p>
        <div className="sample-options" role="group" aria-label="Ngưỡng cảnh báo">
          <button aria-pressed={profile === "home"} onClick={() => setProfile("home")}>Nhà yên tĩnh</button>
          <button aria-pressed={profile === "hospital"} onClick={() => setProfile("hospital")}>Bệnh viện</button>
        </div>
        <a className="text-link" href={reportHref("labelled_hazards/strix_3.6/README.md")}>
          Đọc nghiên cứu Strix 3.6 <Icon name="right" />
        </a>
      </div>
      <figure className="profile-chart">
        <figcaption aria-live="polite">
          <strong>{overall.hits_5s}</strong> / {overall.events} sự kiện trong 5 giây đầu
        </figcaption>
        <dl>
          {Object.entries(categories).map(([id, label]) => {
            const { hits_5s: hits, events } = classes[id];
            return (
              <div key={id}>
                <dt>{label}</dt>
                <dd>
                  <span aria-hidden="true"><i style={{ width: hits / events * 100 + "%" }} /></span>
                  <span className="hit-count">{hits} / {events}</span>
                </dd>
              </div>
            );
          })}
        </dl>
      </figure>
    </section>
  );
}

export default function Landing({ light }) {
  const landing = useRef(null);
  useLayoutEffect(() => {
    const root = landing.current;
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    if (media.matches) return;
    const animations = [
      animate(root.querySelectorAll(".product-hero [data-enter]"), {
        y: [32, 0], opacity: [0, 1], delay: stagger(95, { start: 100 }), duration: 850, ease: "out(4)",
      }),
    ];
    const panels = root.querySelectorAll("[data-reveal] > *");
    const observer = new IntersectionObserver(entries => {
      for (const { target, intersectionRatio } of entries) {
        if (intersectionRatio < 0.15) continue;
        observer.unobserve(target);
        target.removeAttribute("data-waiting");
        animations.push(animate(target, {
          y: [32, 0], opacity: [0, 1], duration: 780, ease: "out(4)",
          delay: target.previousElementSibling ? 110 : 0,
        }));
        const arc = target.querySelector(".time-arc");
        if (arc) animations.push(animate(arc, {
          strokeDashoffset: [parseFloat(arc.getAttribute("stroke-dasharray")), 0], ease: "out(3)", duration: 1350, delay: 280,
        }));
      }
    }, { threshold: 0.15 });
    panels.forEach(panel => {
      panel.setAttribute("data-waiting", "");
      observer.observe(panel);
    });
    const stop = () => {
      observer.disconnect();
      panels.forEach(panel => panel.removeAttribute("data-waiting"));
      animations.forEach(animation => animation.revert());
    };
    media.addEventListener("change", stop);
    return () => {
      media.removeEventListener("change", stop);
      stop();
    };
  }, []);

  return (
    <div className="landing" ref={landing} id="home">
      <section className="product-hero" aria-labelledby="product-title">
        <div className="product-headline">
          <div className="eyebrow" data-enter>RSED · Edge AI</div>
          <h1 id="product-title">
            <span data-enter>Nhận diện </span>
            <span data-enter>nguy hiểm </span>
            <span data-enter>qua âm thanh.</span>
          </h1>
          <p data-enter>Từ tiếng kính vỡ đến tiếng trẻ khóc, RSED phát hiện 8 loại âm thanh theo thời gian thực ngay trên ESP32-S3.</p>
          <div className="hero-actions" data-enter>
            <a href="#signal" className="primary-action"><Icon name="down" size={17} />Xem mô phỏng</a>
            <a href="#listen" className="text-link">Nghe thử <Icon name="play" size={17} /></a>
          </div>
        </div>
        <Suspense fallback={<div className="processor" />}>
          <Processor light={light} />
        </Suspense>
        <a href="#signal" className="scroll-cue" aria-label="Cuộn đến phần mô phỏng" data-enter>
          <svg width="20" height="30" viewBox="0 0 20 30" fill="none" stroke="currentColor" aria-hidden="true">
            <rect x="1" y="1" width="18" height="28" rx="9" />
            <path d="M10 8v4" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </a>
      </section>
      <section className="signal-story" id="signal" aria-labelledby="signal-title">
        <Suspense fallback={<div className="signal-stage" />}>
          <SignalScene />
        </Suspense>
      </section>
      <Demo />
      <DetectionStory />
      <Benchmark />
      <Profiles />
      <footer className="product-footer" data-reveal>
        <h2>Khám phá RSED</h2>
        <nav aria-label="Khám phá dự án">
          <a href="#timeline">Tiến trình phát triển <Icon name="right" /></a>
          <a href="#research">Thư viện nghiên cứu <Icon name="right" /></a>
          <a href="#reports">Báo cáo tổng quát <Icon name="right" /></a>
        </nav>
      </footer>
    </div>
  );
}
