// PC: COUPLE Layout Editor -- canvas UI for ComfyUI.
// Draw / drag / resize character regions or type the numbers; the editor writes the COUPLE prompt (coordinate format) into the
// hidden layout_config widget. The grey area (outside every region) and the red gutters (where two regions meet) are what
// layout anchor nodes will anchor; they are computed with the same rules as the anchor nodes (layout_core.js).
import { app } from "../../scripts/app.js";
import * as L from "./layout_core.js";

const NODE_TYPE = "CoupleLayoutEditor";
const HANDLE = 7;          // handle half-size in CSS pixels
const MIN_SIZE = 0.01;     // smallest region side (fraction of canvas)

const CSS = `
.cle-root{display:flex;flex-direction:column;gap:6px;width:100%;height:100%;box-sizing:border-box;padding:4px;
  font:12px/1.4 system-ui,"Microsoft YaHei",sans-serif;color:var(--input-text,#ddd);}
.cle-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.cle-root button,.cle-root select{background:var(--comfy-input-bg,#222);color:var(--input-text,#ddd);border:1px solid var(--border-color,#555);
  border-radius:4px;padding:3px 8px;font-size:12px;cursor:pointer}
.cle-root button:hover{border-color:#8ab4f8}
.cle-root button:disabled{opacity:.45;cursor:default}
.cle-body{display:flex;gap:8px;flex:1;min-height:0}
.cle-left{flex:1.1;min-width:240px;min-height:0;overflow:hidden;display:flex;flex-direction:column;gap:4px}
.cle-canvas-wrap{position:relative;width:100%}
.cle-canvas{display:block;width:100%;border:1px solid var(--border-color,#555);border-radius:3px;touch-action:none;background:#fff}
.cle-stats{font-size:12px}
.cle-warn{color:#f5a623}
.cle-legend{display:flex;flex-wrap:wrap;gap:10px;font-size:11px;opacity:.85}
.cle-legend i{display:inline-block;width:11px;height:11px;border:1px solid #777;margin-right:3px;vertical-align:-2px}
.cle-right{flex:1;min-width:280px;display:flex;flex-direction:column;gap:6px;min-height:0}
.cle-list{flex:1;overflow:auto;display:flex;flex-direction:column;gap:6px;padding-right:2px;min-height:80px}
.cle-card{border:1px solid var(--border-color,#555);border-radius:5px;padding:5px;background:rgba(127,127,127,.06)}
.cle-card.sel{border-color:#8ab4f8;box-shadow:0 0 0 1px #8ab4f8 inset}
.cle-card.off{opacity:.55}
.cle-row{display:flex;gap:4px;align-items:center;flex-wrap:wrap}
.cle-dot{width:12px;height:12px;border-radius:3px;flex:none}
.cle-root input,.cle-root textarea{background:var(--comfy-input-bg,#222);color:var(--input-text,#ddd);border:1px solid var(--border-color,#555);
  border-radius:3px;font-size:12px;padding:2px 4px;box-sizing:border-box}
.cle-name{flex:1;min-width:60px}
.cle-num{width:58px}
.cle-root textarea{width:100%;resize:vertical;font-family:inherit}
.cle-small{font-size:11px;opacity:.75}
.cle-out{min-height:52px}
.cle-err{color:#ff6b6b;white-space:pre-wrap}
.cle-ok{color:#5fd38d}
.cle-root details summary{cursor:pointer;font-size:12px}
`;

function injectCss() {
  if (document.getElementById("cle-style")) return;
  const s = document.createElement("style");
  s.id = "cle-style";
  s.textContent = CSS;
  document.head.appendChild(s);
}

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== undefined && v !== null) e.setAttribute(k, v);
  }
  for (const k of kids) if (k !== null && k !== undefined) e.append(k);
  return e;
}

const clamp = (v, a, b) => Math.min(Math.max(v, a), b);
const q3 = v => L.quantize(v) / 1000;

export class LayoutEditor {
  constructor(node, configWidget) {
    this.node = node;
    this.cw = configWidget;
    this.sel = -1;
    this.drag = null;
    this.undo = [];
    this.snap = true;
    this.maps = null;
    this.backendPrompt = null;
    this.config = this.parseWidget();
    this.build();
    this.renderList();
    this.refresh(false);
  }

  // ---------------------------------------------------------------- state
  parseWidget() {
    try {
      const c = JSON.parse(this.cw.value || "");
      if (c && Array.isArray(c.characters)) return c;
    } catch (e) { /* fall through */ }
    return L.configFromPrompt(L.PRESETS[Object.keys(L.PRESETS)[0]]);
  }

  widget(name) { return (this.node.widgets || []).find(w => w.name === name); }
  dims() {
    const w = Number(this.widget("width")?.value) || 1024, h = Number(this.widget("height")?.value) || 1024;
    return [w, h];
  }
  gutter() { const g = Number(this.widget("gutter")?.value); return Number.isFinite(g) ? g : 0.03; }

  pushUndo() {
    this.undo.push(JSON.stringify(this.config));
    if (this.undo.length > 60) this.undo.shift();
    this.btnUndo.disabled = false;
  }

  doUndo() {
    if (!this.undo.length) return;
    this.config = JSON.parse(this.undo.pop());
    this.btnUndo.disabled = !this.undo.length;
    this.sel = Math.min(this.sel, this.config.characters.length - 1);
    this.renderList();
    this.refresh(true);
  }

  // write JSON back to the hidden widget; redraw everything that depends on the config
  refresh(write = true, list = false) {
    if (write) {
      this.cw.value = JSON.stringify(this.config);
      this.cw.callback?.(this.cw.value);
      this.node.setDirtyCanvas?.(true, true);
      this.node.graph?.setDirtyCanvas?.(true, true);
    }
    if (list) this.renderList();
    this.maps = L.layoutMaps(this.config, this.gutter());
    this.updateOutput();
    this.draw();
  }

  // ---------------------------------------------------------------- DOM
  build() {
    injectCss();
    const presetSel = el("select", { title: "Load an example layout with its prompts (replaces all characters)" },
      el("option", { value: "" }, "Load example layout…"), ...Object.keys(L.PRESETS).map(k => el("option", { value: k }, k)));
    presetSel.addEventListener("change", () => {
      if (!presetSel.value) return;
      this.pushUndo();
      this.config = L.configFromPrompt(L.PRESETS[presetSel.value]);
      presetSel.value = "";
      this.sel = -1;
      this.refresh(true, true);
    });
    this.btnUndo = el("button", { title: "Undo the last change", onclick: () => this.doUndo() }, "↶ Undo");
    this.btnUndo.disabled = true;
    const snapBox = el("input", { type: "checkbox", checked: "" });
    snapBox.addEventListener("change", () => { this.snap = snapBox.checked; });
    const bar = el("div", { class: "cle-bar" },
      el("button", { onclick: () => this.addChar() }, "+ Add character"),
      el("button", { onclick: () => this.dupChar(), title: "Duplicate the selected character" }, "Duplicate"),
      el("button", { onclick: () => this.delChar(this.sel), title: "Delete the selected character" }, "Delete"),
      this.btnUndo, presetSel,
      el("label", { class: "cle-small", title: "Snap to 0.01 while dragging; unchecked: 0.001" }, snapBox, " Snap 0.01"));

    this.canvas = el("canvas", { class: "cle-canvas", tabindex: "0" });
    this.stats = el("div", { class: "cle-stats" });
    const legend = this.legend = el("div", { class: "cle-legend" },
      el("span", {}, el("i", { style: "background:#a8a8a8" }), "Outside boxes: anchored"),
      el("span", {}, el("i", { style: "background:#cd463c" }), "Gutters where boxes touch: anchored"),
      el("span", {}, el("i", { style: "background:#8a8f99" }), "Overlap: not anchored"),
      el("span", {}, el("i", { style: "background:#fff" }), "Inside boxes: generated freely"));
    const left = this.left = el("div", { class: "cle-left" }, el("div", { class: "cle-canvas-wrap" }, this.canvas), this.stats, legend);

    this.globalTa = el("textarea", { rows: "2", placeholder: "Global prompt (shared by all characters, e.g. 2girls, simple background, …)" });
    this.globalTa.value = this.config.global_prompt || "";
    this.globalTa.addEventListener("focus", () => this.pushUndo());
    this.globalTa.addEventListener("input", () => { this.config.global_prompt = this.globalTa.value; this.refresh(true); });
    this.list = el("div", { class: "cle-list" });
    const right = el("div", { class: "cle-right" }, el("div", { class: "cle-small" }, "Global prompt"), this.globalTa,
      el("div", { class: "cle-small" }, "Characters (order = order in the prompt; coordinates are fractions of the canvas, 0–1)"), this.list);

    this.outTa = el("textarea", { class: "cle-out", rows: "3", readonly: "" });
    this.status = el("div", { class: "cle-small" });
    const copyBtn = el("button", { onclick: () => navigator.clipboard?.writeText(this.outTa.value) }, "Copy prompt");
    const importTa = el("textarea", { rows: "3", placeholder: "Paste a prompt like …, COUPLE(0.10 0.35, 0.20 0.80, 1.00) (character prompt), COUPLE(…) …" });
    const importMsg = el("div", { class: "cle-small" });
    const importBtn = el("button", { onclick: () => {
      try {
        const c = L.configFromPrompt(importTa.value);
        this.pushUndo();
        this.config = c;
        this.sel = -1;
        importMsg.textContent = `Imported ${c.characters.length} character(s)`;
        importMsg.className = "cle-small cle-ok";
        this.refresh(true, true);
      } catch (e) { importMsg.textContent = e.message; importMsg.className = "cle-small cle-err"; }
    } }, "Import");
    const imp = el("details", {}, el("summary", {}, "Import from an existing COUPLE prompt"), importTa, el("div", { class: "cle-row" }, importBtn, importMsg));

    this.root = el("div", { class: "cle-root" }, bar, el("div", { class: "cle-body" }, left, right),
      el("div", { class: "cle-row" }, el("span", { class: "cle-small" }, "Generated prompt (goes to PC text encode, the LoRA loader and Layout Anchor)"), copyBtn),
      this.outTa, this.status, imp);
    // keep LiteGraph from treating clicks inside the editor as node drags
    for (const ev of ["pointerdown", "mousedown", "dblclick", "contextmenu"]) this.root.addEventListener(ev, e => e.stopPropagation());

    this.canvas.addEventListener("pointerdown", e => this.onDown(e));
    this.canvas.addEventListener("pointermove", e => this.onMove(e));
    this.canvas.addEventListener("pointerup", e => this.onUp(e));
    this.canvas.addEventListener("pointercancel", e => this.onUp(e));
    this.canvas.addEventListener("dblclick", e => { const i = this.hitRegion(this.pt(e)); if (i < 0) this.addChar(this.pt(e)); });
    // redraw when the column changes size (the canvas itself is sized by draw())
    this.ro = new ResizeObserver(() => this.draw());
    this.ro.observe(left);
  }

  renderList() {
    this.globalTa.value = this.config.global_prompt || "";
    this.list.replaceChildren();
    this.cards = this.config.characters.map((c, i) => this.card(c, i));
    this.list.append(...this.cards);
    this.markSel();
  }

  card(c, i) {
    const num = (k, title, min = 0, max = 1) => {
      const inp = el("input", { class: "cle-num", type: "number", step: "0.01", min: String(min), max: String(max), title });
      inp.value = L.fmtQ(L.quantize(c[k] ?? (k === "weight" ? 1 : 0)));
      inp.addEventListener("focus", () => { this.pushUndo(); this.select(i); });
      inp.addEventListener("change", () => {
        const v = Number(inp.value);
        if (!Number.isFinite(v)) return;
        c[k] = q3(v);
        inp.value = L.fmtQ(L.quantize(c[k]));
        this.refresh(true);
      });
      return inp;
    };
    const name = el("input", { class: "cle-name", value: c.name || `Character ${i + 1}`, title: "Name shown in the editor only; not written into the prompt" });
    name.addEventListener("focus", () => { this.pushUndo(); this.select(i); });
    name.addEventListener("input", () => { c.name = name.value; this.refresh(true); });
    const on = el("input", { type: "checkbox", title: "Enabled (unchecked: left out of the prompt and of the anchoring)" });
    on.checked = c.enabled !== false;
    on.addEventListener("change", () => { this.pushUndo(); c.enabled = on.checked; this.refresh(true, true); });
    const color = el("input", { type: "color", value: c.color || L.PALETTE[i % L.PALETTE.length], style: "width:22px;height:20px;padding:0;border:none" });
    color.addEventListener("input", () => { c.color = color.value; this.refresh(true); });
    const ta = el("textarea", { rows: "2", placeholder: "Character prompt, e.g. ((girlA:1.1), red hair, green eyes, blue sweater)" });
    ta.value = c.prompt || "";
    ta.addEventListener("focus", () => { this.pushUndo(); this.select(i); });
    ta.addEventListener("input", () => { c.prompt = ta.value; this.refresh(true); });
    const btn = (t, title, f) => el("button", { title, onclick: e => { e.stopPropagation(); f(); } }, t);
    const card = el("div", { class: "cle-card" + (c.enabled === false ? " off" : "") },
      el("div", { class: "cle-row" }, color, el("b", {}, `${i + 1}`), name, on,
        btn("↑", "Move up (prompt order)", () => this.move(i, -1)), btn("↓", "Move down", () => this.move(i, 1)), btn("✕", "Delete", () => this.delChar(i))),
      el("div", { class: "cle-row cle-small" }, "x", num("x1", "left x1"), num("x2", "right x2"), "y", num("y1", "top y1"), num("y2", "bottom y2"),
        "weight", num("weight", "COUPLE weight (default 1.00)", 0.01, 10)),
      ta);
    card.addEventListener("pointerdown", () => this.select(i));
    return card;
  }

  select(i) {
    if (this.sel === i) return;
    this.sel = i;
    this.markSel();
    this.draw();
  }

  markSel() {
    (this.cards || []).forEach((c, j) => c.classList.toggle("sel", j === this.sel));
  }

  // ---------------------------------------------------------------- editing
  addChar(at) {
    this.pushUndo();
    const n = this.config.characters.length;
    let x1 = 0.35, y1 = 0.2, w = 0.3, h = 0.6;
    if (at) { x1 = clamp(q3(at.x - w / 2), 0, 1 - w); y1 = clamp(q3(at.y - h / 2), 0, 1 - h); }
    this.config.characters.push({ name: `Character ${n + 1}`, prompt: "", x1: q3(x1), x2: q3(x1 + w), y1: q3(y1), y2: q3(y1 + h), weight: 1,
      enabled: true, color: L.PALETTE[n % L.PALETTE.length] });
    this.sel = n;
    this.refresh(true, true);
  }

  dupChar() {
    const c = this.config.characters[this.sel];
    if (!c) return;
    this.pushUndo();
    const w = c.x2 - c.x1, h = c.y2 - c.y1, x1 = clamp(q3(c.x1 + 0.05), 0, q3(1 - w)), y1 = clamp(q3(c.y1 + 0.05), 0, q3(1 - h));
    const n = this.config.characters.length;
    this.config.characters.push({ ...c, name: `${c.name || "Character"} copy`, x1, x2: q3(x1 + w), y1, y2: q3(y1 + h), color: L.PALETTE[n % L.PALETTE.length] });
    this.sel = n;
    this.refresh(true, true);
  }

  delChar(i) {
    if (!this.config.characters[i]) return;
    this.pushUndo();
    this.config.characters.splice(i, 1);
    this.sel = -1;
    this.refresh(true, true);
  }

  move(i, d) {
    const j = i + d, cs = this.config.characters;
    if (j < 0 || j >= cs.length) return;
    this.pushUndo();
    [cs[i], cs[j]] = [cs[j], cs[i]];
    this.sel = j;
    this.refresh(true, true);
  }

  // ---------------------------------------------------------------- canvas geometry
  pt(e) {
    const r = this.canvas.getBoundingClientRect();
    return { x: clamp((e.clientX - r.left) / r.width, 0, 1), y: clamp((e.clientY - r.top) / r.height, 0, 1), r };
  }

  hitRegion(p) {
    const cs = this.config.characters;
    for (let i = cs.length - 1; i >= 0; i--) {
      const c = cs[i];
      if (c.enabled === false) continue;
      if (p.x >= c.x1 && p.x <= c.x2 && p.y >= c.y1 && p.y <= c.y2) return i;
    }
    return -1;
  }

  hitHandle(p) {
    const c = this.config.characters[this.sel];
    if (!c || c.enabled === false) return null;
    const tx = HANDLE / p.r.width, ty = HANDLE / p.r.height;
    const nearL = Math.abs(p.x - c.x1) <= tx, nearR = Math.abs(p.x - c.x2) <= tx;
    const nearT = Math.abs(p.y - c.y1) <= ty, nearB = Math.abs(p.y - c.y2) <= ty;
    const inX = p.x >= c.x1 - tx && p.x <= c.x2 + tx, inY = p.y >= c.y1 - ty && p.y <= c.y2 + ty;
    let h = "";
    if (nearT && inX) h += "n"; else if (nearB && inX) h += "s";
    if (nearL && inY) h += "w"; else if (nearR && inY) h += "e";
    return h || null;
  }

  onDown(e) {
    if (e.button !== 0) return;
    e.preventDefault();
    this.canvas.focus();
    const p = this.pt(e);
    let handle = this.hitHandle(p), i = this.sel;
    if (!handle) {
      i = this.hitRegion(p);
      this.select(i);
      if (i < 0) return;
    }
    const c = this.config.characters[i];
    this.drag = { i, handle, start: p, orig: { x1: c.x1, x2: c.x2, y1: c.y1, y2: c.y2 }, moved: false };
    this.canvas.setPointerCapture(e.pointerId);
  }

  onMove(e) {
    const p = this.pt(e);
    if (!this.drag) {
      const h = this.hitHandle(p);
      const cur = { n: "ns-resize", s: "ns-resize", e: "ew-resize", w: "ew-resize", ne: "nesw-resize", sw: "nesw-resize", nw: "nwse-resize", se: "nwse-resize" };
      this.canvas.style.cursor = h ? cur[h] : this.hitRegion(p) >= 0 ? "move" : "crosshair";
      return;
    }
    const d = this.drag, c = this.config.characters[d.i], o = d.orig;
    if (!d.moved) { this.pushUndo(); d.moved = true; }
    const step = this.snap ? 0.01 : 0.001;
    const sn = v => q3(Math.round(v / step) * step);
    const dx = p.x - d.start.x, dy = p.y - d.start.y;
    if (!d.handle) {
      const w = q3(o.x2 - o.x1), h = q3(o.y2 - o.y1);
      const x1 = clamp(sn(o.x1 + dx), 0, q3(1 - w)), y1 = clamp(sn(o.y1 + dy), 0, q3(1 - h));
      Object.assign(c, { x1, x2: q3(x1 + w), y1, y2: q3(y1 + h) });
    } else {
      if (d.handle.includes("w")) c.x1 = clamp(sn(o.x1 + dx), 0, q3(c.x2 - MIN_SIZE));
      if (d.handle.includes("e")) c.x2 = clamp(sn(o.x2 + dx), q3(c.x1 + MIN_SIZE), 1);
      if (d.handle.includes("n")) c.y1 = clamp(sn(o.y1 + dy), 0, q3(c.y2 - MIN_SIZE));
      if (d.handle.includes("s")) c.y2 = clamp(sn(o.y2 + dy), q3(c.y1 + MIN_SIZE), 1);
    }
    this.syncCard(d.i);
    if (!this.raf) this.raf = requestAnimationFrame(() => { this.raf = 0; this.refresh(false); });
  }

  onUp(e) {
    if (!this.drag) return;
    try { this.canvas.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    const moved = this.drag.moved;
    this.drag = null;
    if (moved) this.refresh(true);
  }

  syncCard(i) {
    const card = this.cards?.[i], c = this.config.characters[i];
    if (!card) return;
    const ins = card.querySelectorAll("input.cle-num");
    ["x1", "x2", "y1", "y2"].forEach((k, j) => { if (ins[j]) ins[j].value = L.fmtQ(L.quantize(c[k])); });
  }

  // ---------------------------------------------------------------- output + drawing
  updateOutput() {
    const errs = L.validate(this.config);
    if (errs.length) {
      this.outTa.value = "";
      this.status.className = "cle-small cle-err";
      this.status.textContent = "Needs fixing:\n" + errs.join("\n");
    } else {
      this.outTa.value = L.generatePrompt(this.config);
      if (this.backendPrompt === null) { this.status.className = "cle-small"; this.status.textContent = "Prompt is valid. After a run, the prompt the backend generated is checked here."; }
      else this.showBackendCheck();
    }
    const [W, H] = this.dims(), s = this.maps.stats, pct = v => (100 * v).toFixed(1);
    const c = this.config.characters[this.sel];
    const selInfo = c ? ` · selected ${c.name || ""}: ${Math.round((c.x2 - c.x1) * W)}×${Math.round((c.y2 - c.y1) * H)} px` : "";
    this.stats.innerHTML = "";
    this.stats.append(`Canvas ${W}×${H}, gutter ${this.gutter()} · anchored ${pct(s.anchored)}% (outside ${pct(s.outside)}% + gutters ${pct(s.gutter)}%) · overlap ${pct(s.overlap)}% (not anchored)${selInfo}`);
    if (s.anchored === 0 && !errs.length) this.stats.append(el("div", { class: "cle-warn" }, "Nothing to anchor: the boxes cover the whole canvas without touching (or the gutter is 0), so the result equals two-stage sampling without anchoring."));
  }

  showBackendCheck() {
    if (this.backendPrompt === null) return;
    const same = this.backendPrompt === this.outTa.value;
    this.status.className = "cle-small " + (same ? "cle-ok" : "cle-warn");
    this.status.textContent = same ? "✓ The prompt the backend generated in the last run matches the editor." : "The prompt has changed, or differs from the one the backend generated in the last run; run again to check.";
  }

  draw() {
    const cv = this.canvas;
    if (!cv || !this.maps) return;
    const [W, H] = this.dims();
    // Fit the canvas into the left column: full column width, but no taller than the height left over by the statistics
    // and the legend, so that nothing spills over the prompt area when the node is shorter than the content.
    const wrapW = cv.parentElement?.clientWidth || 402;
    let cssW = Math.max(40, wrapW - 2), cssH = Math.round(cssW * H / W);          // 2 = the canvas border
    const left = this.left;
    if (left && left.clientHeight > 0) {
      const gap = parseFloat(getComputedStyle(left).rowGap) || 0;
      const availH = Math.floor(left.clientHeight - this.stats.offsetHeight - this.legend.offsetHeight - 2 * gap - 2);
      if (cssH > availH) { cssH = Math.max(40, availH); cssW = Math.max(40, Math.round(cssH * W / H)); }
    }
    cssH = Math.max(40, cssH);
    cv.style.width = cssW + "px";
    cv.style.height = cssH + "px";
    const dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(cssW * dpr) || cv.height !== Math.round(cssH * dpr)) { cv.width = Math.round(cssW * dpr); cv.height = Math.round(cssH * dpr); }
    const g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, cssW, cssH);
    g.fillStyle = "#fff";
    g.fillRect(0, 0, cssW, cssH);
    const cs = this.config.characters;
    cs.forEach(c => {
      if (c.enabled === false) return;
      g.globalAlpha = 0.28;
      g.fillStyle = c.color || "#888";
      g.fillRect(c.x1 * cssW, c.y1 * cssH, (c.x2 - c.x1) * cssW, (c.y2 - c.y1) * cssH);
    });
    g.globalAlpha = 1;
    // anchoring maps at the 512x512 mask grid, stretched like the anchor node does
    const m = this.maps;
    if (!this.off) { this.off = document.createElement("canvas"); this.off.width = m.w; this.off.height = m.h; }
    const og = this.off.getContext("2d"), img = og.createImageData(m.w, m.h), px = img.data;
    for (let k = 0; k < m.w * m.h; k++) {
      let r = 0, gg = 0, b = 0, a = 0;
      if (m.gutter[k]) { r = 205; gg = 70; b = 60; a = 235; }
      else if (m.outside[k]) { const hatch = ((k % m.w) + Math.floor(k / m.w)) % 12 < 6; r = gg = b = hatch ? 160 : 180; a = 235; }
      else if (m.shared[k]) { r = 40; gg = 45; b = 60; a = 70; }
      px[4 * k] = r; px[4 * k + 1] = gg; px[4 * k + 2] = b; px[4 * k + 3] = a;
    }
    og.putImageData(img, 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(this.off, 0, 0, cssW, cssH);
    // frames, labels, handles
    g.font = "bold 12px system-ui,sans-serif";
    cs.forEach((c, i) => {
      if (c.enabled === false) return;
      const x = c.x1 * cssW, y = c.y1 * cssH, w = (c.x2 - c.x1) * cssW, h = (c.y2 - c.y1) * cssH, col = c.color || "#888";
      g.lineWidth = i === this.sel ? 3 : 2;
      g.strokeStyle = col;
      g.strokeRect(x + 1, y + 1, w - 2, h - 2);
      const label = `${i + 1} ${c.name || ""}`.trim(), tw = Math.min(g.measureText(label).width + 8, Math.max(w - 4, 18));
      g.fillStyle = col;
      g.fillRect(x + 2, y + 2, tw, 17);
      g.fillStyle = "#fff";
      g.save(); g.beginPath(); g.rect(x + 2, y + 2, tw, 17); g.clip();
      g.fillText(label, x + 6, y + 15);
      g.restore();
      if (i === this.sel) {
        g.fillStyle = "#fff"; g.strokeStyle = col; g.lineWidth = 1.5;
        for (const [hx, hy] of [[x, y], [x + w / 2, y], [x + w, y], [x, y + h / 2], [x + w, y + h / 2], [x, y + h], [x + w / 2, y + h], [x + w, y + h]]) {
          g.fillRect(hx - 4, hy - 4, 8, 8); g.strokeRect(hx - 4, hy - 4, 8, 8);
        }
      }
    });
  }

  setBackend(prompt) { this.backendPrompt = prompt; this.showBackendCheck(); }
  destroy() { this.ro?.disconnect(); }
}

function hideWidget(w) {
  w.hidden = true;
  if (w.options) w.options.hidden = true;
  w.computeSize = () => [0, -4];
  w.draw = () => {};
  w.type = "hidden";
  if (w.inputEl) w.inputEl.style.display = "none";
  if (w.element) w.element.style.display = "none";
}

app.registerExtension({
  name: "PromptControl.CoupleLayoutEditor",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData?.name !== NODE_TYPE) return;

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const r = onNodeCreated?.apply(this, arguments);
      const cw = this.widgets?.find(w => w.name === "layout_config");
      if (!cw) { console.error("[COUPLE Layout Editor] layout_config widget not found"); return r; }
      hideWidget(cw);
      const editor = new LayoutEditor(this, cw);
      this.__cle = editor;
      const dom = this.addDOMWidget("layout_editor", "div", editor.root, { serialize: false, hideOnZoom: false, getMinHeight: () => 560 });
      if (dom) dom.serialize = false;
      for (const name of ["width", "height", "gutter"]) {
        const w = this.widgets.find(x => x.name === name);
        if (!w) continue;
        const cb = w.callback;
        w.callback = function () { const res = cb?.apply(this, arguments); editor.refresh(false); return res; };
      }
      this.size = [Math.max(this.size?.[0] || 0, 1080), Math.max(this.size?.[1] || 0, 860)];
      return r;
    };

    const onWidgetChanged = nodeType.prototype.onWidgetChanged;
    nodeType.prototype.onWidgetChanged = function (name) {
      const r = onWidgetChanged?.apply(this, arguments);
      if (this.__cle && ["width", "height", "gutter"].includes(name)) this.__cle.refresh(false);
      return r;
    };

    const onConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const r = onConfigure?.apply(this, arguments);
      const ed = this.__cle;
      if (ed) {
        ed.config = ed.parseWidget();
        ed.undo = [];
        ed.btnUndo.disabled = true;
        ed.sel = -1;
        ed.renderList();
        ed.refresh(false);
      }
      return r;
    };

    const onExecuted = nodeType.prototype.onExecuted;
    nodeType.prototype.onExecuted = function (out) {
      const r = onExecuted?.apply(this, arguments);
      const p = out?.couple_prompt?.[0];
      if (this.__cle && typeof p === "string") this.__cle.setBackend(p);
      return r;
    };

    const onRemoved = nodeType.prototype.onRemoved;
    nodeType.prototype.onRemoved = function () {
      this.__cle?.destroy();
      return onRemoved?.apply(this, arguments);
    };
  },
});
