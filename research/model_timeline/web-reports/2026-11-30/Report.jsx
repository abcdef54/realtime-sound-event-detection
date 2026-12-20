// Báo cáo tiến độ 30/11/2026 (tương tác). Every number comes from data.json, examples.json or timeline-data.js;
// see scripts/report_2026_11_30_data.py and scripts/report_2026_11_30_examples.py.
import { useEffect } from "react";
import data from "./data.json";
import { stages } from "../../timeline-data";
import { C, ExamplePlayer, Figure, HBars, Columns, RuleTrace, Segments, StatTiles, Table, num, pct } from "./charts";
import "./report.css";

const exampleDoc = Object.values(import.meta.glob("./examples.json", { eager: true, import: "default" }))[0];
const audio = import.meta.glob("./audio/*.mp3", { eager: true, query: "?url&no-inline", import: "default" });
const images = import.meta.glob("./images/*.{png,jpg}", { eager: true, query: "?url&no-inline", import: "default" });

export const REPORT_DATE = "30/11/2026";
const SINS_TEST_HOURS = 13.581072822146947;  // = timeline-data.js "Báo giả/giờ" divisor
const D = data;

const NAMES = {
  explosion: "tiếng nổ", glass_break: "kính vỡ", scream: "tiếng hét", alarm: "chuông báo động",
  baby_cry: "trẻ khóc", siren: "còi hú", fireworks: "pháo", dog_bark: "chó sủa",
};
const QUIET = "Bệnh viện yên tĩnh (SINS)", CROWD = "Bệnh viện đông người (CochlScene)";
// Notes from listening to the examples (the user, 2026-11-30).
const NOTES = {
  "15-home-false_alarm-background": "Âm nền ở đây là một đoạn nhạc. Đúng lúc mô hình cảnh báo, bài nhạc có tiếng còi xe cảnh sát thật: mô hình nghe đúng tiếng còi, nhưng còi phát ra từ loa. Chưa quyết định đây là kết quả tốt hay xấu, vì chưa thống nhất có muốn hệ thống cảnh báo trong trường hợp này hay không.",
};
const OUTCOME = { "15-home-false_alarm-background": "undecided" };  // the user's call, 2026-11-30
const ORDER = ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "fireworks", "dog_bark"];

const vi = s => String(s).replace(".", ",");  // Markdown numbers use a decimal point
const parsePct = s => parseFloat(String(s).replace(",", ".")) / 100;
const lat = (model, kind) => {
  const rows = D.latency.filter(r => r.model === `${model}_w2s_${kind}` && r.cores === 1);
  return rows.length ? rows.reduce((a, b) => (a.median_ms <= b.median_ms ? a : b)) : null;
};
const s2 = D.frozen["Strix 2"].sins, h2 = D.hospital["Strix 2 int8"];
const replay = D.replay;
const perSec = replay.per_window_total_ms.median;

function Section({ n, id, title, children }) {
  return (
    <section className="wr-section" id={id}>
      <h2><span className="wr-num">{n}.</span> {title}</h2>
      {children}
    </section>
  );
}

function Pipeline() {
  const steps = [
    ["Micro / âm thanh", "16-bit, 32 kHz, đọc mỗi 1 giây"],
    ["Phổ mel", "128 dải tần, cửa sổ 2 giây"],
    ["Backbone MN04 INT8", "EfficientAT, chạy bằng TFLite Micro"],
    ["Đặc trưng", "192 đặc trưng khối + 19 điểm AudioSet"],
    ["Head tuyến tính", "5 head nhỏ (Strix 2)"],
    ["Luật cảnh báo", "ngưỡng · k trong n · tích lũy bằng chứng"],
    ["Cảnh báo", "loại nguy hiểm + thời điểm"],
  ];
  return (
    <div className="wr-pipeline" role="img" aria-label="Chuỗi xử lý trên ESP32-S3">
      {steps.map(([a, b], i) => (
        <div key={a} className={"wr-step" + (i > 0 && i < 6 ? " wr-step-board" : "")}>
          <strong>{a}</strong><span>{b}</span>
        </div>
      ))}
    </div>
  );
}

function Examples({ group }) {
  if (!exampleDoc) return <p className="wr-note">Các ví dụ nghe thử đang được tạo.</p>;
  const list = exampleDoc.examples.filter(e => e.group === group && e.board);
  if (!list.length) return <p className="wr-note">Các ví dụ của nhóm này chưa được chạy trên ESP32.</p>;
  const kindLabel = { hit: "Phát hiện đúng", miss: "Bỏ sót", false_alarm: "Báo giả", quiet: "Không cảnh báo", undecided: "Chưa quyết định" };
  const rules = D.frozen["Strix 2"].rules;
  // What the board did: the right hazard fires in a window overlapping the event (plus the n-1 windows its
  // k-of-n rule may need to confirm, as in hazard_eval.event_hits); background: any alert is a false alarm.
  const boardOutcome = ex => {
    if (ex.hazard && ex.event) {
      const h = exampleDoc.hazards.indexOf(ex.hazard);
      const n = rules[ex.hazard][1];
      return ex.board.some(w => w.fired[h] && w.t < ex.event[1] + (n - 1) && w.t + 2 > ex.event[0]) ? "hit" : "miss";
    }
    return ex.board.some(w => w.onset) ? "false_alarm" : "quiet";
  };
  return list.map((ex, i) => {
    const level = ex.level_db == null ? "" : ` · mức ${ex.level_db > 0 ? "+" : ""}${num(ex.level_db, 0)} dB`;
    const title = ex.hazard ? `${NAMES[ex.hazard] ?? ex.hazard}${level}` : (ex.kind === "quiet" ? "chỉ có âm nền" : "âm nền không có sự kiện");
    const measured = boardOutcome(ex);
    const outcome = OUTCOME[ex.id] ?? measured;
    const pcDiffers = measured !== ex.kind;
    return (
      <article key={ex.id} className="wr-example-card" id={ex.id}>
        <header>
          <span className={"wr-badge wr-badge-" + outcome}>{kindLabel[outcome]}</span>
          <h4>{i + 1}. {title}</h4>
          <small>{ex.scene === "home" ? "SINS · môi trường yên tĩnh" : `CochlScene · ${ex.scene} · môi trường đông người`}
            {ex.event_source ? ` · âm sự kiện: ${ex.event_source.toUpperCase()} ${ex.event_ref?.split("/").at(-1)}` : ""}
            {ex.band_limited_8k ? " · giới hạn băng tần 8 kHz" : ""}</small>
        </header>
        {NOTES[ex.id] && <p className="wr-differs"><strong>Ghi chú khi nghe:</strong> {NOTES[ex.id]}</p>}
        {pcDiffers && <p className="wr-differs">Trên máy tính (âm thanh dạng số thực) kết quả là
          “{kindLabel[ex.kind].toLowerCase()}”. ESP32 nhận âm thanh 16-bit và tính phổ mel bằng FFT tối ưu, nên điểm sát ngưỡng có thể
          rơi về phía khác.</p>}
        <ExamplePlayer ex={{ ...ex, title }} hazards={exampleDoc.hazards} names={NAMES}
          thresholds={exampleDoc.thresholds[group]} audioUrl={audio[`./audio/${ex.id}.mp3`]}
          imageUrl={images[`./images/${ex.id}.png`]} />
      </article>
    );
  });
}

function RuleExample({ n, id, hazard, focus, title, caption }) {
  const ex = exampleDoc?.examples.find(e => e.id === id);
  if (!ex?.board) return null;
  const rule = D.frozen["Strix 2"].rules[hazard];
  const number = exampleDoc.examples.filter(e => e.group === ex.group).indexOf(ex) + 1;
  return (
    <Figure n={n} title={title}
      caption={<>{caption(`${rule[0]} trong ${rule[1]}`)} Số liệu là điểm do ESP32 tính trên <a href={`#reports/2026-11-30#${id}`}
        onClick={e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }); }}>ví dụ nghe thử số {number}</a> (mục 9).</>}>
      <RuleTrace ex={{ ...ex, hazards: exampleDoc.hazards }} hazard={hazard} names={NAMES} focus={focus}
        thr={exampleDoc.thresholds[ex.group][hazard]} rule={rule} />
    </Figure>
  );
}

export default function Report() {
  useEffect(() => {  // deep links (#reports/2026-11-30#section): scroll once the lazily loaded report exists
    const section = window.location.hash.split("#")[2];
    if (section) document.getElementById(decodeURIComponent(section))?.scrollIntoView();
  }, []);
  // ---------------------------------------------------------------- derived numbers (all from data files)
  const st = id => stages.find(s => s.id === id);
  const strixRow = (id, variant) => st(id).rows.find(r => r[0] === 4 && (!variant || r[1] === variant));
  const evolution = [
    ["Baseline AudioSet, một lần vượt ngưỡng", strixRow("baseline")],
    ["Luật k trong N (xác nhận nhiều cửa sổ)", strixRow("shots", "Baseline · n-shots · 0h")],
    ["Hiệu chuẩn 24 giờ tại chỗ", strixRow("site24", "Baseline · n-shots · 24h")],
    ["Head trên 527 logits", strixRow("logits")],
    ["Head trên embedding", strixRow("base")],
    ["Đời 1: luật tích lũy", strixRow("fallback")],
  ].map(([label, r]) => ({ label, loud: parsePct(r[2]), mid: parsePct(r[3]), fa: r[4] }))
    .concat([{ label: "Đời 2: Strix 2 INT8", loud: s2.recall_loud_mid_0db[0], mid: s2.recall_loud_mid_0db[1], fa: s2.false_alarms }]);
  const models = ["mn01", "mn02", "mn04"].map(m => ({ m, i8: lat(m, "backbone_int8"), f32: lat(m, "backbone_float32") }));
  const famName = { mn01: "MN01 · Micrathene", mn02: "MN02 · Tyto", mn04: "MN04 · Strix" };
  const backbone = Object.fromEntries(st("backbone").rows.map(r => [r[1].toLowerCase(), { width: r[2], map: r[3] }]));
  const P = D.params;
  const g1 = D.gen1_int8.strix;
  const v = k => D.gen2_variants[k];
  const hold = D.holdout_hospital.strix_int8.hazards;
  const exp = D.export_w2s;
  const ham = D.hospital;
  const hospHours = D.hospital_test_hours;
  const transfer = D.site_transfer_gen1;
  const hc = D.hospital_calibration_gen1;
  const ENV = { home: "Yên tĩnh (SINS)", hospital: "Đông người (CochlScene)" };
  const SHORT = { home: "Yên tĩnh", hospital: "Đông người" };
  const cvp = D.c_vs_python;
  const board = D.board;
  const g2key = "strix | int8, heads: glass break, scream";
  const rules = D.frozen["Strix 2"].rules;
  const heads2 = D.frozen["Strix 2"].heads;
  const perClass = ORDER.map(k => ({ label: NAMES[k], values: [h2.per_hazard_loud[k], D.frozen["Strix 2"].sins.per_hazard_loud_recall[k]] }));

  return (
    <article className="web-report">
      <header className="wr-header">
        <div className="wr-kicker">Báo cáo tiến độ • {REPORT_DATE}</div>
        <h1>Bộ phát hiện âm thanh nguy hiểm chạy trên ESP32-S3</h1>
        <p className="wr-lede">
          Từ báo cáo khảo sát ngày 20/11/2026 đến một bộ phát hiện hoàn chỉnh: mô hình EfficientAT MN04 lượng tử hóa INT8, chạy
          độc lập trên vi điều khiển ESP32-S3, nhận âm thanh liên tục và tự quyết định khi nào phát cảnh báo cho 8 loại âm
          thanh nguy hiểm. Báo cáo có phần nghe thử: mỗi ví dụ kèm âm thanh, phổ âm và điểm số mà chính ESP32 đã tính.
        </p>
        <nav className="wr-toc" aria-label="Mục lục">
          {[["tom-tat", "Tóm tắt"], ["bai-toan", "1. Bài toán và cách quyết định"], ["du-lieu", "2. Dữ liệu"],
            ["backbone", "3. Backbone EfficientAT"], ["phat-trien", "4. Quá trình phát triển"], ["esp32", "5. Triển khai trên ESP32-S3"],
            ["int8", "6. INT8"], ["hieu-chuan", "7. Hiệu chuẩn tại nơi lắp đặt"], ["ket-qua", "8. Kết quả"],
            ["nghe-thu", "9. Nghe thử"], ["bat-thuong", "10. Nhánh bất thường"], ["tham-khao", "Tài liệu tham khảo"]].map(([id, t]) =>
            <a key={id} href={`#reports/2026-11-30#${id}`} onClick={e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }); }}>{t}</a>)}
        </nav>
      </header>

      <section className="wr-section" id="tom-tat">
        <h2>Tóm tắt</h2>
        <StatTiles tiles={[
          { label: "Phát hiện âm thanh trong môi trường bệnh viện đông người", value: pct(h2.loud),
            note: `âm ở gần (mức Lớn) · ${num(h2.fa_per_hour, 2)} báo giả/giờ` },
          { label: "Phát hiện âm thanh trong môi trường bệnh viện yên tĩnh", value: pct(s2.recall_loud_mid_0db[0]),
            note: `âm ở gần (mức Lớn) · ${num(s2.fa_per_hour, 2)} báo giả/giờ` },
          { label: "Thời gian xử lý mỗi giây âm thanh trên ESP32-S3", value: `${num(perSec, 0)} ms`,
            note: `khoảng ${num(perSec / 10, 0)}% một lõi` },
        ]} />
        <Figure n={1} title="Strix 2 INT8 · tỉ lệ phát hiện từng loại âm thanh nguy hiểm (mức Lớn)"
          caption="Tỉ lệ sự kiện được phát hiện, theo từng loại, ở hai môi trường. Mỗi môi trường dùng ngưỡng hiệu chuẩn bằng 24 giờ âm nền của chính nó. Môi trường đông người có ít sự kiện thử cho tiếng nổ (4), chuông báo động (7) và trẻ khóc (12), nên các con số này dao động mạnh."
          table={{ head: ["Loại", CROWD, QUIET], rows: perClass.map(r => [r.label, pct(r.values[0]), pct(r.values[1])]) }}>
          <HBars rows={perClass} series={[{ name: CROWD, color: C.s2 }, { name: QUIET, color: C.s1 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
      </section>

      <Section n={1} id="bai-toan" title="Bài toán và cách hệ thống quyết định">
        <p>Hệ thống nghe liên tục; mỗi giây nó xét 2 giây âm thanh gần nhất và trả lời câu hỏi: <em>có âm thanh nguy hiểm
          nào không, thuộc loại nào</em>. Môi trường mục tiêu là bệnh viện, gồm cả nơi <strong>yên tĩnh</strong> (phòng bệnh)
          lẫn nơi <strong>đông người</strong> (hành lang, sảnh). Danh sách còn 8 loại: tiếng nổ, kính vỡ, tiếng hét, chuông báo
          động, trẻ khóc, còi hú, pháo và chó sủa. Ba loại đã bỏ: tiếng súng (hiếm ở Việt Nam, hay bị nhầm với tiếng va chạm), tiếng
          la/quát (dữ liệu lẫn lời nói thường, đã gộp vào tiếng hét) và lửa (chỉ phát hiện 0–4% sự kiện).</p>
        <Figure n={2} caption="Chuỗi xử lý. Viền xanh: các bước chạy trên vi điều khiển ESP32-S3.">
          <Pipeline />
        </Figure>

        <h3>1.1. Điểm số: đầu AudioSet và head tuyến tính</h3>
        <p>Backbone đã được huấn luyện để nhận 527 loại âm thanh của AudioSet. Với một số loại nguy hiểm (tiếng nổ, trẻ khóc,
          pháo), điểm của các lớp AudioSet tương ứng đã đủ tốt và được dùng trực tiếp. Với các loại khác, điểm AudioSet không đủ
          phân biệt, nên dự án huấn luyện thêm một <strong>head tuyến tính</strong>: một lớp tính tổng có trọng số của các đặc
          trưng bên trong backbone (192 giá trị) và điểm AudioSet, cho ra một điểm riêng cho loại nguy hiểm đó.</p>
        <p>Lý do chọn head tuyến tính: rất nhẹ (vài trăm tham số, gần như không tốn thời gian trên ESP32), huấn luyện nhanh, khó
          học thuộc dữ liệu khi dữ liệu ít, và dễ giải thích. Backbone giữ nguyên, nên một backbone có thể dùng chung cho nhiều head.</p>

        <h3>1.2. Luật k trong N và luật tích lũy</h3>
        <p>Một cửa sổ vượt ngưỡng chưa đủ để báo động, vì tiếng động ngắn bất chợt dễ gây báo giả. <strong>Luật k trong N</strong>:
          một loại nguy hiểm chỉ được báo khi điểm của nó vượt ngưỡng ở <em>ít nhất k</em> trong <em>N</em> cửa sổ gần nhất (mỗi
          cửa sổ cách nhau 1 giây). Âm thanh ngắn như tiếng nổ dùng 1 trong 1 (báo ngay); âm thanh kéo dài như chuông báo động dùng
          3 trong 4 (phải kéo dài vài giây).</p>
        <p><strong>Luật tích lũy</strong> bắt các trường hợp điểm cao nhưng chưa đủ số cửa sổ: khi luật chính bỏ lỡ hai cửa sổ liên
          tiếp, hệ thống cộng điểm của ba cửa sổ gần nhất với trọng số 1; 0,7; 0,49 (cửa sổ mới nhất nặng nhất) và báo động nếu
          tổng vượt một ngưỡng riêng. Mọi ngưỡng đều được chọn khi hiệu chuẩn tại nơi lắp đặt (mục 7).</p>
        <RuleExample n={3} id="03-home-hit-alarm" hazard="alarm" focus="kofn"
          title="Ví dụ luật k trong N · chuông báo động (luật 3 trong 4)"
          caption={k => `Điểm chuông báo động đã vượt ngưỡng ngay từ cửa sổ đầu, nhưng hệ thống chưa báo: luật ${k} yêu cầu âm thanh kéo dài. Chỉ khi đủ 3 trong 4 cửa sổ gần nhất vượt ngưỡng, cảnh báo mới được phát. Tiếng động ngắn bất chợt sẽ không đủ số cửa sổ nên không gây báo giả.`} />
        <RuleExample n={4} id="04-home-hit-baby_cry" hazard="baby_cry" focus="accum"
          title="Ví dụ luật tích lũy · trẻ khóc (luật chính 2 trong 3)"
          caption={() => "Tiếng trẻ khóc chỉ vượt ngưỡng ở một cửa sổ, chưa đủ 2 trong 3 nên luật chính bỏ lỡ. Luật tích lũy cộng điểm của ba cửa sổ gần nhất (trọng số 1; 0,7; 0,49); tổng vượt ngưỡng tích lũy nên hệ thống vẫn báo động đúng."} />
        <Table text head={["Loại nguy hiểm", "Strix 2 tính điểm bằng", "Luật xác nhận"]}
          rows={ORDER.map(k => [NAMES[k], heads2.includes(k) ? "head tuyến tính" : "điểm AudioSet", `${rules[k][0]} trong ${rules[k][1]} cửa sổ`])} />

        <h3>1.3. “Lớn”, “Vừa”, “+20 dB” nghĩa là gì</h3>
        <p>Để đo khả năng phát hiện ở các khoảng cách khác nhau, mỗi âm thanh nguy hiểm được trộn vào âm nền với độ to (cảm nhận)
          lớn hơn âm nền một lượng cho trước, tính bằng dB. Âm càng ở xa micro thì càng nhỏ so với âm nền, nên việc cộng một số dB
          giả lập nguồn âm ở các khoảng cách khác nhau. Khoảng cách dưới đây là ước lượng bằng tai của người phát triển khi nghe các đoạn trộn;
          với một số âm rất to (còi, chuông) khoảng cách có thể xa hơn.</p>
        <Table text head={["Mức trộn", "Nhóm", "Khoảng cách ước lượng"]} rows={[
          ["+30 dB", "Lớn", "rất gần, dưới khoảng 5 m"], ["+20 dB", "Lớn", "5–10 m"],
          ["+10 dB (tiếng hét: +12 dB)", "Vừa", "15–20 m"], ["+6 dB", "Vừa", "20–25 m"], ["0 dB", "0 dB", "rất xa, to ngang âm nền"]]} />
        <p>Như vậy, có thể hiểu: trong khoảng <strong>0–15 m</strong>, Strix 2 phát hiện với độ chính xác của mức <em>Lớn</em>{" "}
          ({pct(h2.loud)} ở môi trường đông người, {pct(s2.recall_loud_mid_0db[0])} ở môi trường yên tĩnh); ở khoảng <strong>20 m trở
          lên</strong>, với độ chính xác của mức <em>Vừa</em> ({pct(h2.mid)} và {pct(s2.recall_loud_mid_0db[1])}). <em>Báo giả</em> là
          số lần cảnh báo khi chỉ có âm nền bình thường, tính trung bình mỗi giờ.</p>
      </Section>

      <Section n={2} id="du-lieu" title="Dữ liệu chính đã dùng">
        <Table text head={["Bộ dữ liệu", "Nội dung", "Dùng để"]} rows={[
          ["SINS [6]", "Một tuần ghi âm liên tục trong một căn nhà", "Xấp xỉ môi trường bệnh viện yên tĩnh (phòng bệnh): 24 giờ đầu để hiệu chuẩn, 13,6 giờ sau để kiểm tra"],
          ["CochlScene [7]", "Hơn 76.000 đoạn 10 giây ghi ở 13 loại môi trường", "Các cảnh Crowded indoor, Cafe, Restaurant, Elevator xấp xỉ môi trường bệnh viện đông người (hành lang, sảnh, căn tin); phần Train dùng để huấn luyện head và hiệu chuẩn"],
          ["FSD50K [3]", "51.000 đoạn âm thanh có nhãn", "Âm thanh nguy hiểm: phần dev để huấn luyện head, phần eval để kiểm tra"],
          ["ESC-50 [4], Dataset-AOB [5]", "Âm thanh môi trường có nhãn", "Âm thanh nguy hiểm để kiểm tra"],
        ]} />
        <p><strong>SINS</strong> được ghi trong một ngôi nhà, phần lớn thời gian khá yên tĩnh, gần giống một phòng yên tĩnh trong bệnh
          viện. <strong>CochlScene</strong> gồm nhiều nơi đông người trong nhà như quán cà phê, nhà hàng, sảnh đông người và thang
          máy, gần giống hành lang và sảnh bệnh viện. Âm thanh nguy hiểm dùng để kiểm tra và để huấn luyện lấy từ các phần khác nhau,
          không trùng nhau.</p>
        <p><strong>Hiệu chuẩn tại chỗ.</strong> Khi lắp đặt, thiết bị nghe 24 giờ âm nền của nơi đó để đặt ngưỡng sao cho số báo giả
          nằm trong giới hạn cho phép, rồi mới bắt đầu cảnh báo. Không dùng âm thanh nguy hiểm khi hiệu chuẩn.</p>
        <Figure n={5} caption="Cách hiệu chuẩn và kiểm tra ở hai môi trường. Phần hiệu chuẩn chỉ có âm nền.">
          <div className="wr-protocol">
            <div className="wr-proto-row"><span className="wr-proto-name">Yên tĩnh (SINS)</span>
              <span className="wr-proto-cal" style={{ flex: 24 }}>24 giờ đầu · hiệu chuẩn ngưỡng</span>
              <span className="wr-proto-test" style={{ flex: SINS_TEST_HOURS }}>{num(SINS_TEST_HOURS, 1)} giờ · kiểm tra</span></div>
            <div className="wr-proto-row"><span className="wr-proto-name">Đông người (CochlScene)</span>
              <span className="wr-proto-cal" style={{ flex: 24 }}>24 giờ CochlScene Train · 5 lần chọn ngẫu nhiên</span>
              <span className="wr-proto-test" style={{ flex: hospHours * 2 }}>{num(hospHours, 1)} giờ CochlScene Test</span></div>
          </div>
        </Figure>
      </Section>

      <Section n={3} id="backbone" title="Backbone: EfficientAT MN02 và MN04">
        <p><strong>EfficientAT</strong> [1] là họ mô hình nhận diện âm thanh dựa trên MobileNetV3 [12], một kiến trúc CNN rất nhẹ cho
          thiết bị nhúng. Các mô hình được huấn luyện trên AudioSet (527 loại âm thanh) bằng cách học lại từ một mô hình Transformer
          lớn (knowledge distillation), nên đạt độ chính xác cao so với kích thước. Hệ số chiều rộng quyết định độ lớn: MN02 rộng 0,2
          và MN04 rộng 0,4 lần MobileNetV3 gốc. Dự án dùng MN02 (họ Tyto) và MN04 (họ Strix); mô hình chính là MN04.</p>
        <Table head={["", "MN02 (Tyto)", "MN04 (Strix)"]} rows={[
          ["Hệ số chiều rộng", backbone.mn02.width, backbone.mn04.width],
          ["mAP AudioSet", backbone.mn02.map, backbone.mn04.map],
          ["Tổng tham số (kèm đầu AudioSet 527 lớp)", num(P.mn02.total, 0), num(P.mn04.total, 0)],
          ["Thời gian chạy INT8 trên ESP32-S3, mỗi cửa sổ 2 giây", `${num(models[1].i8.median_ms, 0)} ms`, `${num(models[2].i8.median_ms, 0)} ms`],
          ["Kích thước INT8", `${num(exp?.mn02.int8_kb, 0)} KB`, `${num(exp?.mn04.int8_kb, 0)} KB`],
        ]} />
        <p><strong>Không dùng toàn bộ đầu Audio Tagging.</strong> Đầu AudioSet tính điểm cho cả 527 loại âm thanh, trong khi bộ phát
          hiện chỉ cần {P.mn04.direct_classes} lớp (MN04) hoặc {P.mn02.direct_classes} lớp (MN02) liên quan đến nguy hiểm. Phần còn lại
          được cắt bỏ; chỉ giữ các lớp cần thiết và thêm {P.mn04.heads} head tuyến tính nhỏ. Với MN04, đầu AudioSet giảm từ
          {` ${num(P.mn04.audioset_head, 0)}`} xuống {num(P.mn04.audioset_head_kept, 0)} tham số, và toàn mô hình giảm từ
          {` ${num(P.mn04.total, 0)}`} xuống <strong>{num(P.mn04.deployed, 0)}</strong> tham số. Với MN02: từ {num(P.mn02.total, 0)} xuống
          {` ${num(P.mn02.deployed, 0)}`} tham số.</p>
      </Section>

      <Section n={4} id="phat-trien" title="Quá trình phát triển mô hình">
        <p>Trang Research Journal ghi lại từng bước. Hình 6 và 7 tóm tắt nhánh MN04 (họ Strix) trên SINS (môi trường yên tĩnh), sau
          24 giờ hiệu chuẩn (riêng hai cột đầu chưa hiệu chuẩn).</p>
        <Figure n={6} title="Tỉ lệ phát hiện mức Lớn qua từng bước · MN04, SINS"
          caption="Cột xanh đậm: mô hình hiện tại. Các bước trước dùng FP32 với 9 loại nguy hiểm (còn lửa); đời 2 là INT8 với 8 loại, nên so sánh chỉ mang tính tham khảo."
          table={{ head: ["Bước", "Lớn", "Vừa", "Báo giả / 13,6 giờ"], rows: evolution.map(e => [e.label, pct(e.loud), pct(e.mid), e.fa]) }}>
          <Columns items={evolution.map(e => ({ label: e.label, value: e.loud }))} max={1} format={x => pct(x, 0)}
            highlight={(_, i) => i === evolution.length - 1} />
        </Figure>
        <Figure n={7} title="Báo giả mỗi giờ qua từng bước · MN04, SINS"
          caption="Hiệu chuẩn 24 giờ tại chỗ là bước giảm báo giả mạnh nhất; các bước sau tăng tỉ lệ phát hiện mà vẫn giữ báo giả dưới 0,5 lần/giờ."
          table={{ head: ["Bước", "Báo giả/giờ"], rows: evolution.map(e => [e.label, num(e.fa / SINS_TEST_HOURS, 2)]) }}>
          <Columns items={evolution.map(e => ({ label: e.label, value: e.fa / SINS_TEST_HOURS }))} max={1.2}
            format={x => num(x, 2)} color={C.s2} highlight={(_, i) => i === evolution.length - 1} />
        </Figure>
        <p className="wr-note">Ở SINS, Strix 2 INT8 thấp hơn đời 1 FP32 ở mức Vừa ({pct(s2.recall_loud_mid_0db[1])} so với
          {` ${pct(evolution[5].mid)}`}) và ở 0 dB, do lượng tử hóa INT8, head được chọn cho môi trường bệnh viện đông người (mục 6)
          và danh sách nguy hiểm khác.</p>
      </Section>

      <Section n={5} id="esp32" title="Triển khai trên ESP32-S3">
        <div className="wr-device">
          <figure className="wr-figure wr-photo">
            <img src={images["./images/esp32-s3-board.jpg"]} alt="Bo mạch ESP32-S3 với module ESP32-S3-WROOM-1 N16R8 và hai cổng USB-C" />
            <figcaption><strong>Hình 8.</strong> Bo mạch phát triển ESP32-S3 cùng loại với bo mạch dự án dùng: module
              ESP32-S3-WROOM-1 <strong>N16R8</strong>, hai cổng USB-C, nút RST/BOOT. Ảnh: VectorVoyager, Wikimedia Commons, CC BY-SA 4.0.</figcaption>
          </figure>
          <div>
            <Table text head={["Thông số", "Giá trị"]} rows={[
              ["Vi điều khiển", `ESP32-S3, ${board.cores} lõi, ${board.cpu_mhz} MHz`],
              ["Bộ nhớ flash", `${board.flash_mb} MB`],
              ["PSRAM", `${board.psram_mb} MB`],
              ["Phần mềm", "ESP-IDF, TensorFlow Lite Micro, ESP-NN"],
              ["Âm thanh thử", "gửi qua USB theo từng giây (chưa có module micro)"],
            ]} />
          </div>
        </div>
        <Figure n={9} title="Thời gian chạy một cửa sổ 2 giây: INT8 và FP32"
          caption="Mỗi giây phải xử lý một cửa sổ, nên thời gian phải dưới 1 giây. FP32 không kịp với MN02 và MN04; INT8 nhanh hơn 10–13 lần. MN01 nhanh nhất nhưng mất gần hết độ chính xác khi lượng tử hóa INT8, nên không được dùng."
          table={{ head: ["Backbone", "INT8", "FP32"], rows: models.map(r => [famName[r.m], `${num(r.i8.median_ms, 0)} ms`, `${num(r.f32.median_ms, 0)} ms`]) }}>
          <HBars rows={models.map(r => ({ label: famName[r.m], values: [r.i8.median_ms, r.f32.median_ms] }))}
            series={[{ name: "INT8", color: C.s1 }, { name: "FP32", color: C.s2 }]} max={4000}
            format={x => `${num(x, 0)} ms`} refLine={{ value: 1000, label: "giới hạn 1 giây" }} />
        </Figure>
        <p><strong>Bộ phát hiện hoàn chỉnh chạy trên bo mạch.</strong> Toàn bộ chuỗi xử lý ở Hình 2 đã được viết bằng C và chạy trên
          ESP32-S3: khoảng <strong>{num(perSec, 0)} ms cho mỗi giây âm thanh</strong>, tức khoảng {num(perSec / 10, 0)}% thời gian của
          một lõi; lõi thứ hai còn trống cho việc thu âm.</p>
        <p><strong>Kiểm tra trên bo mạch.</strong> Phiên bản C cho đúng từng quyết định như phiên bản Python trên
          {` ${num(cvp["Strix 2"].windows, 0)}`} cửa sổ kiểm tra. Khi phát lại {num(replay.audio_minutes, 0)} phút âm thanh qua ESP32,
          {` ${num(replay.windows - replay.windows_with_different_decision, 0)}`} trên {num(replay.windows, 0)} cửa sổ có quyết định giống
          hệt máy tính; vài khác biệt còn lại là các điểm số nằm sát ngưỡng.</p>
      </Section>

      <Section n={6} id="int8" title="INT8: vấn đề và cách xử lý">
        <p>Để chạy kịp trên ESP32, mô hình phải lượng tử hóa INT8 (số nguyên 8 bit). Chuyển nguyên mô hình đời 1 sang INT8: tỉ lệ
          phát hiện chỉ giảm khoảng 2 điểm, nhưng báo giả tăng gấp đôi. Nguyên nhân: các head dựa nhiều vào đặc trưng bên trong
          backbone, và ở INT8 các đặc trưng này lệch khoảng {pct(D.features_export.strix.block_rel_error, 0)} so với FP32.</p>
        <Table head={["Strix đời 1 · SINS", "Lớn", "Vừa", "0 dB", "Báo giả / 13,6 giờ"]} rows={[
          ["FP32", ...g1.fp32.recall.map(x => pct(x)), g1.fp32.false_alarms],
          ["INT8, hiệu chuẩn lại trên điểm INT8", ...g1.int8_recalibrated.recall.map(x => pct(x)), g1.int8_recalibrated.false_alarms],
        ]} />
        <p><strong>Cách xử lý ở đời 2:</strong> huấn luyện lại các head trên chính đặc trưng INT8 mà ESP32 tính ra, và bổ sung âm thanh
          nguy hiểm vào dữ liệu hiệu chuẩn INT8. Kết quả: báo giả trở về mức của FP32.</p>
        <Table head={["Strix · SINS, 8 loại", "Lớn", "Vừa", "0 dB", "Báo giả / 13,6 giờ"]} rows={[
          ["FP32", ...v("strix | FP32, heads: glass break, scream").recall.map(x => pct(x)), v("strix | FP32, heads: glass break, scream").false_alarms],
          ["INT8, head huấn luyện trên FP32", ...v(g2key).recall.map(x => pct(x)), v(g2key).false_alarms],
          ["INT8, head huấn luyện trên INT8", ...v(g2key + " (heads trained on int8)").recall.map(x => pct(x)), v(g2key + " (heads trained on int8)").false_alarms],
          ["Strix 2 (5 head, huấn luyện trên INT8)", ...s2.recall_loud_mid_0db.map(x => pct(x)), s2.false_alarms],
        ]} highlight={(_, i) => i === 3} />
        <p><strong>Chọn head cho từng loại.</strong> Với mỗi loại, head tuyến tính được so với điểm AudioSet trên dữ liệu môi trường
          đông người không dùng khi huấn luyện. Head tốt hơn rõ rệt ở chuông báo động, còi hú và chó sủa; kính vỡ và tiếng hét luôn
          dùng head. Strix 2 dùng 5 head này. Bản <em>Strix 2 All</em> dùng head cho cả 7 loại có dữ liệu huấn luyện; trẻ khóc chưa
          có dữ liệu huấn luyện nên luôn dùng điểm AudioSet.</p>
        <Figure n={10} title="Head so với điểm AudioSet · môi trường đông người, dữ liệu chưa dùng khi huấn luyện"
          caption="Average precision (AP): càng cao càng phân biệt tốt giữa âm nguy hiểm và âm nền."
          table={{ head: ["Loại", "AP head", "AP AudioSet", "Số cửa sổ dương"], rows: Object.entries(hold).map(([k, r]) => [NAMES[k], num(r.ap_head, 3), r.ap_audioset == null ? "–" : num(r.ap_audioset, 3), r.val_positives]) }}>
          <HBars rows={Object.entries(hold).map(([k, r]) => ({ label: NAMES[k], values: [r.ap_head, r.ap_audioset] }))}
            series={[{ name: "Head tuyến tính", color: C.s1 }, { name: "Điểm AudioSet", color: C.s2 }]} max={1} format={x => num(x, 2)} />
        </Figure>
      </Section>

      <Section n={7} id="hieu-chuan" title="Hiệu chuẩn tại nơi lắp đặt (24 và 48 giờ)">
        <p>Mỗi nơi lắp đặt có âm nền riêng: phòng bệnh yên tĩnh khác hẳn sảnh đông người. Vì vậy ngưỡng cảnh báo không cố định mà được
          chọn tại chỗ: thiết bị nghe <strong>24 giờ âm nền</strong> của nơi lắp đặt (không có âm thanh nguy hiểm), rồi đặt ngưỡng của từng
          loại thấp nhất có thể sao cho số báo giả trong 24 giờ đó không vượt giới hạn 0,5 lần/giờ cho mỗi luật. Mục này tổng hợp các thí
          nghiệm đã làm để trả lời ba câu hỏi.</p>

        <h3>7.1. Có cần hiệu chuẩn không?</h3>
        <p>Với ngưỡng chung (chọn trên dữ liệu khác, chưa nghe nơi lắp đặt), mô hình bắt được nhiều sự kiện nhưng báo giả rất nhiều. Sau 24
          giờ hiệu chuẩn, báo giả giảm mạnh, đổi lại tỉ lệ phát hiện giảm một phần.</p>
        <Table head={["MN04 (đời 1)", "Ngưỡng", "Lớn", "Vừa", "Báo giả/giờ"]} rows={[
          ["Yên tĩnh (SINS)", "chung, chưa hiệu chuẩn", strixRow("site24", "Baseline · n-shots · 0h")[2], strixRow("site24", "Baseline · n-shots · 0h")[3], num(strixRow("site24", "Baseline · n-shots · 0h")[4] / SINS_TEST_HOURS, 2)],
          ["Yên tĩnh (SINS)", "hiệu chuẩn 24 giờ tại chỗ", strixRow("site24", "Baseline · n-shots · 24h")[2], strixRow("site24", "Baseline · n-shots · 24h")[3], num(strixRow("site24", "Baseline · n-shots · 24h")[4] / SINS_TEST_HOURS, 2)],
          ["Đông người (CochlScene)", "chung, chưa hiệu chuẩn", vi(hc.generic[1].loud), vi(hc.generic[1].mid), vi(hc.generic[1].fa_per_hour)],
          ["Đông người (CochlScene)", "hiệu chuẩn 24 giờ tại chỗ", vi(hc.median[2].loud), vi(hc.median[2].mid), vi(hc.median[2].fa_per_hour)],
        ]} />

        <h3>7.2. Hiệu chuẩn ở nơi này rồi dùng ở nơi khác được không? (so sánh chéo)</h3>
        <p>Cùng một mô hình (MN04, đời 1), ngưỡng được hiệu chuẩn ở một môi trường rồi đem dùng ở cả hai môi trường.</p>
        <Figure n={11} title="Báo giả mỗi giờ khi hiệu chuẩn ở một nơi và dùng ở nơi khác · MN04 đời 1"
          caption="Hiệu chuẩn ở môi trường yên tĩnh rồi dùng ở môi trường đông người: báo giả tăng khoảng 40 lần. Hiệu chuẩn ở môi trường đông người rồi dùng ở nơi yên tĩnh: báo giả thấp nhưng tỉ lệ phát hiện giảm mạnh (bảng dưới). Kết luận: luôn hiệu chuẩn tại đúng môi trường sẽ lắp đặt."
          table={{ head: ["Hiệu chuẩn tại", "Dùng tại", "Lớn", "Vừa", "0 dB", "Báo giả", "Báo giả/giờ"],
            rows: transfer.map(r => [ENV[r.calibration], ENV[r.test], vi(r.loud), vi(r.mid), vi(r.zero_db), r.false_alarms, vi(r.fa_per_hour)]) }}>
          <HBars rows={transfer.map(r => ({ label: `${SHORT[r.calibration]} → ${SHORT[r.test]}`, values: [parseFloat(r.fa_per_hour)] }))}
            series={[{ name: "Báo giả/giờ", color: C.s2 }]} max={7} format={x => `${num(x, 2)}/giờ`} />
        </Figure>
        <Table text head={["Hiệu chuẩn tại", "Dùng tại", "Lớn", "Vừa", "Báo giả/giờ"]}
          rows={transfer.map(r => [ENV[r.calibration], ENV[r.test], vi(r.loud), vi(r.mid), vi(r.fa_per_hour)])}
          highlight={r => r[0] === r[1]} />
        <p>Mô hình hiện tại (Strix 2 INT8) cho cùng kết luận (Hình 12).</p>
        <Figure n={12} title="Strix 2 INT8 ở môi trường đông người: dùng ngưỡng của SINS hay hiệu chuẩn tại chỗ"
          caption={`Báo giả mỗi giờ ở môi trường đông người: dùng ngưỡng hiệu chuẩn ở SINS so với ngưỡng hiệu chuẩn bằng 24 giờ âm nền đông người. Một trong năm lần hiệu chuẩn cho ${h2.fa_max} báo giả, cho thấy việc chọn âm nền hiệu chuẩn rất quan trọng.`}
          table={{ head: ["Mô hình", "Ngưỡng của SINS", "Ngưỡng hiệu chuẩn tại chỗ (trung vị, khoảng)"], rows: ["Strix 2", "Tyto 2"].map(m => [m, num(ham[`${m} int8, SINS home thresholds`].fa_per_hour, 2), `${num(ham[`${m} int8`].fa_per_hour, 2)} (${ham[`${m} int8`].fa_min}–${ham[`${m} int8`].fa_max} lần)`]) }}>
          <HBars rows={["Strix 2", "Tyto 2"].map(m => ({ label: m, values: [ham[`${m} int8, SINS home thresholds`].fa_per_hour, ham[`${m} int8`].fa_per_hour] }))}
            series={[{ name: "Ngưỡng của SINS (yên tĩnh)", color: C.s2 }, { name: "Hiệu chuẩn tại môi trường đông người", color: C.s1 }]}
            max={20} format={x => `${num(x, 2)}/giờ`} />
        </Figure>

        <h3>7.3. 24 giờ hay 48 giờ?</h3>
        <p>Thêm một ngày âm nền để hiệu chuẩn không cải thiện ổn định: ở môi trường đông người, 48 giờ giảm báo giả một chút nhưng cũng giảm
          tỉ lệ phát hiện của MN04; ở SINS, 48 giờ làm báo giả của MN02 tăng. Vì vậy dự án dùng <strong>24 giờ</strong>.</p>
        <Table head={["Môi trường", "Backbone", "Hiệu chuẩn", "Lớn", "Vừa", "Báo giả/giờ"]} rows={[
          ...st("calibration").rows.map(r => ["Yên tĩnh (SINS)", r[0] === 4 ? "MN04" : "MN02", r[1].includes("48") ? "48 giờ" : "24 giờ", r[2], r[3], num(r[4] / SINS_TEST_HOURS, 2)]),
          ...hc.median.map(r => ["Đông người (CochlScene, trung vị 5 lần)", r.backbone, `${r.hours} giờ`, vi(r.loud), vi(r.mid), vi(r.fa_per_hour)]),
        ]} />
        <p className="wr-note">Các thí nghiệm 7.1–7.3 dùng mô hình đời 1 (FP32, 9 loại); số liệu từ các báo cáo strix_site_transfer,
          strix_hospital_calibration_fp32 và bảng thời gian của Research Journal.</p>
      </Section>

      <Section n={8} id="ket-qua" title="Kết quả của các mô hình đời 2">
        <p>Bốn mô hình đã đóng băng ngày 29/11/2026, đều ở INT8 và chạy được trên ESP32. Mỗi môi trường dùng ngưỡng hiệu chuẩn bằng 24
          giờ âm nền của chính môi trường đó; ở môi trường đông người, kết quả là trung vị của 5 lần chọn dữ liệu hiệu chuẩn.</p>
        <Table text head={["Mô hình", "Đông người · Lớn", "Đông người · Vừa", "Đông người · báo giả/giờ", "Yên tĩnh · Lớn", "Yên tĩnh · Vừa", "Yên tĩnh · báo giả/giờ"]}
          rows={["Strix 2", "Strix 2 All", "Tyto 2", "Tyto 2 All"].map(m => [m,
            pct(ham[`${m} int8`].loud), pct(ham[`${m} int8`].mid), num(ham[`${m} int8`].fa_per_hour, 2),
            pct(D.frozen[m].sins.recall_loud_mid_0db[0]), pct(D.frozen[m].sins.recall_loud_mid_0db[1]), num(D.frozen[m].sins.fa_per_hour, 2)])}
          highlight={r => r[0] === "Strix 2"} />
        <p>Ở môi trường đông người, Strix 2 FP32 đạt {pct(ham["Strix 2 FP32 reference"].loud)} / {pct(ham["Strix 2 FP32 reference"].mid)};
          bản INT8 đạt {pct(h2.loud)} / {pct(h2.mid)}, tức INT8 chỉ mất khoảng 1–3 điểm. Đời 1 (FP32, 9 loại) trên cùng dữ liệu đạt
          {` ${vi(transfer[3].loud)}`} / {vi(transfer[3].mid)} với {vi(transfer[3].fa_per_hour)} báo giả/giờ (tham khảo, cách đo hơi khác).</p>
      </Section>

      <Section n={9} id="nghe-thu" title="Nghe thử: âm thanh và quyết định của ESP32">
        <p>Mỗi ví dụ dưới đây đã được gửi qua USB vào ESP32 theo từng giây, đúng như micro sẽ làm; điểm số và quyết định là của chính
          bo mạch. Các ví dụ được chọn tự động bằng một quy tắc cố định: mỗi loại một sự kiện ở gần được phát hiện rõ ràng, vài sự kiện
          mức Vừa, hai lần bỏ sót, các lần báo giả thật trên âm nền và một đoạn không có cảnh báo.</p>
        <ul className="wr-points">
          <li>Âm thanh là sự kiện thật <strong>được trộn</strong> vào âm nền thật ở mức độ to cho trước (mục 1.3).</li>
          <li>Âm thanh SINS bị giới hạn băng tần 8 kHz (giống micro 16 kHz) nên nghe hơi đục. Âm lượng phát lại được chuẩn hóa cho dễ
            nghe; mô hình nhận âm lượng gốc.</li>
          <li>Phổ âm (trên) là đầu vào của mô hình; khung cam đánh dấu sự kiện, vạch dọc chạy theo vị trí đang phát. Biểu đồ (dưới) là
            điểm của loại nguy hiểm liên quan ở cuối mỗi cửa sổ 2 giây.</li>
        </ul>
        <h3>9.1. Môi trường yên tĩnh (SINS)</h3>
        <Examples group="home" />
        <h3>9.2. Môi trường đông người (CochlScene)</h3>
        <Examples group="hospital" />
      </Section>

      <Section n={10} id="bat-thuong" title="Nhánh phát hiện âm thanh bất thường không có nhãn / chưa từng thấy">
        <p>Song song với nhánh nhận diện nguy hiểm có nhãn, dự án dự kiến một nhánh thứ hai: phát hiện âm thanh <em>khác thường so với
          âm nền bình thường</em> của nơi lắp đặt, kể cả khi chưa có nhãn, bằng một head nhỏ dùng chung backbone MN04. Nhánh này mới ở
          giai đoạn chuẩn bị, chưa có kết quả.</p>
      </Section>

      <section className="wr-section" id="tham-khao">
        <h2>Nguồn dữ liệu, hình ảnh và tài liệu tham khảo</h2>
        <p className="wr-note">Âm thanh nghe thử trích từ FSD50K, ESC-50, Dataset-AOB (sự kiện), SINS và CochlScene (âm nền), dùng cho mục
          đích nghiên cứu theo giấy phép của từng bộ dữ liệu. Ảnh bo mạch: VectorVoyager, “ESP32-S3 on paper.jpg”, Wikimedia Commons,
          CC BY-SA 4.0.</p>
        <ol className="wr-refs">
          <li>F. Schmid, K. Koutini, G. Widmer, “Efficient large-scale audio tagging via transformer-to-CNN knowledge distillation,” in Proc. IEEE ICASSP, 2023.</li>
          <li>J. F. Gemmeke et al., “Audio Set: An ontology and human-labeled dataset for audio events,” in Proc. IEEE ICASSP, 2017.</li>
          <li>E. Fonseca et al., “FSD50K: An open dataset of human-labeled sound events,” IEEE/ACM Trans. Audio, Speech, Lang. Process., 2022.</li>
          <li>K. J. Piczak, “ESC: Dataset for environmental sound classification,” in Proc. ACM Multimedia, 2015.</li>
          <li>J. Ospina, “Dataset-AOB,” Zenodo, 2020. [Online]. Available: zenodo.org/records/4319802</li>
          <li>G. Dekkers et al., “The SINS database for detection of daily activities in a home environment using an acoustic sensor network,” in Proc. DCASE Workshop, 2017.</li>
          <li>I.-Y. Jeong, J. Park, “CochlScene: Acquisition of acoustic scene data using crowdsourcing,” in Proc. APSIPA ASC, 2022.</li>
          <li>ITU-R, “Recommendation BS.1770-5: Algorithms to measure audio programme loudness and true-peak audio level,” 2023.</li>
          <li>R. David et al., “TensorFlow Lite Micro: Embedded machine learning for TinyML systems,” in Proc. MLSys, 2021.</li>
          <li>Espressif Systems, “esp-tflite-micro,” “ESP-NN” và “esp-dsp,” GitHub repositories. [Online]. Available: github.com/espressif</li>
          <li>Espressif Systems, “ESP32-S3 Series Datasheet” và “ESP-IDF Programming Guide v6.1.”</li>
          <li>A. Howard et al., “Searching for MobileNetV3,” in Proc. IEEE/CVF ICCV, 2019.</li>
          <li>B. Jacob et al., “Quantization and training of neural networks for efficient integer-arithmetic-only inference,” in Proc. IEEE CVPR, 2018.</li>
        </ol>
      </section>
    </article>
  );
}
