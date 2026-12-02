"""comfyui-layout-editor: the COUPLE Layout Editor and the layout-anchoring nodes it drives, in one package.

Nodes (menu: promptcontrol/couple_bg_anchor)
  PC: COUPLE Layout Editor                     nodes_editor.py    editor 1.0.1
  PC: COUPLE Layout Anchor (v2)                nodes_anchor.py    anchor 2.0.0
  PC: COUPLE Layout Release (v2)               nodes_anchor.py    anchor 2.0.0
  PC: COUPLE Layout Anchor (Background Plate)  nodes_plate.py     background-plate anchor 1.0.0 (new in 1.1.0)
  PC: Background Colour Estimate (v2.1)        nodes_bgcolour.py  colour estimate 2.1.0

The anchor and colour modules are the released node files of comfyui-couple-layout-anchor 2.0.0 and
comfyui-couple-bgcolour 2.1.0, unchanged apart from their file names. The background-plate anchor uses the same
region and mask code as the v2 anchor. Requires comfyui-prompt-control.

Install only one copy of these nodes. If the separate folders comfyui-couple-layout-editor,
comfyui-couple-layout-anchor or comfyui-couple-bgcolour are also in custom_nodes, the same node names are
registered twice; remove them (or move them out of custom_nodes) and restart ComfyUI.
"""
from .nodes_anchor import NODE_CLASS_MAPPINGS as _ANCHOR, NODE_DISPLAY_NAME_MAPPINGS as _ANCHOR_NAMES
from .nodes_bgcolour import NODE_CLASS_MAPPINGS as _COLOUR, NODE_DISPLAY_NAME_MAPPINGS as _COLOUR_NAMES
from .nodes_editor import NODE_CLASS_MAPPINGS as _EDITOR, NODE_DISPLAY_NAME_MAPPINGS as _EDITOR_NAMES
from .nodes_plate import NODE_CLASS_MAPPINGS as _PLATE, NODE_DISPLAY_NAME_MAPPINGS as _PLATE_NAMES

__version__ = "1.1.0"
WEB_DIRECTORY = "./web/js"
NODE_CLASS_MAPPINGS = {**_EDITOR, **_ANCHOR, **_PLATE, **_COLOUR}
NODE_DISPLAY_NAME_MAPPINGS = {**_EDITOR_NAMES, **_ANCHOR_NAMES, **_PLATE_NAMES, **_COLOUR_NAMES}


def _warn_if_registered_twice():
    """Print a warning when another custom-node folder already registered one of these node names."""
    try:
        import nodes as comfy_nodes  # ComfyUI's own module; absent outside ComfyUI
        taken = sorted(set(NODE_CLASS_MAPPINGS) & set(getattr(comfy_nodes, "NODE_CLASS_MAPPINGS", {})))
    except Exception:
        return
    if taken:
        print("[comfyui-layout-editor] WARNING: these nodes are already registered by another custom-node folder: "
              + ", ".join(taken) + ". Keep only one copy (remove comfyui-couple-layout-editor, comfyui-couple-layout-anchor "
              "or comfyui-couple-bgcolour from custom_nodes) and restart ComfyUI.")


_warn_if_registered_twice()
__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
