import { lidTexture, square } from "./chip-art";

const { cos, sin, PI, hypot, sqrt } = Math;
const clamp = n => Math.max(0, Math.min(1, n));
const mix = (a, b, p) => a + (b - a) * p;
function ease(t, start, end) {
  const p = clamp((t - start) / (end - start));
  return p * p * (3 - 2 * p);
}
const mint = "#66ffdf";
const chipX = 2420;
const chipY = 245;

// All positions are in the same scene, in units of 1/620 of the opening
// frame height. Every pose is a function of time so seeking is reversible.
export function createScene(canvas) {
  const c = canvas.getContext("2d");
  const lid = lidTexture();

  function box(x, y, w, h, fill, r = 0) {
    c.fillStyle = fill;
    if (!r) return c.fillRect(x, y, w, h);
    c.beginPath();
    c.roundRect(x, y, w, h, r);
    c.fill();
  }

  function gradient(x, y, w, h, ...colors) {
    const g = c.createLinearGradient(x, y, x + w, y + h);
    colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color));
    return g;
  }

  function oval(x, y, rx, ry, fill, angle = 0) {
    c.beginPath();
    c.ellipse(x, y, rx, ry, angle, 0, 2 * PI);
    c.fillStyle = fill;
    c.fill();
  }

  function light(x, y, size, color) {
    const glow = c.createRadialGradient(x, y, 0, x, y, size);
    glow.addColorStop(0, color);
    glow.addColorStop(1, "transparent");
    box(x - size, y - size, 2 * size, 2 * size, glow);
  }

  function line(x, y, x2, y2, color, width = 1) {
    c.strokeStyle = color;
    c.lineWidth = width;
    c.beginPath();
    c.moveTo(x, y);
    c.lineTo(x2, y2);
    c.stroke();
  }

  function shape(d, fill) {
    c.fillStyle = fill;
    c.fill(new Path2D(d));
  }

  function plant(x, y) {
    c.save();
    c.translate(x, y);
    for (let i = -4; i <= 4; i++) {
      const a = i * 0.32;
      const h = 120 + 42 * cos(i * 5);
      const dx = 92 * sin(a);
      const dy = -52 - h * cos(a);
      line(0, -35, dx, dy, "#125562", 3);
      oval(dx, dy, 13, 54, i % 2 ? "#105265" : "#0b3547", a);
      line(dx, dy, dx + 47 * sin(a), dy - 47 * cos(a), "#3a9485", 1);
    }
    shape("M-48 -73 H48 L34 0 H-34Z", gradient(-46, 0, 92, 0, "#457b87", "#16314a", "#09152b"));
    box(-50, -80, 100, 11, "#284c61", 3);
    c.restore();
  }

  function hall(t, camera) {
    box(-600, -200, 4200, 880, gradient(0, 0, 0, 440, "#0a1431", "#254e78", "#50aeb6"));
    const drift = (camera - 500) * .62;
    light(750 + drift, 102, 143, "#9eeaff73");
    oval(750 + drift, 102, 32, 32, "#cdfeff");
    for (let i = 0; i < 100; i++) {
      const x = -400 + drift + (i * 349 % 2600);
      oval(x, 10 + i * 73 % 190, 1, 1, "#b1e6f4");
    }
    // Two skylines at different distances give the pan its parallax.
    for (let layer = 0; layer < 2; layer++) {
      for (let i = 0; i < 32; i++) {
        const x = -492 + i * 99 + drift * (1 - layer * .37);
        const y = 145 + layer * 56 + (i * 161 + layer * 85) % 195;
        const color = layer ? "#10283e" : "#224666";
        box(x, y, 92, 420 - y, color);
        if (i % 3 === 1) {
          box(x + 10, y - 14, 60, 18, color);
          box(x + 44, y - 49, 2, 50, color);
          oval(x + 45, y - 49, 2, 2, "#ff977e");
        }
        for (let j = 0; j < 5; j++) {
          for (let k = 0; y + k * 19 < 390; k++) {
            const seed = (i * 19 + j * 83 + k * 43) % 17;
            if (seed < 7) box(x + 8 + j * 16, y + 12 + k * 19, 9, 5,
              seed < 2 ? "#ffcf87be" : "#7de7fa70");
          }
        }
      }
    }
    for (let i = 0; i < 260; i++) {
      const x = (i * 667 + 109) % 2050;
      const y = (i * 283 + t * 240) % 425;
      line(x, y, x - 4, y + 14, "#97dbeb3d");
    }
    box(-600, 402, 3000, 48, "#101d32");
    box(-600, 367, 3000, 7, "#193850");
    for (let x = -322; x < 2120; x += 315) {
      box(x, -180, 25, 606, "#09192e");
      box(x + 23, -180, 2, 585, "#46829a");
    }
    box(-600, -130, 3000, 165, "#07162b");
    box(-600, 430, 4200, 300, gradient(0, 430, 0, 200, "#27526a", "#10253e", "#050f23"));
    for (let x = -322; x < 2120; x += 315) {
      box(x, 430, 26, 235, "#020d271f");
      box(x + 44, 430, 217, 200, gradient(0, 430, 0, 190, "#67e6f52b", "transparent"));
    }
    for (const y of [450, 488, 548, 636]) box(-600, y, 4200, 2, "#040f2061");
    for (let x = -550; x < 3200; x += 230) {
      line(x, 430, x + (x - camera) * .72, 700, "#071a2e80", 2);
    }
    for (const x of [158, 1075, 1680]) {
      line(x, 0, x, 91, "#0a1a2d", 3);
      light(x, 106, 193, "#ffb7666b");
      oval(x, 109, 46, 8, "#ffda84");
      c.save();
      c.translate(x, 109);
      shape("M-49 0 Q-43 -38 0 -38 Q43 -38 49 0Z", "#102037");
      shape("M-43 3 L-158 330 H158 L43 3Z", gradient(0, 0, 0, 330, "#ffb25934", "transparent"));
      c.restore();
    }
    plant(88, 461);
    plant(1015, 467);
    plant(1870, 475);
    box(2050, -160, 1400, 599, gradient(2050, 0, 800, 0, "#091b31", "#184054", "#08142b"));
    for (let x = 2050; x < 3300; x += 67) box(x, -120, 2, 552, "#080f2375");
    box(2060, -160, 4, 596, "#67feeb");
    oval(697, 516, 155, 18, "#319cb5aa");
    oval(738, 526, 78, 13, "#52bbca8c");
    for (let i = 0; i < 12; i++) oval(590 + 19 * i, 510 + i * 7 % 20, 6 + i, 1, "#bef9ff9e");
    box(833, 496, 62, 25, "#9adfedaf", 8);
    box(820, 502, 18, 13, "#c3fcff97", 3);
    box(847, 496, 21, 25, "#127ca0");
    box(840, 500, 49, 3, "#e1f8ffbb", 1);
  }

  // Solve a two-link limb for a planted foot or a reaching hand.
  function joint(a, b, length, bend) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const d = Math.max(1, hypot(dx, dy));
    const h = bend * sqrt(Math.max(0, length ** 2 - d ** 2 / 4)) / d;
    return [(a[0] + b[0]) / 2 + dy * h, (a[1] + b[1]) / 2 - dx * h];
  }

  function person(t) {
    const walk = Math.min(t / .65, 3);
    const slip = ease(t, 1.87, 2.57);
    const fall = ease(t, 1.98, 2.72);
    const reach = ease(t, 1.85, 2.25);
    const breath = sin(t * 7) * fall;
    const hip = [288 + 96 * walk + 40 * slip, 321 + 5 * sin(walk * PI) ** 2 + 161 * fall];
    const lean = .065 - .99 * fall - .22 * sin(PI * slip) + breath * .014;
    const shoulder = [hip[0] + 115 * sin(lean), hip[1] - 115 * cos(lean)];
    const head = [hip[0] + 164 * sin(lean) + 6, hip[1] - 164 * cos(lean)];
    const tilt = lean * .45 - .13 * reach;
    const open = ease(t, 2.08, 2.31) * (1 - ease(t, 3.8, 4.4));
    oval(hip[0], 518, 115 + 80 * fall, 14, "#07142599");
    function leg(near) {
      const step = near ? ease(walk, 0, 1) + ease(walk, 2, 3) : ease(walk, 1, 2);
      const foot = [(near ? 240 : 336) + step * 192 + slip * (near ? 161 : 129),
        496 - Math.abs(sin(step * PI)) * 38 - (near ? 66 * sin(PI * slip) + 6 * fall : 0)];
      const knee = joint(hip, foot, 93, 1);
      line(...hip, ...knee, near ? "#283458" : "#16213c", 46);
      line(...knee, ...foot, near ? "#202f54" : "#142039", 35);
      line(knee[0] - 14, knee[1], foot[0] - 13, foot[1] - 5, "#526294", 3);
      c.save();
      c.translate(...foot);
      c.rotate(near ? -1.12 * slip : -.12 * fall);
      shape("M-17 -8 L13 -10 Q20 2 37 4 Q46 6 44 16 H-20Z", "#ecdfc8");
      box(-20, 14, 65, 6, "#fff6e6", 3);
      box(-15, -2, 15, 7, "#e5724c", 2);
      c.restore();
    }
    function arm(near) {
      const swing = (near ? 1 : -1) * cos(walk * PI);
      const hand = [
        shoulder[0] + mix(16 + 64 * swing, near ? -97 + 23 * fall : 90 - 28 * fall, reach),
        shoulder[1] + mix(122 - swing ** 2 * 10, near ? -50 + 132 * fall : -91 - 35 * fall, reach),
      ];
      const elbow = joint(shoulder, hand, 72, near ? -1 : 1);
      const sleeve = near ? "#fe8750" : "#be4f40";
      line(...shoulder, ...elbow, sleeve, 34);
      line(...elbow, ...hand, sleeve, 26);
      const angle = Math.atan2(hand[1] - elbow[1], hand[0] - elbow[0]);
      c.save();
      c.translate(...hand);
      c.rotate(angle);
      box(-8, -12, 13, 24, "#993d34", 4);
      oval(13, 0, 13, 9, "#ffb18c");
      for (let i = -1; i <= 1; i++) line(17, i * 4, 29, i * (4 + reach * 5), "#ffc3a1", 4);
      c.restore();
    }
    leg(false);
    leg(true);
    arm(false);
    c.save();
    c.translate(...hip);
    c.rotate(lean);
    box(-12, -158, 29, 55, "#de8469", 9);
    shape("M-34 5 Q-24 -32 -38 -97 Q-37 -141 2 -137 Q38 -132 40 -83 L36 6 Q5 14 -34 5",
      gradient(-37, 0, 82, 0, "#d04c39", "#ff8d4b", "#ffbd69"));
    shape("M-37 -83 Q-59 -127 -31 -138 L17 -135 L-2 -114Z", "#e45b3b");
    line(27, -111, 26, -1, "#ad4e37", 2);
    line(-32, 4, 35, 4, "#a43a32", 8);
    c.restore();
    arm(true);
    c.save();
    c.translate(...head);
    c.rotate(tilt);
    oval(-13, -7, 36, 41, "#101932");
    oval(-38, -30, 22, 23, "#101932");
    oval(-42, -36, 14, 10, "#263256");
    shape("M-14 -30 Q30 -45 31 -4 L38 4 L32 7 L31 18 Q28 39 -1 28 L-18 9Z", "#ffb88a");
    shape("M-33 -23 Q-9 -59 24 -33 Q33 -24 34 -16 Q14 -14 1 -28 Q0 -7 -14 3 L-23 16Z", "#131d38");
    oval(-10, 4, 7, 10, "#f9a47c");
    oval(20, -4, 2.7, 4 + open * 2, "#221c31");
    line(14, -12 - open * 5, 24, -13 - open, "#492639", 3);
    oval(26, 15, 5, 1 + 7 * open, "#692637", -.2);
    oval(-10, 12, 2.5, 3, "#ffd573");
    c.restore();
    // Spray arcs away from the slipping shoe.
    const dt = t - 1.94;
    if (dt > 0 && dt < .85) {
      for (let i = 0; i < 25; i++) {
        const y = 513 - dt * (120 + i * 41 % 310) + 530 * dt * dt;
        if (y < 513) oval(643 + dt * (i * 89 % 510 - 110), y, 2.5, 5, "#82eff9", dt * 3);
      }
    }
    return [head[0] + 31 * cos(tilt) - 15 * sin(tilt), head[1] + 31 * sin(tilt) + 15 * cos(tilt)];
  }

  function signal(t, [sx, sy], progress) {
    if (t <= 2.26 || t > 10.3) return;
    const distance = chipX - sx;
    const front = progress * distance;
    const yAt = x => mix(sy, chipY, x / distance) - 45 * sin(x / distance * PI);
    c.save();
    c.translate(sx, 0);
    c.globalCompositeOperation = "lighter";
    for (let i = 0; i < 5; i++) {
      const age = (t - 2.26 - i * .23) / 1.05;
      if (age < 0 || age > 1) continue;
      c.globalAlpha = 1 - age;
      c.beginPath();
      c.arc(0, sy, 10 + age * 175, -.89, .49);
      c.lineWidth = 4;
      c.strokeStyle = mint;
      c.stroke();
    }
    const start = Math.max(0, front - 670);
    const end = Math.min(distance - 57, front);
    if (end > start) {
      const pulse = x => {
        const u = (front - x) / 670;
        const shape = sin(PI * u) ** 2 * Math.min(1, x / 114);
        return shape * (48 + 64 * sin(x * .024 - t * 4) ** 4) * Math.min(1, (distance - x - 50) / 185);
      };
      for (let k = 0; k < 9; k++) {
        c.beginPath();
        for (let x = start; x <= end; x += 2) {
          const y = pulse(x) * sin(x * .043 - t * 8 + k * .36);
          c.lineTo(x, yAt(x) + y);
        }
        c.lineWidth = k === 0 ? 3.5 : 1.6;
        c.strokeStyle = k === 0 ? "#71ffdf" : "#24e9dc6f";
        c.globalAlpha = .89;
        c.stroke();
      }
      for (let x = start; x <= end; x += 7) {
        const height = pulse(x) * (.25 + .8 * sin(x * 1.91) ** 2);
        line(x, yAt(x) - height, x, yAt(x) + height, "#69fded63", 3);
        oval(x, yAt(x) - height - 8 * sin(x * .3), 1.6, 1.6, "#cdfff5");
      }
      light(end, yAt(end), 95, "#4afabd92");
      oval(end, yAt(end), 5, 5, "#a8ffe9");
    }
    c.restore();
  }

  function receiver(t) {
    const signal = ease(t, 8.58, 9.18);
    const alert = ease(t, 10.5, 10.95);
    const color = alert > 0 ? "#ff996f" : mint;
    c.save();
    c.translate(chipX, chipY);
    c.scale(1 - .22 * alert, 1 - .22 * alert);
    light(0, 0, 206, alert > 0 ? "#f55e4638" : "#00ffd333");
    for (let side = 0; side < 4; side++) {
      c.rotate(PI / 2);
      for (let i = -7; i <= 7; i++) {
        const x = i * 8;
        const y = 101 + (i * i * 19 % 80);
        const offset = Math.sign(x) * 32;
        const reach = 208 + 38 * cos(i * 2);
        c.beginPath();
        c.moveTo(x, 64);
        c.lineTo(x, y);
        c.lineTo(x + offset, y + 32);
        c.lineTo(x + offset, reach);
        c.lineWidth = 1.4;
        c.strokeStyle = "#60d3da39";
        c.stroke();
        c.save();
        c.globalAlpha = signal;
        c.setLineDash([22, 204]);
        c.lineDashOffset = -t * 125 + i * 14;
        c.strokeStyle = color;
        c.stroke();
        c.restore();
        oval(x + offset, reach, 2.4, 2.4, "#79edd872");
        box(x - 2, 63, 4, 13, "#adc5ce");
      }
    }
    c.shadowBlur = 22 + 22 * signal;
    c.shadowColor = color;
    square(c, 137, 8, "#0e2532", color, 2);
    c.shadowBlur = 0;
    c.drawImage(lid, -65, -65, 130, 130);
    if (t > 8.6 && t < 10.62) {
      const y = -65 + 130 * ((t - 8.6) % 1);
      box(-62, y, 124, 2, mint);
      box(-62, y - 22, 124, 22, gradient(0, y - 22, 0, 22, "transparent", "#64ffc355"));
    }
    c.restore();
    if (alert > 0) {
      c.save();
      c.translate(chipX, chipY + 105 + 22 * (1 - alert));
      c.scale(.9 + .1 * alert, .9 + .1 * alert);
      c.globalAlpha = alert;
      box(-145, -32, 290, 64, "#ff9e70", 12);
      box(-144, -31, 288, 62, "#261c29", 11);
      shape("M-114 -15 L-96 15 H-132Z", "#ff9e70");
      line(-114, -4, -114, 4, "#261c29", 3);
      oval(-114, 9, 1.6, 1.6, "#261c29");
      c.fillStyle = "#ffac88";
      c.font = 'bold 10px "Inter Variable", sans-serif';
      c.fillText("CẢNH BÁO", -83, -7);
      c.fillStyle = "#fff8ee";
      c.font = 'bold 18px "Inter Variable", sans-serif';
      c.fillText("Phát hiện tiếng hét", -83, 16);
      c.restore();
    }
  }

  return function render(t) {
    // Ease into the tracking shot, then push in as the signal reaches the board.
    const progress = Math.max(0, (t - 2.26) / 6.54);
    const track = ease(t, 2.75, 4.55);
    const arrive = ease(t, 7.28, 9.2);
    const zoom = ease(t, 7.48, 10.48);
    const camera = mix(mix(458 + Math.min(t, 2.8) * 74, 526 + progress * (chipX - 526) - 180, track), chipX, arrive);
    const center = mix(307 + 42 * ease(t, 2, 2.85), chipY, ease(t, 3, 8)) + 36 * ease(t, 10.38, 11.2);
    const view = 620 - 126 * ease(t, 2.05, 4.1) - 183 * zoom;
    const scale = canvas.height / view;
    c.setTransform(scale, 0, 0, scale, canvas.width / 2 - camera * scale, canvas.height / 2 - center * scale);
    c.lineCap = "round";
    hall(t, camera);
    const mouth = person(t);
    if (t > 3.7) box(-400, -200, 3900, 1000, `rgba(1,8,23,${.42 * ease(t, 3.7, 5.5)})`);
    signal(t, mouth, progress);
    receiver(t);
    const shade = c.createRadialGradient(camera, center, view * .22, camera, center, view * 1.24);
    shade.addColorStop(0, "transparent");
    shade.addColorStop(1, "#020812c2");
    box(-400, -200, 3900, 1000, shade);
  };
}
