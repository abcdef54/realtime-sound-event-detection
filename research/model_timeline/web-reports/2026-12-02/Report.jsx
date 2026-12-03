// Báo cáo tiến độ 02/12/2026 (tương tác): Strix 3.2 trên âm thanh thực tế. Every number comes from data.json or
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
const SETS = { hospital: `Ngưỡng ${CROWD.toLowerCase()} (CochlScene)`, home: `Ngưỡng ${QUIET.toLowerCase()} (SINS)` };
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
      <h3>8.1. Mỗi loại một ví dụ tiêu biểu</h3>
      {main.map((ex, i) => <Example key={ex.id} ex={ex} n={i + 1} set={set} />)}
      <h3>8.2. Thêm một số ví dụ: phát hiện, bỏ sót và báo nhầm</h3>
      <p className="wr-note">Với mỗi loại: thêm một lần phát hiện ở một bản ghi khác và lần bỏ sót dài nhất (theo ngưỡng bệnh viện đông
        người, recall@5s đúng loại); sau đó là các cảnh báo mà người nghe đánh giá là sai, ở đoạn không có âm thanh nguy hiểm.</p>
      {more.map((ex, i) => <Example key={ex.id} ex={ex} n={main.length + i + 1} set={set} />)}
    </div>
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
  const q = ds.quiet, c = ds.crowded;
  const faRows = [[QUIET, "SINS test (một căn nhà, phần lớn thời gian yên tĩnh)", q.false_alarms, q.hours, q.false_alarms_per_hour],
    [CROWD, "CochlScene Val, các cảnh giống bệnh viện (sảnh đông người, quán cà phê, nhà hàng, thang máy)", c.false_alarms, c.hours, c.false_alarms_per_hour]];
  const nMain = exampleDoc.examples.filter(e => e.group === "main").length;
  const rate = k => R.hospital.per_hazard[k].class_aware_at_5s / R.hospital.per_hazard[k].events;
  const good = ORDER.filter(k => rate(k) >= 0.7);
  const confusion = k => {  // "(n sự kiện): người lớn khóc 12, tiếng hét 4"
    const c = rl.other_class_only_at_5s.hospital[k];
    return c ? `(${c.events} sự kiện): ${Object.entries(c.fired).map(([h, v]) => `${NAMES[h].split(" / ")[0]} ${v}`).join(", ")}` : "(không có)";
  };
  const replay = prev.replay, cvp = prev.c_vs_python["Strix 2"];
  const T = data.tyto, PR = data.precision;
  const prec = (m, env) => { const x = PR[m][env]; const n = x.ok + x.bad + (x.other_class ?? 0); return { ok: x.ok, n, p: x.ok / n }; };
  const f1 = (p, r) => (2 * p * r) / (p + r);
  const recallOf = { "Strix 3.2": R, "Tyto 3.2": T.real_life };
  const prRows = ["Strix 3.2", "Tyto 3.2"].flatMap(m => ["hospital", "home"].map(env => {
    const x = prec(m, env), r = recallOf[m][env].all;
    return [`${m} · ${env === "hospital" ? CROWD.toLowerCase() : QUIET.toLowerCase()}`, `${x.ok}/${x.n}`, pct(x.p),
      ...["class_aware_at_5s", "class_aware_at_10s", "class_aware_any"].map(k => pct(f1(x.p, r[k] / r.events)))];
  }));
  const tytoRows = ["Strix 3.2", "Tyto 3.2"].flatMap(m => ["hospital", "home"].map(env => {
    const r = recallOf[m][env].all, x = prec(m, env);
    return [`${m} · ${env === "hospital" ? CROWD.toLowerCase() : QUIET.toLowerCase()}`,
      ...["class_aware_at_5s", "class_aware_at_10s", "class_aware_any"].map(k => frac(r[k], r.events)), pct(x.p), pct(f1(x.p, r.class_aware_at_5s / r.events))];
  }));
  const agree = (() => { const a = PR.agreement; const n = Object.values(a).reduce((s, v) => s + v, 0);
    const same = (a["user ok / inferred ok"] ?? 0) + (a["user bad / inferred bad"] ?? 0) + (a["user bad / inferred other_class"] ?? 0);
    return { n, same }; })();
  const lat = m => Math.min(...prev.latency.filter(r => r.model === `${m}_w2s_backbone_int8` && r.cores === 1).map(r => r.median_ms));
  const DL = data.delay_limits;
  const limitRows = c => {
    const sec = v => `${num(v, 1)} s`;
    const real = (r, key) => [`${key === "hospital" ? "Đông người" : "Yên tĩnh"} · thực tế (${r.events} sự kiện)`,
      ...["at_5s", "at_10s", "any"].map(l => frac(r[`class_${c}_${l}`], r.events)),
      sec(r[`class_${c}_any_median_delay_s`]), sec(r[`class_${c}_any_max_delay_s`])];
    const set = (name, x) => [name, ...["5s", "10s", "any"].map(l => pct(x[c][l])), sec(x[c].median_delay_s), sec(x[c].max_delay_s)];
    return [set("Đông người · CochlScene (Lớn, 8 loại)", DL.crowded), real(hAll, "hospital"),
      set("Yên tĩnh · SINS (Lớn, 8 loại)", DL.quiet), real(oAll, "home")];
  };

  return (
    <article className="web-report">
      <header className="wr-header">
        <div className="wr-kicker">Báo cáo tiến độ • {REPORT_DATE}</div>
        <h1>Bộ phát hiện âm thanh nguy hiểm: kiểm tra trên âm thanh thực tế</h1>
        <p className="wr-lede">
          Mô hình Strix 3.2 (EfficientAT MN04, INT8) được chạy trên {rl.recordings} bản ghi âm thanh thực tế lấy từ YouTube, phim và
          truyền hình, tổng cộng {num(rl.minutes, 1)} phút, với {rl.events} sự kiện nguy hiểm do người nghe gán nhãn. Mô hình nhỏ hơn Tyto 3.2
          (MN02, cùng công thức) được so sánh ở mục 6. Báo cáo có phần nghe
          thử: mỗi ví dụ kèm âm thanh, video, phổ âm, điểm số, ngưỡng và quyết định của mô hình cho từng loại.
        </p>
        <nav className="wr-toc" aria-label="Mục lục">
          {[["tom-tat", "Tóm tắt"], ["mo-hinh", "1. Mô hình"], ["bo-du-lieu", "2. Kết quả trên bộ dữ liệu"], ["du-lieu", "3. Dữ liệu thực tế"],
            ["cach-do", "4. Cách đo"], ["ket-qua", "5. Kết quả thực tế"], ["tyto", "6. Tyto 3.2"], ["esp32", "7. Máy tính và ESP32"], ["nghe-thu", "8. Nghe thử"],
            ["tham-khao", "Nguồn"]].map(([id, t]) => <a key={id} href={`#reports/${ID}#${id}`} onClick={go(id)}>{t}</a>)}
        </nav>
      </header>

      <section className="wr-section" id="tom-tat">
        <h2>Tóm tắt</h2>
        <StatTiles tiles={[
          { label: `Sự kiện thực tế được báo đúng loại trong 5 giây · ${CROWD.toLowerCase()}`, value: pct(hAll.class_aware_at_5s / hAll.events),
            note: `${hAll.class_aware_at_5s}/${hAll.events} sự kiện · có cảnh báo (bất kỳ loại): ${pct(hAll.class_agnostic_at_5s / hAll.events)}` },
          { label: `Sự kiện thực tế được báo đúng loại trong 5 giây · ${QUIET.toLowerCase()}`, value: pct(oAll.class_aware_at_5s / oAll.events),
            note: `${oAll.class_aware_at_5s}/${oAll.events} sự kiện · có cảnh báo (bất kỳ loại): ${pct(oAll.class_agnostic_at_5s / oAll.events)}` },
          { label: "Báo nhầm mỗi giờ trên âm nền bình thường", value: `${num(c.false_alarms_per_hour, 2)} · ${num(q.false_alarms_per_hour, 2)}`,
            note: `${CROWD.toLowerCase()} · ${QUIET.toLowerCase()}` },
        ]} />
        <p>Dữ liệu thực tế gồm {rl.recordings} bản ghi ({num(rl.minutes, 1)} phút, {num(rl.windows, 0)} cửa sổ 2 giây) với {rl.events} sự
          kiện thuộc {ORDER.length} loại. Một sự kiện được tính là phát hiện nếu mô hình cảnh báo trong vòng 5 giây (hoặc 10 giây) kể từ khi âm thanh bắt
          đầu. Các video có nhiều nhạc nền, lời thoại và tiếng ồn hơn môi trường bệnh viện thật, nên đây là một phép thử khó (mục 3).</p>
        <Figure n={1} title="Strix 3.2 · tỉ lệ sự kiện thực tế được báo đúng loại trong 5 giây (class-aware recall@5s)"
          caption={`Theo từng loại, với hai bộ ngưỡng. Số sự kiện mỗi loại: ${ORDER.map((k, i) => `${NAMES[k]} ${events[i]}`).join(", ")}. Các loại có ít sự kiện (chuông báo động, còi hú) dao động mạnh.`}
          table={{ head: ["Loại", "Số sự kiện", CROWD, QUIET], rows: ORDER.map(k => [NAMES[k], R.hospital.per_hazard[k].events,
            frac(R.hospital.per_hazard[k].class_aware_at_5s, R.hospital.per_hazard[k].events), frac(R.home.per_hazard[k].class_aware_at_5s, R.home.per_hazard[k].events)]) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [R.hospital.per_hazard[k].class_aware_at_5s / R.hospital.per_hazard[k].events,
            R.home.per_hazard[k].class_aware_at_5s / R.home.per_hazard[k].events] }))}
            series={[{ name: `Ngưỡng ${CROWD.toLowerCase()}`, color: C.s2 }, { name: `Ngưỡng ${QUIET.toLowerCase()}`, color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
      </section>

      <Section n={1} id="mo-hinh" title="Mô hình Strix 3.2">
        <p>Mô hình hiện tại là <strong>Strix 3.2</strong>, đóng băng ngày 03/12/2026: backbone EfficientAT <strong>MN04</strong> lượng tử hóa
          INT8 (chạy bằng TensorFlow Lite Micro), các head tuyến tính nhỏ tính điểm cho từng loại, rồi luật cảnh báo. Mỗi giây mô hình xét
          2 giây âm thanh gần nhất (cửa sổ 2 giây, bước 1 giây). So với báo cáo 30/11 có hai thay đổi về danh sách loại: thêm loại mới
          <strong> người lớn đau đớn, khóc, rên</strong>, và <strong>gộp tiếng nổ và pháo thành một loại "tiếng nổ"</strong>. Mô hình nhận
          diện {ORDER.length} loại:</p>
        <Table text head={["Loại", "Điểm tính bằng", "Luật xác nhận"]}
          rows={ORDER.map(k => [NAMES[k], SOURCE_OF[data.model.hazards[k].source], `${data.model.hazards[k].rule[0]} trong ${data.model.hazards[k].rule[1]} cửa sổ`])}
          highlight={r => r[0] === NAMES.adult_cry} />
        <p>Luật xác nhận và luật tích lũy giống báo cáo 30/11: một loại chỉ được báo khi điểm vượt ngưỡng ở ít nhất k trong n cửa sổ gần
          nhất; nếu luật chính bỏ lỡ, luật tích lũy cộng điểm (dạng log-odds) của {data.model.fallback_windows} cửa sổ gần nhất và báo nếu tổng
          vượt một ngưỡng riêng. Hai luật đổi nhãn tránh nhầm lẫn giữa các loại gần nhau: một cửa sổ chó sủa được báo là người lớn khóc khi
          điểm khóc ≥ 0,9, và tiếng hét được báo là trẻ khóc khi điểm trẻ khóc ≥ 0,99. Mọi ngưỡng được chọn khi hiệu chuẩn bằng 24 giờ âm nền
          của môi trường lắp đặt.</p>
        <p><strong>Vì sao gộp tiếng nổ và pháo.</strong> Ngoài đời hai âm này rất giống nhau, kể cả với người nghe khi gán nhãn, và người
          trực phản ứng giống nhau với cả hai. Loại gộp có một điểm, một ngưỡng và một phần ngân sách báo nhầm như mọi loại khác. Điểm được
          chọn bằng so sánh bốn cách trên bộ dữ liệu, ở mọi mức ngân sách từ 1 đến 32 lần báo nhầm/ngày: lấy điểm lớn nhất của 4 lớp AudioSet,
          hai cách dùng head tuyến tính, và "hoặc" có hiệu chỉnh. Cách được chọn là "hoặc" có hiệu chỉnh: điểm tiếng nổ và điểm pháo được quy về
          mức vượt ngưỡng riêng của mỗi loại (ngưỡng này cũng hiệu chuẩn bằng 24 giờ âm nền của nơi lắp đặt), rồi lấy giá trị lớn hơn. Ở mức
          vận hành, cách này đạt gần bằng hai bộ phát hiện riêng cũ (vốn dùng hai phần ngân sách) và tốt nhất trong bốn cách ở cả hai
          môi trường, rõ rệt nhất ở môi trường đông người. Bảy loại còn lại giữ nguyên như trước.</p>
      </Section>

      <Section n={2} id="bo-du-lieu" title="Kết quả trên bộ dữ liệu và số lần báo nhầm mỗi giờ">
        <p>Cách đo giống báo cáo 30/11: âm thanh nguy hiểm thật được trộn vào âm nền thật ở mức <em>Lớn</em> (gần micro, khoảng 0–15 m) và
          <em> Vừa</em> (xa hơn, khoảng 20 m trở lên). Môi trường yên tĩnh dùng SINS (ghi âm liên tục trong một căn nhà): 24 giờ đầu để hiệu
          chuẩn ngưỡng, {num(q.hours, 1)} giờ sau để kiểm tra. Môi trường đông người dùng các cảnh giống bệnh viện của CochlScene: phần Train để
          hiệu chuẩn, sự kiện và người ghi âm chưa dùng khi huấn luyện để đo tỉ lệ phát hiện, và phần Val ({num(c.hours, 1)} giờ) để đếm báo
          nhầm. Phần Test của CochlScene được giữ lại, chưa dùng.</p>
        <Table head={["Strix 3.2 · 8 loại", "Lớn", "Vừa", "Báo nhầm/giờ"]} rows={[
          [`${CROWD} (CochlScene)`, pct(c.recall8_loud_mid_0db[0]), pct(c.recall8_loud_mid_0db[1]), num(c.false_alarms_per_hour, 2)],
          [`${QUIET} (SINS)`, pct(q.recall8_loud_mid_0db[0]), pct(q.recall8_loud_mid_0db[1]), num(q.false_alarms_per_hour, 2)],
        ]} />
        <Figure n={2} title="Tỉ lệ phát hiện mức Lớn theo từng loại · bộ dữ liệu"
          caption={`Ở môi trường đông người, số sự kiện thử của còi hú rất ít (${c.events_loud_mid_0db.siren[0]} ở mức Lớn, ${c.events_loud_mid_0db.siren[1]} ở mức Vừa) và của chuông báo động ít (${c.events_loud_mid_0db.alarm[0]}), nên các con số này dao động mạnh.`}
          table={{ head: ["Loại", `${CROWD} · Lớn`, `${CROWD} · Vừa`, `${QUIET} · Lớn`, `${QUIET} · Vừa`],
            rows: ORDER.map(k => [NAMES[k], pct(c.per_hazard_loud_mid_0db[k][0]), pct(c.per_hazard_loud_mid_0db[k][1]), pct(q.per_hazard_loud_mid_0db[k][0]), pct(q.per_hazard_loud_mid_0db[k][1])]) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [c.per_hazard_loud_mid_0db[k][0], q.per_hazard_loud_mid_0db[k][0]] }))}
            series={[{ name: CROWD, color: C.s2 }, { name: QUIET, color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <h3 id="bao-nham">Báo nhầm mỗi giờ</h3>
        <p>Báo nhầm là số lần mô hình cảnh báo khi chỉ có âm nền bình thường (không có âm thanh nguy hiểm), tính cho cả {ORDER.length} loại cộng lại.
          Con số này được đo trên âm nền của hai môi trường bệnh viện, không đo trên dữ liệu YouTube: các video được chọn vì có âm thanh nguy
          hiểm, nên gần như không có những giờ âm nền bình thường để đếm.</p>
        <Figure n={3} title="Strix 3.2 · số lần báo nhầm mỗi giờ trên âm nền bệnh viện"
          caption="Mỗi môi trường dùng ngưỡng hiệu chuẩn bằng 24 giờ âm nền của chính nó; dữ liệu đếm báo nhầm khác với dữ liệu hiệu chuẩn. Số lần báo nhầm đếm được nhỏ, nên sai số thống kê lớn."
          table={{ head: ["Môi trường", "Âm nền kiểm tra", "Báo nhầm", "Số giờ", "Báo nhầm/giờ", "Khoảng mỗi ngày"],
            rows: faRows.map(r => [r[0], r[1], num(r[2], 0), num(r[3], 1), num(r[4], 2), num(r[4] * 24, 0)]) }}>
          <HBars rows={faRows.map(r => ({ label: r[0], values: [r[4]] }))} series={[{ name: "Báo nhầm/giờ", color: C.s2 }]}
            max={1.5} format={x => `${num(x, 2)}/giờ`} />
        </Figure>
      </Section>

      <Section n={3} id="du-lieu" title="Dữ liệu thực tế">
        <p>Dữ liệu thực tế gồm <strong>{rl.recordings} bản ghi</strong>, tổng thời lượng <strong>{num(rl.minutes, 1)} phút</strong>, tức
          {` ${num(rl.windows, 0)}`} cửa sổ 2 giây mà mô hình đã xét. Mỗi bản ghi được chạy liên tục từ đầu đến cuối như một luồng âm thanh,
          giống khi thiết bị nghe liên tục. Người nghe đã nghe toàn bộ, xem video kèm theo, đánh dấu thời điểm bắt đầu và kết thúc của từng
          âm thanh nguy hiểm, được <strong>{rl.events} sự kiện</strong> thuộc {ORDER.length} loại (nhãn pháo được tính vào loại tiếng nổ).</p>
        <Table text head={["Nguồn", "Bản ghi", "Thời lượng", "Sự kiện"]}
          rows={SOURCE_ROWS.filter(([k]) => rl.sources[k]).map(([k, t]) => [t, rl.sources[k].recordings, `${num(rl.sources[k].minutes, 1)} phút`, rl.sources[k].events])
            .concat([["Tổng", rl.recordings, `${num(rl.minutes, 1)} phút`, rl.events]])} highlight={r => r[0] === "Tổng"} />
        <p>Số sự kiện theo loại:</p>
        <Table head={["Loại", "Số sự kiện"]} rows={ORDER.map((k, i) => [NAMES[k], events[i]]).sort((a, b) => b[1] - a[1])} />
        <p><strong>Đặc điểm của dữ liệu.</strong> Âm thanh lấy từ YouTube, phim, YouTube Shorts và truyền hình nên có nhiều nhạc nền,
          lời thoại, tiếng diễn viên, hiệu ứng âm thanh và tiếng ồn hơn nhiều so với môi trường bệnh viện thật khi triển khai. Âm thanh
          nguy hiểm thường bị lẫn với nhạc và lời nói, và nhiều âm khác giống âm nguy hiểm (tiếng hét khi chơi đùa, tiếng khóc giả trong
          phim). Vì vậy, đây là một phép thử khó hơn so với khi lắp đặt, và mô hình có thể ổn định và hoạt động tốt hơn trong thực tế.</p>
        <ul className="wr-points">
          <li>Ngược lại, âm thanh trong video thường được ghi gần nguồn âm. Khi lắp đặt, nguồn âm có thể ở xa micro hơn; khả năng phát hiện
            theo khoảng cách được đo ở mức Lớn / Vừa (mục 2).</li>
          <li>Ba phóng sự VTV đã được nghe trong quá trình phát triển mô hình, nên không hoàn toàn là dữ liệu kiểm tra mới.</li>
          <li>Video tiếng chó sủa là nhiều đoạn ghép liền nhau, nên tiếng sủa của đoạn trước có thể giúp mô hình bắt đoạn sau.</li>
        </ul>
      </Section>

      <Section n={4} id="cach-do" title="Cách đo: recall@5s, recall@10s, class-aware và class-agnostic">
        <p>Ứng dụng cần <strong>một cảnh báo kịp thời cho mỗi sự kiện</strong>, không cần cảnh báo ở mọi cửa sổ 2 giây của sự kiện. Vì vậy
          kết quả được đo theo sự kiện: một sự kiện được tính là phát hiện nếu có ít nhất một cửa sổ được quyết định là nguy hiểm trong
          vòng <strong>5 giây</strong> (recall@5s) hoặc <strong>10 giây</strong> (recall@10s) kể từ khi âm thanh bắt đầu. Độ trễ được tính từ
          lúc âm thanh bắt đầu (theo nhãn) đến cuối cửa sổ báo động. Cửa sổ 2 giây có thể bắt đầu trước nhãn một chút, nên độ trễ có thể
          dưới 2 giây.</p>
        <Table text head={["Chỉ số", "Một sự kiện được tính là phát hiện khi", "Trả lời câu hỏi"]} rows={[
          ["Class-aware recall (báo đúng loại)", "Cửa sổ báo động được quyết định đúng loại đã gán nhãn. Riêng hai cặp chưa đủ dữ liệu để tách (chuông báo động / còi hú, tiếng hét / người lớn khóc): báo loại kia của cặp cũng được tính nếu điểm của loại đúng cũng ≥ 0,9 ở cửa sổ đó.", "Hệ thống có báo đúng là chuyện gì đang xảy ra không?"],
          ["Class-agnostic recall (có cảnh báo)", "Có cảnh báo, của bất kỳ loại nào.", "Hệ thống có báo cho người trực biết là có chuyện không?"],
        ]} />
        <p><strong>Vì sao dùng cả hai.</strong> Với người trực, điều quan trọng nhất là có cảnh báo để đến kiểm tra: tiếng trẻ khóc bị báo
          là người lớn khóc vẫn khiến người trực đến xem. Class-agnostic đo điều đó. Class-aware khắt khe hơn: nó đo mô hình có hiểu đúng loại âm
          thanh hay không, điều cần để ưu tiên mức độ khẩn cấp và để cải thiện mô hình. Khoảng cách giữa hai chỉ số cho biết bao nhiêu sự
          kiện được phát hiện nhưng bị gọi sai tên.</p>
      </Section>

      <Section n={5} id="ket-qua" title="Kết quả trên dữ liệu thực tế">
        <Table head={["Bộ ngưỡng", "Class-aware @5s", "Class-aware @10s", "Class-agnostic @5s", "Class-agnostic @10s"]} rows={[
          [CROWD, frac(hAll.class_aware_at_5s, hAll.events), frac(hAll.class_aware_at_10s, hAll.events), frac(hAll.class_agnostic_at_5s, hAll.events), frac(hAll.class_agnostic_at_10s, hAll.events)],
          [QUIET, frac(oAll.class_aware_at_5s, oAll.events), frac(oAll.class_aware_at_10s, oAll.events), frac(oAll.class_agnostic_at_5s, oAll.events), frac(oAll.class_agnostic_at_10s, oAll.events)],
        ]} />
        <h3>5.1. So với bộ dữ liệu theo cùng giới hạn thời gian</h3>
        <p>Con số trên bộ dữ liệu ở mục 2 không có giới hạn 5 hay 10 giây: cảnh báo chỉ cần đến trong lúc sự kiện còn diễn ra (cộng thêm vài
          giây để luật k trong N xác nhận). Để so cho công bằng, cả hai bên được tính với cùng ba giới hạn: 5 giây, 10 giây và <em>@any</em> (không
          giới hạn, chỉ cần cảnh báo đến trong lúc sự kiện diễn ra hoặc ngay sau đó). Bộ dữ liệu lấy mức Lớn (nguồn âm gần), vì âm thanh trong
          video thường được ghi gần nguồn.</p>
        <p><strong>Bảng 1. Báo đúng loại (class-aware).</strong> Hai cột cuối là độ trễ của các sự kiện được phát hiện ở @any (với bộ dữ liệu đông người: gộp 5 lần hiệu chuẩn).</p>
        <Table text head={["Môi trường · dữ liệu", "@5s", "@10s", "@any", "Trễ trung vị", "Trễ tối đa"]} rows={limitRows("aware")}
          highlight={r => r[0].includes("thực tế")} />
        <p><strong>Bảng 2. Có cảnh báo, bất kỳ loại (class-agnostic).</strong></p>
        <Table text head={["Môi trường · dữ liệu", "@5s", "@10s", "@any", "Trễ trung vị", "Trễ tối đa"]} rows={limitRows("agnostic")}
          highlight={r => r[0].includes("thực tế")} />
        <ul className="wr-points">
          <li>So cùng giới hạn thời gian, kết quả trên âm thanh thực tế <strong>gần với bộ dữ liệu ở mức Lớn</strong>: ở {CROWD.toLowerCase()} kém
            {` ${num(100 * (DL.crowded.aware["5s"] - hAll.class_aware_at_5s / hAll.events), 0)}`} điểm ở @5s và gần như bằng nhau ở @any; ở {QUIET.toLowerCase()} bằng
            hoặc cao hơn từ @10s. Mô hình không bị sụp đổ khi chuyển từ dữ liệu trộn sang âm thanh thực tế.</li>
          <li>Trên bộ dữ liệu, @10s bằng @any và độ trễ tối đa dưới 10 giây, vì các sự kiện trộn vào đều ngắn. Ngoài thực tế, từ @5s lên @any
            tăng thêm khoảng {num(100 * (hAll.class_aware_any - hAll.class_aware_at_5s) / hAll.events, 0)} điểm (đúng loại, cả hai bộ ngưỡng):
            sự kiện thực tế dài hơn (có sự kiện kéo dài 20–50 giây) và âm nguy hiểm thường to dần sau lúc bắt đầu, nên một phần được báo muộn hơn
            5 giây. Độ trễ trung vị ở hai bên gần như nhau, khoảng 2 giây; độ trễ tối đa ngoài thực tế cao hơn nhiều vì các sự kiện dài đó.</li>
          <li>Khác biệt nhỏ về cách tính: ở dữ liệu thực tế, hai cặp chuông báo động / còi hú và tiếng hét / người lớn khóc được tính là đúng
            loại khi cả hai điểm cùng cao (mục 4); ở bộ dữ liệu thì không. Con số tổng gần nhau, nhưng theo từng loại vẫn chênh nhiều (kính vỡ, Hình 4).</li>
        </ul>
        <h3>5.2. Theo từng loại</h3>
        <Figure n={4} title="Recall theo từng loại · ngưỡng bệnh viện đông người"
          caption="Thanh cam: báo đúng loại trong 5 giây. Thanh xanh: có cảnh báo (bất kỳ loại) trong 5 giây. Bảng số liệu có thêm @10s và ngưỡng bệnh viện yên tĩnh."
          table={{ head: ["Loại", "Sự kiện", "Đông người · aware @5s", "@10s", "agnostic @5s", "@10s", "Yên tĩnh · aware @5s", "@10s", "agnostic @5s", "@10s"],
            rows: ORDER.map(k => { const a = R.hospital.per_hazard[k], b = R.home.per_hazard[k];
              return [NAMES[k], a.events, ...[a, b].flatMap(x => [x.class_aware_at_5s, x.class_aware_at_10s, x.class_agnostic_at_5s, x.class_agnostic_at_10s].map(v => pct(v / x.events, 0)))]; }) }}>
          <HBars rows={ORDER.map((k, i) => ({ label: NAMES[k].split(" / ")[0], values: [per("hospital")[i].class_aware_at_5s / events[i], per("hospital")[i].class_agnostic_at_5s / events[i]] }))}
            series={[{ name: "Class-aware @5s", color: C.s2 }, { name: "Class-agnostic @5s", color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <h3>Nhận xét</h3>
        <ul className="wr-points">
          <li><strong>{good.map(k => NAMES[k]).join(", ")}</strong> được phát hiện tốt ({pct(Math.min(...good.map(rate)), 0)}–{pct(Math.max(...good.map(rate)), 0)} đúng
            loại trong 5 giây ở ngưỡng bệnh viện đông người), độ trễ trung vị dưới {num(Math.ceil(Math.max(...good.map(k => R.hospital.per_hazard[k].median_delay_s))), 0)} giây.</li>
          <li><strong>Báo khác loại.</strong> Một số sự kiện có cảnh báo trong 5 giây nhưng sai loại; loại được báo thay:
            {" "}{Object.entries(rl.other_class_only_at_5s.hospital).filter(([, v]) => v.events >= 5).sort((a, b) => b[1].events - a[1].events).map(([k]) => `${NAMES[k].split(" / ")[0]} ${confusion(k)}`).join("; ")}. Một sự kiện có thể bị báo nhiều loại.</li>
          <li><strong>Kính vỡ</strong> yếu nhất ({pct(rate("glass_break"), 0)}) và không tăng khi nới lên 10 giây
            ({pct(R.hospital.per_hazard.glass_break.class_aware_at_10s / R.hospital.per_hazard.glass_break.events, 0)}): mô hình gần như không nhận ra phần
            lớn tiếng kính vỡ thực tế, chứ không phải nhận ra chậm. Dữ liệu huấn luyện kính vỡ hiện chỉ có 232 đoạn "Shatter" của FSD50K.</li>
          <li><strong>Ngưỡng bệnh viện yên tĩnh cho recall cao hơn</strong> ở cả bốn chỉ số tổng. Lý do: hai bộ ngưỡng dùng chung một mô hình, chỉ khác
            ngưỡng. Âm nền đông người (quán cà phê, sảnh) có nhiều âm giống âm nguy hiểm, nên khi hiệu chuẩn ở đó ngưỡng phải cao hơn để giữ báo
            nhầm thấp (ví dụ trẻ khóc {num(data.thresholds.hospital.baby_cry, 3)} so với {num(data.thresholds.home.baby_cry, 3)}). Ngưỡng cao hơn thì sự
            kiện thật cũng khó vượt hơn. Ngược lại, nếu dùng ngưỡng của nơi yên tĩnh ở nơi đông người, số
            lần báo nhầm tăng nhiều lần (báo cáo 30/11, mục 7.2); vì vậy mỗi nơi lắp đặt cần hiệu chuẩn bằng âm nền của chính nó.</li>
        </ul>
        <h3 id="precision">5.3. Precision và F1</h3>
        <p><strong>Precision</strong> là tỉ lệ cảnh báo đúng trong số các lần cảnh báo trên dữ liệu thực tế. Một cảnh báo được tính là đúng
          nếu nó trùng một sự kiện đã gán nhãn của chính loại được báo (hai cặp chuông báo động / còi hú và tiếng hét / người lớn khóc tính thay
          nhau được, như recall); cảnh báo trùng sự kiện của loại khác, hoặc không trùng sự kiện nào, là sai. Người nghe đã tự chấm phần lớn
          cảnh báo của Strix 3.2; với các cảnh báo còn lại (và với Tyto 3.2, mục 6), đánh giá được suy ra từ nhãn, vì mọi âm thanh nguy hiểm
          đã được gán nhãn. Trên {agree.n} cảnh báo người nghe đã chấm, quy tắc suy ra trùng với người nghe ở {agree.same} trường hợp
          ({pct(agree.same / agree.n)}). <strong>F1</strong> = 2·P·R/(P+R), với R là recall báo đúng loại ở mục 5.1.</p>
        <Table head={["Mô hình · bộ ngưỡng", "Cảnh báo đúng / tổng", "Precision", "F1 @5s", "F1 @10s", "F1 @any"]} rows={prRows} highlight={r => r[0].startsWith("Strix")} />
        <ul className="wr-points">
          <li>Recall đếm theo sự kiện, precision đếm theo lần cảnh báo (một sự kiện dài có thể gây vài lần cảnh báo), nên F1 ở đây là xấp xỉ,
            dùng để so sánh hai mô hình trên cùng dữ liệu, không so với F1 của các công trình khác.</li>
          <li>Các video được chọn vì có âm thanh nguy hiểm, nên phần lớn cảnh báo là đúng. Khi triển khai, âm thanh nguy hiểm hiếm hơn nhiều trong
            khi báo nhầm vẫn ở mức của mục 2, nên precision và F1 khi lắp đặt sẽ thấp hơn. Cặp chỉ số dùng cho triển khai vẫn là recall và số
            lần báo nhầm mỗi giờ.</li>
        </ul>
      </Section>

      <Section n={6} id="tyto" title="Tyto 3.2: mô hình nhỏ hơn">
        <p>Song song với Strix, dự án phát triển <strong>Tyto 3.2</strong> trên backbone nhỏ hơn <strong>MN02</strong> (INT8), với đúng công thức
          của Strix 3.2: cùng dữ liệu, cùng cách huấn luyện ba head (head 7 loại, head trẻ khóc, head người lớn khóc có 4 điểm AudioSet về
          tiếng khóc), cùng luật k trong N, luật tích lũy, cách gộp tiếng nổ / pháo và cách hiệu chuẩn. Trên ESP32-S3, backbone MN02 chạy
          một cửa sổ 2 giây trong {num(lat("mn02"), 0)} ms, so với {num(lat("mn04"), 0)} ms của MN04 (báo cáo 30/11), tức nhanh gần gấp đôi.</p>
        <p>Hai ngưỡng của luật đổi nhãn được chọn lại cho Tyto trên dữ liệu giữ riêng, theo đúng quy trình của Strix: chó sủa được báo là người
          lớn khóc khi điểm khóc ≥ {num(T.arbitration[0].theta, 2)}; luật tiếng hét → trẻ khóc không có ngưỡng nào đạt điều kiện (đổi nhãn nhầm
          không quá 2% tiếng hét thật), nên Tyto 3.2 không dùng luật này.</p>
        <Table head={["8 loại · bộ dữ liệu", "Đông người: Lớn", "Vừa", "Báo nhầm/giờ", "Yên tĩnh: Lớn", "Vừa", "Báo nhầm/giờ"]} rows={[
          ["Strix 3.2 (MN04)", pct(c.recall8_loud_mid_0db[0]), pct(c.recall8_loud_mid_0db[1]), num(c.false_alarms_per_hour, 2),
            pct(q.recall8_loud_mid_0db[0]), pct(q.recall8_loud_mid_0db[1]), num(q.false_alarms_per_hour, 2)],
          ["Tyto 3.2 (MN02)", pct(T.dataset.crowded.recall_loud_mid[0]), pct(T.dataset.crowded.recall_loud_mid[1]), num(T.dataset.crowded.false_alarms_per_hour, 2),
            pct(T.dataset.quiet.recall_loud_mid[0]), pct(T.dataset.quiet.recall_loud_mid[1]), num(T.dataset.quiet.false_alarms_per_hour, 2)],
        ]} highlight={r => r[0].startsWith("Tyto")} />
        <p>Trên dữ liệu thực tế (cùng {rl.events} sự kiện, precision và F1 như mục 5.3):</p>
        <Table head={["Dữ liệu thực tế · báo đúng loại", "@5s", "@10s", "@any", "Precision", "F1 @5s"]} rows={tytoRows} highlight={r => r[0].startsWith("Tyto")} />
        <Figure n={5} title="Báo đúng loại trong 5 giây trên dữ liệu thực tế · Strix 3.2 và Tyto 3.2, ngưỡng bệnh viện yên tĩnh"
          caption="Cùng 352 sự kiện. Bảng số liệu có thêm ngưỡng bệnh viện đông người."
          table={{ head: ["Loại", "Sự kiện", "Strix · yên tĩnh", "Tyto · yên tĩnh", "Strix · đông người", "Tyto · đông người"],
            rows: ORDER.map(k => { const ev = R.hospital.per_hazard[k].events, r = (x, e) => pct(x[e].per_hazard[k].class_aware_at_5s / ev, 0);
              return [NAMES[k], ev, r(R, "home"), r(T.real_life, "home"), r(R, "hospital"), r(T.real_life, "hospital")]; }) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k].split(" / ")[0], values: [R.home.per_hazard[k].class_aware_at_5s / R.home.per_hazard[k].events,
            T.real_life.home.per_hazard[k].class_aware_at_5s / T.real_life.home.per_hazard[k].events] }))}
            series={[{ name: "Strix 3.2 (MN04)", color: C.s1 }, { name: "Tyto 3.2 (MN02)", color: C.s2 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <ul className="wr-points">
          <li>Vì ngưỡng của mỗi mô hình được hiệu chuẩn cho cùng một mức báo nhầm trên âm nền, báo nhầm mỗi giờ của hai mô hình gần như bằng nhau;
            khác biệt về chất lượng hiện ra ở recall. Tyto 3.2 giữ tốt chó sủa, trẻ khóc và tiếng hét ở ngưỡng yên tĩnh, nhưng giảm mạnh ở môi
            trường đông người.</li>
          <li>Tiếng hét là loại duy nhất Tyto cao hơn Strix ở ngưỡng yên tĩnh. Một phần là vì Tyto không có luật tiếng hét → trẻ khóc: với Strix,
            luật này chuyển một số cửa sổ tiếng hét thành trẻ khóc khi điểm trẻ khóc rất cao.</li>
          <li>Precision của Tyto ngang Strix ở ngưỡng yên tĩnh và thấp hơn ở ngưỡng đông người: số cảnh báo sai tương tự, nhưng số sự kiện bắt được ít
            hơn nên phần sai chiếm tỉ lệ lớn hơn.</li>
        </ul>
      </Section>

      <Section n={7} id="esp32" title="Chạy trên máy tính và trên ESP32">
        <p>Các kết quả trong báo cáo này được chạy trên máy tính, không chạy trên ESP32, nên báo cáo không đo thời gian chạy. Mô hình
          được chạy theo cách để kết quả gần như không thay đổi khi triển khai lên ESP32; điều này đã được kiểm tra với Strix 2:</p>
        <ul className="wr-points">
          <li>Backbone MN04 chạy bằng <strong>đúng tệp mô hình INT8 và đúng trình thông dịch TensorFlow Lite Micro</strong> mà ESP32 dùng,
            với âm thanh 16-bit như bo mạch nhận: cùng một phổ mel đầu vào thì đặc trưng ra giống nhau đến từng bit. Bo mạch tính phổ mel bằng
            FFT tối ưu nên phổ hơi khác; khi phát lại {num(replay.audio_minutes, 0)} phút âm thanh qua bo mạch với Strix 2,
            {` ${num(replay.features_windows_not_bit_exact, 0)}`}/{num(replay.windows, 0)} cửa sổ ({pct(replay.features_windows_not_bit_exact / replay.windows, 0)})
            có đặc trưng lệch nhẹ (tối đa {num(replay.features_max_lsb, 0)} bước lượng tử).</li>
          <li>Phần còn lại (head tuyến tính, luật k trong N, luật tích lũy) là các phép tính nhỏ. Với Strix 2, bản viết bằng C chạy trên ESP32
            cho đúng từng quyết định như bản Python trên {num(cvp.windows, 0)} cửa sổ kiểm tra. Tính cả độ lệch phổ mel ở trên, khi phát lại
            âm thanh qua bo mạch, {num(replay.windows - replay.windows_with_different_decision, 0)}/{num(replay.windows, 0)} cửa sổ có quyết định
            giống hệt máy tính; {replay.windows_with_different_decision} cửa sổ khác đều có điểm số sát ngưỡng.</li>
          <li>Tyto 3.2 cũng chỉ mới chạy trên máy tính, với cùng cách đảm bảo như trên (mô hình đặc trưng INT8 của Tyto, cùng trình thông dịch).</li>
          <li>Các phần mới của Strix 3.1 và 3.2 (head trẻ khóc, head người lớn khóc, luật tích lũy dạng log-odds, hai luật đổi nhãn, điểm
            của loại tiếng nổ gộp) chưa được viết
            bằng C. Khi chuyển lên ESP32, chúng sẽ được kiểm tra khớp với Python theo cùng cách.</li>
        </ul>
      </Section>

      <Section n={8} id="nghe-thu" title="Nghe thử: âm thanh, video và quyết định của mô hình">
        <p>Mỗi ví dụ là một đoạn cắt từ bản ghi, hiển thị giống ứng dụng nghe và gán nhãn đã dùng. Điểm số và quyết định là của lần chạy
          liên tục trên cả bản ghi, không phải chạy lại trên đoạn cắt.</p>
        <ul className="wr-points">
          <li><strong>Phổ mel</strong> (trên cùng) là âm thanh mô hình nghe; khung cam là nhãn của người nghe.</li>
          <li><strong>Mỗi dòng một loại</strong>: ô hồng là cửa sổ có điểm vượt ngưỡng nhưng chưa đủ luật k trong N, ô đỏ là cửa sổ được quyết định
            là có nguy hiểm; vạch đỏ dọc là lúc bắt đầu một cảnh báo. Mỗi cửa sổ được vẽ ở giây mới nhất của nó.</li>
          <li><strong>Biểu đồ dưới</strong>: điểm của một loại ở cuối mỗi cửa sổ 2 giây, trên trục log-odds, cùng ngưỡng của loại đó. Bấm vào tên một
            loại bên trái để xem điểm của loại đó; di chuột để xem điểm và ngưỡng của từng cửa sổ; bấm vào hình để nghe từ thời điểm đó.</li>
          <li>Có thể đổi bộ ngưỡng ở thanh phía trên để xem quyết định với ngưỡng bệnh viện đông người hoặc yên tĩnh. Âm lượng phát lại được
            chuẩn hóa cho dễ nghe; mô hình nhận âm lượng gốc. Video không có tiếng, chạy theo trình phát âm thanh.</li>
          <li>{nMain} ví dụ tiêu biểu được chọn bằng một quy tắc cố định (ngưỡng bệnh viện đông người): báo đúng loại trong 5 giây, người nghe
            đánh giá cảnh báo là đúng và không có cảnh báo sai trong đoạn, không có loại khác cùng báo (trừ cặp chuông báo động / còi hú và cặp tiếng hét / người lớn khóc), sự kiện dài 2–15 giây, có video; trong
            số đó chọn đoạn có điểm vượt ngưỡng rõ nhất.</li>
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
