import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { animate, stagger } from "animejs";
import { createRoot } from "react-dom/client";
import { reportsById } from "./library";
import Research from "./Research";
import MentorReports from "./MentorReports";
import { organizationKey, readOrganization } from "./report-organization";
import Timeline from "./Timeline";
import Landing from "./Landing";
import Icon from "./Icon";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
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
  if (!page || page === "home") return { tab: "home" };
  if (["signal", "listen", "process", "edge", "profiles"].includes(page)) return { tab: "home", section: page };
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
  const [light, setLight] = useState(false);
  const [family, setFamily] = useState("all");
  const [filters, setFilters] = useState({ query: "", tags: [], match: "all", savedOnly: false });
  const main = useRef(null);
  const route = readRoute(hash);
  const report = reportsById.get(route.reportId);

  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const copy = main.current.querySelector(".intro-copy, .intro:not(.timeline-intro)");
    if (!copy) return;
    const reveal = animate(copy.children, {
      opacity: [0, 1], y: [14, 0], delay: stagger(80), duration: 680, ease: "out(4)",
    });
    return () => reveal.revert();
  }, [route.tab]);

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

  const themeLabel = light ? "Chuyển sang nền tối" : "Chuyển sang nền sáng";
  return (
    <div className="journal" data-theme={light ? "light" : "dark"}>
      <a className="skip" href="#main-content" onClick={event => {
        event.preventDefault();
        document.getElementById("main-content").focus();
      }}>Đến nội dung chính</a>
      <header className="site-header">
        <div className="wrap header-inner">
          <a className="wordmark" href="#home">
            <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true" stroke="currentColor" strokeWidth="3.7" strokeLinecap="round">
              <path d="M3 16v5m6-12v18m6-24v30m6-21v12m6-17v22m6-14v6" />
            </svg>
            Research Journal
          </a>
          <nav className="app-nav" aria-label="Điều hướng chính">
            <a href="#home" aria-current={route.tab === "home" ? "page" : undefined}><Icon name="home" />Trang chủ</a>
            <a href="#timeline" aria-current={route.tab === "timeline" ? "page" : undefined}><Icon name="timeline" size={20} />Timeline</a>
            <a href="#research" aria-current={route.tab === "research" ? "page" : undefined}><Icon name="book" />Nghiên cứu</a>
            <a href="#reports" aria-current={route.tab === "reports" ? "page" : undefined}><Icon name="file" />Báo cáo tổng quát</a>
          </nav>
          <button className="icon-button theme-toggle" aria-label={themeLabel} title={themeLabel} onClick={() => setLight(!light)}>
            <Icon name={light ? "moon" : "sun"} size={20} />
          </button>
        </div>
      </header>
      <main ref={main} className="wrap" id="main-content" tabIndex={-1}>
        {route.tab === "home" && <Landing light={light} />}
        {route.tab === "timeline" && <Timeline light={light} family={family} setFamily={setFamily} section={route.section} />}
        {route.tab === "research" && <Research {...{ route, report, saved, toggleSaved, filters, setFilters, organization, setOrganization }} />}
        {route.tab === "reports" && <MentorReports route={route} />}
      </main>
    </div>
  );
}

// The splash starts during module loading. Only wait for the remaining
// part of its animation, then let the hero entrance play in full.
async function startJournal() {
  const splash = document.getElementById("launch");
  const track = splash?.querySelector(".boot-track div").getAnimations()[0];
  if (track) {
    const skip = () => track.finish();
    const onKey = event => { if (event.key === "Escape") skip(); };
    splash.querySelector("button").addEventListener("click", skip);
    window.addEventListener("keydown", onKey);
    await track.finished.catch(() => {}); // Motion preferences can change mid-animation.
    window.removeEventListener("keydown", onKey);
  }
  createRoot(document.getElementById("root")).render(<App />);
  if (!splash) return;
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    await animate(splash, { opacity: [1, 0], duration: 320, ease: "inOut(2)" });
  }
  splash.remove();
}

startJournal();
