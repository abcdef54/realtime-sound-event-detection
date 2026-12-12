import { useEffect, useRef, useState } from "react";
import { createTimer } from "animejs";
import { Euler, MathUtils, Matrix4, Vector2 } from "three";
import Icon from "./Icon";
import { gradient, square, lidTexture } from "./chip-art";

function scene(canvas, light) {
  const ctx = canvas.getContext("2d");
  const rotation = new Matrix4();
  const tilt = new Vector2();
  const pointer = new Vector2();
  const dust = Array.from({ length: 310 }, () => [Math.random() * 960, Math.random() * 720, Math.random()]);
  const metal = gradient(ctx, 130, 90, "#6cbfc4", "#0b1620", "#283743", "#08121e", "#8fabbd");
  const lid = lidTexture();

  function field(time, power) {
    ctx.save();
    ctx.globalAlpha = power;
    const glow = ctx.createRadialGradient(460, 376, 60, 460, 376, 348);
    glow.addColorStop(0, light ? "#0cdab73a" : "#00ffc250");
    glow.addColorStop(0.62, light ? "#01989d11" : "#00d7d117");
    glow.addColorStop(1, "transparent");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, 960, 720);
    ctx.fillStyle = light ? "#027985" : "#83fbe6";
    for (const [x, y, size] of dust) {
      ctx.globalAlpha = power * size * 0.65;
      ctx.fillRect(x, y + 8 * Math.sin(time + x), size * 2, size * 2);
    }

    const color = ctx.createLinearGradient(0, 0, 960, 0);
    color.addColorStop(0, "transparent");
    color.addColorStop(0.24, light ? "#009978" : "#27ffc4");
    color.addColorStop(0.65, light ? "#017ba0" : "#54fff6");
    color.addColorStop(1, light ? "#5179dd" : "#459aff");
    ctx.fillStyle = color;
    for (let line = 0; line < 46; line++) {
      const depth = line / 45;
      ctx.globalAlpha = power * (0.16 + 0.68 * (1 - depth) ** 2);
      const size = 2.2 - depth;
      for (let x = 0; x < 980; x += 5) {
        const y = 343 + 172 * depth + 86 * Math.sin(x * 0.009 + depth * 4 + time * 0.6)
          + 43 * Math.sin(x * 0.018 - depth * 2 + time * 0.9);
        ctx.fillRect(x, y, size, size);
      }
    }
    ctx.restore();
  }

  // Orthographic projection of a stack of parallel planes. The first two
  // columns orient the surface. The third offsets each layer in depth.
  function draw(time, progress, scroll) {
    ctx.setTransform(canvas.width / 960, 0, 0, canvas.height / 720, 0, 0);
    ctx.clearRect(0, 0, 960, 720);
    field(time, progress);
    tilt.lerp(pointer, 0.075);
    const opening = 1 - progress;
    rotation.makeRotationFromEuler(new Euler(
      0.73 + 0.65 * opening + tilt.y * 0.14 + scroll * 0.22,
      0.08 + tilt.x * 0.16,
      0.51 - 0.55 * opening + Math.sin(time * 0.5) * 0.035 - scroll * 0.17,
    ));
    const m = rotation.elements;
    const elevation = 10 * Math.sin(time * 1.1) + scroll * 85;
    const layer = (z, paint) => {
      ctx.save();
      ctx.transform(m[0], m[1], m[4], m[5], 472 + m[8] * z, 380 + elevation + m[9] * z);
      paint();
      ctx.restore();
    };
    ctx.globalAlpha = progress;
    layer(-26, () => {
      ctx.shadowBlur = 50;
      ctx.shadowColor = "#00e6c4";
      square(ctx, 356, 18, "#011e25");
    });

    // Four banks of contacts with a polished bevel across each pin.
    function pins() {
      for (let side = 0; side < 4; side++) {
        ctx.rotate(Math.PI / 2);
        const shine = ctx.createLinearGradient(0, 173, 0, 209);
        ["#14212a", "#739192", "#e1ffed", "#729694", "#112837", "#65969e", "#d6f8ee"].forEach(
          (c, i) => shine.addColorStop(i / 6, c));
        for (let i = -11; i <= 11; i++) {
          const x = i * 14;
          ctx.fillStyle = shine;
          ctx.fillRect(x - 4.1, 170, 8.2, 39);
          ctx.fillStyle = "#d4ffff99";
          ctx.fillRect(x - 4, 182, 0.9, 25);
        }
      }
    }
    layer(0, pins);
    for (let z = 0; z <= 31; z++) {
      layer(z, () => square(ctx, 368, 17, z === 6 ? "#1c8f8a" : metal));
    }
    layer(32, () => {
      square(ctx, 368, 17, "#0a1a23", "#8ad5d7", 1.4);
      square(ctx, 358, 15, "#113036", "#39616a");
      ctx.shadowColor = "#00ffcf";
      ctx.shadowBlur = 16;
      square(ctx, 344, 14, "#0d1b25", "#6dffde", 3);
    });
    const gap = 130 * opening;
    for (let z = 34; z < 48; z++) {
      layer(z + gap, () => square(ctx, 331, 17, metal));
    }
    layer(48 + gap, () => {
      ctx.drawImage(lid, -171, -171, 342, 342);
      const scan = 800 * progress - 440 + 38 * tilt.x;
      const sheen = ctx.createLinearGradient(scan - 110, -32, scan + 110, 32);
      sheen.addColorStop(0, "transparent");
      sheen.addColorStop(0.5, "#c8ffff35");
      sheen.addColorStop(1, "transparent");
      square(ctx, 328, 16, sheen);
    });
    ctx.globalAlpha = 1;
  }
  return { draw, pointer };
}

export default function Processor({ light }) {
  const canvas = useRef(null);
  const [paused, setPaused] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const timer = useRef(null);
  const entered = useRef(false);

  useEffect(() => {
    const el = canvas.current;
    const { draw, pointer } = scene(el, light);
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    const intro = !entered.current && !media.matches;
    entered.current = true;
    let progress = intro ? 0 : 1;
    let scroll = 0;
    const render = () => draw(clock.currentTime / 1000, progress, scroll);
    const clock = createTimer({
      autoplay: false, frameRate: 30,
      onUpdate() {
        progress = intro ? 1 - (1 - Math.min(clock.currentTime / 1550, 1)) ** 3 : 1;
        scroll = MathUtils.clamp(-el.getBoundingClientRect().top / el.clientHeight, 0, 1);
        render();
      },
    });
    timer.current = clock;
    const resize = new ResizeObserver(() => {
      const density = Math.min(devicePixelRatio, 2);
      el.width = el.clientWidth * density;
      el.height = el.clientHeight * density;
      render();
    });
    resize.observe(el);
    const move = event => {
      const rect = el.getBoundingClientRect();
      pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, (event.clientY - rect.top) / rect.height * 2 - 1);
    };
    const reset = () => pointer.set(0, 0);
    const onMotion = () => setPaused(media.matches);
    media.addEventListener("change", onMotion);
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerleave", reset);
    return () => {
      clock.cancel();
      resize.disconnect();
      media.removeEventListener("change", onMotion);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerleave", reset);
    };
  }, [light]);

  useEffect(() => {
    const clock = timer.current;
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting && !paused) clock.resume();
      else clock.pause();
    });
    observer.observe(canvas.current);
    return () => observer.disconnect();
  }, [paused, light]);

  const label = paused ? "Phát chuyển động" : "Tạm dừng chuyển động";
  return (
    <div className="processor">
      <canvas ref={canvas} aria-hidden="true" />
      <button className="icon-button" aria-label={label} title={label} onClick={() => setPaused(value => !value)}>
        <Icon name={paused ? "play" : "pause"} size={16} />
      </button>
    </div>
  );
}
