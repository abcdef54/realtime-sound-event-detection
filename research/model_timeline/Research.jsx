import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeSlug from "rehype-slug";
import { reportHref, reports, searchText, sourceHref } from "./library";

import { CategoryManager, ReportCategoryPicker } from "./ReportCategories";
import { reportCategories } from "./report-organization";
import { useReaderFullscreen } from "./reader-fullscreen";
const stripTitle = /^#\s+[^\n]+\r?\n(?:\r?\n)*/;

function ReportReader({ report, isSaved, toggleSaved, categoryPicker }) {
  const from = "research/benchmark_results/" + report.id;
  const { readerRef, expanded, toggleFullscreen } = useReaderFullscreen();
  return (
    <article ref={readerRef} className={expanded ? "reader reader-expanded" : "reader"} id="report-reader" aria-labelledby="report-title">
      <div className="reader-toolbar">
        {!expanded && <a className="text-sm lg:hidden" href="#research">Về thư viện</a>}
        <button type="button" className="save-button" onClick={toggleFullscreen}>
          {expanded ? "Thoát toàn màn hình" : "Toàn màn hình"}
        </button>
        <button className="save-button" aria-pressed={isSaved} onClick={toggleSaved}>
          {isSaved ? "Đã lưu báo cáo" : "Lưu báo cáo"}
        </button>
      </div>
      <h2 className="report-title" id="report-title" tabIndex={-1}>{report.title}</h2>
      {categoryPicker}
      <div className="markdown mt-5">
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

export default function Research({ route, report, saved, toggleSaved, filters, setFilters, organization, setOrganization }) {
  const { query, folder, savedOnly } = filters;
  const { order } = organization;
  const words = searchText(query.trim()).split(/\s+/).filter(Boolean);
  const groups = new Map([...order, ""].map(name => [name, []]));
  let matchCount = 0;
  for (const item of reports) {
    const assigned = reportCategories(organization, item);
    if (folder && !assigned.includes(folder)) continue;
    if (savedOnly && !saved.includes(item.id)) continue;
    const search = item.search + " " + searchText(assigned.join(" "));
    if (!words.every(word => search.includes(word))) continue;
    groups.get(folder || assigned[0] || "").push({ item, assigned });
    matchCount += 1;
  }

  const update = (field, value) => setFilters(previous => ({ ...previous, [field]: value }));

  function addCategory(name, toReport) {
    setOrganization(previous => ({
      order: [...previous.order, name],
      assignments: toReport
        ? { ...previous.assignments, [report.id]: [...reportCategories(previous, report), name] }
        : previous.assignments,
    }));
  }

  function moveCategory(index, offset) {
    setOrganization(previous => {
      const next = [...previous.order];
      [next[index], next[index + offset]] = [next[index + offset], next[index]];
      return { ...previous, order: next };
    });
  }

  function toggleCategory(name) {
    setOrganization(previous => {
      const current = reportCategories(previous, report);
      const assigned = current.includes(name) ? current.filter(category => category !== name) : [...current, name];
      return { ...previous, assignments: { ...previous.assignments, [report.id]: assigned } };
    });
  }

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
            <label className="field">Danh mục
              <select value={folder} onChange={event => update("folder", event.target.value)}>
                <option value="">Tất cả danh mục</option>
                {order.map(name => <option key={name}>{name}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={savedOnly} onChange={event => update("savedOnly", event.target.checked)} />
              Chỉ hiện đã lưu
            </label>
          </div>
          <CategoryManager categories={order} onCreate={addCategory} onMove={moveCategory} />
          <p role="status" className="mt-4 text-sm text-muted">{matchCount} báo cáo</p>
          <div className="report-list">
            {[...groups].filter(([, items]) => items.length).map(([name, items]) => (
              <section key={name}>
                <h3 className="report-group-title">{name || "Chưa có danh mục"}</h3>
                <ul>
                  {items.map(({ item, assigned }) => (
                    <li key={item.id}>
                      <a href={reportHref(item.id)} aria-current={report?.id === item.id ? "page" : undefined}>
                        <span>{item.title}</span>
                        <small>{[...assigned, ...(saved.includes(item.id) ? ["Đã lưu"] : [])].join(" · ")}</small>
                      </a>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
          {!matchCount && <p className="mt-3 text-muted">Chưa tìm thấy báo cáo phù hợp.</p>}
        </aside>
        {report ? <ReportReader key={report.id} report={report} isSaved={saved.includes(report.id)}
          toggleSaved={() => toggleSaved(report.id)} categoryPicker={
            <ReportCategoryPicker categories={order} assigned={reportCategories(organization, report)}
              onToggle={toggleCategory} onCreate={name => addCategory(name, true)} />
          } />
          : <section className={route.reportId ? "reader" : "reader library-start"}>
              <h2>{route.reportId ? "Không tìm thấy báo cáo" : "Đọc báo cáo"}</h2>
              <p className="mt-2 text-muted">Chọn một báo cáo từ thư viện để xem phương pháp, kết quả và liên kết nguồn.</p>
            </section>}
      </div>
    </>
  );
}
