# comfyui-layout-editor

[中文说明](README_zh-CN.md)

A visual COUPLE region editor and layout anchoring nodes for ComfyUI, used with [Prompt Control](https://github.com/asagi4/comfyui-prompt-control).

Package version: **1.1.0**. The editor component is **1.0.1**; the other component versions are listed below.

Draw character boxes, write their prompts, and pass one shared layout to text encoding and layout anchoring. The package includes the editor, background-colour estimation, solid-colour and background-plate anchor nodes, a release node, and three example workflows. The editor defines input regions; these are not guaranteed boundaries of the generated characters.

![Editor panel with two disjoint character regions](docs/images/editor-panel-c1.png)

*Editor panel with the C1 reference layout. This is an interface preview, not a generated image.*

## Requirements

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI) and [comfyui-prompt-control](https://github.com/asagi4/comfyui-prompt-control). The examples use `PCLazyTextEncode` and `PCLazyLoraLoader` from Prompt Control.
- An SDXL / Illustrious checkpoint. The examples use the checkpoint's own VAE. Select your installed checkpoint after opening an example; model weights are not included.
- The Python environment used by ComfyUI, with NumPy, PyTorch and Pillow. This package does not require additional Python packages beyond those dependencies.
- Node.js on `PATH` only if you run the Python–JavaScript parity test; it is not required to use the nodes in ComfyUI.

The implementation reference is ComfyUI **0.8.0** (`fc0cb10`) with Prompt Control **3.0.0-beta.4** (`f9c5da7`). The recorded frontend version is **1.35.9**. The Python checks below do not test frontend integration.

## Installation

**Keep only one installation of these nodes.** Before installing this combined package, stop ComfyUI and move any separate `comfyui-couple-layout-editor`, `comfyui-couple-layout-anchor` and `comfyui-couple-bgcolour` folders outside `custom_nodes`. Keep those folders as a backup. Keep **comfyui-prompt-control** installed: it remains a dependency.

Choose one installation method:

### Git

Open a terminal in your ComfyUI `custom_nodes` directory and run:

```sh
git clone https://github.com/Citru-Gan/comfyui-layout-editor.git comfyui-layout-editor
```

### ZIP

Download the repository using **Code → Download ZIP**, extract it, and rename the extracted package folder to `comfyui-layout-editor`. Place that folder in `custom_nodes`. Its `__init__.py` must be directly inside `custom_nodes/comfyui-layout-editor`, not in another nested folder.

### ComfyUI-Manager

If your Manager exposes **Install via Git URL**, enter:

```text
https://github.com/Citru-Gan/comfyui-layout-editor
```

If URL installation is unavailable in your Manager configuration, use Git or ZIP installation above. This package does not need a registry entry for either manual method.

Restart ComfyUI and refresh the browser with **Ctrl+F5**. The five nodes appear under `promptcontrol/couple_bg_anchor`.

## Quick start

1. Open an example from the template browser, under **Workflow → Browse Templates** (the menu wording depends on the frontend). Alternatively, drag any JSON file below into ComfyUI. ComfyUI discovers examples from the package's [`example_workflows`](example_workflows) folder; see the [template documentation](https://docs.comfy.org/custom-nodes/workflow_templates).
2. In **① Load Checkpoint**, select your installed SDXL / Illustrious checkpoint. The saved example model name is `Illustrious\WAI_v17_illustrious.safetensors`; it is a selector value, not a bundled model.
3. In **② Layout Editor**, edit the global prompt and each character's prompt, then move or resize the boxes. Set `width`, `height` and `gutter` here; their outputs are already connected to the other nodes.
4. Keep the example settings for the first run, or change the main seed and sampling controls in **③**. The Background Plate example also has a separate **③ Background plate seed**, default **1**, connected only to the plate sampler; **③ Seed** connects only to the two main sampling stages.
5. Run the workflow. In the Preview Colour and Fixed White examples, **⑥ Result** contains the final image, layout preview, anchor mask, colour-preview image and selected colour swatch. In the Background Plate example, it contains the final image, layout preview, background-plate preview and anchor mask.
6. After a successful run, the editor checks its prompt against the backend output. The matching status reads: `✓ The prompt the backend generated in the last run matches the editor.` This checks the prompt text, not the visual outcome.

| Example | Starting layout | Anchored area holds |
|---|---|---|
| [COUPLE_Layout_Editor_Preview_Colour.json](example_workflows/COUPLE_Layout_Editor_Preview_Colour.json) | A: two touching half-width boxes | `estimate` from a separate preview |
| [COUPLE_Layout_Editor_Fixed_White.json](example_workflows/COUPLE_Layout_Editor_Fixed_White.json) | C1: two disjoint narrow boxes | `fixed`, white `#FFFFFF` |
| [COUPLE_Layout_Editor_Background_Plate.json](example_workflows/COUPLE_Layout_Editor_Background_Plate.json) | C1: two disjoint narrow boxes; global prompt `2girls, green meadow, blue sky, looking at viewer` | A background plate sampled from `green meadow, blue sky, scenery, no humans`, with its own seed |

All three examples start at **1024×1024**, batch size **1**, main seed **50960261244645**, **30** main sampling steps, **Euler / simple**, **CFG 5**, an empty negative prompt and `gutter = 0.03`.

In the Preview Colour and Fixed White examples, the colour preview takes the start of a **30-step schedule** and performs **six updates** without anchoring; its **sixth update goes directly to zero noise** before decoding. It is not a separate six-step schedule. Main generation starts again from the same seed, anchors for steps **0–10**, then releases the constraint and completes the remaining **20** steps without adding new noise. The preview updates are additional to the main 30 steps.

The Fixed White example still executes the connected preview branch; `fixed` mode ignores its image when choosing the colour.

The Background Plate example uses a full **30-step** background-sampling run in **④**, with its own seed and a scene-only prompt. Main generation then anchors to that plate for steps **0–10**, releases the constraint, and completes the remaining **20** steps without adding new noise. The background run is additional to the main 30 steps; it is distinct from the six-update colour preview.

## Using the editor

| Action | Control |
|---|---|
| Move a box | Drag inside it |
| Resize a box | Select it, then drag an edge or corner handle |
| Set exact coordinates | Edit `x1`, `x2`, `y1`, `y2` in the character card; coordinates are fractions of the canvas from 0 to 1 |
| Add a character | **+ Add character**, or double-click an empty part of the canvas |
| Copy or remove a character | Select it and use **Duplicate** or **Delete** |
| Change prompt order | Use **↑ / ↓** on the character card |
| Temporarily exclude a character | Uncheck its enabled box; its prompt and region are omitted |
| Undo an edit | **↶ Undo** |
| Load a reference | **Load reference layout…** |
| Import a prompt | Expand **Import from an existing COUPLE prompt**, paste it and press **Import** |
| Change size or gutter | Use the node's `width`, `height`, `gutter` controls |

Character names and card colours are editor labels; they do not become prompt text. **Snap 0.01** uses a 0.01 coordinate grid while dragging. Uncheck it for a 0.001 grid. Generated coordinates use two decimal places, or three where needed.

The reference menu contains seven layouts: **A**, **B · 5 characters**, **B · 7 characters**, **C1**, and **C2 · overlap 25% / 50% / 75%**. Loading a reference also replaces the global and character prompts.

The canvas legend distinguishes:

- **Grey:** outside all enabled boxes; anchored in the first sampling stage.
- **Red:** gutters where boxes touch; also anchored in the first stage.
- **Dark overlap shading:** shared regions, which are not anchored.
- **Inside boxes:** generated freely except for any anchored gutter.

The statistics line reports canvas size, gutter width, anchored area (outside plus gutters), and overlap area. In the separate `free_mask` image, **white means free** and **black means anchored**. These mask values differ from the editor's coloured display.

`gutter` is a fraction of canvas width for side-by-side neighbours, or height for vertically stacked neighbours. Set it to `0` to disable gutters while retaining anchoring outside all boxes.

## Node reference

All five nodes use the menu category `promptcontrol/couple_bg_anchor`.

| Node | Component version | Inputs → outputs | Purpose |
|---|---|---|---|
| **PC: COUPLE Layout Editor** | 1.0.1 | `layout_config`, `width`, `height`, `gutter` → `prompt`, `width`, `height`, `gutter`, `layout_preview` | Edits regions and produces the shared COUPLE prompt; `layout_config` is managed by the canvas |
| **PC: COUPLE Layout Anchor (v2)** | 2.0.0 | `latent`, `vae`, `text`, `color`, `gutter` → `latent`, `free_mask` | Encodes the constant background colour and prepares the anchored latent and noise mask for the first sampling stage |
| **PC: COUPLE Layout Anchor (Background Plate)** | 1.0.0 | `latent`, `plate`, `text`, `gutter` → `latent`, `free_mask` | Holds the area outside all boxes and in the gutters at a background plate latent during the first sampling stage; use the v2 release node before the second stage |
| **PC: COUPLE Layout Release (v2)** | 2.0.0 | `latent` → `latent` | Makes the whole canvas free before the second sampling stage |
| **PC: Background Colour Estimate (v2.1)** | 2.1.0 | `image`, `mode`, `fixed_color` → `color`, `swatch` | Estimates a colour from a preview or passes through the fixed colour |

The editor alone does not apply anchoring. The examples connect its same prompt to Prompt Control's text and LoRA nodes and to the anchor node. Anchor duration is controlled by the two samplers, not by a timer inside the anchor node.

## Choosing what the anchored area holds

- **Background plate:** uses scene content in the area outside all boxes and in the gutters. Start with the Background Plate example for scenery such as a meadow and sky, with either disjoint or touching boxes. It also supports dark backgrounds; for a black-background plate, use `simple background, black background, no humans` as the background prompt.
- **`estimate`:** reads the preview's top border and upper side borders, selects bright pixels with low colour variation, and takes their per-channel median. Too few qualifying pixels cause a white fallback. It produces one colour, so it cannot supply the spatial detail of a scene. Dark or saturated backgrounds can leave too few qualifying pixels; a white anchor can then appear as a white background or a strip between touching boxes. Start with the Preview Colour example for a simple light background.
- **`fixed`:** outputs `fixed_color` directly. Use it for a specified solid colour, including black (`#000000`) or a saturated colour. The Fixed White example starts with white (`#FFFFFF`).

`fixed_color` does not set the fallback colour in `estimate` mode: that fallback is white. Check the swatch in **⑥ Result** of either solid-colour example to see the colour actually used.

## Background plate

The Background Plate example first generates a background from a scene-only prompt. The anchor uses that plate's latent in the area outside all character boxes and in the gutters during the first sampling stage. Its mask geometry is the same as the v2 solid-colour anchor. After the v2 release node removes the constraint, the second stage continues denoising across the canvas with the full COUPLE conditioning, including the global and character prompts.

- Describe the same scene in the editor's global prompt and in **④ Background prompt**, and keep `no humans` in the background prompt. Inspect the plate preview before relying on it as a background.
- If a character box ends above the bottom edge, the area below it is anchored to the background plate during the first stage. Extend the box toward the bottom edge to leave generation space for the character's lower body.
- Give the plate **its own seed**, different from the main **③ Seed**. The example uses **③ Background plate seed = 1**. Reusing ③ Seed for the plate can make the scenery over-sharpened and over-saturated. If scenery looks over-sharpened or over-saturated, try changing the plate seed and inspect the plate preview alongside the final image.
- The plate latent must match the canvas latent's height, width and channel count. The node reports an error for a mismatch and does not resize the plate.
- The example adds a full background-sampling branch to the main generation process.

### Using your own background picture

Connect **Load Image** → resize to the canvas size (for example, **Upscale Image** to 1024×1024) → **VAE Encode**, using the checkpoint's VAE → the anchor's `plate` input. Keep the original canvas latent connected to its `latent` input. The background prompt and plate sampler in **④** are then unnecessary. To avoid running that unused sampling branch, also disconnect or remove its sampled-plate preview output in **⑥**.

- The anchor copies the picture's latent only outside all boxes and in the gutters. Inside the free regions, the example starts character generation from noise.
- The picture is held during the first stage, from step 0 to *anchor until step*. The second stage continues from that latent after release and can change the background, including its layout, colours and details. Describe the picture's scene in the global prompt so that it also conditions the main generation.
- Match the picture dimensions to the canvas before encoding and use the checkpoint's VAE to keep the latent format compatible.
- The separate-seed setting applies to sampled plates; a loaded picture does not need a plate sampler.

## Prompt format and limits

Use the editor's coordinate-based format:

```text
2girls, simple background, white background, COUPLE(0.00 0.50, 0.00 1.00, 1.00) (girlA, red hair, blue sweater), COUPLE(0.50 1.00, 0.00 1.00, 1.00) (girlB, blue hair, red sweater)
```

Each region is `COUPLE(x1 x2, y1 y2, weight)`. Coordinates must satisfy `0 ≤ x1 < x2 ≤ 1` and `0 ≤ y1 < y2 ≤ 1`. The weight must be a positive multiple of 0.01 (default `1.00`). Prompt Control reads COUPLE weights to two decimal places, so the editor rejects values such as `0.005` or `0.125`.

This editor supports a subset of Prompt Control syntax. Import rejects pixel coordinates, more than three COUPLE arguments, `AND`, `MASK`, `IMASK`, `MASKW`, `MASK_SIZE`, `FEATHER`, `AREA` and `FILL`. A prompt schedule may be used inside one prompt field, for example `[girl:boy:0.5]` in a character prompt, but `[` and `]` must pair up within each field: a COUPLE region cannot be placed inside a schedule. Global and character text fields must not contain additional region commands. The editor checks layout and format constraints, not the complete Prompt Control grammar; it trims surrounding whitespace and trailing commas when assembling prompt text. Prompt Control's default mask grid for this format is 512×512.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `[comfyui-layout-editor] WARNING` about nodes already registered | Stop ComfyUI and move duplicate standalone packages out of `custom_nodes`, then restart. Check the folders even if no warning appears: detection depends on loading order |
| Old editor UI, or no canvas | Restart ComfyUI, press **Ctrl+F5**, and check the custom-node load messages and browser extension settings |
| Missing `PCLazyTextEncode` or `PCLazyLoraLoader` | Install/enable **comfyui-prompt-control** and restart ComfyUI. These nodes come from that dependency |
| `No COUPLE regions found` | Connect the editor's `prompt` output to the anchor's `text` input, and keep at least one enabled character with a non-empty prompt |
| `WARNING: nothing to anchor` (anchor node) or `no area to anchor` (editor) | The layout leaves no outside area or active gutter to constrain. Use the layout preview to check the boxes and `gutter`. Sampling can still proceed without anchoring |
| The prompt differs from the last backend output | Run again after editing. If the message persists, check that only one copy of the editor is installed |
| Import or backend format error | Use the supported format above and inspect the generated prompt before running |
| White background or a white strip between touching boxes despite a scene prompt | Check the colour mode and swatch: `fixed` may be white, or `estimate` may have selected white or fallen back to it. Use the Background Plate example to provide scene content in the anchored area |
| Over-sharpened or over-saturated scenery in the Background Plate example | Check that **Background plate seed** differs from **Seed**, try another plate seed, and inspect the plate preview |
| `the plate is …x… but the canvas is …x…; make the plate at the canvas size` | Feed the plate sampler the same Empty Latent as the main branch, or resize a loaded picture to the canvas size before VAE Encode |

## Local tests

From the package folder, use a Python environment with NumPy and Pillow; the parity test also needs Node.js on `PATH`:

```sh
python -B tests/test_package.py
python -B tests/test_editor_core.py
python -B tests/test_parity.py
python -B tests/test_couple_regions.py
python -B tests/test_layout.py
python -B tests/test_bgcolour.py
```

These checks cover package registration, source consistency, example connections, prompt handling, mask construction, colour estimation and Python–JavaScript agreement. They do not load models or run diffusion sampling. The package-import test uses lightweight substitutes for PyTorch and ComfyUI modules; it does not replace loading the nodes and running the examples in ComfyUI.

`tests/test_plate.py` compares the background-plate anchor with **InvertMask → LatentCompositeMasked → SetLatentNoiseMask** from ComfyUI on real tensors. Use ComfyUI's Python, with PyTorch installed, and pass the ComfyUI directory containing `nodes.py` and `comfy_extras`:

```text
<ComfyUI Python> -B tests/test_plate.py <ComfyUI directory>
```

Without the directory argument, the test prints `SKIP` and exits with code 0. A full run checks 126 combinations of prompts, canvas sizes, gutters and batch sizes, plus shape and input-preservation checks; it uses a stub VAE, loads no model weights and generates no images.

Expected results: package **22/22**, editor core **57/57**, Python–JavaScript parity **400/400** cases (**156** valid), region parser **22/22**, layout **13/13**, colour estimation **8/8**, and the plate test **5/5** check groups when run with ComfyUI. A `SKIP` is not a tensor-equivalence pass.

## Sources and licence

The v2 solid-colour anchor/release and v2.1 colour-estimation modules come from [comfyui-layout-anchoring](https://github.com/Citru-Gan/comfyui-layout-anchoring/tree/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/4_layout_anchoring/custom_nodes); their contents are unchanged, with node-module filenames adapted to this combined package.

The background-plate node uses ComfyUI's masked latent-compositing function with the same free mask as the v2 anchor.

The seven reference prompts match the [published experiment configuration](https://github.com/Citru-Gan/comfyui-layout-anchoring/blob/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/5_inputs_and_records/experiment_configuration.md). This repository distributes the usable node package and examples, not experimental records or model weights.

Released under **GPL-3.0**; see [LICENSE](LICENSE), [NOTICE.md](NOTICE.md) and [CHANGELOG.md](CHANGELOG.md). Citation metadata is in [CITATION.cff](CITATION.cff). Thanks to the authors of ComfyUI and Prompt Control; the latter also supplies the parsing helpers retained in this package.
