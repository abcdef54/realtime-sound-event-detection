import { lazy, Suspense, useEffect, useState } from "react";
import { listDocuments, saveDocuments } from "./document-store";
import { useReaderFullscreen } from "./reader-fullscreen";

const repoFiles = import.meta.glob("../reports/**/*.{pdf,doc,docx}", {
  eager: true, query: "?url&no-inline", import: "default",
});
const repoDocuments = Object.entries(repoFiles).map(([id, url]) => ({
  id, url, name: id.split("/").at(-1), addedAt: 0,
}));

const supported = /\.(pdf|docx?)$/i;

// Interactive reports written as pages of this app (audio, charts). Open at #reports/<id>.
const webReports = [
  { id: "2026-12-16", name: "Báo cáo tiến độ 16/12/2026 · Strix 4.0",
    note: "So với Strix 3.2 trên 98 bản ghi và nghe thử các sự kiện từng bị bỏ sót", Component: lazy(() => import("./web-reports/2026-12-16/Report.jsx")) },
  { id: "2026-12-02", name: "Báo cáo tiến độ 02/12/2026 · âm thanh thực tế, có nghe thử",
    note: "Strix 3.2 trên YouTube, phim và truyền hình", Component: lazy(() => import("./web-reports/2026-12-02/Report.jsx")) },
  { id: "2026-11-30", name: "Báo cáo tiến độ 30/11/2026 · có nghe thử",
    note: "Bộ phát hiện chạy trên ESP32-S3", Component: lazy(() => import("./web-reports/2026-11-30/Report.jsx")) },
];
const dateFormat = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium" });

function DocumentReader({ entry }) {
  const { file, name, url: repoUrl } = entry;
  const extension = name.split(".").at(-1).toLowerCase();
  const [url, setUrl] = useState(repoUrl ?? "");
  const [preview, setPreview] = useState({ loading: true });
  const { readerRef, expanded, toggleFullscreen } = useReaderFullscreen();

  useEffect(() => {
    if (!file) return;
    const blob = extension === "pdf" ? file.slice(0, file.size, "application/pdf") : file;
    const objectUrl = URL.createObjectURL(blob);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file, extension]);

  useEffect(() => {
    if (extension !== "docx") return;
    let active = true;
    async function readWord() {
      try {
        const { extractRawText } = await import("mammoth");
        const bytes = file ? await file.arrayBuffer() : await fetch(repoUrl).then(response => {
          if (!response.ok) throw new Error("Unable to load the Word file");
          return response.arrayBuffer();
        });
        const result = await extractRawText({ arrayBuffer: bytes });
        if (active) setPreview({ text: result.value.trim() });
      } catch {
        if (active) setPreview({ error: true });
      }
    }
    readWord();
    return () => { active = false; };
  }, [file, extension, repoUrl]);

  return (
    <article ref={readerRef} className={expanded ? "reader reader-expanded" : "reader"}>
      <div className="reader-toolbar">
        {extension !== "doc" && <button type="button" className="save-button" onClick={toggleFullscreen}>
          {expanded ? "Thoát toàn màn hình" : "Toàn màn hình"}
        </button>}
        {url && <a href={url} download={name}>Tải tệp gốc</a>}
        {extension === "pdf" && url && <a href={url} target="_blank" rel="noopener noreferrer">Mở PDF trong tab mới</a>}
      </div>
      <h2 className="report-title">{name}</h2>
      {extension === "pdf" && url && <iframe className="pdf-preview" src={url} title={name} />}
      {extension === "doc" && <p className="text-muted">Tải tệp .doc về để mở bằng Word.</p>}
      {extension === "docx" && (
        <section aria-label="Xem trước văn bản Word">
          <p className="mb-3 text-sm text-muted">Bản xem trước văn bản. Tải tệp gốc để xem đầy đủ định dạng và hình ảnh.</p>
          {preview.loading ? <p role="status">Đang đọc tệp Word…</p>
            : preview.text ? <div className="word-preview">{preview.text}</div>
            : <p role="status">{preview.error ? "Không đọc được bản xem trước. Bạn vẫn có thể tải tệp gốc." : "Tệp này không có văn bản để xem trước."}</p>}
        </section>
      )}
    </article>
  );
}

function WebReport({ report }) {
  const { Component } = report;
  return (
    <div className="py-4">
      <a href="#reports" className="text-sm">← Danh sách báo cáo</a>
      <Suspense fallback={<p className="py-8" role="status">Đang tải báo cáo…</p>}>
        <Component />
      </Suspense>
    </div>
  );
}

export default function MentorReports({ route }) {
  const web = webReports.find(r => r.id === route?.reportId);
  const [documents, setDocuments] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const entries = [...repoDocuments, ...documents.map(entry => ({ ...entry, name: entry.file.name }))];
  const selected = entries.find(entry => entry.id === selectedId);
  const sorted = entries.sort((a, b) => b.addedAt - a.addedAt || a.name.localeCompare(b.name, "vi"));

  useEffect(() => {
    let active = true;
    listDocuments().then(entries => {
      if (active) setDocuments(entries);
    }).catch(() => {
      if (active) setError("Không mở được kho tài liệu của trình duyệt.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  async function upload(event) {
    const files = Array.from(event.currentTarget.files);
    event.currentTarget.value = "";
    if (!files.length) return;
    setStatus("");
    setError("");
    if (files.some(file => !supported.test(file.name) || file.size === 0)) {
      setError("Chọn tệp PDF, .docx hoặc .doc có nội dung.");
      return;
    }
    setUploading(true);
    try {
      const entries = await saveDocuments(files);
      setDocuments(previous => [...previous, ...entries]);
      setSelectedId(entries[0].id);
      setStatus(`Đã lưu ${entries.length} tệp.`);
    } catch {
      setError("Không lưu được tệp vào trình duyệt. Hãy kiểm tra dung lượng lưu trữ.");
    } finally {
      setUploading(false);
    }
  }

  if (web) return <WebReport report={web} />;

  return (
    <>
      <section className="intro">
        <h1>Báo Cáo Tổng Quát</h1>
      </section>
      <div className="research-layout">
        <aside className="report-index" aria-label="Danh sách báo cáo tổng quát">
          <label className="field">Tải báo cáo lên
            <input type="file" accept=".pdf,.docx,.doc" multiple disabled={loading || uploading} onChange={upload} />
          </label>
          <p className="mt-1 text-sm text-muted">PDF, Word (.docx, .doc)</p>
          {loading && <p className="mt-3 text-sm" role="status">Đang tải danh sách…</p>}
          {uploading && <p className="mt-3 text-sm" role="status">Đang lưu tệp…</p>}
          {status && <p className="mt-3 text-sm text-accent" role="status">{status}</p>}
          {error && <p className="mt-3 text-sm text-muted" role="alert">{error}</p>}
          <ul className="report-list mentor-list">
            {webReports.map(r => (
              <li key={r.id}><a href={"#reports/" + r.id}><span>{r.name}</span><small>{r.note}</small></a></li>
            ))}
          </ul>
          {!!sorted.length && <ul className="report-list mentor-list">
            {sorted.map(entry => (
              <li key={entry.id}>
                <button type="button" aria-pressed={entry.id === selectedId} onClick={() => setSelectedId(entry.id)}>
                  <span>{entry.name}</span>
                  <small>{entry.file ? `${dateFormat.format(entry.addedAt)} · ${Math.ceil(entry.file.size / 1024)} KB` : "Từ thư mục báo cáo"}</small>
                </button>
              </li>
            ))}
          </ul>}
          {!loading && !sorted.length && <p className="mt-3 text-sm text-muted">Chưa có tài liệu.</p>}
        </aside>
        {selected && <DocumentReader key={selected.id} entry={selected} />}
      </div>
    </>
  );
}
