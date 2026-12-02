"""COUPLE Layout Anchor (Background Plate).

PC: COUPLE Layout Anchor (Background Plate) -- anchors the same area as PC: COUPLE Layout Anchor (v2) (outside every
COUPLE region, plus the gutters where two regions touch), but holds it at a background plate instead of a solid colour.
The plate is any latent of the canvas size: a background-only image sampled with its own seed (as in the example
workflow), or a picture of your own through VAE Encode. Release it with PC: COUPLE Layout Release (v2).

The tensor operations are those of ComfyUI v0.8.0 core nodes applied to the v2 anchor's free_mask:
InvertMask -> LatentCompositeMasked (x 0, y 0, resize_source off; destination = the canvas latent, source = the plate)
-> SetLatentNoiseMask (mask = free_mask). The anchored area is computed by the same code as the v2 anchor.
"""
import logging

import torch
from comfy_extras.nodes_mask import composite

from .couple_regions import UnsupportedCouplePrompt, parse_couple_regions
from .layout import build_free_mask, describe_layout

log = logging.getLogger("comfyui-layout-editor")
VERSION = "1.0.0"
LATENT_SCALE = 8
TAG = "[COUPLE Layout Anchor (Background Plate)]"


class CoupleLayoutAnchorPlate:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "latent": ("LATENT", {"tooltip": "The empty canvas latent (Empty Latent Image)."}),
            "plate": ("LATENT", {"tooltip": "The background plate, the same size as the canvas: the latent of a background-only "
                                            "sampler, or your own picture through VAE Encode."}),
            "text": ("STRING", {"multiline": True, "default": "",
                                "tooltip": "The same positive prompt that goes into PC Schedule Prompt. COUPLE regions are read from it."}),
            "gutter": ("FLOAT", {"default": 0.03, "min": 0.0, "max": 0.2, "step": 0.005,
                                 "tooltip": "Width of the anchored strip where two regions meet, as a fraction of canvas width "
                                            "(height for vertical neighbours). 0 = no gutters."}),
        }}

    RETURN_TYPES = ("LATENT", "MASK")
    RETURN_NAMES = ("latent", "free_mask")
    FUNCTION = "anchor"
    CATEGORY = "promptcontrol/couple_bg_anchor"
    DESCRIPTION = ("Holds the area outside all COUPLE regions plus the gutters between touching regions at a background plate "
                   "during the first sampler stage.")

    def anchor(self, latent, plate, text, gutter):
        samples = latent["samples"]
        source = plate["samples"]
        h, w = samples.shape[-2], samples.shape[-1]
        H, W = h * LATENT_SCALE, w * LATENT_SCALE
        if tuple(source.shape[-2:]) != (h, w):
            raise ValueError(f"{TAG} the plate is {source.shape[-1] * LATENT_SCALE}x{source.shape[-2] * LATENT_SCALE} but the canvas "
                             f"is {W}x{H}; make the plate at the canvas size.")
        if source.shape[1] != samples.shape[1]:
            raise ValueError(f"{TAG} the plate latent has {source.shape[1]} channels but the canvas latent has {samples.shape[1]}; "
                             "make the plate with the same model as the image.")
        try:
            regions, mask_size = parse_couple_regions(text)
        except UnsupportedCouplePrompt as e:
            raise ValueError(f"{TAG} {e}") from e
        if not regions:
            raise ValueError(f"{TAG} No COUPLE regions found in the prompt text.")
        free = torch.from_numpy(build_free_mask(regions, mask_size, (H, W), gutter)).unsqueeze(0)   # (1,H,W) 1=free
        anchored = 1.0 - free                                                                         # = core InvertMask
        lines, frac = describe_layout(regions, mask_size, gutter)
        msg = "\n".join(lines)
        log.info("COUPLE Layout Anchor (Background Plate) v%s\n%s", VERSION, msg)
        print(f"[COUPLE Layout Anchor (Background Plate) v{VERSION}]\n{msg}")
        if frac == 0.0:
            print(f"{TAG} WARNING: nothing to anchor; output equals plain two-stage sampling.")

        output = latent.copy()                                                                        # = core LatentCompositeMasked
        output["samples"] = composite(samples.clone(), source, 0, 0, anchored, LATENT_SCALE, False)
        output["noise_mask"] = free.reshape((-1, 1, free.shape[-2], free.shape[-1]))                  # = core SetLatentNoiseMask
        return (output, free)


NODE_CLASS_MAPPINGS = {"CoupleLayoutAnchorPlate": CoupleLayoutAnchorPlate}
NODE_DISPLAY_NAME_MAPPINGS = {"CoupleLayoutAnchorPlate": "PC: COUPLE Layout Anchor (Background Plate)"}
