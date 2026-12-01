"""PC: COUPLE Layout Editor.

Edit character regions on a canvas (drag / resize, or type the numbers). The node writes the COUPLE prompt in the
thesis format and passes width, height and gutter on, so that one place controls the prompt, the latent size and the
anchor gutter. The anchoring itself is done by the unchanged PC: COUPLE Layout Anchor (v2) node, which reads the
COUPLE regions back from this prompt: everything outside the regions plus the gutters where two regions meet is
anchored for the first steps, overlaps are never anchored.
"""
import logging

import numpy as np
import torch

from .editor_core import LayoutConfigError, analyse, default_config, load_config, render_preview, stats

log = logging.getLogger("comfyui-couple-layout-editor")
VERSION = "1.0.1"
DEFAULT_CONFIG = __import__("json").dumps(default_config(), ensure_ascii=False)


class CoupleLayoutEditor:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "layout_config": ("STRING", {"default": DEFAULT_CONFIG, "multiline": False,
                                         "tooltip": "Edited by the canvas above (JSON). Not meant to be typed by hand."}),
            "width": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8,
                              "tooltip": "Canvas width; connect to EmptyLatentImage width."}),
            "height": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8,
                               "tooltip": "Canvas height; connect to EmptyLatentImage height."}),
            "gutter": ("FLOAT", {"default": 0.03, "min": 0.0, "max": 0.2, "step": 0.005,
                                 "tooltip": "Gutter width between touching regions, as a fraction of the canvas. "
                                            "Connect to the gutter input of PC: COUPLE Layout Anchor (v2)."}),
        }}

    RETURN_TYPES = ("STRING", "INT", "INT", "FLOAT", "IMAGE")
    RETURN_NAMES = ("prompt", "width", "height", "gutter", "layout_preview")
    FUNCTION = "build"
    CATEGORY = "promptcontrol/couple_bg_anchor"
    DESCRIPTION = ("Edit COUPLE character regions on a canvas. Outputs the COUPLE prompt (thesis format) plus width, height and "
                   "gutter; the area not covered by any region and the gutters between touching regions are what "
                   "PC: COUPLE Layout Anchor (v2) will anchor.")

    def build(self, layout_config, width, height, gutter):
        try:
            cfg = load_config(layout_config)
            a = analyse(cfg, gutter)
        except LayoutConfigError as e:
            raise ValueError(f"[COUPLE Layout Editor] {e}") from e
        st = stats(a)
        msg = "\n".join(a["lines"])
        log.info("COUPLE Layout Editor v%s\n%s", VERSION, msg)
        print(f"[COUPLE Layout Editor v{VERSION}] canvas {width}x{height}\n{msg}\n  prompt: {a['prompt']}")
        if st["anchored"] == 0.0:
            print("[COUPLE Layout Editor] WARNING: no area to anchor (regions cover the whole canvas and do not touch).")
        img = render_preview(cfg, a, width, height)
        preview = torch.from_numpy(img.astype(np.float32) / 255.0).unsqueeze(0)
        ui = {"couple_prompt": [a["prompt"]],
              "couple_stats": [f"{100 * st['outside']:.1f}|{100 * st['gutter']:.1f}|{100 * st['anchored']:.1f}|{100 * st['overlap']:.1f}"]}
        return {"ui": ui, "result": (a["prompt"], width, height, gutter, preview)}


NODE_CLASS_MAPPINGS = {"CoupleLayoutEditor": CoupleLayoutEditor}
NODE_DISPLAY_NAME_MAPPINGS = {"CoupleLayoutEditor": "PC: COUPLE Layout Editor"}
