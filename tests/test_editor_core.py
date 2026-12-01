"""Tests for the COUPLE Layout Editor (no ComfyUI needed; torch is stubbed for the node smoke test).
Run: python -I tests/test_editor_core.py"""
import hashlib
import json
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
import numpy as np  # noqa: E402
import editor_core as E  # noqa: E402
from layout import build_free_mask  # noqa: E402

# copied byte-for-byte from comfyui-couple-layout-anchor v2.0.0 (the node used for every thesis result)
VENDORED = {"couple_regions.py": "ea3065a193044e28fb57d258b88c547b989744b14752a779fd05eb7546c76dd2",
            "layout.py": "ca77d3044176d88201586876e74cf51e972f8830cca8ae5553697811920e642a"}
# the COUPLE prompts published with the thesis (comfyui-layout-anchoring, 5_inputs_and_records/experiment_configuration.md)
REF_PROMPTS = os.path.join(HERE, "fixtures", "prompts")
PUBLISHED_TEXT_SHA256 = {
    "A_WAI_COUPLE.txt": "f50c144a5b538d9efadac105166956a1881074c74a701b78e5c73b048b18b97a",
    "B5_WAI_COUPLE.txt": "5823f7d46315c5078e0c0d6f78b4842730e8f8b037d848df508d4ec4b054d2b9",
    "B7_WAI_COUPLE.txt": "7e989ea6301aaafd74c6f436e16da924f7b8cdf0e9178a8816fea1c630664cb1",
    "C1_WAI_COUPLE.txt": "b356456108c5cbc7162fc379f86c90a879c9dd49f84613261282e3012329d033",
    "C2_25_WAI_COUPLE.txt": "965da0c1ee659b45e422b22973b0d86e9d1056b1cb8a2a170a266cdadc6389e2",
    "C2_50_WAI_COUPLE.txt": "2a487d519537d03bb5515e43cc9cc2408904f1fbefff9cbdcdab99fd445412cb",
    "C2_75_WAI_COUPLE.txt": "e3e4acb21ec394aa7de164b72ce2d514203d9e680b4407ce662186be3c30893d",
}
results = []


def check(name, ok):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def js_presets():
    s = open(os.path.join(PKG, "web", "js", "layout_core.js"), encoding="utf-8").read()
    block = s[s.index("export const PRESETS"):]
    return {k: json.loads(v) for k, v in re.findall(r'^\s*"([^"]+)":\s*("(?:[^"\\]|\\.)*"),?$', block, flags=re.M)}


def main():
    for f, h in VENDORED.items():
        check(f"{f} is identical to comfyui-couple-layout-anchor v2.0.0", hashlib.sha256(open(os.path.join(PKG, f), "rb").read()).hexdigest() == h)

    # thesis prompts: import -> generate gives the same bytes; JS presets are exactly these prompts
    refs = {}
    if os.path.isdir(REF_PROMPTS):
        refs = {f: open(os.path.join(REF_PROMPTS, f), encoding="utf-8").read() for f in sorted(os.listdir(REF_PROMPTS))}
    for f, h in PUBLISHED_TEXT_SHA256.items():
        check(f"fixture {f} is the published prompt (text SHA-256)", hashlib.sha256(refs.get(f, "").encode("utf-8")).hexdigest() == h)
    presets = js_presets()
    check("layout_core.js has 7 thesis presets", len(presets) == 7)
    if refs:
        check("every JS preset is verbatim one of the thesis prompts", sorted(presets.values()) == sorted(refs.values()))
    for name, p in {**refs, **presets}.items():
        cfg = E.config_from_prompt(p)
        check(f"round trip is byte-identical: {name}", E.generate_prompt(cfg) == p)
    a_final = "2girls, simple background, white background, standing side by side, looking at viewer, COUPLE(0.00 0.50, 0.00 1.00, 1.00) ((girlA:1.1), (standing on the left:1.2), red hair, green eyes, brown scarf, blue sweater), COUPLE(0.50 1.00, 0.00 1.00, 1.00) ((girlB:1.1), (standing on the right:1.2), blue hair, brown eyes, green scarf, red sweater)"
    check("default configuration writes the thesis experiment A prompt", E.generate_prompt(E.default_config()) == a_final == refs.get("A_WAI_COUPLE.txt"))

    # number formatting
    check("coordinates: 2 decimals, 3 only when needed", [E.fmt_q(E.quantize(v)) for v in (0, 0.5, 1, 0.143, 0.375, 0.1, 0.0625)]
          == ["0.00", "0.50", "1.00", "0.143", "0.375", "0.10", "0.063"])
    check("trailing commas and spaces are removed", E.clean_text("  red hair, ,  ") == "red hair")

    # anchored areas of the thesis layouts (same numbers as the thesis final workflows)
    want = {"A": 0.03125, "B5": 0.125, "B7": 0.1875, "C1": 0.7002, "C2_25": 0.125, "C2_50": 0.25, "C2_75": 0.375}
    for f, p in refs.items():
        key = f.split("_WAI")[0]
        st = E.stats(E.analyse(E.config_from_prompt(p), 0.03))
        check(f"anchored fraction {key} = {want[key]}", abs(st["anchored"] - want[key]) < 6e-5)

    # the editor's maps are the anchor node's maps
    rng = np.random.default_rng(1)
    same = True
    for _ in range(60):
        n = int(rng.integers(1, 6))
        chars = []
        for i in range(n):
            x = np.sort(rng.integers(0, 1001, 2)); y = np.sort(rng.integers(0, 1001, 2))
            if x[0] == x[1] or y[0] == y[1]:
                continue
            chars.append({"prompt": "1girl", "x1": x[0] / 1000, "x2": x[1] / 1000, "y1": y[0] / 1000, "y2": y[1] / 1000, "weight": 1})
        if not chars:
            continue
        cfg = {"global_prompt": "test", "characters": chars}
        g = float(rng.choice([0, 0.015, 0.03, 0.1]))
        a = E.analyse(cfg, g)
        free = build_free_mask(a["regions"], a["mask_size"], (128, 96), g)
        mw, mh = a["mask_size"]
        iy = (np.arange(128) * mh) // 128
        ix = (np.arange(96) * mw) // 96
        same &= np.array_equal(free == 0, (a["outside"] | a["gutter_map"])[iy][:, ix])
    check("editor anchoring map == COUPLE Layout Anchor (v2) build_free_mask on 60 random layouts", same)

    # validation
    bad = {"global_prompt": "x AND y", "characters": [{"name": "A", "prompt": "", "x1": 0.5, "x2": 0.4, "y1": 0, "y2": 1, "weight": 0},
                                                       {"name": "B", "prompt": "red FEATHER(5)", "x1": 0, "x2": 1, "y1": 0, "y2": 1},
                                                       {"name": "C", "prompt": "solo:0", "x1": 0, "x2": 1, "y1": 0, "y2": 1}]}
    errs = E.validate(bad)
    check("validation reports forbidden syntax, empty prompt, bad ranges, zero weights", len(errs) == 6 and any("AND" in e for e in errs)
          and any("FEATHER" in e for e in errs) and any("empty" in e for e in errs) and any("horizontal" in e for e in errs))
    check("no enabled character is an error", E.validate({"global_prompt": "x", "characters": [{"prompt": "a", "x1": 0, "x2": 1, "y1": 0, "y2": 1,
                                                                                                 "enabled": False}]}) == ["at least one enabled character is needed"])
    for t in ("a AND b", "COUPLE MASK(0 1, 0 1) a", "x, COUPLE(0 512, 0 512) a", "MASK_SIZE(512,512) COUPLE(0 1) a", "no regions", "COUPLE a",
              "base, COUPLE(0 0.5, 0 1, 1, subtract) girl"):
        try:
            E.config_from_prompt(t)
            check(f"import rejects: {t}", False)
        except E.LayoutConfigError:
            check(f"import rejects: {t}", True)
    cfg = E.config_from_prompt("solo, COUPLE(0.2 0.8) 1girl")
    check("import fills a missing y range (0-1) and weight (1)", E.generate_prompt(cfg) == "solo, COUPLE(0.20 0.80, 0.00 1.00, 1.00) 1girl")

    # what the editor accepts, the anchor node reads the same way (weights to 2 decimals, no COUPLE inside a schedule)
    def two(g, p1, w1=1.0):
        return {"version": 1, "global_prompt": g, "characters": [
            {"name": "A", "prompt": p1, "x1": 0, "x2": 0.5, "y1": 0, "y2": 1, "weight": w1},
            {"name": "B", "prompt": "boy", "x1": 0.5, "x2": 1, "y1": 0, "y2": 1, "weight": 1.0}]}
    for w in (0.001, 0.005, 0.125):
        errs = E.validate(two("base", "girl", w))
        check(f"weight {w} is rejected (Prompt Control reads 2 decimals)", len(errs) == 1 and "multiple of 0.01" in errs[0])
    check("weight 0.01 is accepted and read back as 0.01", E.analyse(two("base", "girl", 0.01), 0.03)["regions"][0]["value"] == 0.01)
    for g, p1 in (("base [", "girl:other:0.5]"), ("base ]", "girl"), ("base", "red [hair")):
        errs = E.validate(two(g, p1))
        check(f"unpaired [ ] is rejected: {g!r} / {p1!r}", errs and all("must pair up" in e for e in errs))
    ok = E.analyse(two("[day:night:0.5] sky", "[girl:boy:0.5], red hair"), 0.03)
    check("a schedule that opens and closes inside one prompt is accepted by editor and anchor node", len(ok["regions"]) == 2)

    # preview
    a = E.analyse(E.config_from_prompt(refs.get("C1_WAI_COUPLE.txt", a_final)), 0.03)
    img = E.render_preview(E.config_from_prompt(refs.get("C1_WAI_COUPLE.txt", a_final)), a, 1216, 832)
    check("preview keeps the canvas aspect (1216x832 -> 768x525)", img.shape == (525, 768, 3) and img.dtype == np.uint8)

    # node smoke test with a torch stub
    torch = types.ModuleType("torch")

    class T:
        def __init__(self, a): self.a = a
        def unsqueeze(self, d): return T(np.expand_dims(self.a, d))
    torch.from_numpy = T
    sys.modules["torch"] = torch
    pkg = types.ModuleType("cle")
    pkg.__path__ = [PKG]
    sys.modules["cle"] = pkg
    import importlib
    nodes = importlib.import_module("cle.nodes_editor")
    out = nodes.CoupleLayoutEditor().build(nodes.DEFAULT_CONFIG, 1024, 1024, 0.03)
    check("node returns prompt, width, height, gutter, preview and the UI check value",
          out["result"][0] == a_final and out["result"][1:4] == (1024, 1024, 0.03) and out["result"][4].a.shape == (1, 768, 768, 3)
          and out["ui"]["couple_prompt"] == [a_final])
    try:
        nodes.CoupleLayoutEditor().build(json.dumps(bad, ensure_ascii=False), 1024, 1024, 0.03)
        check("node raises a readable error for an invalid layout", False)
    except ValueError as e:
        check("node raises a readable error for an invalid layout", "[COUPLE Layout Editor]" in str(e))
    print(f"{sum(results)}/{len(results)} checks passed")
    return all(results)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
