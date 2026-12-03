// Báo cáo tiến độ 02/12/2026 (tương tác): Strix 3.2 và Tyto 3.2 trên âm thanh thực tế. Every number comes from data.json or
// examples.json (scripts/report_2026_12_02_real_life.py) or, for the ESP32 checks of Strix 2, from ../2026-11-30/data.json.
// The listening media (YouTube audio and video excerpts) live in ./media, which is not committed.
import { useEffect, useState } from "react";
import data from "./data.json";
import exampleDoc from "./examples.json";
import prev from "../2026-11-30/data.json";
import { C, Figure, HBars, StatTiles, Table, num, pct } from "../2026-11-30/charts";
import { RealLifePlayer, mmss, outcome } from "./player";
import "../2026-11-30/report.css";
import "./report.css";

const media = import.meta.glob("./media/*.{mp3,png,mp4}", { eager: true, query: "?url&no-inline", import: "default" });
const ID = "2026-12-02";
export const REPORT_DATE = "02/12/2026";

const NAMES = {
  explosion: "tiếng nổ / pháo", glass_break: "kính vỡ", scream: "tiếng hét", alarm: "chuông báo động",
  baby_cry: "trẻ khóc", siren: "còi hú", fireworks: "pháo", dog_bark: "chó sủa",
  adult_cry: "người lớn đau đớn / khóc / rên", other: "âm khác",
};
const ORDER = ["explosion", "glass_break", "scream", "adult_cry", "alarm", "siren", "baby_cry", "dog_bark"];
const SOURCE_ROWS = [
  ["video", "Video YouTube: video gia đình quay trẻ khóc, video tổng hợp tiếng nổ, tiếng chó sủa…"],
  ["excerpt", `Đoạn ngắn có âm thanh nguy hiểm, cắt từ ${data.real_life.excerpt_source_videos} video YouTube dài`],
  ["film", "Trích đoạn phim, phim bộ (Galaxy Play) đăng dạng YouTube Shorts"],
  ["shorts", "YouTube Shorts khác: chương trình hài, trò chơi, video tin tức"],
  ["tv", "Phóng sự truyền hình (VTV)"],
  ["sfx", "Hiệu ứng âm thanh (tiengdong.com)"],
];
const QUIET = "Bệnh viện yên tĩnh", CROWD = "Bệnh viện đông người";
// threshold sets: named after where they were calibrated; on the real-life recordings both run on the same audio
const TH = { hospital: "Ngưỡng đông người", home: "Ngưỡng yên tĩnh" };
const SETS = { hospital: "Ngưỡng đông người (hiệu chỉnh trên CochlScene)", home: "Ngưỡng yên tĩnh (hiệu chỉnh trên SINS)" };
const SOURCE_OF = { head: "head tuyến tính", audioset: "điểm AudioSet", baby_head: "head trẻ khóc riêng",
  head_context: "head người lớn khóc (2 cửa sổ liên tiếp + 4 điểm AudioSet về tiếng khóc)",
  calibrated_or: "điểm AudioSet của tiếng nổ và của pháo, mỗi điểm so với ngưỡng riêng tại nơi lắp đặt, lấy giá trị lớn hơn" };
const KIND = { hit: "Phát hiện đúng", late: "Phát hiện muộn", other: "Báo khác loại", miss: "Bỏ sót", false_alarm: "Báo nhầm", quiet: "Không cảnh báo" };

const rl = data.real_life, ds = data.dataset;
const frac = (a, b) => `${a}/${b} (${pct(a / b)})`;
const go = id => e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }); };

function Section({ n, id, title, children }) {
  return (
    <section className="wr-section" id={id}>
      <h2><span className="wr-num">{n}.</span> {title}</h2>
      {children}
    </section>
  );
}

function Example({ ex, n, set }) {
  const res = outcome(ex, exampleDoc.hazards, set, Object.fromEntries(rl.swap_pairs.flatMap(([a, b]) => [[a, b], [b, a]])), rl.both_high);
  const url = f => media[`./media/${ex.id}.${f}`];
  const title = ex.kind === "false_alarm" ? `Âm thanh không nguy hiểm · mô hình báo ${NAMES[ex.hazard]}` : NAMES[ex.hazard];
  return (
    <article className="wr-example-card" id={ex.id}>
      <header>
        <span className={"wr-badge wr-badge-" + res.kind}>{KIND[res.kind]}</span>
        <h4>{n}. {title.charAt(0).toUpperCase() + title.slice(1)}</h4>
        <span className="wr-src">{res.text} · nguồn: {ex.source_vi}
          {ex.recording_duration > ex.duration + 1 ? ` · đoạn ${mmss(ex.start_in_recording)}–${mmss(ex.start_in_recording + ex.duration)} của bản ghi ${mmss(ex.recording_duration)}` : ""}
          {ex.youtube && <> · <a href={ex.youtube} target="_blank" rel="noopener noreferrer">mở trên YouTube</a></>}</span>
      </header>
      {url("mp3") ? (
        <RealLifePlayer ex={ex} hazards={exampleDoc.hazards} names={NAMES} thresholds={data.thresholds} set={set}
          audioUrl={url("mp3")} imageUrl={url("png")} videoUrl={url("mp4")} />
      ) : <p className="wr-differs">Âm thanh và video của ví dụ này không có trong bản này của báo cáo (trích từ YouTube, chỉ lưu trên máy).</p>}
    </article>
  );
}

function Listening() {
  const [set, setSet] = useState("hospital");
  const main = exampleDoc.examples.filter(e => e.group === "main");
  const more = exampleDoc.examples.filter(e => e.group === "more");
  return (
    <div className="wr-wide">
      <div className="wr-switch" role="group" aria-label="Bộ ngưỡng">
        <strong>Bộ ngưỡng:</strong>
        {Object.entries(SETS).map(([k, t]) => <button key={k} type="button" className={k === set ? "on" : ""} onClick={() => setSet(k)}>{t}</button>)}
      </div>
      <h3>5.1. Mỗi loại một ví dụ tiêu biểu</h3>
      {main.map((ex, i) => <Example key={ex.id} ex={ex} n={i + 1} set={set} />)}
      <h3>5.2. Thêm một số ví dụ: phát hiện, bỏ sót và báo nhầm</h3>
      <p className="wr-note">Với mỗi loại: thêm một lần phát hiện ở một bản ghi khác và lần bỏ sót dài nhất (theo ngưỡng đông người,
        recall@5s đúng loại); sau đó là các cảnh báo mà người nghe đánh giá là sai, ở đoạn không có âm thanh nguy hiểm.</p>
      {more.map((ex, i) => <Example key={ex.id} ex={ex} n={main.length + i + 1} set={set} />)}
    </div>
  );
}

const METRICS = [["class_aware_at_5s", "Class-aware @5s"], ["class_aware_any", "Class-aware @any"],
  ["class_agnostic_at_5s", "Class-agnostic @5s"], ["class_agnostic_any", "Class-agnostic @any"]];
const ENV_NAME = TH;
const f1 = (p, r) => (2 * p * r) / (p + r);
const PR = data.precision, T = data.tyto;
const RECALL = { "Strix 3.2": rl.recall, "Tyto 3.2": T.real_life };
const prec = (m, env) => { const x = PR[m][env]; const n = x.ok + x.bad + (x.other_class ?? 0); return { ok: x.ok, n, p: x.ok / n }; };
const lat = m => Math.min(...prev.latency.filter(r => r.model === `${m}_w2s_backbone_int8` && r.cores === 1).map(r => r.median_ms));

// Figure 1: recall per class, the reader picks the metric
function RecallByClass({ n }) {
  const [metric, setMetric] = useState(METRICS[0][0]);
  const R = rl.recall;
  const label = Object.fromEntries(METRICS)[metric];
  const v = (env, k) => R[env].per_hazard[k][metric] / R[env].per_hazard[k].events;
  return (
    <Figure n={n} title={`Strix 3.2 · ${label} theo từng loại trên dữ liệu thực tế`}
      caption={`Số sự kiện mỗi loại: ${ORDER.map(k => `${NAMES[k]} ${R.hospital.per_hazard[k].events}`).join(", ")}. Các loại có ít sự kiện (chuông báo động, còi hú) dao động mạnh. Thuật ngữ: xem mục ngay dưới.`}
      table={{ head: ["Loại", "Số sự kiện", ...METRICS.flatMap(([, t]) => [`${t} · đông người`, `${t} · yên tĩnh`])],
        rows: ORDER.map(k => [NAMES[k], R.hospital.per_hazard[k].events, ...METRICS.flatMap(([m]) => ["hospital", "home"].map(env => pct(R[env].per_hazard[k][m] / R[env].per_hazard[k].events, 0)))]) }}>
      <div className="wr-switch wr-switch-inline" role="group" aria-label="Chỉ số">
        {METRICS.map(([m, t]) => <button key={m} type="button" className={m === metric ? "on" : ""} onClick={() => setMetric(m)}>{t}</button>)}
      </div>
      <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [v("hospital", k), v("home", k)] }))}
        series={[{ name: TH.hospital, color: C.s2 }, { name: TH.home, color: C.s1 }]} max={1} format={x => pct(x, 0)} />
    </Figure>
  );
}

function Glossary() {
  const items = [
    ["Recall", "Trong các âm thanh nguy hiểm thật, bao nhiêu phần được mô hình cảnh báo."],
    ["Precision", "Trong các lần mô hình cảnh báo, bao nhiêu phần là đúng."],
    ["F1", "Trung bình (điều hòa) của precision và recall: chỉ cao khi cả hai cùng cao."],
    ["Class-aware", "Chỉ tính là phát hiện khi mô hình báo đúng loại âm thanh (tiếng nổ được báo là tiếng nổ)."],
    ["Class-agnostic", "Tính là phát hiện khi mô hình có cảnh báo, bất kể báo loại nào: người trực vẫn được báo để đến kiểm tra."],
    ["@5s, @10s", "Cảnh báo phải đến trong vòng 5 (hoặc 10) giây kể từ khi âm thanh nguy hiểm bắt đầu."],
    ["@any", "Không giới hạn thời gian: chỉ cần cảnh báo đến trong lúc âm thanh còn diễn ra (hoặc ngay sau đó)."],
    ["Ngưỡng đông người", "Bộ ngưỡng của mô hình sau khi được hiệu chỉnh (tune) bằng 24 giờ âm thanh của môi trường đông người, ồn ào, nhiều tiếng động (sảnh, quán cà phê, nhà hàng, thang máy) để làm quen với môi trường. Các kết quả được tính sau khi hiệu chỉnh; việc hiệu chỉnh giúp giảm đáng kể số lần báo nhầm."],
    ["Ngưỡng yên tĩnh", "Tương tự, nhưng hiệu chỉnh bằng 24 giờ âm thanh của một nơi yên tĩnh (ghi âm liên tục trong một căn nhà, giống phòng bệnh)."],
    ["Hai bộ ngưỡng trên dữ liệu thực tế", "Trên bộ dữ liệu (mục 2), mỗi bộ ngưỡng được thử trong đúng môi trường của nó: ngưỡng đông người trên CochlScene, ngưỡng yên tĩnh trên SINS. Dữ liệu thực tế (YouTube, phim, truyền hình) không chia theo môi trường và phần lớn đều ồn; cả hai bộ ngưỡng được chạy trên cùng các bản ghi đó. Tên bộ ngưỡng chỉ cho biết ngưỡng được hiệu chỉnh ở đâu, không phải âm thanh được thử thuộc môi trường nào."],
    ["Báo nhầm mỗi giờ", "Số lần mô hình cảnh báo khi chỉ có âm nền bình thường, không có âm thanh nguy hiểm."],
    ["Mức Lớn, Vừa", "Trên bộ dữ liệu, âm nguy hiểm được trộn vào âm nền ở mức to (nguồn âm gần, khoảng 0–15 m) hoặc vừa (xa hơn, khoảng 20 m trở lên)."],
  ];
  return (
    <section className="wr-section" id="thuat-ngu">
      <h2>Giải thích thuật ngữ</h2>
      <dl className="wr-glossary">{items.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
    </section>
  );
}

export default function Report() {
  useEffect(() => {  // deep links (#reports/2026-12-02#section)
    const section = window.location.hash.split("#")[2];
    if (section) document.getElementById(decodeURIComponent(section))?.scrollIntoView();
  }, []);
  const R = rl.recall, hAll = R.hospital.all, oAll = R.home.all;
  const per = env => ORDER.map(k => R[env].per_hazard[k]);
  const events = ORDER.map(k => R.hospital.per_hazard[k].events);
  const q = ds.quiet, c = ds.crowded, FR = data.false_alarm_review;
  const nMain = exampleDoc.examples.filter(e => e.group === "main").length;
  const rate = k => R.hospital.per_hazard[k].class_aware_at_5s / R.hospital.per_hazard[k].events;
  const good = ORDER.filter(k => rate(k) >= 0.7);
  const confusion = k => {
    const x = rl.other_class_only_at_5s.hospital[k];
    return x ? `(${x.events} sự kiện): ${Object.entries(x.fired).map(([h, v]) => `${NAMES[h].split(" / ")[0]} ${v}`).join(", ")}` : "(không có)";
  };
  const prf = (m, env) => { const x = prec(m, env), r = RECALL[m][env].all; const rr = r.class_aware_at_5s / r.events; return { p: x.p, r: rr, f: f1(x.p, rr), x, all: r }; };
  const prRows = ["Strix 3.2", "Tyto 3.2"].flatMap(m => ["hospital", "home"].map(env => {
    const x = prec(m, env), r = RECALL[m][env].all;
    return [`${m} · ${ENV_NAME[env].toLowerCase()}`, `${x.ok}/${x.n}`, pct(x.p),
      ...["class_aware_at_5s", "class_aware_at_10s", "class_aware_any"].map(k => pct(f1(x.p, r[k] / r.events)))];
  }));
  const realRows = ["Strix 3.2", "Tyto 3.2"].flatMap(m => ["hospital", "home"].map(env => {
    const r = RECALL[m][env].all;
    return [`${m} · ${ENV_NAME[env].toLowerCase()}`, ...["class_aware_at_5s", "class_aware_at_10s", "class_aware_any", "class_agnostic_at_5s", "class_agnostic_any"].map(k => frac(r[k], r.events))];
  }));
  const agree = (() => { const a = PR.agreement; const n = Object.values(a).reduce((s, v) => s + v, 0);
    const same = (a["user ok / inferred ok"] ?? 0) + (a["user bad / inferred bad"] ?? 0) + (a["user bad / inferred other_class"] ?? 0);
    return { n, same }; })();
  const DL = data.delay_limits;
  const limitRows = cc => {
    const sec = v => `${num(v, 1)} s`;
    const real = (r, key) => [`Thực tế · ${TH[key].toLowerCase()} (${r.events} sự kiện)`,
      ...["at_5s", "at_10s", "any"].map(l => frac(r[`class_${cc}_${l}`], r.events)),
      sec(r[`class_${cc}_any_median_delay_s`]), sec(r[`class_${cc}_any_max_delay_s`])];
    const set = (name, x) => [name, ...["5s", "10s", "any"].map(l => pct(x[cc][l])), sec(x[cc].median_delay_s), sec(x[cc].max_delay_s)];
    return [set("Bộ dữ liệu CochlScene (đông người, Lớn, 8 loại)", DL.crowded), real(hAll, "hospital"),
      set("Bộ dữ liệu SINS (yên tĩnh, Lớn, 8 loại)", DL.quiet), real(oAll, "home")];
  };
  const fh = (n, h) => `${num(n / h, 2)}/giờ`;
  const tiles = env => { const x = prf("Strix 3.2", env); return [
    { label: `${ENV_NAME[env]} · Precision`, value: pct(x.p), note: `${x.x.ok}/${x.x.n} lần cảnh báo là đúng` },
    { label: `${ENV_NAME[env]} · Recall (class-aware @5s)`, value: pct(x.r), note: `${x.all.class_aware_at_5s}/${x.all.events} sự kiện được báo đúng loại trong 5 giây` },
    { label: `${ENV_NAME[env]} · F1`, value: pct(x.f), note: "kết hợp precision và recall" }]; };
  const ty = env => prf("Tyto 3.2", env);
  const sizeKB = n => num(data.sizes[n] / 1024, 0);

  return (
    <article className="web-report">
      <header className="wr-header">
        <div className="wr-kicker">Báo cáo tiến độ • {REPORT_DATE}</div>
        <h1>Bộ phát hiện âm thanh nguy hiểm: kiểm tra trên âm thanh thực tế</h1>
        <p className="wr-lede">
          Hai mô hình đời 3.2, Strix 3.2 (MN04) và Tyto 3.2 (MN02, nhỏ và nhanh hơn), được chạy trên {rl.recordings} bản ghi âm thanh thực
          tế lấy từ YouTube, phim và truyền hình ({num(rl.minutes, 1)} phút, {rl.events} sự kiện nguy hiểm do người nghe gán nhãn). Báo cáo có
          phần nghe thử: mỗi ví dụ kèm âm thanh, video, phổ âm, điểm số, ngưỡng và quyết định của mô hình.
        </p>
        <nav className="wr-toc" aria-label="Mục lục">
          {[["tom-tat", "Tóm tắt"], ["thuat-ngu", "Thuật ngữ"], ["mo-hinh", "1. Mô hình đời 3.2"], ["bo-du-lieu", "2. Kết quả trên bộ dữ liệu"],
            ["du-lieu", "3. Dữ liệu thực tế"], ["ket-qua", "4. Kết quả thực tế"], ["nghe-thu", "5. Nghe thử"], ["tham-khao", "Nguồn"]]
            .map(([id, t]) => <a key={id} href={`#reports/${ID}#${id}`} onClick={go(id)}>{t}</a>)}
        </nav>
      </header>

      <section className="wr-section" id="tom-tat">
        <h2>Tóm tắt</h2>
        <p className="wr-note">Strix 3.2 trên {rl.events} sự kiện thực tế, chạy với hai bộ ngưỡng trên cùng dữ liệu (xem Thuật ngữ):</p>
        <div className="wr-tiles-3"><StatTiles tiles={[...tiles("hospital"), ...tiles("home")]} /></div>
        <p>Tyto 3.2, mô hình nhỏ hơn ({sizeKB("tyto")} KB so với {sizeKB("strix")} KB, nhanh gần gấp đôi trên ESP32): precision / recall / F1 là
          {` ${pct(ty("hospital").p)} / ${pct(ty("hospital").r)} / ${pct(ty("hospital").f)}`} với ngưỡng đông người và
          {` ${pct(ty("home").p)} / ${pct(ty("home").r)} / ${pct(ty("home").f)}`} với ngưỡng yên tĩnh. Các video có nhiều nhạc nền, lời thoại
          và tiếng ồn hơn bệnh viện thật, nên đây là một phép thử khó (mục 3). Ngưỡng yên tĩnh cho recall cao hơn, nhưng nếu dùng ở nơi ồn nó báo nhầm
          khoảng {num(data.threshold_transfer.home_thresholds.cochlscene_val_hospital_like.per_hour, 1)} lần/giờ, so với
          {` ${num(data.threshold_transfer.hospital_thresholds.cochlscene_val_hospital_like.per_hour, 1)}`} lần/giờ của ngưỡng đông người (mục 4.2).</p>
        <RecallByClass n={1} />
      </section>

      <Glossary />

      <Section n={1} id="mo-hinh" title="Mô hình đời 3.2: thay đổi so với đời 2">
        <p>Đời 3.2 giữ nguyên cách làm của đời 2 (báo cáo 30/11): backbone EfficientAT lượng tử hóa INT8, các head tuyến tính nhỏ tính điểm cho
          từng loại, luật k trong N và luật tích lũy, ngưỡng hiệu chỉnh bằng 24 giờ âm nền tại nơi lắp đặt; mỗi giây xét 2 giây âm thanh gần nhất.
          Những thay đổi:</p>
        <ul className="wr-points">
          <li><strong>Thêm loại mới: người lớn đau đớn / khóc / rên</strong>, với head riêng dùng thêm 4 điểm AudioSet về khóc, nức nở, rên và than
            (backbone được xuất lại với 4 đầu ra này).</li>
          <li><strong>Gộp tiếng nổ và pháo thành một loại "tiếng nổ"</strong>: ngoài đời hai âm này rất khó phân biệt, kể cả với người nghe, và
            người trực phản ứng giống nhau. Điểm của loại gộp là "hoặc" có hiệu chỉnh của hai điểm cũ, được chọn bằng so sánh bốn cách trên bộ
            dữ liệu.</li>
          <li><strong>Trẻ khóc</strong> dùng head riêng thay cho điểm AudioSet; <strong>luật tích lũy</strong> mới cộng log-odds của 3 cửa sổ gần
            nhất; <strong>hai luật đổi nhãn</strong> giảm nhầm giữa các loại gần nhau (chó sủa → người lớn khóc, tiếng hét → trẻ khóc khi điểm
            của loại kia rất cao).</li>
        </ul>
        <p>Danh sách còn {ORDER.length} loại: {ORDER.map(k => NAMES[k]).join(", ")}. Đời 3.2 có hai kích cỡ, cùng một công thức:</p>
        <Table text head={["", "Strix 3.2", "Tyto 3.2"]} rows={[
          ["Backbone", "EfficientAT MN04", "EfficientAT MN02"],
          ["Mô hình đặc trưng INT8", `${sizeKB("strix")} KB`, `${sizeKB("tyto")} KB`],
          ["Thời gian một cửa sổ 2 giây trên ESP32-S3 (báo cáo 30/11)", `${num(lat("mn04"), 0)} ms`, `${num(lat("mn02"), 0)} ms`],
          ["Luật đổi nhãn", "chó sủa → người lớn khóc (≥ 0,9), tiếng hét → trẻ khóc (≥ 0,99)",
            `chó sủa → người lớn khóc (≥ ${num(T.arbitration[0].theta, 2)}); luật tiếng hét → trẻ khóc không đạt điều kiện chọn ngưỡng nên không dùng`],
        ]} />
        <p><strong>Lựa chọn giữa hai mô hình.</strong> Tyto 3.2 nhỏ gần ba lần và chạy nhanh gần gấp đôi, nhưng recall thấp hơn Strix 3.2, nhất là trên
          bộ dữ liệu đông người (mục 2) và với ngưỡng đông người trên dữ liệu thực tế (mục 4). Hai mô hình có số báo nhầm gần như nhau vì cùng được hiệu chỉnh theo một mức. Strix 3.2 phù hợp khi
          cần bắt được nhiều sự kiện nhất; Tyto 3.2 phù hợp khi cần tiết kiệm tài nguyên trên thiết bị.</p>
      </Section>

      <Section n={2} id="bo-du-lieu" title="Kết quả trên bộ dữ liệu và số lần báo nhầm mỗi giờ">
        <p>Cách đo giống báo cáo 30/11: âm thanh nguy hiểm thật được trộn vào âm nền thật ở mức Lớn và Vừa. Môi trường yên tĩnh dùng SINS (24 giờ
          đầu để hiệu chỉnh, {num(q.hours, 1)} giờ sau để kiểm tra); môi trường đông người dùng các cảnh giống bệnh viện của CochlScene (phần Train
          để hiệu chỉnh, sự kiện và người ghi âm chưa dùng khi huấn luyện để đo recall, phần Val {num(c.hours, 1)} giờ để đếm báo nhầm; phần Test
          chưa dùng).</p>
        <Table head={["8 loại · recall", "Đông người: Lớn", "Vừa", "Yên tĩnh: Lớn", "Vừa"]} rows={[
          ["Strix 3.2", pct(c.recall8_loud_mid_0db[0]), pct(c.recall8_loud_mid_0db[1]), pct(q.recall8_loud_mid_0db[0]), pct(q.recall8_loud_mid_0db[1])],
          ["Tyto 3.2", pct(T.dataset.crowded.recall_loud_mid[0]), pct(T.dataset.crowded.recall_loud_mid[1]), pct(T.dataset.quiet.recall_loud_mid[0]), pct(T.dataset.quiet.recall_loud_mid[1])],
        ]} />
        <Figure n={2} title="Strix 3.2 · recall mức Lớn theo từng loại · bộ dữ liệu"
          caption={`Ở môi trường đông người, số sự kiện thử của còi hú rất ít (${c.events_loud_mid_0db.siren[0]} ở mức Lớn) và của chuông báo động ít (${c.events_loud_mid_0db.alarm[0]}), nên các con số này dao động mạnh. Bảng số liệu có thêm Tyto 3.2.`}
          table={{ head: ["Loại", `Strix · ${CROWD}`, `Strix · ${QUIET}`, `Tyto · ${CROWD}`, `Tyto · ${QUIET}`],
            rows: ORDER.map(k => [NAMES[k], pct(c.per_hazard_loud_mid_0db[k][0]), pct(q.per_hazard_loud_mid_0db[k][0]), pct(T.dataset.crowded.per_hazard_loud[k]), pct(T.dataset.quiet.per_hazard_loud[k])]) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [c.per_hazard_loud_mid_0db[k][0], q.per_hazard_loud_mid_0db[k][0]] }))}
            series={[{ name: CROWD, color: C.s2 }, { name: QUIET, color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <h3 id="bao-nham">Báo nhầm mỗi giờ</h3>
        <p>Báo nhầm được đếm trên âm nền của hai môi trường (không phải trên dữ liệu YouTube, vì các video gần như không có những giờ âm nền bình
          thường). Mọi lần báo nhầm của Strix 3.2 đã được nghe lại; một số hóa ra là âm thanh nguy hiểm thật có sẵn trong âm nền.</p>
        <Table text head={["", "Đếm tự động", "Sau khi nghe lại", "Báo nhầm/giờ (sau khi nghe lại)"]} rows={[
          [`Strix 3.2 · ${CROWD} (CochlScene Val, ${num(c.hours, 1)} giờ)`, `${FR.hospital.counted} lần`,
            `${FR.hospital.bad} lần báo nhầm thật; ${FR.hospital.ok} lần là tiếng hét thật`, fh(FR.hospital.bad, c.hours)],
          [`Strix 3.2 · ${QUIET} (SINS test, ${num(q.hours, 1)} giờ)`, `${FR.home.counted} lần`,
            `${FR.home.bad} lần báo nhầm; ${FR.home.unsure} lần chưa rõ (người nói chuyện nhiều cảm xúc); ${FR.home.ok} lần là tiếng còi cảnh sát thật trong một bài hát`,
            `${fh(FR.home.bad, q.hours)} – ${fh(FR.home.bad + FR.home.unsure, q.hours)}`],
          [`Tyto 3.2 · ${CROWD}`, `${num(T.dataset.crowded.false_alarms, 0)} lần`, "chưa nghe lại", fh(T.dataset.crowded.false_alarms, T.dataset.crowded.hours)],
          [`Tyto 3.2 · ${QUIET}`, `${num(T.dataset.quiet.false_alarms, 0)} lần`, "chưa nghe lại", fh(T.dataset.quiet.false_alarms, T.dataset.quiet.hours)],
        ]} highlight={r => r[0].startsWith("Strix")} />
        <p className="wr-note">Ba trong {FR.hospital.bad} lần báo nhầm thật ở môi trường đông người là kính vỡ, đều do tiếng thủy tinh va chạm mà không vỡ (ly
          cụng nhau, dao nĩa chạm đĩa): dữ liệu huấn luyện kính vỡ cần thêm những âm như vậy làm mẫu âm.</p>
      </Section>

      <Section n={3} id="du-lieu" title="Dữ liệu thực tế">
        <p>Gồm <strong>{rl.recordings} bản ghi</strong>, <strong>{num(rl.minutes, 1)} phút</strong> ({num(rl.windows, 0)} cửa sổ 2 giây). Mỗi bản
          ghi được chạy liên tục từ đầu đến cuối như một luồng âm thanh. Người nghe đã nghe toàn bộ, xem video kèm theo và đánh dấu từng âm thanh
          nguy hiểm, được <strong>{rl.events} sự kiện</strong> thuộc {ORDER.length} loại (nhãn pháo tính vào loại tiếng nổ). Dữ liệu này không chia
          theo môi trường: cả hai bộ ngưỡng (đông người, yên tĩnh) được chạy trên cùng các bản ghi.</p>
        <Table text head={["Nguồn", "Bản ghi", "Thời lượng", "Sự kiện"]}
          rows={SOURCE_ROWS.filter(([k]) => rl.sources[k]).map(([k, t]) => [t, rl.sources[k].recordings, `${num(rl.sources[k].minutes, 1)} phút`, rl.sources[k].events])
            .concat([["Tổng", rl.recordings, `${num(rl.minutes, 1)} phút`, rl.events]])} highlight={r => r[0] === "Tổng"} />
        <p>Số sự kiện theo loại:</p>
        <Table head={["Loại", "Số sự kiện"]} rows={ORDER.map((k, i) => [NAMES[k], events[i]]).sort((a, b) => b[1] - a[1])} />
        <p><strong>Đặc điểm của dữ liệu.</strong> Âm thanh lấy từ YouTube, phim, YouTube Shorts và truyền hình nên có nhiều nhạc nền, lời thoại,
          hiệu ứng âm thanh và tiếng ồn hơn nhiều so với bệnh viện thật; nhiều âm khác giống âm nguy hiểm (tiếng hét khi đùa, tiếng khóc trong
          phim). Đây là một phép thử khó hơn so với khi lắp đặt, và mô hình có thể ổn định và hoạt động tốt hơn trong thực tế.</p>
        <ul className="wr-points">
          <li>Ngược lại, âm thanh trong video thường được ghi gần nguồn âm; khi lắp đặt, nguồn âm có thể ở xa micro hơn (mức Vừa ở mục 2).</li>
        </ul>
      </Section>

      <Section n={4} id="ket-qua" title="Kết quả trên dữ liệu thực tế">
        <Table text head={["Recall", "Class-aware @5s", "@10s", "@any", "Class-agnostic @5s", "@any"]} rows={realRows} highlight={r => r[0].startsWith("Strix")} />

        <h3>4.1. Precision và F1</h3>
        <p>Một cảnh báo được tính là đúng nếu nó trùng một sự kiện đã gán nhãn của chính loại được báo (hai cặp chuông báo động / còi hú và tiếng
          hét / người lớn khóc tính thay nhau được, như recall). Người nghe đã tự chấm phần lớn cảnh báo của Strix 3.2; các cảnh báo còn lại và của
          Tyto 3.2 được chấm từ nhãn, vì mọi âm thanh nguy hiểm đã được gán nhãn. Trên {agree.n} cảnh báo người nghe đã chấm, cách chấm từ nhãn
          trùng với người nghe ở {agree.same} trường hợp ({pct(agree.same / agree.n)}).</p>
        <Table head={["Mô hình · bộ ngưỡng", "Cảnh báo đúng / tổng", "Precision", "F1 @5s", "F1 @10s", "F1 @any"]} rows={prRows} highlight={r => r[0].startsWith("Strix")} />
        <ul className="wr-points">
          <li>Recall đếm theo sự kiện, precision đếm theo lần cảnh báo, nên F1 ở đây là xấp xỉ, dùng để so sánh hai mô hình trên cùng dữ liệu.</li>
          <li>Các video được chọn vì có âm thanh nguy hiểm, nên phần lớn cảnh báo là đúng. Khi lắp đặt, âm thanh nguy hiểm hiếm hơn nhiều, nên
            precision sẽ thấp hơn; khi đó số báo nhầm mỗi giờ (mục 2) là con số cần xem.</li>
        </ul>

        <h3 id="hai-bo-nguong">4.2. Ngưỡng yên tĩnh hay ngưỡng đông người (Strix 3.2)</h3>
        <p>Trên cùng dữ liệu thực tế, ngưỡng yên tĩnh cho recall cao hơn hẳn ngưỡng đông người. Lý do: hai bộ ngưỡng dùng chung một mô hình, chỉ
          khác ngưỡng. Âm nền đông người có nhiều âm giống âm nguy hiểm, nên ngưỡng hiệu chỉnh ở đó cao hơn (ví dụ trẻ khóc
          {` ${num(data.thresholds.hospital.baby_cry, 3)}`} so với {num(data.thresholds.home.baby_cry, 3)}); ngưỡng thấp hơn của bộ yên tĩnh bắt được
          nhiều sự kiện hơn, nhưng cũng báo nhầm nhiều hơn khi âm nền ồn:</p>
        <Table text head={["Bộ ngưỡng", "Recall thực tế (class-aware @5s)", "Precision thực tế", "Cảnh báo sai trên dữ liệu thực tế", "Báo nhầm/giờ trên âm nền đông người (CochlScene Val)", "Báo nhầm/giờ trên âm nền yên tĩnh (SINS test)"]}
          rows={["hospital", "home"].map(env => { const x = prf("Strix 3.2", env), tt = data.threshold_transfer[`${env}_thresholds`];
            return [TH[env], pct(x.r), pct(x.p), `${x.x.n - x.x.ok}/${x.x.n}`, num(tt.cochlscene_val_hospital_like.per_hour, 2), num(tt.sins_test.per_hour, 2)]; })}
          highlight={r => r[0] === TH.home} />
        <ul className="wr-points">
          <li>Nếu đặt thiết bị ở nơi đông người mà dùng ngưỡng yên tĩnh, số báo nhầm tăng từ
            {` ${num(data.threshold_transfer.hospital_thresholds.cochlscene_val_hospital_like.per_hour, 2)}`} lên
            {` ${num(data.threshold_transfer.home_thresholds.cochlscene_val_hospital_like.per_hour, 2)}`} lần/giờ (khoảng
            {` ${num(data.threshold_transfer.home_thresholds.cochlscene_val_hospital_like.per_hour / data.threshold_transfer.hospital_thresholds.cochlscene_val_hospital_like.per_hour, 0)}`} lần),
            tức khoảng {num(data.threshold_transfer.home_thresholds.cochlscene_val_hospital_like.per_hour * 24, 0)} lần mỗi ngày.</li>
          <li>Trên dữ liệu thực tế (phần lớn ồn), ngưỡng yên tĩnh cũng tạo nhiều cảnh báo sai hơn, nên precision thấp hơn dù recall cao hơn.</li>
          <li>Ở nơi yên tĩnh, hai bộ ngưỡng báo nhầm gần như nhau, và ngưỡng yên tĩnh bắt được nhiều sự kiện hơn.</li>
          <li>Vì vậy recall cao hơn của ngưỡng yên tĩnh không thể dùng cho mọi nơi: mỗi nơi lắp đặt cần ngưỡng hiệu chỉnh bằng 24 giờ âm nền của
            chính nó. Số báo nhầm ở bảng này là đếm tự động, chưa nghe lại.</li>
        </ul>

        <h3>4.3. So với bộ dữ liệu theo cùng giới hạn thời gian (Strix 3.2)</h3>
        <p>Recall trên bộ dữ liệu (mục 2) không có giới hạn 5 hay 10 giây. Để so cho công bằng, cả hai bên được tính với cùng ba giới hạn; bộ dữ liệu
          lấy mức Lớn, vì âm thanh trong video thường được ghi gần nguồn. Hai cột cuối là độ trễ của các sự kiện được phát hiện ở @any.</p>
        <p><strong>Bảng 1. Class-aware.</strong></p>
        <Table text head={["Môi trường · dữ liệu", "@5s", "@10s", "@any", "Trễ trung vị", "Trễ tối đa"]} rows={limitRows("aware")} highlight={r => r[0].includes("thực tế")} />
        <p><strong>Bảng 2. Class-agnostic.</strong></p>
        <Table text head={["Môi trường · dữ liệu", "@5s", "@10s", "@any", "Trễ trung vị", "Trễ tối đa"]} rows={limitRows("agnostic")} highlight={r => r[0].includes("thực tế")} />
        <ul className="wr-points">
          <li>So cùng giới hạn thời gian, kết quả thực tế <strong>gần với bộ dữ liệu ở mức Lớn</strong>: với ngưỡng đông người (so với CochlScene) kém
            {` ${num(100 * (DL.crowded.aware["5s"] - hAll.class_aware_at_5s / hAll.events), 0)}`} điểm ở @5s và gần như bằng nhau ở @any; với ngưỡng yên tĩnh (so với SINS) bằng
            hoặc cao hơn từ @10s. Mô hình không bị sụp đổ khi chuyển từ dữ liệu trộn sang âm thanh thực tế.</li>
          <li>Độ trễ trung vị ở hai bên gần như nhau, khoảng 2 giây. Ngoài thực tế có những sự kiện dài 20–50 giây, âm nguy hiểm thường to dần,
            nên một phần được báo muộn hơn 5 giây và độ trễ tối đa cao hơn.</li>
        </ul>

        <h3>4.4. Theo từng loại (Strix 3.2)</h3>
        <Figure n={3} title="Recall theo từng loại · ngưỡng đông người"
          caption="Thanh cam: class-aware @5s. Thanh xanh: class-agnostic @5s. Bảng số liệu có thêm @10s và ngưỡng yên tĩnh."
          table={{ head: ["Loại", "Sự kiện", "Ngưỡng đông người · aware @5s", "@10s", "agnostic @5s", "@10s", "Ngưỡng yên tĩnh · aware @5s", "@10s", "agnostic @5s", "@10s"],
            rows: ORDER.map(k => { const a = R.hospital.per_hazard[k], b = R.home.per_hazard[k];
              return [NAMES[k], a.events, ...[a, b].flatMap(x => [x.class_aware_at_5s, x.class_aware_at_10s, x.class_agnostic_at_5s, x.class_agnostic_at_10s].map(v => pct(v / x.events, 0)))]; }) }}>
          <HBars rows={ORDER.map((k, i) => ({ label: NAMES[k].split(" / ")[0], values: [per("hospital")[i].class_aware_at_5s / events[i], per("hospital")[i].class_agnostic_at_5s / events[i]] }))}
            series={[{ name: "Class-aware @5s", color: C.s2 }, { name: "Class-agnostic @5s", color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <ul className="wr-points">
          <li><strong>{good.map(k => NAMES[k]).join(", ")}</strong> được phát hiện tốt ({pct(Math.min(...good.map(rate)), 0)}–{pct(Math.max(...good.map(rate)), 0)} đúng
            loại trong 5 giây với ngưỡng đông người).</li>
          <li><strong>Báo khác loại.</strong> Một số sự kiện có cảnh báo trong 5 giây nhưng sai loại; loại được báo thay:
            {" "}{Object.entries(rl.other_class_only_at_5s.hospital).filter(([, v]) => v.events >= 5).sort((a, b) => b[1].events - a[1].events).map(([k]) => `${NAMES[k].split(" / ")[0]} ${confusion(k)}`).join("; ")}.</li>
          <li><strong>Kính vỡ</strong> yếu nhất ({pct(rate("glass_break"), 0)}) và không tăng khi nới lên 10 giây: mô hình gần như không nhận ra phần lớn tiếng
            kính vỡ thực tế. Dữ liệu huấn luyện kính vỡ hiện chỉ có 232 đoạn "Shatter" của FSD50K.</li>
        </ul>

        <h3>4.5. Strix 3.2 hay Tyto 3.2</h3>
        <Figure n={4} title="Class-aware @5s trên dữ liệu thực tế · Strix 3.2 và Tyto 3.2, ngưỡng yên tĩnh"
          caption="Cùng 352 sự kiện. Bảng số liệu có thêm ngưỡng đông người."
          table={{ head: ["Loại", "Sự kiện", "Strix · ngưỡng yên tĩnh", "Tyto · ngưỡng yên tĩnh", "Strix · ngưỡng đông người", "Tyto · ngưỡng đông người"],
            rows: ORDER.map(k => { const ev = R.hospital.per_hazard[k].events, r = (x, e) => pct(x[e].per_hazard[k].class_aware_at_5s / ev, 0);
              return [NAMES[k], ev, r(R, "home"), r(T.real_life, "home"), r(R, "hospital"), r(T.real_life, "hospital")]; }) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [R.home.per_hazard[k].class_aware_at_5s / R.home.per_hazard[k].events,
            T.real_life.home.per_hazard[k].class_aware_at_5s / T.real_life.home.per_hazard[k].events] }))}
            series={[{ name: "Strix 3.2 (MN04)", color: C.s1 }, { name: "Tyto 3.2 (MN02)", color: C.s2 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <ul className="wr-points">
          <li><strong>Tyto 3.2 có recall thấp hơn Strix 3.2</strong> (class-aware @5s: {pct(ty("home").r)} so với {pct(prf("Strix 3.2", "home").r)} với
            ngưỡng yên tĩnh, {pct(ty("hospital").r)} so với {pct(prf("Strix 3.2", "hospital").r)} với ngưỡng đông người), đổi lại mô hình nhỏ gần ba lần
            và chạy nhanh gần gấp đôi trên ESP32. Báo nhầm của hai mô hình gần như bằng nhau vì cùng được hiệu chỉnh theo một mức.</li>
          <li>Precision của Tyto ngang Strix với ngưỡng yên tĩnh và thấp hơn với ngưỡng đông người, nơi Tyto bắt được ít sự kiện nhất.</li>
          <li>Tiếng hét là loại duy nhất Tyto cao hơn Strix với ngưỡng yên tĩnh, một phần vì Tyto không dùng luật tiếng hét → trẻ khóc.</li>
        </ul>
      </Section>

      <Section n={5} id="nghe-thu" title="Nghe thử: âm thanh, video và quyết định của mô hình (Strix 3.2)">
        <p>Mỗi ví dụ là một đoạn cắt từ bản ghi, hiển thị giống ứng dụng nghe và gán nhãn đã dùng. Điểm số và quyết định là của lần chạy liên tục
          trên cả bản ghi.</p>
        <ul className="wr-points">
          <li><strong>Phổ mel</strong> (trên cùng) là âm thanh mô hình nghe; khung cam là nhãn của người nghe.</li>
          <li><strong>Mỗi dòng một loại</strong>: ô hồng là cửa sổ có điểm vượt ngưỡng nhưng chưa đủ luật k trong N, ô đỏ là cửa sổ được quyết định
            là có nguy hiểm; vạch đỏ dọc là lúc bắt đầu một cảnh báo.</li>
          <li><strong>Biểu đồ dưới</strong>: điểm của một loại ở cuối mỗi cửa sổ 2 giây cùng ngưỡng của loại đó. Bấm tên một loại bên trái để đổi
            loại; di chuột để xem điểm và ngưỡng; bấm vào hình để nghe từ thời điểm đó. Một cửa sổ có thể được báo nhờ luật tích lũy dù điểm
            chưa vượt đường ngưỡng.</li>
          <li>Có thể đổi bộ ngưỡng ở thanh phía trên. Âm lượng phát lại được chuẩn hóa cho dễ nghe; video không có tiếng, chạy theo âm thanh.</li>
          <li>{nMain} ví dụ tiêu biểu được chọn bằng một quy tắc cố định (ngưỡng đông người): báo đúng loại trong 5 giây, người nghe đánh
            giá cảnh báo là đúng và không có cảnh báo sai trong đoạn, không có loại khác cùng báo (trừ hai cặp ở trên), sự kiện dài 2–15 giây,
            có video; trong số đó chọn đoạn có điểm vượt ngưỡng rõ nhất.</li>
        </ul>
        <Listening />
      </Section>

      <section className="wr-section" id="tham-khao">
        <h2>Nguồn dữ liệu</h2>
        <p className="wr-note">Âm thanh và video nghe thử trích từ YouTube (video, YouTube Shorts, trích đoạn phim Galaxy Play, phóng sự VTV) và
          tiengdong.com; mỗi ví dụ có liên kết tới video gốc. Các trích đoạn chỉ dùng cho mục đích nghiên cứu, không được lưu cùng mã nguồn.
          Bộ dữ liệu: SINS (G. Dekkers et al., DCASE 2017), CochlScene (I.-Y. Jeong, J. Park, APSIPA ASC 2022), FSD50K (E. Fonseca et al.,
          IEEE/ACM TASLP 2022). Mô hình: EfficientAT (F. Schmid, K. Koutini, G. Widmer, ICASSP 2023). Danh sách đầy đủ ở báo cáo 30/11/2026.</p>
      </section>
    </article>
  );
}
