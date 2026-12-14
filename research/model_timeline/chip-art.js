export function gradient(ctx, x, y, ...stops) {
  const fill = ctx.createLinearGradient(-x, -y, x, y);
  stops.forEach((color, i) => fill.addColorStop(i / (stops.length - 1), color));
  return fill;
}

export function square(ctx, size, radius, fill, border, thickness = 1) {
  ctx.beginPath();
  ctx.roundRect(-size / 2, -size / 2, size, size, radius);
  ctx.fillStyle = fill;
  ctx.fill();
  if (border) {
    ctx.strokeStyle = border;
    ctx.lineWidth = thickness;
    ctx.stroke();
  }
}

// Paint the brushed lid once at high resolution. The moving highlight and
// package sides are drawn separately as the viewing angle changes.
export function lidTexture() {
  const surface = document.createElement("canvas");
  surface.width = surface.height = 1024;
  const ctx = surface.getContext("2d");
  ctx.translate(512, 512);
  ctx.scale(3, 3);
  const rim = gradient(ctx, 80, 165, "#c6fffa", "#234757", "#87b9bb", "#102834", "#93dede");
  square(ctx, 330, 17, gradient(ctx, 135, 120, "#50646a", "#101e29", "#0c141b", "#32444f"), rim, 2.5);
  square(ctx, 318, 13, gradient(ctx, 50, 155, "#23353d", "#0b1923", "#172432"), "#051218", 2);
  for (let i = 0; i < 2100; i++) {
    ctx.fillStyle = i % 3 ? "#00091820" : "#b3eeff0a";
    ctx.fillRect(-155, Math.random() * 310 - 155, 310, Math.random() * 0.75);
  }
  square(ctx, 293, 9, "transparent", "#87aec33d");
  ctx.fillStyle = "#81aab9";
  ctx.beginPath();
  ctx.arc(-129, -129, 4, 0, Math.PI * 2);
  ctx.fill();

  ctx.shadowColor = "#0bffc6";
  ctx.shadowBlur = 32;
  ctx.lineCap = "round";
  ctx.strokeStyle = "#65ffdc";
  ctx.lineWidth = 8;
  [12, 37, 64, 26, 48, 15].forEach((height, i) => {
    const x = (i - 2.5) * 14;
    ctx.beginPath();
    ctx.moveTo(x, -61 - height / 2);
    ctx.lineTo(x, -61 + height / 2);
    ctx.stroke();
  });
  ctx.shadowBlur = 0;
  ctx.textAlign = "center";
  ctx.fillStyle = "#edfafa";
  ctx.font = '800 61px "Manrope Variable", sans-serif';
  ctx.fillText("RSED", 0, 44);
  ctx.fillStyle = "#adc5d0";
  ctx.font = '500 19px "Inter Variable", sans-serif';
  ctx.letterSpacing = "4px";
  ctx.fillText("ESP32-S3", 2, 83);
  return surface;
}
