import { useState } from "react";
import { tagGroups } from "./library";

function CategoryForm({ categories, onCreate }) {
  const [name, setName] = useState("");
  const [error, setError] = useState("");

  function submit(event) {
    event.preventDefault();
    const category = name.trim().replace(/\s+/g, " ");
    if (!category) {
      setError("Nhập tên danh mục.");
      return;
    }
    if (categories.some(existing => existing.localeCompare(category, "vi", { sensitivity: "accent" }) === 0)) {
      setError("Danh mục này đã có.");
      return;
    }
    onCreate(category);
    setName("");
    setError("");
  }

  return (
    <form className="category-form" onSubmit={submit}>
      <div className="flex flex-wrap items-end gap-2">
        <label className="field min-w-32 flex-1">Tên danh mục mới
          <input value={name} maxLength={60} onChange={event => {
            setName(event.target.value);
            setError("");
          }} />
        </label>
        <button type="submit" className="save-button">Thêm</button>
      </div>
      {error && <p className="mt-1 text-sm text-muted" role="alert">{error}</p>}
    </form>
  );
}

export function CategoryManager({ categories, onCreate, onMove }) {
  return (
    <details className="categories">
      <summary>Quản lý danh mục</summary>
      <CategoryForm categories={categories} onCreate={onCreate} />
      <ol className="category-order" aria-label="Thứ tự danh mục">
        {categories.map((category, index) => (
          <li key={category}>
            <span className="min-w-0 flex-1 wrap-break-word">{category}</span>
            <div className="inline-flex gap-1">
              <button type="button" disabled={index === 0} aria-label={`Đưa ${category} lên`} onClick={() => onMove(index, -1)}>↑</button>
              <button type="button" disabled={index === categories.length - 1} aria-label={`Đưa ${category} xuống`} onClick={() => onMove(index, 1)}>↓</button>
            </div>
          </li>
        ))}
      </ol>
    </details>
  );
}

export function ReportCategoryPicker({ categories, assigned, onToggle, onCreate }) {
  return (
    <details className="categories">
      <summary>Gắn danh mục</summary>
      <fieldset className="mt-2 grid gap-2 sm:grid-cols-2">
        <legend className="sr-only">Danh mục của báo cáo</legend>
        {categories.map(category => (
          <label key={category} className="flex min-w-0 items-start gap-2 text-sm">
            <input type="checkbox" className="mt-1 shrink-0" checked={assigned.includes(category)}
              onChange={() => onToggle(category)} />
            <span className="wrap-break-word">{category}</span>
          </label>
        ))}
      </fieldset>
      <CategoryForm categories={categories} onCreate={onCreate} />
    </details>
  );
}

export function TagFilter({ order, counts, selected, match, onToggle, onMatch, onClear }) {
  const builtIn = new Set(tagGroups.flatMap(([, names]) => names));
  const groups = [
    ...tagGroups.map(([label, names]) => [label, names.filter(name => order.includes(name))]),
    ["Danh mục của bạn", order.filter(name => !builtIn.has(name))],
  ].filter(([, names]) => names.length);
  return (
    <details className="categories">
      <summary>Lọc theo tag{selected.length ? ` · ${selected.length} đã chọn` : ""}</summary>
      <div className="mt-2 grid gap-1 text-sm">
        <label className="flex items-center gap-2">
          <input type="radio" name="tag-match" checked={match === "all"} onChange={() => onMatch("all")} />
          Có tất cả tag đã chọn
        </label>
        <label className="flex items-center gap-2">
          <input type="radio" name="tag-match" checked={match === "any"} onChange={() => onMatch("any")} />
          Có ít nhất một tag đã chọn
        </label>
      </div>
      {selected.length > 0 && <button type="button" className="save-button mt-2" onClick={onClear}>Bỏ chọn tất cả</button>}
      {groups.map(([label, names]) => (
        <fieldset key={label} className="mt-3">
          <legend className="text-xs font-semibold uppercase text-muted">{label}</legend>
          <div className="mt-1 grid gap-1">
            {names.map(name => (
              <label key={name} className="flex min-w-0 items-start gap-2 text-sm">
                <input type="checkbox" className="mt-1 shrink-0" checked={selected.includes(name)}
                  onChange={() => onToggle(name)} />
                <span className="wrap-break-word">{name} <span className="text-muted">({counts.get(name) ?? 0})</span></span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
    </details>
  );
}
