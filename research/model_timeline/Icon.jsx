const paths = {
  home: "m3 10 9-8 9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1Z",
  right: "M4 12h16m-7-7 7 7-7 7",
  bell: "M4 17h16l-2-3V9a6 6 0 0 0-12 0v5Zm6 3a2.3 2.3 0 0 0 4 0M12 3V2",
  timeline: "M3 12h3m4 0h4m4 0h3M10 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm8 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM8 10V5m8 9v5",
  book: "M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Zm0 0v6h6M8 13h8m-8 4h5",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5",
  moon: "M21 13A9 9 0 0 1 11 3a9.4 9.4 0 1 0 10 10Z",
  calendar: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2Zm3-3v6m8-6v6M3 11h18",
  activity: "M2 12h5l3-9 4 18 3-9h5",
  layers: "m2 7 10-5 10 5-10 5Zm0 5 10 5 10-5M2 17l10 5 10-5",
  list: "M8 5h13M8 12h13M8 19h13M3 5h.1M3 12h.1M3 19h.1",
  down: "M12 4v16m-7-7 7 7 7-7",
  pause: "M8 6v12M16 6v12",
  play: "M7 4v16l12-8Z",
  filter: "M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm8 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z",
};

export default function Icon({ name, size = 18 }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth={name === "pause" ? 3.5 : 1.8} strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}
