# comfyui-layout-editor

[中文说明](README_zh-CN.md) · Version **1.1.2**

Draw character regions, write a prompt for each character, and choose what fills the background. This ComfyUI package works with [Prompt Control](https://github.com/asagi4/comfyui-prompt-control) and includes three ready-to-use workflows.

## Features

- Move and resize character boxes, edit their coordinates, and set individual prompts.
- Load example layouts for two, five or seven characters, including touching, disjoint and overlapping boxes.
- Choose a fixed colour, a colour estimated from a preview, or a generated background plate.
- Hold the background outside the boxes and in the gutters during early sampling, then release it for the remaining steps.

The boxes guide the layout; generated characters can extend beyond them.

![COUPLE Layout Editor in ComfyUI](docs/images/editor-panel-c1.png)

## Installation

You need **ComfyUI**, **[comfyui-prompt-control](https://github.com/asagi4/comfyui-prompt-control)** and an **SDXL / Illustrious checkpoint**. The examples use the checkpoint's VAE.

Choose one installation method:

- **Git:** open a terminal in ComfyUI's `custom_nodes` directory and run:

  ```sh
  git clone https://github.com/Citru-Gan/comfyui-layout-editor.git
  ```

- **ZIP:** use **Code → Download ZIP**, extract it, rename the package folder to `comfyui-layout-editor`, and put it in `custom_nodes`. Its `__init__.py` should be directly inside `custom_nodes/comfyui-layout-editor`.
- **ComfyUI-Manager:** if your Manager offers **Install via Git URL**, enter `https://github.com/Citru-Gan/comfyui-layout-editor`.

Restart ComfyUI and refresh the browser with **Ctrl+F5**.

## Choose an example

Choose by the background you want. Each example lets you change the character boxes and prompts.

| Background | Workflow | What it does |
|---|---|---|
| White | [Fixed White](example_workflows/COUPLE_Layout_Editor_Fixed_White.json) | Anchors to white; starts with two boxes apart |
| A simple light colour estimated from the image | [Preview Colour](example_workflows/COUPLE_Layout_Editor_Preview_Colour.json) | Estimates one colour from a quick preview; starts with two touching boxes |
| Scenery, such as a meadow and sky | [Background Plate](example_workflows/COUPLE_Layout_Editor_Background_Plate.json) | Generates a separate background plate and anchors to its content |

For a **specific solid colour**, including black, start with Fixed White and change `fixed_color` in **④**. Keep the mode set to `fixed`, and replace `white background` in the global prompt with the colour you want. For a picture of your own, follow the [background-picture instructions](docs/USER_GUIDE.md#using-your-own-background-picture).

## Generate your first image

1. Drag a workflow JSON above into ComfyUI, or open it from **Workflow → Browse Templates**.
2. In **① Load Checkpoint**, select your installed model.
3. In **② Layout Editor**, edit the global prompt and character prompts. Drag or resize the boxes, or use **Load example layout…** to start from a preset. Loading a preset replaces the current characters and prompts.
4. Set the image size and `gutter` in the editor. In **③**, keep the sample settings for your first run or change the main seed.
5. For Background Plate, describe the same scene in the global prompt and **④ Background prompt**. Keep `no humans` in the background prompt. Give **Background plate seed** a different value from **Seed**; reusing the main seed can make scenery over-sharpened or over-saturated.
6. Run the workflow and check **⑥ Result**. It includes the final image and previews of the layout and anchored area; the Background Plate example also shows the plate.

## Common questions

| Question | What to do |
|---|---|
| A model or a node is missing | Select a checkpoint installed on your machine. Missing `PCLazyTextEncode` or `PCLazyLoraLoader` means Prompt Control needs to be installed or enabled |
| The editor is missing or still shows the old menu | Restart ComfyUI, press **Ctrl+F5**, and check the custom-node load messages |
| ComfyUI reports duplicate nodes | Check for another installation of the same nodes. See [duplicate-node troubleshooting](docs/USER_GUIDE.md#duplicate-nodes) |
| A scene prompt still gives a white background or strip | Check the colour mode and swatch. Colour estimation returns one colour and falls back to white when too few pixels qualify. Use Background Plate for scenery |
| Scenery in the final image looks too sharp or saturated | Use a plate seed different from the main seed, try another plate seed, and inspect the plate preview |
| The plate size does not match the canvas | Generate the plate at the same size, or resize your picture before VAE Encode |
| A character extends outside its box | The boxes guide generation rather than clip the final image. Adjust the boxes and prompts, then inspect the result |
| A prompt import fails | Check the [supported prompt format](docs/USER_GUIDE.md#prompt-format-and-limits) |

More: [Detailed usage](docs/USER_GUIDE.md) · [Development and tests](docs/DEVELOPMENT.md) · [Changelog](CHANGELOG.md).

Released under **GPL-3.0**. See [LICENSE](LICENSE) and [credits](NOTICE.md). Software citation metadata is in [CITATION.cff](CITATION.cff).
