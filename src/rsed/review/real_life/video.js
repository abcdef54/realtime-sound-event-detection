// A video that the user added later beside the original audio, under the same name. RSED prepares it in the background.
"use strict";
const VIDEO_NOTES = {
  working: "Đang chuẩn bị video",
  different: "Âm thanh của video không khớp với bản ghi",
  partial: "Video không dài hết bản ghi",
  ffmpeg: "Cài FFmpeg bằng phím F2 trong app để hiện video",
  unreadable: "FFmpeg không đọc được video",
};
async function lateVideo(slug, current, note, ready) {
  while (current()) {
    const answer = await fetch(`/api/video/${slug}`, { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    if (!current()) return;
    const text = answer && VIDEO_NOTES[answer.state === "failed" ? answer.code : answer.state];
    note(text ? `${text}: ${answer.name}` : "");
    if (answer?.state === "ready") return ready(answer.video);
    if (answer?.state !== "working") return;
    await new Promise(done => setTimeout(done, 1500));
  }
}
