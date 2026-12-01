"""Random configurations: layout_core.js and editor_core.py must give the same validation messages, the same prompt,
the same anchoring maps (bit for bit, compared with the anchor node's own code) and the same stats; every configuration the
editor accepts must be read by the anchor node's parser with the same regions and weights.
Run: python -I tests/test_parity.py   (needs node on PATH)"""
import hashlib, json, os, random, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import editor_core as E

def rnd_cfg(rng):
    n = rng.randint(1, 7)
    chars = []
    for i in range(n):
        mode = rng.random()
        if mode < 0.25:      # strips touching side by side (like A/B)
            x1, x2 = i / n, (i + 1) / n; y1, y2 = 0.0, 1.0
        elif mode < 0.4:     # stacked vertically
            x1, x2 = 0.0, 1.0; y1, y2 = i / n, (i + 1) / n
        else:
            a, b = sorted(rng.sample(range(0, 1001), 2)); c, d = sorted(rng.sample(range(0, 1001), 2))
            x1, x2, y1, y2 = a / 1000, b / 1000, c / 1000, d / 1000
        if rng.random() < 0.05: x2 = x1      # invalid
        if rng.random() < 0.15: x1 = round(x1 + rng.uniform(-0.0004, 0.0004), 6)  # 4+ decimals
        w = rng.choice([1.0, 1.0, 1.0, 0.8, 1.25, 0.0 if rng.random() < 0.05 else 1.5])
        if rng.random() < 0.06: w = rng.choice([0.001, 0.005, 0.01, 0.125, 0.995])   # sub-0.01 steps: rejected
        p = rng.choice(["((girlA:1.1), red hair, blue sweater)", "red hair, green eyes,", "  1girl, (smile:1.2)  ", "",
                        "solo:0", "girl AND boy", "x COUPLE y", "[girl:boy:0.5], red hair", "red [hair", "a ] b [c]",
                        "girl:other:0.5]"] if rng.random() < 0.2 else
                       ["((girlA:1.1), red hair, blue sweater)", "1girl, long hair, (red dress:1.2),", "(girlB:1.1), short hair"])
        chars.append({"name": f"Character {i + 1}", "prompt": p, "x1": x1, "x2": x2, "y1": y1, "y2": y2, "weight": w,
                      "enabled": rng.random() > 0.08, "color": E.PALETTE[i % 10]})
    g = rng.choice(["2girls, simple background, white background, looking at viewer,", "", "masterpiece, best quality",
                    "bad AND global" if rng.random() < 0.1 else "3girls, outdoors", "[day:night:0.5] sky", "base ["])
    return {"version": 1, "global_prompt": g, "characters": chars}

def main(n=400, seed=7):
    rng = random.Random(seed)
    cases = [{"config": rnd_cfg(rng), "gutter": rng.choice([0.0, 0.005, 0.015, 0.03, 0.03, 0.05, 0.1, 0.2, 0.0371])} for _ in range(n)]
    with tempfile.TemporaryDirectory() as td:
        ci, co = os.path.join(td, "c.json"), os.path.join(td, "o.json")
        json.dump(cases, open(ci, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run(["node", os.path.join(HERE, "parity_js.mjs"), ci, co], check=True)
        js = json.load(open(co, encoding="utf-8"))
    bad, valid = 0, 0
    for k, (case, j) in enumerate(zip(cases, js)):
        cfg, g = case["config"], case["gutter"]
        errs = E.validate(cfg)
        ok = errs == j["errors"]
        if not errs:
            valid += 1
            try:   # whatever the editor accepts must be read by the anchor node with the same regions and weights
                a = E.analyse(cfg, g)
            except E.LayoutConfigError as e:
                bad += 1
                print("BACKEND REJECTS a configuration the editor accepts, case", k, e)
                continue
            sha = lambda m: hashlib.sha256(m.astype(np.uint8).tobytes()).hexdigest()
            st = E.stats(a)
            ok &= a["prompt"] == j["prompt"]
            ok &= [sha(a["outside"]), sha(a["gutter_map"]), sha(a["shared"])] == j["maps"]
            ok &= all(abs(st[x] - j["stats"][x]) < 1e-12 for x in st)
            ok &= j["roundtrip"] and E.generate_prompt(E.config_from_prompt(a["prompt"])) == a["prompt"]
        if not ok:
            bad += 1
            if bad <= 5:
                print("MISMATCH case", k, json.dumps(case, ensure_ascii=False)[:400], "\n py errs", errs, "\n js", json.dumps(j, ensure_ascii=False)[:400])
    print(f"{n} cases ({valid} valid): {n - bad} identical, {bad} mismatches")
    return bad == 0

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
