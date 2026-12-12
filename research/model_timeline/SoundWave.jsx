import { useEffect, useRef, useState } from "react";
import { createTimer } from "animejs";
import { Matrix4, PerspectiveCamera, Vector2, Vector3 } from "three";
import Icon from "./Icon";

// A ribbon of phase-shifted oscillations. Project in Three.js, then stroke
// the fine lines on a 2D canvas so the journal also works without WebGL.
function createWave(canvas, light) {
  const ctx = canvas.getContext("2d");
  const camera = new PerspectiveCamera(28, 2.1, 0.1, 10);
  const projection = new Matrix4();
  const point = new Vector3();
  const tilt = new Vector2();
  const target = new Vector2();
  const colors = light
    ? ["#04aa83", "#009d9c", "#187ad9", "#6854ed"]
    : ["#1aff9e", "#39ffdc", "#2ca3ff", "#9471ff"];
  const dust = Array.from({ length: 3600 }, () => ({
    x: Math.random(), depth: Math.random() * 2 - 1,
    spread: (Math.random() - 0.5) * Math.random() ** 3,
    size: 0.45 + Math.random() ** 3 * 1.6,
  }));
  let width, height, gradient;

  function resize() {
    const ratio = Math.min(window.devicePixelRatio, 2);
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    ctx.scale(ratio, ratio);
    gradient = ctx.createLinearGradient(width * 0.18, 0, width * 0.9, 0);
    colors.forEach((color, i) => gradient.addColorStop(i / (colors.length - 1), color));
  }

  function project(x, depth, time, spread = 0) {
    const phase = x * 22 - 4 + depth * 2.2 + 0.65 * Math.sin(time - depth * 2);
    const envelope = 0.09 + 0.57 * Math.exp(-(((x - 0.56) * 4.3) ** 2));
    const wave = Math.sin(phase) * 0.8 + Math.sin(x * 13 + depth * 3.2 + time) * 0.2;
    const y = envelope * wave + 0.08 * Math.sin(phase * 0.68 + time + depth) + spread;
    point.set((x - 0.5) * 5.2, y, depth * 0.82).applyMatrix4(projection);
    point.x = (point.x + 1) * width / 2;
    point.y = (1 - point.y) * height / 2;
  }

  function draw(time) {
    tilt.lerp(target, 0.075);
    camera.position.set(tilt.x * 0.65, 0.25 + tilt.y * 0.8, 4);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld();
    projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);

    ctx.clearRect(0, 0, width, height);
    ctx.globalCompositeOperation = light ? "source-over" : "lighter";
    ctx.strokeStyle = ctx.fillStyle = gradient;
    for (let row = 0; row <= 68; row++) {
      const depth = row / 34 - 1;
      ctx.beginPath();
      for (let i = 0; i <= 240; i++) {
        project(i / 240, depth, time);
        ctx.lineTo(point.x, point.y);
      }
      ctx.globalAlpha = 0.27 + 0.36 * ((depth + 1) / 2) ** 3;
      if (row % 17 === 0) {
        ctx.globalAlpha = 0.8;
        ctx.shadowColor = colors[1];
        ctx.shadowBlur = 9;
      }
      ctx.lineWidth = row % 17 === 0 ? 1.6 : 0.85;
      ctx.stroke();
      ctx.shadowBlur = 0;
    }
    for (const { x, depth, spread, size } of dust) {
      project(x, depth, time, spread + Math.sin(x * 130 + time) * 0.025);
      ctx.globalAlpha = size * 0.42;
      ctx.fillRect(point.x, point.y, size, size);
    }
  }

  return { draw, resize, target };
}

export default function SoundWave({ light }) {
  const canvas = useRef(null);
  const [paused, setPaused] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const animation = useRef(null);

  useEffect(() => {
    const element = canvas.current;
    const wave = createWave(element, light);
    const render = () => wave.draw(timer.currentTime * 0.0007);
    const timer = createTimer({ autoplay: false, frameRate: 30, onUpdate: render });
    const resize = new ResizeObserver(() => {
      wave.resize();
      render();
    });
    resize.observe(element);
    const move = event => {
      const { left, top, width, height } = element.getBoundingClientRect();
      wave.target.set(2 * (event.clientX - left) / width - 1, 2 * (event.clientY - top) / height - 1);
    };
    const reset = () => wave.target.set(0, 0);
    element.addEventListener("pointermove", move);
    element.addEventListener("pointerleave", reset);
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setPaused(media.matches);
    media.addEventListener("change", update);
    animation.current = timer;
    return () => {
      timer.cancel();
      resize.disconnect();
      element.removeEventListener("pointermove", move);
      element.removeEventListener("pointerleave", reset);
      media.removeEventListener("change", update);
    };
  }, [light]);

  useEffect(() => {
    const timer = animation.current;
    const visibility = new IntersectionObserver(([entry]) => {
      if (!paused && entry.isIntersecting) timer.resume();
      else timer.pause();
    });
    visibility.observe(canvas.current);
    return () => visibility.disconnect();
  }, [paused, light]);

  const label = paused ? "Phát hiệu ứng sóng âm" : "Tạm dừng hiệu ứng sóng âm";
  return (
    <div className="wave">
      <canvas ref={canvas} aria-hidden="true" />
      <button type="button" className="icon-button wave-control" aria-label={label} title={label}
        onClick={() => setPaused(value => !value)}>
        <Icon name={paused ? "play" : "pause"} size={16} />
      </button>
    </div>
  );
}
