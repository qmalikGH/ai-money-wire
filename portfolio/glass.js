// Orthographic glass facades. Project mullions onto the same faces used for picking.
const brick = (x0, y0, x1, y1, z0, z1, top, side) => {
  const height = z1 - z0;
  const faces = box(
    x0,
    y0,
    x1,
    y1,
    z0,
    z1,
    mix(side, "#ffffff", 0.54),
    side,
    0,
  );
  if (height < 5) return faces;
  for (const [a, b, c, d] of faces.slice(0, -1)) {
    const width = Math.abs(b[0] - a[0]);
    if (width < 2) continue;
    const dark = (b[1] - a[1]) / (b[0] - a[0]) < 0;
    const gradient = paper.createLinearGradient(d[0], d[1], a[0], a[1]);
    gradient.addColorStop(0, mix(side, "#ffffff", dark ? 0.08 : 0.36));
    gradient.addColorStop(0.58, mix(side, "#102442", dark ? 0.28 : 0.03));
    gradient.addColorStop(1, mix(side, "#102442", dark ? 0.53 : 0.23));
    polygon([a, b, c, d], gradient);
    if (width < 7) continue;
    paper.save();
    paper.transform(b[0] - a[0], b[1] - a[1], 0, -1, a[0], a[1]);
    const cols = Math.max(2, Math.round(width / 4));
    paper.fillStyle = "rgba(255,255,255,.21)";
    for (let i = 1; i < cols; i++)
      paper.fillRect(i / cols, 0, 0.7 / width, height);
    paper.fillStyle = "rgba(14,32,63,.18)";
    for (let y = 5; y < height; y += 5) paper.fillRect(0, y, 1, 0.65);
    paper.fillStyle = "rgba(255,255,255,.32)";
    paper.fillRect(0, height - 1, 1, 1);
    paper.restore();
  }
  if (height > 12 && (x1 - x0) * scale > 16) {
    const lid = faces.at(-1);
    const center = toScreen((x0 + x1) / 2, (y0 + y1) / 2, z1);
    const inset = (k) =>
      lid.map((pt) => pt.map((v, i) => center[i] + (v - center[i]) * k));
    polygon(inset(0.87), mix(side, "#ffffff", 0.28), "#ffffff99", 0.7);
    polygon(inset(0.75), mix(side, "#ffffff", 0.44));
  }
  return faces;
};
