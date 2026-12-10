import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { reportsById } from "./library";
import Research from "./Research";
import MentorReports from "./MentorReports";
import { organizationKey, readOrganization } from "./report-organization";
import Timeline from "./Timeline";
import "./style.css";

const savedKey = "rsed-saved-reports";

function decodeHash(value = "") {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function readRoute(hash) {
  const [page, section] = hash.slice(1).split("#");
  if (page === "research" || page.startsWith("research/")) {
    return { tab: "research", reportId: decodeHash(page.slice("research/".length)), section };
  }
  if (page === "reports" || page.startsWith("reports/")) {
    return { tab: "reports", reportId: decodeHash(page.slice("reports/".length)), section };
  }
  return { tab: "timeline", section: page };
}

function readSaved() {
  try {
    const stored = JSON.parse(localStorage.getItem(savedKey));
    return Array.isArray(stored) ? stored.filter(id => reportsById.has(id)) : [];
  } catch {
    return [];
  }
}

function App() {
  const [hash, setHash] = useState(window.location.hash);
  const [saved, setSaved] = useState(readSaved);
  const [organization, setOrganization] = useState(readOrganization);
  const [family, setFamily] = useState("all");
  const [filters, setFilters] = useState({ query: "", tags: [], match: "all", savedOnly: false });
  const route = readRoute(hash);
  const report = reportsById.get(route.reportId);

  useEffect(() => {
    const onHash = () => setHash(window.location.hash);
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    const id = decodeHash(route.section);
    const anchor = document.getElementById(id);
    if (anchor) {
      if (anchor.matches(".stage")) anchor.focus({ preventScroll: true });
      anchor.scrollIntoView();
    } else if (report) {
      const title = document.getElementById("report-title");
      title.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    } else {
      window.scrollTo(0, 0);
    }
  }, [route.tab, route.section, report]);

  useEffect(() => {
    try {
      localStorage.setItem(savedKey, JSON.stringify(saved));
      localStorage.setItem(organizationKey, JSON.stringify(organization));
    } catch {
      // Keep the current session usable when browser storage is unavailable.
    }
  }, [saved, organization]);

  function toggleSaved(id) {
    setSaved(previous => previous.includes(id) ? previous.filter(item => item !== id) : [...previous, id]);
  }

  return (
    <>
      <a className="skip" href="#main-content" onClick={event => {
        event.preventDefault();
        document.getElementById("main-content").focus();
      }}>Đến nội dung chính</a>
      <header className="site-header">
        <div className="wrap flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
          <a className="wordmark" href="#timeline">Research Journal</a>
          <nav className="app-nav" aria-label="Điều hướng chính">
            <a href="#timeline" aria-current={route.tab === "timeline" ? "page" : undefined}>Timeline</a>
            <a href="#research" aria-current={route.tab === "research" ? "page" : undefined}>Nghiên cứu</a>
            <a href="#reports" aria-current={route.tab === "reports" ? "page" : undefined}>Báo Cáo Tổng Quát</a>
          </nav>
        </div>
      </header>
      <main className="wrap" id="main-content" tabIndex={-1}>
        {route.tab === "research"
          ? <Research {...{ route, report, saved, toggleSaved, filters, setFilters, organization, setOrganization }} />
          : route.tab === "reports"
            ? <MentorReports route={route} />
            : <Timeline family={family} setFamily={setFamily} section={route.section} />}
      </main>
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
