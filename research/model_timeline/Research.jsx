import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeSlug from "rehype-slug";
import { reportHref, reports, searchText, sourceHref } from "./library";

const folders = [...new Set(reports.map(report => report.category))].sort((a, b) => a.localeCompare(b, "vi"));
const stripTitle = /^#\s+[^\n]+\r?\n(?:\r?\n)*/;

function ReportReader({ report, isSaved, toggleSaved }) {
  const from = "research/benchmark_results/" + report.id;
  return (
    <article className="reader" id="report-reader" aria-labelledby="report-title">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <a className="text-sm lg:hidden" href="#research">Về thư viện</a>
        <button className="save-button" aria-pressed={isSaved} onClick={toggleSaved}>
          {isSaved ? "Đã lưu báo cáo" : "Lưu báo cáo"}
        </button>
      </div>
      <p className="mt-4 text-sm text-muted">{report.category}</p>
      <h2 className="report-title" id="report-title" tabIndex={-1}>{report.title}</h2>
      <div className="markdown">
        <Markdown
          remarkPlugins={[remarkGfm]}
          rehypePlugins={[rehypeSlug]}
          urlTransform={url => sourceHref(url, from, report.id)}
          components={{
            a: ({ node, href, children }) => (
              <a href={href} download={/\.(csv|npz)(?:$|[?#])/.test(href) || undefined}>{children}</a>
            ),
            table: ({ node, children, ...props }) => (
              <div className="report-table" tabIndex={0} role="region" aria-label="Bảng kết quả">
                <table {...props}>{children}</table>
              </div>
            ),
          }}
        >
          {report.body.replace(stripTitle, "")}
        </Markdown>
      </div>
    </article>
  );
}

export default function Research({ route, report, saved, toggleSaved, filters, setFilters }) {
  const { query, folder, savedOnly } = filters;
  const words = searchText(query.trim()).split(/\s+/).filter(Boolean);
  const matches = reports.filter(item =>
    (!folder || item.category === folder)
    && (!savedOnly || saved.includes(item.id))
    && words.every(word => item.search.includes(word))
  );
  const update = (field, value) => setFilters(previous => ({ ...previous, [field]: value }));

  return (
    <>
      <section className="intro">
        <h1>Thư viện nghiên cứu</h1>
        <p>Duyệt benchmark đã lưu trong repo, đọc bảng kết quả và lưu báo cáo để mở lại trên trình duyệt này.</p>
      </section>
      <div className="research-layout">
        <aside className={report ? "report-index hidden lg:block" : "report-index"} aria-label="Danh sách báo cáo">
          <div className="grid gap-3">
            <label className="field">Tìm báo cáo
              <input type="search" value={query} onChange={event => update("query", event.target.value)} placeholder="Ví dụ: SINS, hospital, INT8" />
            </label>
            <label className="field">Nhóm nghiên cứu
              <select value={folder} onChange={event => update("folder", event.target.value)}>
                <option value="">Tất cả nhóm</option>
                {folders.map(name => <option key={name}>{name}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={savedOnly} onChange={event => update("savedOnly", event.target.checked)} />
              Chỉ hiện đã lưu
            </label>
          </div>
          <p role="status" className="mt-4 text-sm text-muted">{matches.length} báo cáo</p>
          <ul className="report-list">
            {matches.map(item => (
              <li key={item.id}>
                <a href={reportHref(item.id)} aria-current={report?.id === item.id ? "page" : undefined}>
                  <span>{item.title}</span>
                  <small>{item.category}{saved.includes(item.id) ? " · Đã lưu" : ""}</small>
                </a>
              </li>
            ))}
          </ul>
          {!matches.length && <p className="mt-3 text-muted">Chưa tìm thấy báo cáo phù hợp.</p>}
        </aside>
        {report ? <ReportReader report={report} isSaved={saved.includes(report.id)} toggleSaved={() => toggleSaved(report.id)} />
          : <section className={route.reportId ? "reader" : "reader library-start"}>
              <h2>{route.reportId ? "Không tìm thấy báo cáo" : "Đọc báo cáo"}</h2>
              <p className="mt-2 text-muted">Chọn một báo cáo từ thư viện để xem phương pháp, kết quả và liên kết nguồn.</p>
            </section>}
      </div>
    </>
  );
}
