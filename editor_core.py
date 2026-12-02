"""COUPLE Layout Editor: configuration -> Prompt Control COUPLE prompt, plus the anchoring preview.

Pure Python + numpy (Pillow only for the preview labels), so it can be tested outside ComfyUI.

The editor never computes the anchoring itself for sampling. It only writes the COUPLE prompt; the COUPLE Layout
Anchor nodes of this pack read that prompt and anchor the area outside the regions plus the gutters.
The preview here uses the same, unmodified code as that node (couple_regions.py, layout.py, byte-identical to
comfyui-couple-layout-anchor v2.0.0) so that what the editor shows is what the anchor node will anchor.

Prompt format (the coordinate format of the example prompts):
    <global prompt>, COUPLE(x1 x2, y1 y2, w) <character 1>, COUPLE(x1 x2, y1 y2, w) <character 2>, ...
Coordinates are fractions of the canvas, written with 2 decimals, or 3 when needed (e.g. 0.143); weights are multiples of 0.01.
"""
from __future__ import annotations

import json
import math
import re

import numpy as np

try:  # inside ComfyUI (package import)
    from .couple_regions import UnsupportedCouplePrompt, _region_pixels, parse_couple_regions
    from .layout import describe_layout, layout_maps
except ImportError:  # tests / tools (plain import)
    from couple_regions import UnsupportedCouplePrompt, _region_pixels, parse_couple_regions
    from layout import describe_layout, layout_maps

CONFIG_VERSION = 1
PALETTE = ["#e74c3c", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6", "#e67e22", "#1abc9c", "#ec407a", "#8d6e63", "#7f8c8d"]
# Prompt Control functions that would change how the prompt is split or masked; the editor writes these itself.
FORBIDDEN = re.compile(r"\b(COUPLE|AND|MASK|IMASK|MASKW|MASK_SIZE|FEATHER|AREA|FILL)\b")
_WEIGHT_RE = re.compile(r":(-?\d\.?\d*)(![A-Za-z]+)?$")  # same as couple_regions._trailing_weight


class LayoutConfigError(ValueError):
    pass


def brackets_unpaired(s: str) -> bool:
    """True when [ and ] do not pair up. A COUPLE after an unclosed [ is rejected by the anchor node (prompt schedule)."""
    depth = 0
    for ch in s:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth < 0:
                return True
    return depth != 0


# ---------------------------------------------------------------- numbers and text
def quantize(v) -> int:
    """Value -> integer thousandths, round half up. Same arithmetic as layout_core.js (Math.floor(v * 1000 + 0.5))."""
    return math.floor(float(v) * 1000 + 0.5)


def fmt_q(q: int) -> str:
    """Integer thousandths -> '0.50' / '0.143' / '1.00' (2 decimals, 3 only when needed)."""
    if q < 0:
        raise LayoutConfigError("negative values are not allowed")
    ip, fp = divmod(q, 1000)
    return f"{ip}.{fp // 10:02d}" if fp % 10 == 0 else f"{ip}.{fp:03d}"


def clean_text(s) -> str:
    """Strip whitespace and trailing commas (the editor adds the separators)."""
    s = str(s or "").strip()
    while s.endswith(","):
        s = s[:-1].rstrip()
    return s


def default_config() -> dict:
    """The first example layout: two characters, boxes touching (left / right halves)."""
    return config_from_prompt(
        "2girls, simple background, white background, standing side by side, looking at viewer, "
        "COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), (standing on the left:1.2), red hair, green eyes, brown scarf, blue sweater), "
        "COUPLE(0.50 1.00, 0.00 1.00, 1.00) ((girlB:1.1), (standing on the right:1.2), blue hair, brown eyes, green scarf, red sweater)")


# ---------------------------------------------------------------- config <-> prompt
def _char_fields(c: dict, i: int):
    name = str(c.get("name") or f"Character {i + 1}")
    try:
        q = [quantize(c.get(k)) for k in ("x1", "x2", "y1", "y2")]
        qw = quantize(c.get("weight", 1.0))
    except (TypeError, ValueError) as e:
        raise LayoutConfigError(f"{name}: coordinates or weight are not numbers ({e})") from e
    return name, q, qw


def validate(config: dict) -> list[str]:
    """Return a list of problems (empty = valid). Same rules as layout_core.js validate()."""
    errs = []
    if not isinstance(config, dict):
        return ["the configuration is not a JSON object"]
    g = clean_text(config.get("global_prompt", ""))
    if FORBIDDEN.search(g):
        errs.append(f"global prompt: {FORBIDDEN.search(g).group(1)} is not allowed (the editor writes the region syntax)")
    m = _WEIGHT_RE.search(g)
    if m and float(m[1]) == 0:
        errs.append("global prompt: a weight of 0 is not supported by the anchor node")
    if brackets_unpaired(g):
        errs.append("global prompt: [ and ] must pair up (a prompt schedule has to open and close inside one prompt; COUPLE regions cannot be scheduled)")
    chars = config.get("characters") or []
    enabled = [c for c in chars if isinstance(c, dict) and c.get("enabled", True)]
    if not enabled:
        errs.append("at least one enabled character is needed")
    for i, c in enumerate(chars):
        if not isinstance(c, dict) or not c.get("enabled", True):
            continue
        try:
            name, (x1, x2, y1, y2), qw = _char_fields(c, i)
        except LayoutConfigError as e:
            errs.append(str(e))
            continue
        p = clean_text(c.get("prompt", ""))
        if not p:
            errs.append(f"{name}: the prompt is empty")
        elif FORBIDDEN.search(p):
            errs.append(f"{name}: {FORBIDDEN.search(p).group(1)} is not allowed in the prompt (the editor writes the region syntax)")
        else:
            m = _WEIGHT_RE.search(p)
            if m and float(m[1]) == 0:
                errs.append(f"{name}: the prompt ends with weight 0, so Prompt Control would skip this region")
        if p and brackets_unpaired(p):
            errs.append(f"{name}: [ and ] must pair up in the prompt (a prompt schedule has to open and close inside this character's prompt)")
        if not (0 <= x1 < x2 <= 1000):
            errs.append(f"{name}: horizontal range must satisfy 0 ≤ x1 < x2 ≤ 1 (now {x1 / 1000:g}–{x2 / 1000:g})")
        if not (0 <= y1 < y2 <= 1000):
            errs.append(f"{name}: vertical range must satisfy 0 ≤ y1 < y2 ≤ 1 (now {y1 / 1000:g}–{y2 / 1000:g})")
        if qw <= 0:
            errs.append(f"{name}: the weight must be greater than 0")
        elif qw % 10:
            errs.append(f"{name}: the weight must be a multiple of 0.01 (Prompt Control reads COUPLE weights to 2 decimals)")
    return errs


def generate_prompt(config: dict) -> str:
    errs = validate(config)
    if errs:
        raise LayoutConfigError("; ".join(errs))
    parts = []
    g = clean_text(config.get("global_prompt", ""))
    if g:
        parts.append(g)
    for i, c in enumerate(config.get("characters") or []):
        if not c.get("enabled", True):
            continue
        _, (x1, x2, y1, y2), qw = _char_fields(c, i)
        parts.append(f"COUPLE({fmt_q(x1)} {fmt_q(x2)}, {fmt_q(y1)} {fmt_q(y2)}, {fmt_q(qw)}) {clean_text(c['prompt'])}")
    return ", ".join(parts)


_COUPLE_RE = re.compile(r"\bCOUPLE\(([^()]*)\)")


def config_from_prompt(text: str) -> dict:
    """Import a prompt written in the editor's format (global, COUPLE(x1 x2, y1 y2[, w]) prompt, ...).
    Same rules as layout_core.js configFromPrompt(). Raises LayoutConfigError for anything else."""
    text = str(text or "")
    if re.search(r"\b(AND|MASK|IMASK|MASKW|MASK_SIZE|FEATHER|AREA|FILL)\b", text) or re.search(r"\bCOUPLE\s+MASK\b", text):
        raise LayoutConfigError("only COUPLE(x1 x2, y1 y2, weight) can be imported; AND, MASK, FEATHER, FILL, MASK_SIZE etc. are not supported")
    ms = list(_COUPLE_RE.finditer(text))
    if not ms:
        raise LayoutConfigError("the prompt contains no COUPLE(x1 x2, y1 y2, weight)")
    if re.search(r"\bCOUPLE\b(?!\()", text):
        raise LayoutConfigError("COUPLE must be followed directly by its coordinates, e.g. COUPLE(0.00 0.50, 0.00 1.00, 1.00)")
    chars = []
    for i, m in enumerate(ms):
        args = [a.strip() for a in m.group(1).split(",")]
        if len(args) > 3:
            raise LayoutConfigError(f"COUPLE #{i + 1}: only x1 x2, y1 y2 and an optional weight are supported; extra arguments are not: {m.group(0)}")
        try:
            xs = [float(v) for v in args[0].split()]
            ys = [float(v) for v in args[1].split()] if len(args) > 1 and args[1] else [0.0, 1.0]
            w = float(args[2]) if len(args) > 2 and args[2] else 1.0
        except (ValueError, IndexError) as e:
            raise LayoutConfigError(f"COUPLE #{i + 1}: cannot read the coordinates: {m.group(0)}") from e
        if len(xs) != 2 or len(ys) != 2:
            raise LayoutConfigError(f"COUPLE #{i + 1}: x1 x2, y1 y2 are needed: {m.group(0)}")
        if any(v > 1 for v in xs + ys):
            raise LayoutConfigError(f"COUPLE #{i + 1} uses pixel coordinates; the editor supports only fractions 0–1")
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        chars.append({"name": f"Character {i + 1}", "prompt": clean_text(text[m.end():end]), "x1": quantize(xs[0]) / 1000,
                      "x2": quantize(xs[1]) / 1000, "y1": quantize(ys[0]) / 1000, "y2": quantize(ys[1]) / 1000,
                      "weight": quantize(w) / 1000, "enabled": True, "color": PALETTE[i % len(PALETTE)]})
    return {"version": CONFIG_VERSION, "global_prompt": clean_text(text[:ms[0].start()]), "characters": chars}


def load_config(s: str) -> dict:
    try:
        cfg = json.loads(s) if str(s or "").strip() else default_config()
    except json.JSONDecodeError as e:
        raise LayoutConfigError(f"layout_config is not valid JSON: {e}") from e
    if not isinstance(cfg, dict):
        raise LayoutConfigError("layout_config is not a JSON object")
    return cfg


# ---------------------------------------------------------------- anchoring maps (same code as the anchor node)
def analyse(config: dict, gutter: float):
    """Generate the prompt, read it back with the anchor node's parser and compute its anchoring maps.
    Returns dict(prompt, regions, mask_size, outside, gutter_map, shared, lines, anchored_fraction)."""
    prompt = generate_prompt(config)
    try:
        regions, mask_size = parse_couple_regions(prompt)
    except UnsupportedCouplePrompt as e:
        raise LayoutConfigError(f"the anchor node cannot read the generated prompt: {e}") from e
    enabled = [c for c in config.get("characters") or [] if c.get("enabled", True)]
    if len(regions) != len(enabled):
        raise LayoutConfigError(f"the anchor node reads {len(regions)} regions but the editor has {len(enabled)} enabled characters; check the character prompts")
    for r, c in zip(regions, enabled):
        want = tuple(quantize(c[k]) for k in ("x1", "x2", "y1", "y2"))
        got = tuple(quantize(v) for v in (*r["x"], *r["y"]))
        if want != got or r["full"]:
            raise LayoutConfigError(f"regions read back differ: editor {want}, anchor node {got}")
        if quantize(r["value"]) != quantize(c.get("weight", 1.0)):
            raise LayoutConfigError(f"weights read back differ: editor {c.get('weight', 1.0)}, anchor node {r['value']}")
    outside, gut, shared = layout_maps(regions, mask_size, gutter)
    lines, frac = describe_layout(regions, mask_size, gutter)
    return dict(prompt=prompt, regions=regions, mask_size=mask_size, outside=outside, gutter_map=gut, shared=shared,
                lines=lines, anchored_fraction=frac)


def stats(a: dict) -> dict:
    o, g, s = a["outside"], a["gutter_map"], a["shared"]
    return {"outside": float(o.mean()), "gutter": float(g.mean()), "anchored": float((o | g).mean()), "overlap": float(s.mean())}


# ---------------------------------------------------------------- preview image
def _hex(c, default=(128, 128, 128)):
    try:
        c = str(c).lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError):
        return default


def render_preview(config: dict, a: dict, width: int, height: int, max_side: int = 768) -> np.ndarray:
    """uint8 (H, W, 3): white = free, regions tinted with their colour, grey hatched = anchored outside area,
    red = anchored gutters, darker tint = overlap (never anchored). Region frames and numbers on top."""
    s = max_side / max(width, height)
    W, H = max(1, int(round(width * s))), max(1, int(round(height * s)))
    mw, mh = a["mask_size"]
    iy = (np.arange(H) * mh) // H
    ix = (np.arange(W) * mw) // W
    pick = lambda m: m[iy][:, ix]
    img = np.full((H, W, 3), 255.0, dtype=np.float32)
    enabled = [c for c in config.get("characters") or [] if c.get("enabled", True)]
    for r, c in zip(a["regions"], enabled):
        (xa, xb), (ya, yb) = _region_pixels(r, a["mask_size"])
        m = np.zeros((mh, mw), dtype=bool)
        m[ya:yb, xa:xb] = True
        tint = np.array(_hex(c.get("color")), dtype=np.float32)
        mm = pick(m)
        img[mm] = img[mm] * 0.72 + tint * 0.28
    shared = pick(a["shared"])
    img[shared] *= 0.82
    outside = pick(a["outside"])
    yy, xx = np.mgrid[0:H, 0:W]
    hatch = ((xx + yy) // 6) % 2 == 0
    img[outside] = np.where(hatch[outside][:, None], [150, 150, 150], [175, 175, 175])
    gut = pick(a["gutter_map"])
    img[gut] = [205, 70, 60]
    out = img.clip(0, 255).astype(np.uint8)
    try:
        from PIL import Image, ImageDraw
        im = Image.fromarray(out)
        d = ImageDraw.Draw(im)
        for i, (r, c) in enumerate(zip(a["regions"], enabled)):
            x1, x2 = r["x"]
            y1, y2 = r["y"]
            box = [x1 * W, y1 * H, x2 * W - 1, y2 * H - 1]
            col = _hex(c.get("color"))
            d.rectangle(box, outline=col, width=3)
            d.rectangle([box[0] + 3, box[1] + 3, box[0] + 22, box[1] + 19], fill=col)
            d.text((box[0] + 8, box[1] + 5), str(i + 1), fill=(255, 255, 255))
        out = np.asarray(im)
    except ImportError:
        pass
    return out
