import { useEffect, useRef, useState } from "react";
import { createScene } from "./signal-scene";
import Icon from "./Icon";

// Give the slip more scrolling distance than the walk. The sound wave
// gets the longest uninterrupted camera movement.
const stages = [
  { at: 0, pose: 0, still: 1.25, label: "Sàn ướt" },
  { at: .12, pose: 1.85, still: 2.55, label: "Trượt chân" },
  { at: .26, pose: 2.7, still: 3.15, label: "Tiếng hét" },
  { at: .38, pose: 3.9, still: 5.55, label: "Sóng âm" },
  { at: .73, pose: 8.6, still: 9.85, label: "Phân tích" },
  { at: .87, pose: 10.6, still: 12, label: "Cảnh báo" },
];

export default function SignalScene() {
  const canvas = useRef(null);
  const [step, setStep] = useState(0);

  useEffect(() => {
    const el = canvas.current;
    const section = el.closest(".signal-story");
    const stage = el.closest(".signal-stage");
    const draw = createScene(el);
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let frame, previous, position, lastPose;

    function render(now) {
      frame = null;
      const { top, height } = section.getBoundingClientRect();
      const travel = height - stage.offsetHeight;
      const target = Math.max(0, Math.min(1, -top / travel));
      // Smooth discrete wheel ticks only. Native scrolling, direction and
      // the final position always stay under the reader's control.
      if (position === undefined || reduced.matches || -top < -100 || -top > travel + 100 ||
          Math.abs(target - position) < .0003) {
        position = target;
      } else {
        position += (target - position) * (1 - Math.exp(-Math.min(40, previous ? now - previous : 16) / 58));
        schedule();
      }
      previous = frame ? now : null;
      const i = stages.findLastIndex(s => position >= s.at);
      const start = stages[i];
      const end = stages[i + 1] ?? { at: 1, pose: 13 };
      const p = (position - start.at) / (end.at - start.at);
      const pose = reduced.matches ? start.still : start.pose + p * (end.pose - start.pose);
      if (pose !== lastPose) {
        draw(pose);
        lastPose = pose;
        setStep(i);
      }
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(render);
    }
    const resize = new ResizeObserver(() => {
      const ratio = Math.min(devicePixelRatio, 2);
      el.width = Math.round(el.clientWidth * ratio);
      el.height = Math.round(el.clientHeight * ratio);
      lastPose = undefined;
      schedule();
    });
    resize.observe(el);
    resize.observe(section);
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    reduced.addEventListener("change", schedule);
    return () => {
      cancelAnimationFrame(frame);
      resize.disconnect();
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      reduced.removeEventListener("change", schedule);
    };
  }, []);

  return (
    <div className="signal-stage">
      <div className="signal-composition">
        <header>
          <h2 id="signal-title">Hành trình của một tiếng hét.</h2>
          <span className="scroll-hint">Cuộn để khám phá <Icon name="down" size={15} /></span>
        </header>
        <canvas ref={canvas} role="img" aria-label="Mô phỏng một người trượt chân trên sàn ướt và hét lên. Sóng âm truyền đến chip RSED. Thiết bị nhận diện tiếng hét và phát cảnh báo." />
        <ol className="scene-chapters" aria-label="Các giai đoạn mô phỏng">
          {stages.map(({ label }, i) => (
            <li key={label} aria-current={step === i ? "step" : undefined} data-past={i < step || undefined}>
              <span>0{i + 1}</span>{label}
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
