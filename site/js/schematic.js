// The task schematic: the block sequence of two real runs (data/task.json) and one block.

export const CATEGORY_COLORS = {
  faces: "#ef4444", places: "#22c55e", bodies: "#60a5fa", characters: "#a78bfa",
  objects: "#f59e0b", baseline: "#334155",
};

const NS = "http://www.w3.org/2000/svg";
function el(name, attrs = {}, text) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

// Two rows of blocks over the run duration, with a time axis.
export function runsSvg(task) {
  const W = 1000;
  const left = 64;
  const rowH = 34;
  const gap = 18;
  const names = Object.keys(task.runs);
  const H = 24 + names.length * (rowH + gap) + 26;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", class: "schematic-runs",
    "aria-label": `Block sequence of ${names.length} fLoc runs (${task.source})` });
  const total = task.run_s || 231;
  const x = (t) => left + (t / total) * (W - left - 8);
  names.forEach((name, r) => {
    const y = 16 + r * (rowH + gap);
    svg.append(el("text", { x: 0, y: y + rowH / 2 + 5, class: "sch-label" }, name.replace("run-0", "run ")));
    for (const b of task.runs[name]) {
      const rect = el("rect", { x: x(b.onset), y, width: Math.max(x(b.onset + b.duration) - x(b.onset) - 1, 1),
        height: rowH, rx: 3, fill: CATEGORY_COLORS[b.category] || "#666" });
      rect.append(el("title", {}, `${b.category}${b.subcategory ? ` (${b.subcategory})` : ""}, ${b.onset.toFixed(1)} s`
        + (b.n_images ? `, ${b.n_images} images, ${b.targets} repeat${b.targets === 1 ? "" : "s"}` : "")));
      svg.append(rect);
      if (b.targets) {
        svg.append(el("circle", { cx: x(b.onset + b.duration / 2), cy: y + rowH - 7, r: 2.6, fill: "#0f131b", opacity: 0.8 }));
      }
    }
  });
  const yAxis = 16 + names.length * (rowH + gap) - gap + 8;
  svg.append(el("line", { x1: x(0), x2: x(total), y1: yAxis, y2: yAxis, class: "sch-axis" }));
  for (let t = 0; t <= total; t += 30) {
    svg.append(el("line", { x1: x(t), x2: x(t), y1: yAxis, y2: yAxis + 5, class: "sch-axis" }));
    svg.append(el("text", { x: x(t), y: yAxis + 18, class: "sch-tick", "text-anchor": "middle" }, `${t} s`));
  }
  return svg;
}

// One block: 12 images of 0.4 s, 0.1 s apart, one of them repeated (the one-back target).
export function blockSvg(category = "faces") {
  const W = 1000;
  const H = 120;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", class: "schematic-block",
    "aria-label": "One block: 12 images of 0.4 s with about 0.1 s between them; a repeated image is a one-back target" });
  const left = 20;
  const per = (W - 2 * left) / 12;
  const size = per * 0.78;
  for (let i = 0; i < 12; i++) {
    const x0 = left + i * per;
    const repeat = i === 7;
    svg.append(el("rect", { x: x0, y: 14, width: size, height: size * 0.85, rx: 6,
      fill: CATEGORY_COLORS[category], opacity: repeat ? 1 : 0.55 + 0.04 * (i % 4) }));
    svg.append(el("circle", { cx: x0 + size / 2, cy: 14 + (size * 0.85) / 2, r: 3.5, fill: "#ff2d2d" }));
    svg.append(el("text", { x: x0 + size / 2, y: 14 + size * 0.85 + 18, class: "sch-tick", "text-anchor": "middle" },
      repeat ? "repeat!" : `${(i * 0.5).toFixed(1)} s`));
    if (repeat) {
      svg.append(el("path", { d: `M ${x0 - per + size / 2} 10 Q ${x0 - per / 2 + size / 2} -2 ${x0 + size / 2} 10`,
        fill: "none", stroke: "#e7ecf3", "stroke-width": 1.5 }));
    }
  }
  return svg;
}

export function legend(container) {
  for (const [cat, color] of Object.entries(CATEGORY_COLORS)) {
    const item = document.createElement("span");
    item.className = "legend-item";
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = color;
    item.append(sw, document.createTextNode(cat));
    container.append(item);
  }
}
