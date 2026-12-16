import { useLayoutEffect, useRef, useState } from "react";
import { animate, stagger } from "animejs";
import Icon from "./Icon";
import { stages } from "./timeline-data";
import "./timeline-overview.css";

const milestones = stages.flatMap(({ id, title, milestone }) => {
  if (!milestone) return [];
  const [date, label, summary] = milestone;
  return [{ id, title, date, label, summary }];
});

const columns = Math.ceil(milestones.length / 2);

function shortDate(date) {
  const [, month, day] = date.split("-");
  return `${day}/${month}`;
}

export default function TimelineOverview({ section }) {
  const [preview, setPreview] = useState(null);
  const latest = milestones.at(-1);
  const active = (preview?.section === section && preview?.milestone)
    || milestones.find(milestone => milestone.id === section) || latest;

  const overview = useRef(null);
  const previewText = useRef(null);

  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const markers = animate(overview.current.querySelectorAll(".milestone-dot"), {
      scale: [0, 1], delay: stagger(60, { start: 160 }), duration: 500, ease: "outBack",
    });
    return () => markers.revert();
  }, []);

  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const reveal = animate(previewText.current, {
      opacity: [0.3, 1], y: [5, 0], duration: 280, ease: "out(3)",
    });
    return () => reveal.revert();
  }, [active]);

  return (
    <nav ref={overview} className="timeline-overview" aria-labelledby="milestones-title">
      <div className="timeline-overview-heading">
        <h2 id="milestones-title"><Icon name="activity" size={24} />Các mốc nổi bật</h2>
        <p><Icon name="calendar" size={16} /><time dateTime={milestones[0].date}>{shortDate(milestones[0].date)}</time>{" – "}
          <time dateTime={latest.date}>{shortDate(latest.date)}/{latest.date.slice(0, 4)}</time></p>
      </div>
      <ol className="milestones" role="list" style={{ "--milestone-columns": columns }}>
        {milestones.map((milestone, i) => (
          <li key={milestone.id} className="milestone" data-row-start={i % columns === 0 || undefined}>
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
        <div className="preview-art"><Icon name="layers" size={28} /></div>
        <div className="milestone-preview-text" ref={previewText}>
          <h3>{active.title}</h3>
          <p>{active.summary}</p>
        </div>
        <a href={"#" + active.id} aria-label={"Đọc chi tiết · " + active.title}>
          Đọc chi tiết <Icon name="down" size={16} />
        </a>
      </div>
    </nav>
  );
}
