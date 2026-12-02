// COUPLE Layout Editor -- pure functions (no DOM, no ComfyUI), mirrored 1:1 by editor_core.py.
// Prompt generation, validation, import, and the anchoring maps (same rules as couple_regions.py + layout.py).

export const CONFIG_VERSION = 1;
export const PALETTE = ["#e74c3c", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6", "#e67e22", "#1abc9c", "#ec407a", "#8d6e63", "#7f8c8d"];
export const MASK_SIZE = [512, 512]; // Prompt Control default when the prompt has no MASK_SIZE()
const FORBIDDEN = /\b(COUPLE|AND|MASK|IMASK|MASKW|MASK_SIZE|FEATHER|AREA|FILL)\b/;
const IMPORT_FORBIDDEN = /\b(AND|MASK|IMASK|MASKW|MASK_SIZE|FEATHER|AREA|FILL)\b/;
const WEIGHT_RE = /:(-?\d\.?\d*)(![A-Za-z]+)?$/;

// ------------------------------------------------------------ numbers and text
export function quantize(v) { return Math.floor(Number(v) * 1000 + 0.5); }

export function fmtQ(q) {
  const ip = Math.floor(q / 1000), fp = q - ip * 1000;
  return fp % 10 === 0 ? `${ip}.${String(Math.floor(fp / 10)).padStart(2, "0")}` : `${ip}.${String(fp).padStart(3, "0")}`;
}

export function cleanText(s) {
  s = String(s ?? "").trim();
  while (s.endsWith(",")) s = s.slice(0, -1).trimEnd();
  return s;
}

// Python round(): half to even.
export function pyRound(x) {
  const f = Math.floor(x), d = x - f;
  if (d > 0.5) return f + 1;
  if (d < 0.5) return f;
  return f % 2 === 0 ? f : f + 1;
}

// True when [ and ] do not pair up. A COUPLE after an unclosed [ is rejected by the anchor node (prompt schedule).
export function bracketsUnpaired(s) {
  let depth = 0;
  for (const ch of s) {
    if (ch === "[") depth++;
    else if (ch === "]" && --depth < 0) return true;
  }
  return depth !== 0;
}

// ------------------------------------------------------------ config <-> prompt
function charFields(c, i) {
  const name = String(c.name || `Character ${i + 1}`);
  const q = ["x1", "x2", "y1", "y2"].map(k => quantize(c[k]));
  const qw = quantize(c.weight ?? 1.0);
  if ([...q, qw].some(v => !Number.isFinite(v))) throw new Error(`${name}: coordinates or weight are not numbers`);
  return { name, q, qw };
}

export function validate(config) {
  const errs = [];
  if (!config || typeof config !== "object") return ["the configuration is not a JSON object"];
  const g = cleanText(config.global_prompt);
  let m = g.match(FORBIDDEN);
  if (m) errs.push(`global prompt: ${m[1]} is not allowed (the editor writes the region syntax)`);
  m = g.match(WEIGHT_RE);
  if (m && parseFloat(m[1]) === 0) errs.push("global prompt: a weight of 0 is not supported by the anchor node");
  if (bracketsUnpaired(g)) errs.push("global prompt: [ and ] must pair up (a prompt schedule has to open and close inside one prompt; COUPLE regions cannot be scheduled)");
  const chars = config.characters || [];
  if (!chars.some(c => c && typeof c === "object" && c.enabled !== false)) errs.push("at least one enabled character is needed");
  chars.forEach((c, i) => {
    if (!c || typeof c !== "object" || c.enabled === false) return;
    let f;
    try { f = charFields(c, i); } catch (e) { errs.push(e.message); return; }
    const { name, q: [x1, x2, y1, y2], qw } = f;
    const p = cleanText(c.prompt);
    if (!p) errs.push(`${name}: the prompt is empty`);
    else if ((m = p.match(FORBIDDEN))) errs.push(`${name}: ${m[1]} is not allowed in the prompt (the editor writes the region syntax)`);
    else if ((m = p.match(WEIGHT_RE)) && parseFloat(m[1]) === 0) errs.push(`${name}: the prompt ends with weight 0, so Prompt Control would skip this region`);
    if (p && bracketsUnpaired(p)) errs.push(`${name}: [ and ] must pair up in the prompt (a prompt schedule has to open and close inside this character's prompt)`);
    if (!(0 <= x1 && x1 < x2 && x2 <= 1000)) errs.push(`${name}: horizontal range must satisfy 0 ≤ x1 < x2 ≤ 1 (now ${x1 / 1000}–${x2 / 1000})`);
    if (!(0 <= y1 && y1 < y2 && y2 <= 1000)) errs.push(`${name}: vertical range must satisfy 0 ≤ y1 < y2 ≤ 1 (now ${y1 / 1000}–${y2 / 1000})`);
    if (qw <= 0) errs.push(`${name}: the weight must be greater than 0`);
    else if (qw % 10) errs.push(`${name}: the weight must be a multiple of 0.01 (Prompt Control reads COUPLE weights to 2 decimals)`);
  });
  return errs;
}

export function generatePrompt(config) {
  const errs = validate(config);
  if (errs.length) throw new Error(errs.join("; "));
  const parts = [];
  const g = cleanText(config.global_prompt);
  if (g) parts.push(g);
  (config.characters || []).forEach((c, i) => {
    if (c.enabled === false) return;
    const { q: [x1, x2, y1, y2], qw } = charFields(c, i);
    parts.push(`COUPLE(${fmtQ(x1)} ${fmtQ(x2)}, ${fmtQ(y1)} ${fmtQ(y2)}, ${fmtQ(qw)}) ${cleanText(c.prompt)}`);
  });
  return parts.join(", ");
}

export function configFromPrompt(text) {
  text = String(text ?? "");
  if (IMPORT_FORBIDDEN.test(text) || /\bCOUPLE\s+MASK\b/.test(text))
    throw new Error("only COUPLE(x1 x2, y1 y2, weight) can be imported; AND, MASK, FEATHER, FILL, MASK_SIZE etc. are not supported");
  const ms = [...text.matchAll(/\bCOUPLE\(([^()]*)\)/g)];
  if (!ms.length) throw new Error("the prompt contains no COUPLE(x1 x2, y1 y2, weight)");
  if (/\bCOUPLE\b(?!\()/.test(text)) throw new Error("COUPLE must be followed directly by its coordinates, e.g. COUPLE(0.00 0.50, 0.00 1.00, 1.00)");
  const characters = ms.map((m, i) => {
    const args = m[1].split(",").map(a => a.trim());
    if (args.length > 3) throw new Error(`COUPLE #${i + 1}: only x1 x2, y1 y2 and an optional weight are supported; extra arguments are not: ${m[0]}`);
    const num = s => { const v = Number(s); if (s === "" || !Number.isFinite(v)) throw new Error(`COUPLE #${i + 1}: cannot read the coordinates: ${m[0]}`); return v; };
    const xs = args[0].split(/\s+/).filter(Boolean).map(num);
    const ys = args.length > 1 && args[1] ? args[1].split(/\s+/).filter(Boolean).map(num) : [0, 1];
    const w = args.length > 2 && args[2] ? num(args[2]) : 1.0;
    if (xs.length !== 2 || ys.length !== 2) throw new Error(`COUPLE #${i + 1}: x1 x2, y1 y2 are needed: ${m[0]}`);
    if ([...xs, ...ys].some(v => v > 1)) throw new Error(`COUPLE #${i + 1} uses pixel coordinates; the editor supports only fractions 0–1`);
    const end = i + 1 < ms.length ? ms[i + 1].index : text.length;
    return { name: `Character ${i + 1}`, prompt: cleanText(text.slice(m.index + m[0].length, end)),
             x1: quantize(xs[0]) / 1000, x2: quantize(xs[1]) / 1000, y1: quantize(ys[0]) / 1000, y2: quantize(ys[1]) / 1000,
             weight: quantize(w) / 1000, enabled: true, color: PALETTE[i % PALETTE.length] };
  });
  return { version: CONFIG_VERSION, global_prompt: cleanText(text.slice(0, ms[0].index)), characters };
}

// ------------------------------------------------------------ anchoring maps (mirror of layout.py at the 512x512 mask grid)
// Region pixels use the coordinate as written in the prompt (2-3 decimals), exactly like the anchor node.
export function regionPixels(c) {
  const [w, h] = MASK_SIZE;
  const v = k => parseFloat(fmtQ(quantize(c[k])));
  return [Math.trunc(w * v("x1")), Math.trunc(w * v("x2")), Math.trunc(h * v("y1")), Math.trunc(h * v("y2"))];
}

function dilate(m, w, h, ry, rx) {
  if (ry <= 0 && rx <= 0) return m.slice();
  const W1 = w + 1, ii = new Int32Array((h + 1) * W1);
  for (let y = 0; y < h; y++) {
    let row = 0;
    for (let x = 0; x < w; x++) { row += m[y * w + x]; ii[(y + 1) * W1 + x + 1] = ii[y * W1 + x + 1] + row; }
  }
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const y0 = Math.min(Math.max(y - ry, 0), h), y1 = Math.min(Math.max(y + ry + 1, 0), h);
    for (let x = 0; x < w; x++) {
      const x0 = Math.min(Math.max(x - rx, 0), w), x1 = Math.min(Math.max(x + rx + 1, 0), w);
      const s = ii[y1 * W1 + x1] - ii[y0 * W1 + x1] - ii[y1 * W1 + x0] + ii[y0 * W1 + x0];
      out[y * w + x] = s > 0 ? 1 : 0;
    }
  }
  return out;
}

// Returns {w, h, outside, gutter, shared} as Uint8Array maps (1 = true) plus fractions.
export function layoutMaps(config, gutter) {
  const [w, h] = MASK_SIZE, n = w * h;
  const masks = [];
  for (const c of config.characters || []) {
    if (c.enabled === false || quantize(c.weight ?? 1.0) <= 0) continue;
    const [xa, xb, ya, yb] = regionPixels(c);
    const m = new Uint8Array(n);
    for (let y = Math.max(ya, 0); y < Math.min(yb, h); y++) m.fill(1, y * w + Math.max(xa, 0), y * w + Math.min(xb, w));
    masks.push(m);
  }
  const cnt = new Uint8Array(n);
  for (const m of masks) for (let i = 0; i < n; i++) cnt[i] += m[i];
  const outside = new Uint8Array(n), shared = new Uint8Array(n), gut = new Uint8Array(n);
  for (let i = 0; i < n; i++) { outside[i] = cnt[i] === 0 ? 1 : 0; shared[i] = cnt[i] > 1 ? 1 : 0; }
  const rx = pyRound(gutter * w / 2), ry = pyRound(gutter * h / 2);
  if (gutter > 0 && masks.length > 1) {
    const excl = masks.map(m => { const e = new Uint8Array(n); for (let i = 0; i < n; i++) e[i] = m[i] && cnt[i] === 1 ? 1 : 0; return e; });
    excl.forEach((e, i) => {
      const others = new Uint8Array(n);
      excl.forEach((f, j) => { if (j !== i) for (let k = 0; k < n; k++) others[k] |= f[k]; });
      const d = dilate(others, w, h, ry, rx);
      for (let k = 0; k < n; k++) if (e[k] && d[k]) gut[k] = 1;
    });
  }
  let so = 0, sg = 0, sa = 0, ss = 0;
  for (let i = 0; i < n; i++) { so += outside[i]; sg += gut[i]; sa += outside[i] | gut[i]; ss += shared[i]; }
  return { w, h, outside, gutter: gut, shared, stats: { outside: so / n, gutter: sg / n, anchored: sa / n, overlap: ss / n } };
}

// ------------------------------------------------------------ presets: the seven example layouts (menu name -> prompt; the
// code in brackets is the layout's name in the comfyui-layout-anchoring repository)
export const PRESETS = {
  "Two characters · boxes touching (A)": "2girls, simple background, white background, standing side by side, looking at viewer, COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), (standing on the left:1.2), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.50 1.00, 0.00 1.00, 1.00) ((girlB:1.1), (standing on the right:1.2), blue hair, brown eyes, green scarf, red sweater)",
  "Five characters · side by side (B5)": "5girls, simple background, white background, standing side by side, looking at viewer, COUPLE(0.00 0.20, 0.00 1.00, 1.00) ((girlA:1.1), red hair, green eyes, blue sweater), COUPLE(0.20 0.40, 0.00 1.00, 1.00) ((girlB:1.1), blue hair, brown eyes, yellow sweater), COUPLE(0.40 0.60, 0.00 1.00, 1.00) ((girlC:1.1), green hair, purple eyes, red sweater), COUPLE(0.60 0.80, 0.00 1.00, 1.00) ((girlD:1.1), yellow hair, blue eyes, purple sweater), COUPLE(0.80 1.00, 0.00 1.00, 1.00) ((girlE:1.1), purple hair, red eyes, green sweater)",
  "Seven characters · side by side (B7)": "7girls, simple background, white background, standing side by side, looking at viewer, COUPLE(0.00 0.143, 0.00 1.00, 1.00) ((girlA:1.1), red hair, green eyes, blue sweater), COUPLE(0.143 0.286, 0.00 1.00, 1.00) ((girlB:1.1), blue hair, brown eyes, yellow sweater), COUPLE(0.286 0.429, 0.00 1.00, 1.00) ((girlC:1.1), green hair, purple eyes, red sweater), COUPLE(0.429 0.571, 0.00 1.00, 1.00) ((girlD:1.1), yellow hair, blue eyes, purple sweater), COUPLE(0.571 0.714, 0.00 1.00, 1.00) ((girlE:1.1), purple hair, red eyes, green sweater), COUPLE(0.714 0.857, 0.00 1.00, 1.00) ((girlF:1.1), orange hair, blue eyes, pink sweater), COUPLE(0.857 1.00, 0.00 1.00, 1.00) ((girlG:1.1), pink hair, green eyes, orange sweater)",
  "Two characters · boxes apart (C1)": "2girls, simple background, white background, looking at viewer, COUPLE(0.10 0.35, 0.20 0.80, 1.00) ((girlA:1.1), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.65 0.90, 0.20 0.80, 1.00) ((girlB:1.1), blue hair, brown eyes, green scarf, red sweater)",
  "Two characters · overlap 25% (C2_25)": "2girls, simple background, white background, looking at viewer, COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.375 0.875, 0.00 1.00, 1.00) ((girlB:1.1), blue hair, brown eyes, green scarf, red sweater)",
  "Two characters · overlap 50% (C2_50)": "2girls, simple background, white background, looking at viewer, COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.25 0.75, 0.00 1.00, 1.00) ((girlB:1.1), blue hair, brown eyes, green scarf, red sweater)",
  "Two characters · overlap 75% (C2_75)": "2girls, simple background, white background, looking at viewer, COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.125 0.625, 0.00 1.00, 1.00) ((girlB:1.1), blue hair, brown eyes, green scarf, red sweater)",
};
