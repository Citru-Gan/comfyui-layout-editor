"""Background-plate anchor against the ComfyUI core nodes it replaces.

For the prompts in tests/fixtures/prompts, several canvas sizes and gutters, PC: COUPLE Layout Anchor (Background Plate)
must return exactly what this chain of nodes returns:
  PC: COUPLE Layout Anchor (v2) free_mask -> InvertMask -> LatentCompositeMasked(destination = canvas, source = plate,
  x 0, y 0, resize_source off) -> SetLatentNoiseMask(mask = free_mask)
Also checks that the canvas latent is not modified and that a plate of the wrong size or channel count is rejected.

Needs torch and ComfyUI. Run it with ComfyUI's own Python and give the ComfyUI folder (the one that holds nodes.py):
  python -B tests/test_plate.py <ComfyUI folder>
Without the folder argument it prints SKIP and exits 0."""
import contextlib
import importlib.util
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
res = []


def check(name, ok):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def first(out):
    """First output of a node call: a tuple (classic nodes) or an IO.NodeOutput (new-style nodes)."""
    return out.result[0] if hasattr(out, "result") else out[0]


def load_pack():
    """Same calls as ComfyUI's load_custom_node for a folder: spec from <folder>/__init__.py, module name = folder name."""
    name = os.path.basename(ROOT)
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main(comfy):
    sys.path.insert(0, comfy)
    import torch
    import nodes as core
    from comfy_extras.nodes_mask import InvertMask, LatentCompositeMasked

    pack = load_pack()
    V2 = pack.NODE_CLASS_MAPPINGS["CoupleLayoutAnchorV2"]
    Plate = pack.NODE_CLASS_MAPPINGS["CoupleLayoutAnchorPlate"]
    check("the pack registers PC: COUPLE Layout Anchor (Background Plate)",
          pack.NODE_DISPLAY_NAME_MAPPINGS.get("CoupleLayoutAnchorPlate") == "PC: COUPLE Layout Anchor (Background Plate)")

    class NoVAE:  # the v2 free_mask does not depend on the VAE; its colour latent is not compared
        def encode(self, img):
            return torch.zeros([1, 4, img.shape[1] // 8, img.shape[2] // 8])

    pdir = os.path.join(HERE, "fixtures", "prompts")
    prompts = {f[:-4]: open(os.path.join(pdir, f), encoding="utf-8").read().strip() for f in sorted(os.listdir(pdir)) if f.endswith(".txt")}
    gen = torch.Generator().manual_seed(7)
    n, bad = 0, []
    for key, text in prompts.items():
        for (W, H) in ((1024, 1024), (832, 1216), (1216, 832)):
            for gutter in (0.0, 0.03, 0.1):
                for batch in (1, 2):
                    canvas = torch.zeros([batch, 4, H // 8, W // 8])
                    plate = torch.randn([1, 4, H // 8, W // 8], generator=gen)
                    keep = canvas.clone()
                    cdict = {"samples": canvas, "batch_index": [0, 1]} if batch == 2 else {"samples": canvas}   # other keys are kept
                    with contextlib.redirect_stdout(io.StringIO()):   # the anchor nodes print the layout of every case
                        free = V2().anchor(cdict, NoVAE(), text, 0xFFFFFF, gutter)[1]
                        inv = first(InvertMask.execute(free))
                        comp = first(LatentCompositeMasked.execute(cdict, {"samples": plate}, 0, 0, False, inv))
                        ref = first(core.SetLatentNoiseMask().set_mask(comp, free))
                        out, free2 = Plate().anchor(cdict, {"samples": plate}, text, gutter)
                    ok = (set(out) == set(ref) and all(out[k] == ref[k] for k in out if k not in ("samples", "noise_mask"))
                          and torch.equal(out["samples"], ref["samples"])
                          and torch.equal(out["noise_mask"], ref["noise_mask"]) and torch.equal(free2, free)
                          and torch.equal(canvas, keep))
                    n += 1
                    if not ok:
                        bad.append((key, W, H, gutter, batch))
    check(f"{n} cases: latent, noise mask and free_mask equal the core-node chain; the canvas is not modified", not bad)
    for b in bad[:5]:
        print("    differs:", b)

    text = prompts[sorted(prompts)[0]]

    def raises(fn, words):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn()
        except ValueError as e:
            return words in str(e)
        return False

    canvas = {"samples": torch.zeros([1, 4, 128, 128])}
    check("a plate of another size is rejected",
          raises(lambda: Plate().anchor(canvas, {"samples": torch.zeros([1, 4, 104, 128])}, text, 0.03), "make the plate at the canvas size"))
    check("a plate with another channel count is rejected",
          raises(lambda: Plate().anchor(canvas, {"samples": torch.zeros([1, 16, 128, 128])}, text, 0.03), "same model"))
    check("a prompt without COUPLE regions is rejected",
          raises(lambda: Plate().anchor(canvas, {"samples": torch.zeros([1, 4, 128, 128])}, "2girls", 0.03), "No COUPLE regions"))
    print(f"\n{sum(res)}/{len(res)} passed")
    return all(res)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("SKIP: give the ComfyUI folder and run with ComfyUI's Python (needs torch), e.g. python -B tests/test_plate.py ../..")
        sys.exit(0)
    sys.exit(0 if main(os.path.abspath(sys.argv[1])) else 1)
