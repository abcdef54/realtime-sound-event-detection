// Báo cáo tiến độ 30/11/2026 (tương tác). Every number comes from data.json, examples.json or timeline-data.js;
// see scripts/report_2026_11_30_data.py and scripts/report_2026_11_30_examples.py.
import { useEffect } from "react";
import data from "./data.json";
import { stages } from "../../timeline-data";
import { C, ExamplePlayer, Figure, HBars, Columns, Segments, StatTiles, Table, num, pct } from "./charts";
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
    ["Phổ mel (C)", `128 dải mel · ${num(replay.timing_ms.mel_us.median)} ms/giây`],
    ["MN04 INT8", `TFLite Micro + ESP-NN · ${num(replay.timing_ms.invoke_us.median, 0)} ms`],
    ["Đặc trưng", "192 đặc trưng khối + 19 điểm AudioSet"],
    ["Head tuyến tính", "5 head (Strix 2) · số thực"],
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
  const kindLabel = { hit: "Phát hiện đúng", miss: "Bỏ sót", false_alarm: "Báo giả", quiet: "Nền yên tĩnh" };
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
    const outcome = boardOutcome(ex);
    const pcDiffers = outcome !== ex.kind;
    return (
      <article key={ex.id} className="wr-example-card" id={ex.id}>
        <header>
          <span className={"wr-badge wr-badge-" + outcome}>{kindLabel[outcome]}</span>
          <h4>{i + 1}. {title}</h4>
          <small>{ex.scene === "home" ? "Căn nhà SINS" : `CochlScene · ${ex.scene}`}
            {ex.event_source ? ` · âm sự kiện: ${ex.event_source.toUpperCase()} ${ex.event_ref?.split("/").at(-1)}` : ""}
            {ex.band_limited_8k ? " · giới hạn băng tần 8 kHz" : ""}</small>
        </header>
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
    ["N-shots (xác nhận nhiều cửa sổ)", strixRow("shots", "Baseline · n-shots · 0h")],
    ["Hiệu chuẩn 24 giờ tại chỗ", strixRow("site24", "Baseline · n-shots · 24h")],
    ["Head trên 527 logits", strixRow("logits")],
    ["Head trên embedding (Base)", strixRow("base")],
    ["Đời 1: tích lũy bằng chứng", strixRow("fallback")],
  ].map(([label, r]) => ({ label, loud: parsePct(r[2]), mid: parsePct(r[3]), fa: r[4] }))
    .concat([{ label: "Đời 2: Strix 2 INT8", loud: s2.recall_loud_mid_0db[0], mid: s2.recall_loud_mid_0db[1], fa: s2.false_alarms }]);
  const models = ["mn01", "mn02", "mn04"].map(m => ({ m, i8: lat(m, "backbone_int8"), f32: lat(m, "backbone_float32"), head: lat(m, "audioset_int8") }));
  const famName = { mn01: "MN01 · Micrathene", mn02: "MN02 · Tyto", mn04: "MN04 · Strix" };
  const prof = D.profile.mn04;
  const profTotal = prof.optypes.reduce((a, o) => a + o.ms, 0);
  const g1 = D.gen1_int8.strix;
  const v = k => D.gen2_variants[k];
  const hold = D.holdout_hospital.strix_int8.hazards;
  const exp = D.export_w2s;
  const ham = D.hospital;
  const hospHours = D.hospital_test_hours;
  const transfer = D.site_transfer_gen1;
  const melStages = D.mel_stages.filter(s => !s.stage.includes("Total"));
  const melTotal = D.mel_stages.find(s => s.stage.includes("Total"));
  const cvp = D.c_vs_python;
  const board = D.board;
  const g2key = "strix | int8, heads: glass break, scream";

  return (
    <article className="web-report">
      <header className="wr-header">
        <div className="wr-kicker">Báo cáo tiến độ • {REPORT_DATE}</div>
        <h1>Bộ phát hiện âm thanh nguy hiểm chạy trên ESP32-S3</h1>
        <p className="wr-lede">
          Từ báo cáo khảo sát ngày 20/11/2026 đến một bộ phát hiện hoàn chỉnh: mô hình MN04 lượng tử hóa INT8, chạy
          độc lập trên vi điều khiển ESP32-S3, nhận âm thanh liên tục và tự quyết định khi nào phát cảnh báo cho 8 loại âm
          thanh nguy hiểm. Báo cáo có phần nghe thử: mỗi ví dụ kèm âm thanh gốc, phổ âm và điểm số mà chính ESP32 đã tính.
        </p>
        <nav className="wr-toc" aria-label="Mục lục">
          {[["tom-tat", "Tóm tắt"], ["bai-toan", "1. Bài toán đã chốt"], ["du-lieu", "2. Dữ liệu và đánh giá"],
            ["phat-trien", "3. Quá trình phát triển"], ["esp32", "4. Triển khai trên ESP32-S3"], ["int8", "5. INT8"],
            ["ket-qua", "6. Kết quả"], ["nghe-thu", "7. Nghe thử"], ["bat-thuong", "8. Nhánh bất thường"],
            ["tiep-theo", "9. Hạn chế, bước tiếp theo"], ["tham-khao", "Tài liệu tham khảo"]].map(([id, t]) =>
            <a key={id} href={`#reports/2026-11-30#${id}`} onClick={e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }); }}>{t}</a>)}
        </nav>
      </header>

      <section className="wr-section" id="tom-tat">
        <h2>Tóm tắt</h2>
        <StatTiles tiles={[
          { label: "Phát hiện tiếng to · căn nhà (SINS)", value: pct(s2.recall_loud_mid_0db[0]),
            note: `${num(s2.fa_per_hour, 2)} báo giả/giờ · Strix 2 INT8` },
          { label: "Phát hiện tiếng to · môi trường giống bệnh viện", value: pct(h2.loud),
            note: `${num(h2.fa_per_hour, 2)} báo giả/giờ · CochlScene` },
          { label: "Thời gian xử lý mỗi giây âm thanh", value: `${num(perSec, 0)} ms`,
            note: `khoảng ${num(perSec / 10, 0)}% một lõi ESP32-S3` },
          { label: "Quyết định trùng với máy tính", value: `${num(replay.windows - replay.windows_with_different_decision, 0)}/${num(replay.windows, 0)}`,
            note: "cửa sổ phát lại qua ESP32" },
        ]} />
        <ul className="wr-points">
          <li><strong>Câu hỏi còn mở ở báo cáo trước đã có lời giải.</strong> Báo cáo 20/11 chưa chọn giữa MN02 và MN04
            vì chưa đo trên bo mạch. Đo thật cho thấy cả hai chạy kịp thời gian thực ở INT8
            (MN02 {num(models[1].i8.median_ms)} ms, MN04 {num(models[2].i8.median_ms)} ms cho mỗi cửa sổ 2 giây), nên dự án
            chọn MN04 (họ Strix) vì phát hiện tốt hơn.</li>
          <li><strong>Bộ nhớ thực tế khác ước tính trên máy tính.</strong> Báo cáo trước ghi Tensor Arena INT8 là
            {` ${exp?.mn02.pc_tflm_arena_kb ?? 258}`} KB (MN02) và {exp?.mn04.pc_tflm_arena_kb ?? 388} KB (MN04), đo bằng
            TFLite Micro trên máy tính. Trên ESP32-S3 với ESP-NN, con số là {models[1].i8.arena_kb} KB và {models[2].i8.arena_kb} KB,
            vì ESP-NN cần thêm bộ nhớ đệm.</li>
          <li><strong>Toàn bộ chuỗi quyết định đã được viết lại bằng C.</strong> Phổ mel, head, ngưỡng, luật k trong n và
            luật tích lũy chạy trên ESP32 và cho đúng quyết định như Python trên {num(cvp["Strix 2"].windows, 0)} cửa sổ kiểm tra.</li>
          <li><strong>INT8 là bắt buộc nhưng có giá.</strong> FP32 chậm hơn 10–13 lần và không kịp thời gian thực. Bản INT8 đầu
            tiên làm số báo giả tăng gấp đôi; đời 2 xử lý bằng cách huấn luyện lại head trên chính đặc trưng INT8 mà ESP32 tính ra.</li>
          <li><strong>Hiệu chuẩn tại nơi lắp đặt là bắt buộc.</strong> Dùng ngưỡng của căn nhà cho môi trường giống bệnh viện
            tạo ra {num(ham["Strix 2 int8, SINS home thresholds"].false_alarms, 0)} báo giả trong {num(hospHours, 1)} giờ, so với
            {` ${num(h2.false_alarms, 0)}`} khi hiệu chuẩn bằng 24 giờ âm nền giống bệnh viện.</li>
        </ul>
      </section>

      <Section n={1} id="bai-toan" title="Bài toán đã chốt">
        <p>Hệ thống nghe liên tục, mỗi giây xét một cửa sổ 2 giây gần nhất và trả lời: <em>có âm thanh nguy hiểm thuộc
          loại nào không</em>. Môi trường mục tiêu là <strong>môi trường giống bệnh viện</strong> (trong nhà, nhiều người,
          tương đối yên tĩnh); căn nhà SINS là phép xấp xỉ dùng để phát triển. Danh sách nguy hiểm còn 8 loại:</p>
        <Table head={["Loại nguy hiểm", "Strix 2 tính điểm bằng", "Luật xác nhận (k trong n cửa sổ)"]}
          rows={ORDER.map(k => [NAMES[k], D.frozen["Strix 2"].heads.includes(k) ? "head tuyến tính" : "điểm AudioSet",
            `${D.frozen["Strix 2"].rules[k][0]} trong ${D.frozen["Strix 2"].rules[k][1]}`])} />
        <p className="wr-note">Ba loại đã loại khỏi danh sách: <strong>tiếng súng</strong> (hiếm ở Việt Nam; các lớp súng
          của AudioSet kêu nhầm khi có tiếng va chạm trong bếp), <strong>tiếng la/quát</strong> (dữ liệu bị lẫn lời nói
          thường, đã gộp vào tiếng hét) và <strong>lửa</strong> (chỉ phát hiện 0–4% sự kiện, phần lớn clip lửa khó nhận ra
          bằng tai; loại bỏ ngày 29/11).</p>
        <Figure n={1} caption="Chuỗi xử lý trên ESP32-S3. Viền xanh: các bước chạy trên vi điều khiển; thời gian là trung vị đo trên bo mạch cho mỗi giây âm thanh.">
          <Pipeline />
        </Figure>
        <p><strong>Cách đo.</strong> <em>Recall</em> là tỉ lệ sự kiện nguy hiểm được báo đúng lúc. Recall được tách theo độ to
          cảm nhận của sự kiện so với âm nền: <strong>lớn</strong> (+20 và +30 dB, như ở cách 4–5 m),
          <strong> vừa</strong> (+6 và +10 dB, thêm +12 dB cho tiếng hét) và <strong>0 dB</strong> (to ngang âm nền).
          <em> Báo giả</em> là số lần hệ thống cảnh báo khi chỉ có âm nền bình thường, tính theo giờ. Mục tiêu là recall cao
          với báo giả dưới 1 lần/giờ.</p>
        <p><strong>Luật cảnh báo.</strong> Một loại nguy hiểm được báo khi điểm của nó vượt ngưỡng ở ít nhất <em>k</em> trong
          <em> n</em> cửa sổ gần nhất. Nếu luật chính bỏ lỡ hai cửa sổ liên tiếp, nhánh phụ cộng điểm ba cửa sổ gần nhất với trọng
          số 1; 0,7; 0,49 và báo nếu tổng vượt ngưỡng riêng.</p>
      </Section>

      <Section n={2} id="du-lieu" title="Dữ liệu và cách đánh giá">
        <p><strong>Âm thanh nguy hiểm.</strong> Sự kiện thử lấy từ FSD50K eval, ESC-50 và Dataset-AOB [3]–[5]. Sự kiện
          dùng huấn luyện head lấy từ FSD50K dev; hai nhóm không trùng nhau. Mỗi sự kiện được trộn vào một đoạn âm nền thật
          ở 5 mức độ to, đo theo độ to cảm nhận ITU-R BS.1770 [8] (0, +6, +10, +20, +30 dB).</p>
        <p><strong>Âm nền.</strong> <em>Căn nhà SINS</em> [6]: một tuần ghi âm liên tục trong một căn hộ; 24 giờ đầu dùng để
          hiệu chuẩn, {num(SINS_TEST_HOURS, 1)} giờ sau dùng để đo báo giả. <em>Môi trường giống bệnh viện</em> lấy từ
          CochlScene [7]: bốn cảnh Cafe, CrowdedIndoor, Elevator, Restaurant (chọn bằng cách nghe, giống căn tin, sảnh và
          thang máy bệnh viện).</p>
        <Figure n={2} caption="Một lần lắp đặt: thiết bị nghe 24 giờ âm nền để đặt ngưỡng sao cho số báo giả nằm trong ngân sách, rồi mới bắt đầu cảnh báo. Không có âm thanh nguy hiểm nào được dùng khi hiệu chuẩn.">
          <div className="wr-protocol">
            <div className="wr-proto-row"><span className="wr-proto-name">Căn nhà SINS</span>
              <span className="wr-proto-cal" style={{ flex: 24 }}>24 giờ đầu · hiệu chuẩn ngưỡng</span>
              <span className="wr-proto-test" style={{ flex: SINS_TEST_HOURS }}>{num(SINS_TEST_HOURS, 1)} giờ · đo báo giả + trộn sự kiện thử</span></div>
            <div className="wr-proto-row"><span className="wr-proto-name">Giống bệnh viện</span>
              <span className="wr-proto-cal" style={{ flex: 24 }}>24 giờ CochlScene Train · 5 lần chọn ngẫu nhiên</span>
              <span className="wr-proto-test" style={{ flex: hospHours * 2 }}>{num(hospHours, 1)} giờ CochlScene Test</span></div>
          </div>
        </Figure>
        <p className="wr-note">Nguyên tắc chia dữ liệu: CochlScene Test là tập kiểm tra cuối cùng và chưa từng được dùng để
          chọn mô hình. Báo cáo này dùng nó một lần để báo kết quả của các mô hình đã đóng băng.</p>
      </Section>

      <Section n={3} id="phat-trien" title="Quá trình phát triển mô hình">
        <p>Bảng thời gian trên trang Research Journal ghi lại từng bước. Hình 3 tóm tắt nhánh MN04 (họ Strix) trên căn nhà SINS
          sau 24 giờ hiệu chuẩn (riêng hai cột đầu chưa hiệu chuẩn).</p>
        <Figure n={3} title="Recall mức lớn qua từng bước · MN04, căn nhà SINS"
          caption="Recall các sự kiện to (+20/+30 dB). Cột xanh đậm: mô hình hiện tại. Các bước trước dùng FP32 với 9 loại nguy hiểm (còn lửa); đời 2 là INT8 với 8 loại, nên phép so sánh chỉ mang tính tham khảo."
          table={{ head: ["Bước", "Recall lớn", "Recall vừa", "Báo giả / 13,6 giờ"], rows: evolution.map(e => [e.label, pct(e.loud), pct(e.mid), e.fa]) }}>
          <Columns items={evolution.map(e => ({ label: e.label, value: e.loud }))} max={1} format={v => pct(v, 0)}
            highlight={(_, i) => i === evolution.length - 1} />
        </Figure>
        <Figure n={4} title="Báo giả mỗi giờ qua từng bước · MN04, căn nhà SINS"
          caption="Hiệu chuẩn 24 giờ tại chỗ là bước giảm báo giả mạnh nhất; các bước sau tăng recall mà vẫn giữ báo giả dưới 0,5 lần/giờ."
          table={{ head: ["Bước", "Báo giả/giờ"], rows: evolution.map(e => [e.label, num(e.fa / SINS_TEST_HOURS, 2)]) }}>
          <Columns items={evolution.map(e => ({ label: e.label, value: e.fa / SINS_TEST_HOURS }))} max={1.2}
            format={v => num(v, 2)} color={C.s2} highlight={(_, i) => i === evolution.length - 1} />
        </Figure>
        <p><strong>Lưu ý trung thực.</strong> Ở căn nhà, Strix 2 INT8 thấp hơn đời 1 FP32 ở mức vừa
          ({pct(s2.recall_loud_mid_0db[1])} so với {pct(evolution[5].mid)}) và ở 0 dB. Ba nguyên nhân: lượng tử hóa INT8,
          head được chọn cho môi trường giống bệnh viện (mục 5.3) và danh sách nguy hiểm khác.</p>
      </Section>

      <Section n={4} id="esp32" title="Triển khai trên ESP32-S3">
        <div className="wr-device">
          <figure className="wr-figure wr-photo">
            <img src={images["./images/esp32-s3-board.jpg"]} alt="Bo mạch ESP32-S3 với module ESP32-S3-WROOM-1 N16R8 và hai cổng USB-C" />
            <figcaption><strong>Hình 5.</strong> Bo mạch phát triển ESP32-S3 cùng loại với bo mạch dự án dùng: module
              ESP32-S3-WROOM-1 <strong>N16R8</strong>, hai cổng USB-C, nút RST/BOOT. Ảnh: VectorVoyager, Wikimedia Commons, CC BY-SA 4.0.</figcaption>
          </figure>
          <div>
            <Table head={["Thông số", "Giá trị (đo trên bo mạch)"]} rows={[
              ["Vi điều khiển", `ESP32-S3, ${board.cores} lõi Xtensa LX7, ${board.cpu_mhz} MHz`],
              ["Bộ nhớ flash", `${board.flash_mb} MB (chứa mô hình, ~1 MB INT8)`],
              ["PSRAM", `${board.psram_mb} MB (bộ nhớ làm việc của MN04)`],
              ["SRAM trong chip còn trống", `${board.internal_free_kb} KB, khối liền lớn nhất ${board.internal_largest_kb} KB`],
              ["Phần mềm", "ESP-IDF v6.1.1 · esp-tflite-micro 1.4.3 · ESP-NN 1.5.0 · esp-dsp 1.8.2"],
              ["Kết nối thử nghiệm", "USB-Serial-JTAG (thay micro khi chưa có module I2S)"],
            ]} />
            <p className="wr-note">Bo mạch kết nối với WSL qua usbipd-win. Âm thanh thử được gửi qua USB theo từng giây, đúng như
              micro sẽ cung cấp.</p>
          </div>
        </div>

        <h3>4.1. Tốc độ: INT8 là bắt buộc</h3>
        <Figure n={6} title="Thời gian chạy backbone cho một cửa sổ 2 giây (một lõi, trung vị)"
          caption="FP32 vượt quá 1 giây cho MN02 và MN04, tức không kịp thời gian thực khi mỗi giây phải xử lý một cửa sổ. INT8 nhanh hơn 10–13 lần nhờ các nhân ESP-NN."
          table={{ head: ["Backbone", "INT8 (ms)", "FP32 (ms)", "INT8 + đầu AudioSet (ms)", "Bộ nhớ làm việc INT8"],
            rows: models.map(r => [famName[r.m], num(r.i8.median_ms), num(r.f32.median_ms), num(r.head.median_ms), `${r.i8.arena_kb} KB (${r.i8.arena === "internal" ? "SRAM" : "PSRAM"})`]) }}>
          <HBars rows={models.map(r => ({ label: famName[r.m], values: [r.i8.median_ms, r.f32.median_ms] }))}
            series={[{ name: "INT8", color: C.s1 }, { name: "FP32", color: C.s2 }]} max={4000}
            format={v => `${num(v, 0)} ms`} refLine={{ value: 1000, label: "hạn 1 giây" }} />
        </Figure>
        <p>MN01 (Micrathene) nhanh nhất nhưng mất gần hết độ chính xác khi lượng tử hóa INT8 thông thường (độ tương đồng
          embedding chỉ {num(exp?.mn01.block_emb_cosine_int8, 2)}), nên không được dùng. Dùng hai lõi chỉ nhanh thêm 5–6%.
          Lớp convolution đầu tiên (1 kênh vào) chiếm {num(prof.first_conv_ms)} ms ở mọi backbone vì không đi qua nhánh tối
          ưu của ESP-NN: đây là chỗ có thể tăng tốc tiếp.</p>
        <Figure n={7} title="MN04 INT8: thời gian theo loại lớp (một lần chạy)"
          caption={`Convolution chiếm phần lớn thời gian. Riêng lớp convolution đầu tiên chiếm ${num(prof.first_conv_ms)} ms dù chỉ có 460.800 phép nhân-cộng.`}
          table={{ head: ["Loại lớp", "Số lớp", "ms", "Tỉ lệ"], rows: prof.optypes.map(o => [o.op, o.count, num(o.ms), pct(o.ms / profTotal)]) }}>
          <HBars rows={prof.optypes.slice(0, 6).map(o => ({ label: o.op, values: [o.ms] }))}
            series={[{ name: "ms", color: C.s1 }]} max={160} format={v => `${num(v, 0)} ms`} />
        </Figure>

        <h3>4.2. Phổ mel viết bằng C</h3>
        <p>Bước biến âm thanh thành phổ mel được viết lại bằng C, dùng đúng hằng số (cửa sổ Hann, bộ lọc mel) xuất từ mã
          Python. Trên máy tính, kết quả lệch tối đa 5,9·10⁻⁵ so với PyTorch. Trên ESP32, sau khi tối ưu (FFT của esp-dsp,
          hàm log không dùng phép chia), thời gian giảm từ {num(melTotal.first_ms)} xuống {num(melTotal.final_ms)} ms cho
          cả cửa sổ 2 giây, và khi chạy liên tục chỉ cần tính 103 khung mới mỗi giây:
          {` ${num(replay.timing_ms.mel_us.median)}`} ms.</p>
        <Figure n={8} title="Thời gian tính phổ mel cho một cửa sổ 2 giây"
          caption="Mỗi bước của phổ mel, trước và sau tối ưu."
          table={{ head: ["Bước", "Ban đầu (ms)", "Sau tối ưu (ms)"], rows: D.mel_stages.map(s => [s.stage.replaceAll("*", ""), num(s.first_ms), num(s.final_ms)]) }}>
          <HBars rows={melStages.map(s => ({ label: s.stage, values: [s.first_ms, s.final_ms] }))}
            series={[{ name: "Ban đầu", color: C.s2 }, { name: "Sau tối ưu", color: C.s1 }]} max={70} format={v => `${num(v, 0)} ms`} />
        </Figure>

        <h3>4.3. Bộ phát hiện hoàn chỉnh trên bo mạch</h3>
        <Figure n={9} title={`Một giây âm thanh của Strix 2 trên ESP32-S3 (${num(perSec, 0)} ms bận, phần còn lại trống)`}
          caption="Thời gian trung vị trên một lõi cho mỗi giây âm thanh, đo khi phát lại gần 50 phút âm thanh. Lõi thứ hai hoàn toàn trống cho việc thu âm."
          table={{ head: ["Bước", "Trung vị (ms)", "Lớn nhất (ms)"], rows: [
            ["Phổ mel (liên tục)", num(replay.timing_ms.mel_us.median), num(replay.timing_ms.mel_us.max)],
            ["MN04 INT8", num(replay.timing_ms.invoke_us.median), num(replay.timing_ms.invoke_us.max)],
            ["Head + luật", num(replay.timing_ms.detector_us.median, 2), num(replay.timing_ms.detector_us.max, 2)],
            ["Tổng", num(perSec), num(replay.per_window_total_ms.max)]] }}>
          <Segments total={1000} parts={[
            { label: "MN04 INT8", value: replay.timing_ms.invoke_us.median, color: C.s1 },
            { label: "Phổ mel", value: replay.timing_ms.mel_us.median, color: C.s2 },
            { label: "Còn trống", value: 1000 - perSec, color: "#dfe4df", dark: true },
          ]} />
        </Figure>
        <p><strong>Kiểm tra đúng-sai.</strong> Ba lớp kiểm tra, từ trong ra ngoài:</p>
        <ul className="wr-points">
          <li>Mô hình INT8 trên ESP32 cho đầu ra <strong>giống từng bit</strong> với TFLite Micro trên máy tính ở cả
            {` ${num(D.parity.n_windows, 0)}`} cửa sổ thử, cho cả MN02 và MN04.</li>
          <li>Chuỗi quyết định bằng C cho <strong>đúng từng quyết định</strong> như Python trên
            {` ${num(cvp["Strix 2"].windows, 0)}`} cửa sổ của căn nhà SINS, với cả bốn mô hình đời 2.</li>
          <li>Phát lại {num(replay.audio_minutes, 0)} phút âm thanh qua ESP32: {num(replay.windows_with_different_decision, 0)} trên
            {` ${num(replay.windows, 0)}`} cửa sổ có quyết định khác máy tính ({num(replay.onsets_board, 0)} so với
            {` ${num(replay.onsets_pc, 0)}`} lần bắt đầu cảnh báo). Chênh lệch đến từ FFT tối ưu của esp-dsp làm tròn khác
            PyTorch một chút, đủ để đổi một số rất ít quyết định sát ngưỡng.</li>
        </ul>
      </Section>

      <Section n={5} id="int8" title="INT8: vấn đề và cách xử lý">
        <h3>5.1. Lần chuyển INT8 đầu tiên</h3>
        <p>Chuyển nguyên mô hình đời 1 (Strix 1 Folded) sang INT8 và hiệu chuẩn lại ngưỡng trên điểm INT8: recall chỉ giảm khoảng
          2 điểm, nhưng báo giả tăng gấp đôi. Nếu giữ ngưỡng FP32, riêng kính vỡ đã gây {g1.int8_fp32_thresholds.per_hazard_false_alarms.glass_break} báo giả.</p>
        <Table head={["Strix 1 Folded · căn nhà SINS", "Recall lớn", "Recall vừa", "0 dB", "Báo giả / 13,6 giờ"]} rows={[
          ["FP32", ...g1.fp32.recall.map(x => pct(x)), g1.fp32.false_alarms],
          ["INT8, giữ ngưỡng FP32", ...g1.int8_fp32_thresholds.recall.map(x => pct(x)), g1.int8_fp32_thresholds.false_alarms],
          ["INT8, hiệu chuẩn lại trên điểm INT8", ...g1.int8_recalibrated.recall.map(x => pct(x)), g1.int8_recalibrated.false_alarms],
        ]} />
        <p><strong>Nguyên nhân.</strong> Các head có giám sát dựa nhiều vào đặc trưng lấy từ các khối giữa của backbone.
          Ở INT8, các đặc trưng này sai lệch khoảng {pct(D.features_export.strix.block_rel_error, 0)} so với FP32, nên điểm
          của kính vỡ và lửa bị đẩy lên trên âm nền gia đình.</p>
        <h3>5.2. Đời 2: huấn luyện head trên chính đặc trưng INT8</h3>
        <p>Mô hình INT8 trên ESP32 giờ chỉ xuất đặc trưng (192 giá trị khối + 19 điểm AudioSet); các head tuyến tính chạy bằng
          số thực, chi phí gần như bằng 0. Nhờ vậy head có thể được huấn luyện trên đúng đặc trưng INT8 mà bo mạch tính ra.
          Dữ liệu hiệu chuẩn INT8 được bổ sung âm thanh nguy hiểm, giúp vùng giá trị đầu ra AudioSet không còn bị cắt ở
          {` ${num(D.features_export.strix.old_direct_range[1], 2)}`} mà mở rộng tới {num(D.features_export.strix.direct_range[1], 2)} (logit).</p>
        <Table head={["Strix (MN04) · căn nhà SINS, 8 loại", "Recall lớn", "Recall vừa", "0 dB", "Báo giả / 13,6 giờ"]} rows={[
          ["FP32 · head kính vỡ, tiếng hét", ...v("strix | FP32, heads: glass break, scream").recall.map(x => pct(x)), v("strix | FP32, heads: glass break, scream").false_alarms],
          ["INT8 · cùng head, huấn luyện trên FP32", ...v(g2key).recall.map(x => pct(x)), v(g2key).false_alarms],
          ["INT8 · cùng head, huấn luyện trên INT8", ...v(g2key + " (heads trained on int8)").recall.map(x => pct(x)), v(g2key + " (heads trained on int8)").false_alarms],
          ["INT8 · Strix 2 (5 head, huấn luyện trên INT8)", ...s2.recall_loud_mid_0db.map(x => pct(x)), s2.false_alarms],
        ]} highlight={(_, i) => i === 3} />

        <h3>5.3. Chọn head cho từng loại nguy hiểm</h3>
        <p>Với mỗi loại, head tuyến tính được so với điểm AudioSet gốc trên những người dùng CochlScene được giữ lại (không
          dùng khi huấn luyện), chỉ ở các cảnh giống bệnh viện. Head thắng rõ ở chuông báo động, còi hú và chó sủa; kính vỡ và
          tiếng hét không có cột AudioSet tương ứng nên luôn dùng head. Strix 2 dùng 5 head này; bản <em>Strix 2 All</em> dùng head
          cho cả 7 loại có dữ liệu huấn luyện. Trẻ khóc không có dữ liệu huấn luyện nên luôn dùng điểm AudioSet.</p>
        <Figure n={10} title="Head so với điểm AudioSet · cảnh giống bệnh viện, người dùng giữ lại, đặc trưng INT8"
          caption="Average precision (AP) trên cửa sổ của những người dùng CochlScene Train không tham gia huấn luyện, ở bốn cảnh giống bệnh viện. AP cao hơn là phân biệt tốt hơn."
          table={{ head: ["Loại", "AP head", "AP AudioSet", "Số cửa sổ dương"], rows: Object.entries(hold).map(([k, r]) => [NAMES[k], num(r.ap_head, 3), r.ap_audioset == null ? "–" : num(r.ap_audioset, 3), r.val_positives]) }}>
          <HBars rows={Object.entries(hold).map(([k, r]) => ({ label: NAMES[k], values: [r.ap_head, r.ap_audioset] }))}
            series={[{ name: "Head tuyến tính", color: C.s1 }, { name: "Điểm AudioSet", color: C.s2 }]} max={1} format={x => num(x, 2)} />
        </Figure>
      </Section>

      <Section n={6} id="ket-qua" title="Kết quả của các mô hình đời 2">
        <p>Bốn mô hình đã đóng băng ngày 29/11/2026, tất cả ở INT8 và chạy được trên ESP32. Mỗi môi trường dùng ngưỡng hiệu
          chuẩn bằng 24 giờ âm nền của chính môi trường đó. Ở môi trường giống bệnh viện, kết quả là trung vị của 5 lần chọn
          24 giờ hiệu chuẩn.</p>
        <Table head={["Mô hình", "Nhà · lớn", "Nhà · vừa", "Nhà · báo giả/giờ", "Giống bệnh viện · lớn", "· vừa", "· báo giả/giờ"]}
          rows={["Strix 2", "Strix 2 All", "Tyto 2", "Tyto 2 All"].map(m => [m,
            pct(D.frozen[m].sins.recall_loud_mid_0db[0]), pct(D.frozen[m].sins.recall_loud_mid_0db[1]), num(D.frozen[m].sins.fa_per_hour, 2),
            pct(ham[`${m} int8`].loud), pct(ham[`${m} int8`].mid), num(ham[`${m} int8`].fa_per_hour, 2)])}
          highlight={r => r[0] === "Strix 2"} />
        <Figure n={11} title="Strix 2 · recall theo loại nguy hiểm (tiếng to)"
          caption={`Recall mức lớn theo từng loại ở hai môi trường. Môi trường giống bệnh viện có ít sự kiện thử cho một số loại (tiếng nổ 4, chuông báo động 7, trẻ khóc 12), nên các con số đó dao động mạnh.`}
          table={{ head: ["Loại", "Căn nhà SINS", "Giống bệnh viện"], rows: ORDER.map(k => [NAMES[k], pct(D.frozen["Strix 2"].sins.per_hazard_loud_recall[k]), pct(h2.per_hazard_loud[k])]) }}>
          <HBars rows={ORDER.map(k => ({ label: NAMES[k], values: [D.frozen["Strix 2"].sins.per_hazard_loud_recall[k], h2.per_hazard_loud[k]] }))}
            series={[{ name: "Căn nhà SINS", color: C.s1 }, { name: "Giống bệnh viện", color: C.s2 }]} max={1} format={x => pct(x, 0)} />
        </Figure>
        <p><strong>INT8 so với FP32 ở môi trường giống bệnh viện:</strong> Strix 2 FP32 đạt {pct(ham["Strix 2 FP32 reference"].loud)} /
          {` ${pct(ham["Strix 2 FP32 reference"].mid)}`} với {num(ham["Strix 2 FP32 reference"].fa_per_hour, 2)} báo giả/giờ;
          INT8 đạt {pct(h2.loud)} / {pct(h2.mid)} với {num(h2.fa_per_hour, 2)} báo giả/giờ. Ở môi trường mục tiêu, INT8 chỉ mất
          khoảng 1–3 điểm. Đời 1 (Strix base, FP32, 9 loại) trên cùng tập thử đạt {vi(transfer[3].loud)} / {vi(transfer[3].mid)} với
          {` ${vi(transfer[3].fa_per_hour)}`} báo giả/giờ (tham khảo, giao thức khác).</p>
        <Figure n={12} title="Không hiệu chuẩn tại chỗ thì báo giả tăng vọt"
          caption={`Báo giả mỗi giờ trên ${num(hospHours, 1)} giờ âm nền giống bệnh viện: dùng ngưỡng hiệu chuẩn tại căn nhà SINS, so với ngưỡng hiệu chuẩn bằng 24 giờ âm nền giống bệnh viện. Một trong năm lần hiệu chuẩn cho ${h2.fa_max} báo giả (kính vỡ và trẻ khóc), cho thấy việc chọn âm nền hiệu chuẩn rất quan trọng.`}
          table={{ head: ["Mô hình", "Ngưỡng của căn nhà", "Ngưỡng hiệu chuẩn tại chỗ (trung vị, khoảng)"], rows: ["Strix 2", "Tyto 2"].map(m => [m, num(ham[`${m} int8, SINS home thresholds`].fa_per_hour, 2), `${num(ham[`${m} int8`].fa_per_hour, 2)} (${ham[`${m} int8`].fa_min}–${ham[`${m} int8`].fa_max} lần)`]) }}>
          <HBars rows={["Strix 2", "Tyto 2"].map(m => ({ label: m, values: [ham[`${m} int8, SINS home thresholds`].fa_per_hour, ham[`${m} int8`].fa_per_hour] }))}
            series={[{ name: "Ngưỡng của căn nhà SINS", color: C.s2 }, { name: "Hiệu chuẩn tại môi trường giống bệnh viện", color: C.s1 }]}
            max={20} format={x => `${num(x, 2)}/giờ`} />
        </Figure>
      </Section>

      <Section n={7} id="nghe-thu" title="Nghe thử: âm thanh và quyết định của ESP32">
        <p>Mỗi ví dụ dưới đây đã được gửi qua USB vào ESP32 theo từng giây, đúng như micro sẽ làm; điểm số và quyết định là
          của chính bo mạch. Các ví dụ được chọn tự động bằng một quy tắc cố định, không chọn tay: mỗi loại một sự kiện to được phát hiện rõ ràng
          (vượt ngưỡng ở nhiều cửa sổ hơn mức luật yêu cầu), vài sự kiện mức vừa, hai lần bỏ sót, các lần báo giả thật trên âm
          nền và một đoạn yên tĩnh.</p>
        <ul className="wr-points">
          <li>Âm thanh là sự kiện thật <strong>được trộn</strong> vào âm nền thật ở một mức độ to cho trước.</li>
          <li>Âm thanh căn nhà SINS đã bị giới hạn băng tần 8 kHz (giống micro 16 kHz) nên nghe hơi đục. Âm lượng phát lại được
            chuẩn hóa để dễ nghe; mô hình nhận âm lượng gốc.</li>
          <li>Phổ mel (trên) là đúng đầu vào của mô hình; vạch dọc theo vị trí đang phát. Biểu đồ (dưới) là điểm của loại nguy
            hiểm liên quan tại cuối mỗi cửa sổ 2 giây, trục dọc theo thang xác suất giãn ở hai đầu.</li>
        </ul>
        <h3>7.1. Căn nhà SINS (ngưỡng hiệu chuẩn tại căn nhà)</h3>
        <Examples group="home" />
        <h3>7.2. Môi trường giống bệnh viện (CochlScene, ngưỡng của lần hiệu chuẩn {exampleDoc?.hospital_draw ?? 2})</h3>
        <Examples group="hospital" />
      </Section>

      <Section n={8} id="bat-thuong" title="Nhánh phát hiện âm thanh bất thường">
        <p>Song song với nhánh nhận diện nguy hiểm có nhãn ở báo cáo này, dự án dự kiến một nhánh thứ hai: phát hiện âm thanh
          <em> khác thường so với âm nền bình thường</em> của nơi lắp đặt, kể cả khi chưa có nhãn, bằng một head nhỏ dùng chung
          backbone MN04. Nhánh này mới ở giai đoạn chuẩn bị, chưa có kết quả để báo cáo.</p>
      </Section>

      <Section n={9} id="tiep-theo" title="Hạn chế và bước tiếp theo">
        <ul className="wr-points">
          <li><strong>Dữ liệu thử ở môi trường giống bệnh viện còn ít</strong> cho tiếng nổ, chuông báo động và trẻ khóc; cảnh
            CochlScene là nhiều nơi khác nhau, chưa phải một bệnh viện cụ thể.</li>
          <li><strong>Trẻ khóc chưa có dữ liệu huấn luyện</strong> (FSD50K không có nhãn này); cần nguồn dữ liệu bổ sung.</li>
          <li><strong>Chưa có micro.</strong> Bước tiếp theo về phần cứng: module micro I2S và trình điều khiển, đo âm thanh thật
            qua micro rẻ tiền.</li>
          <li><strong>Hiệu chuẩn hiện làm trên máy tính</strong> rồi nạp ngưỡng vào bo mạch; có thể chuyển sang tự hiệu chuẩn trên
            thiết bị trong 24 giờ đầu.</li>
          <li><strong>Hướng cải thiện mô hình:</strong> huấn luyện có lượng tử hóa (QAT) để giảm sai lệch INT8; thử backbone MN05
            (ước tính ~45% một lõi); kernel riêng cho lớp convolution đầu tiên (tiết kiệm ~30 ms).</li>
          <li><strong>Thu âm tại một môi trường bệnh viện thật</strong> để hiệu chuẩn và kiểm tra là bước quan trọng nhất trước khi
            triển khai.</li>
        </ul>
      </Section>

      <section className="wr-section" id="tham-khao">
        <h2>Nguồn dữ liệu, hình ảnh và tài liệu tham khảo</h2>
        <p className="wr-note">Âm thanh nghe thử trích từ FSD50K, ESC-50, Dataset-AOB (sự kiện), SINS và CochlScene (âm nền), dùng
          cho mục đích nghiên cứu theo giấy phép của từng bộ dữ liệu. Ảnh bo mạch: VectorVoyager, “ESP32-S3 on paper.jpg”,
          Wikimedia Commons, CC BY-SA 4.0. Số liệu của báo cáo: {Object.values(D.sources).join("; ")}.</p>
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
