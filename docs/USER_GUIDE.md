# Detailed usage

[Back to quick start](../README.md) · [中文](USER_GUIDE_zh-CN.md)

## Editor controls

Resizing the node scales the canvas display to the available space, leaving room for the statistics and legend above the prompt area. It does not change the generated image dimensions set by `width` and `height`.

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
| Load an example | **Load example layout…** |
| Import a prompt | Expand **Import from an existing COUPLE prompt**, paste it and press **Import** |
| Change size or gutter | Use the node's `width`, `height`, `gutter` controls |

Character names and card colours are editor labels; they do not become prompt text. **Snap 0.01** uses a 0.01 coordinate grid while dragging. Uncheck it for a 0.001 grid. Generated coordinates use two decimal places, or three where needed.

The example menu offers seven layouts, listed in the source-and-identifier table below. Loading an example replaces the current characters and the global and character prompts.

The canvas legend distinguishes:

- **Grey:** outside all enabled boxes; anchored in the first sampling stage.
- **Red:** gutters where boxes touch; also anchored in the first stage.
- **Dark overlap shading:** shared regions, which are not anchored.
- **Inside boxes:** generated freely except for any anchored gutter.

The statistics line reports canvas size, gutter width, anchored area (outside plus gutters), and overlap area. In the separate `free_mask` image, **white means free** and **black means anchored**. These mask values differ from the editor's coloured display.

`gutter` is a fraction of canvas width for side-by-side neighbours, or height for vertically stacked neighbours. Set it to `0` to disable gutters while retaining anchoring outside all boxes.

## Sampling and previews

The examples start at **1024×1024**, batch size **1**, main seed **50960261244645**, **30** main sampling steps, **Euler / simple**, **CFG 5**, an empty negative prompt and `gutter = 0.03`. Choose a checkpoint available on your machine; the saved selector `Illustrious\WAI_v17_illustrious.safetensors` is a relative model name.

In Preview Colour and Fixed White, the colour preview follows the first part of a **30-step schedule** for **six updates**, without anchoring. The sixth update goes directly to zero noise before decoding. Main generation restarts from the same seed, anchors for steps **0–10**, then releases the constraint and completes the remaining **20** steps without adding new noise. The preview updates are additional to the main 30 steps. Fixed White still runs the connected preview branch; fixed-colour selection ignores that preview image.

Background Plate uses a separate **full 30-step** background-sampling branch with its own seed, default **1**, and a scene-only prompt. The main branch then anchors for steps **0–10**, releases the constraint and completes the remaining **20** steps without new noise. This full background run is additional to the main 30 steps and is different from the six-update colour preview.

After a successful run, the editor compares its prompt with the backend output. A match reads `✓ The prompt the backend generated in the last run matches the editor.` This confirms the prompt text; inspect the generated image separately.

## Node connections

All five nodes use the menu category `promptcontrol/couple_bg_anchor`.

| Node | Inputs → outputs | Purpose |
|---|---|---|
| **PC: COUPLE Layout Editor** | `layout_config`, `width`, `height`, `gutter` → `prompt`, `width`, `height`, `gutter`, `layout_preview` | Edits regions and produces the shared COUPLE prompt; `layout_config` is managed by the canvas |
| **PC: COUPLE Layout Anchor (v2)** | `latent`, `vae`, `text`, `color`, `gutter` → `latent`, `free_mask` | Encodes the constant background colour and prepares the anchored latent and noise mask for the first sampling stage |
| **PC: COUPLE Layout Anchor (Background Plate)** | `latent`, `plate`, `text`, `gutter` → `latent`, `free_mask` | Holds the area outside all boxes and in the gutters at a background plate latent during the first sampling stage; use the v2 release node before the second stage |
| **PC: COUPLE Layout Release (v2)** | `latent` → `latent` | Makes the whole canvas free before the second sampling stage |
| **PC: Background Colour Estimate (v2.1)** | `image`, `mode`, `fixed_color` → `color`, `swatch` | Estimates a colour from a preview or passes through the fixed colour |

The editor alone does not apply anchoring. The examples connect its same prompt to Prompt Control's text and LoRA nodes and to the anchor node. Anchor duration is controlled by the two samplers, not by a timer inside the anchor node.

## Choosing the anchored content

- **Background plate:** uses scene content in the area outside all boxes and in the gutters. Start with the Background Plate example for scenery such as a meadow and sky, with either disjoint or touching boxes. It also supports dark backgrounds; for a black-background plate, use `simple background, black background, no humans` as the background prompt.
- **`estimate`:** reads the preview's top border and upper side borders, selects bright pixels with low colour variation, and takes their per-channel median. Too few qualifying pixels cause a white fallback. It produces one colour, so it cannot supply the spatial detail of a scene. Dark or saturated backgrounds can leave too few qualifying pixels; a white anchor can then appear as a white background or a strip between touching boxes. Start with the Preview Colour example for a simple light background.
- **`fixed`:** outputs `fixed_color` directly. Use it for a specified solid colour, including black (`#000000`) or a saturated colour. The Fixed White example starts with white (`#FFFFFF`); when changing that colour, also replace `white background` in the global prompt with the background colour you want.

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

## Duplicate nodes

If ComfyUI reports duplicate registrations, stop ComfyUI and check whether another copy of the same nodes is installed. Older standalone packages may be named `comfyui-couple-layout-editor`, `comfyui-couple-layout-anchor` or `comfyui-couple-bgcolour`. Move duplicate packages outside `custom_nodes` and keep them as backups, then restart. Keep **comfyui-prompt-control** installed; it is a dependency. Detection depends on load order, so inspect the folders if duplicates are suspected even without a warning.

## Sources and preset identifiers

The identifiers in parentheses map the presets to the [published reference configuration](https://github.com/Citru-Gan/comfyui-layout-anchoring/blob/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/5_inputs_and_records/experiment_configuration.md). The descriptive part of each name explains the layout; loading a preset also loads its prompts.

| Menu name | Identifier | Layout |
|---|---|---|
| `Two characters · boxes touching (A)` | `A` | Two touching half-width boxes |
| `Five characters · side by side (B5)` | `B5` | Five side-by-side boxes |
| `Seven characters · side by side (B7)` | `B7` | Seven side-by-side boxes |
| `Two characters · boxes apart (C1)` | `C1` | Two disjoint narrow boxes |
| `Two characters · overlap 25% (C2_25)` | `C2_25` | Two boxes with 25% overlap |
| `Two characters · overlap 50% (C2_50)` | `C2_50` | Two boxes with 50% overlap |
| `Two characters · overlap 75% (C2_75)` | `C2_75` | Two boxes with 75% overlap |


For overlap presets, the percentage is measured relative to the width of one character box. Source attribution is retained in [NOTICE](../NOTICE.md). Component versions, the reference environment and test commands are in [Development and tests](DEVELOPMENT.md).
