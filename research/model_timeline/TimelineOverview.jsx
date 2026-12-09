import { useState } from "react";
import { stages } from "./timeline-data";
import "./timeline-overview.css";

const milestones = stages.flatMap(({ id, title, milestone }) => {
  if (!milestone) return [];
  const [date, label, summary] = milestone;
  return [{ id, title, date, label, summary }];
});

function shortDate(date) {
  const [, month, day] = date.split("-");
  return `${day}/${month}`;
}

export default function TimelineOverview({ section }) {
  const [preview, setPreview] = useState(null);
  const latest = milestones.at(-1);
  const active = (preview?.section === section && preview?.milestone)
    || milestones.find(milestone => milestone.id === section) || latest;

  return (
    <nav className="timeline-overview" aria-labelledby="milestones-title">
      <div className="timeline-overview-heading">
        <h2 id="milestones-title">Các mốc nổi bật</h2>
        <p><time dateTime={milestones[0].date}>{shortDate(milestones[0].date)}</time>{" – "}
          <time dateTime={latest.date}>{shortDate(latest.date)}/{latest.date.slice(0, 4)}</time></p>
      </div>
      <ol className="milestones" role="list" style={{ "--milestone-count": milestones.length }}>
        {milestones.map((milestone, index) => (
          <li key={milestone.id} className="milestone" style={{ "--milestone-index": index }}>
            <a
              href={"#" + milestone.id}
              aria-current={section === milestone.id ? "location" : undefined}
              aria-describedby={`milestone-summary-${milestone.id}`}
              data-preview={active === milestone || undefined}
              onPointerEnter={event => {
                if (event.pointerType !== "touch") setPreview({ section, milestone });
              }}
              onFocus={() => setPreview({ section, milestone })}
            >
              <span className="milestone-dot" aria-hidden="true" />
              <span className="milestone-label">
                <time dateTime={milestone.date}>{shortDate(milestone.date)}</time>
                <span>{milestone.label}</span>
              </span>
            </a>
            <p className="milestone-summary" id={`milestone-summary-${milestone.id}`}>{milestone.summary}</p>
          </li>
        ))}
      </ol>
      <div className="milestone-preview">
        <div className="milestone-preview-text" key={active.id}>
          <h3>{active.title}</h3>
          <p>{active.summary}</p>
        </div>
        <a href={"#" + active.id} aria-label={"Đọc chi tiết · " + active.title}>
          Đọc chi tiết <span aria-hidden="true">↓</span>
        </a>
      </div>
    </nav>
  );
}
