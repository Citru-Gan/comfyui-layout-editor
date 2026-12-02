"""Package checks without ComfyUI (torch and comfy_extras are stubbed). Needs Python 3.10+, numpy and Pillow.
  * the anchor and colour modules are the released files of comfyui-couple-layout-anchor 2.0.0 and
    comfyui-couple-bgcolour 2.1.0 (SHA-256), and the editor uses the same region code;
  * the folder imports the way ComfyUI loads a custom-node folder and registers exactly the five nodes;
  * the editor's JavaScript is where WEB_DIRECTORY points;
  * the example workflows use only ComfyUI core, Prompt Control and this pack, their links are consistent, and the prompt
    copies on the linked text inputs equal what the editor writes.
Run: python -B tests/test_package.py"""
import hashlib
import importlib.util
import json
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RELEASED = {  # file in this pack -> SHA-256 of the released file it must equal
    "nodes_anchor.py": "7d36ea387601d6d4aa83b451e88b2c7c5236773b146207f0d9c8d231e5533ae9",     # comfyui-couple-layout-anchor 2.0.0 nodes.py
    "couple_regions.py": "ea3065a193044e28fb57d258b88c547b989744b14752a779fd05eb7546c76dd2",   # comfyui-couple-layout-anchor 2.0.0
    "layout.py": "ca77d3044176d88201586876e74cf51e972f8830cca8ae5553697811920e642a",           # comfyui-couple-layout-anchor 2.0.0
    "nodes_bgcolour.py": "c8b1e0071481200c72f21f7ae1cc98035506d1a2e90293b9d0f8fceff9c4c146",   # comfyui-couple-bgcolour 2.1.0 nodes.py
    "bgcolour.py": "305404399329d11217a9d55a9ba4157c3e7f5e70b45fcd8132c873c37c52f46d",         # comfyui-couple-bgcolour 2.1.0
}
NODES = {"CoupleLayoutEditor": "PC: COUPLE Layout Editor",
         "CoupleLayoutAnchorV2": "PC: COUPLE Layout Anchor (v2)",
         "CoupleLayoutReleaseV2": "PC: COUPLE Layout Release (v2)",
         "BackgroundColourEstimateV21": "PC: Background Colour Estimate (v2.1)",
         "CoupleLayoutAnchorPlate": "PC: COUPLE Layout Anchor (Background Plate)"}
ANCHORS = {"CoupleLayoutAnchorV2", "CoupleLayoutAnchorPlate"}
CORE = {"CheckpointLoaderSimple", "EmptyLatentImage", "KSamplerAdvanced", "VAEDecode", "SaveImage", "PreviewImage", "MaskToImage",
        "PrimitiveNode", "MarkdownNote", "Reroute"}
PROMPT_CONTROL = {"PCLazyTextEncode", "PCLazyLoraLoader"}
ABS_PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/home/|/mnt/|/Users/|/tmp/")
res = []


def check(name, ok):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def stub_modules():
    torch = types.ModuleType("torch")
    torch.from_numpy = lambda a: a
    sys.modules.setdefault("torch", torch)
    ce = types.ModuleType("comfy_extras")
    nm = types.ModuleType("comfy_extras.nodes_mask")
    nm.composite = lambda *a, **k: None
    ce.nodes_mask = nm
    sys.modules.setdefault("comfy_extras", ce)
    sys.modules.setdefault("comfy_extras.nodes_mask", nm)


def load_like_comfyui():
    """Same calls as ComfyUI's load_custom_node for a folder: spec from <folder>/__init__.py, module name = folder name."""
    name = os.path.basename(ROOT)
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    for f, h in RELEASED.items():
        check(f"{f} is the released file", hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest() == h)

    stub_modules()
    mod = load_like_comfyui()
    check("the package registers exactly the five nodes", set(mod.NODE_CLASS_MAPPINGS) == set(NODES))
    check("display names", mod.NODE_DISPLAY_NAME_MAPPINGS == NODES)
    ok = True
    for k, cls in mod.NODE_CLASS_MAPPINGS.items():
        it = cls.INPUT_TYPES()
        ok &= isinstance(it, dict) and "required" in it and callable(getattr(cls(), cls.FUNCTION)) and isinstance(cls.RETURN_TYPES, tuple)
        ok &= cls.CATEGORY == "promptcontrol/couple_bg_anchor"
    check("every node has INPUT_TYPES, RETURN_TYPES, its FUNCTION and the shared menu category", ok)
    web = os.path.normpath(os.path.join(ROOT, mod.WEB_DIRECTORY))
    check("WEB_DIRECTORY holds the editor's JavaScript", sorted(os.listdir(web)) == ["couple_layout_editor.js", "layout_core.js"])

    sys.path.insert(0, ROOT)
    import editor_core as E
    wdir = os.path.join(ROOT, "example_workflows")
    files = sorted(f for f in os.listdir(wdir) if f.endswith(".json"))
    check("three example workflows", len(files) == 3)
    for f in files:
        raw = open(os.path.join(wdir, f), encoding="utf-8").read()
        ui = json.loads(raw)
        types_ = {n["type"] for n in ui["nodes"]}
        check(f"{f}: only ComfyUI core, Prompt Control and this pack", types_ <= CORE | PROMPT_CONTROL | set(NODES))
        nodes = {n["id"]: n for n in ui["nodes"]}
        links_ok = all(l[1] in nodes and l[3] in nodes and nodes[l[3]]["inputs"][l[4]]["link"] == l[0] for l in ui["links"])
        check(f"{f}: every link points at existing nodes and sockets", links_ok)
        ed = [n for n in ui["nodes"] if n["type"] == "CoupleLayoutEditor"]
        prompt = E.generate_prompt(E.load_config(ed[0]["widgets_values"][0]))
        fed = [l[3] for l in ui["links"] if l[1] == ed[0]["id"] and l[2] == 0]          # targets of the editor's prompt output
        copies = [nodes[t]["widgets_values"][0] for t in fed]
        fed_types = sorted(nodes[t]["type"] for t in fed)
        check(f"{f}: one editor; its prompt feeds 3 text inputs (one anchor, LoRA loader, prompt encoder), whose stored copies equal that prompt",
              len(ed) == 1 and len(fed_types) == 3 and fed_types[0] in ANCHORS and fed_types[1:] == ["PCLazyLoraLoader", "PCLazyTextEncode"]
              and set(copies) == {prompt})
        check(f"{f}: no absolute local paths", not ABS_PATH.search(raw))
    print(f"\n{sum(res)}/{len(res)} passed")
    return all(res)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
