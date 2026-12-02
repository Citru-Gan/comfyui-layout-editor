# Changelog

## 1.1.2

### Fixed

- Fixed the editor canvas, statistics and legend overlapping the generated-prompt area when the node was too short. The canvas now scales to the available space as the node is resized.
- Editor component version: **1.0.3**.

### Documentation

- Restored the English and Chinese README screenshot with an updated capture of the editor in ComfyUI.
- Clarified that resizing the node changes the canvas display, not the generated image dimensions.

### Compatibility

- Node interfaces, saved prompts, region coordinates, example workflows and generation logic are unchanged.

### 中文对应

#### 修正

- 修正节点高度不足时，编辑器画布、统计行和图例与生成提示区重叠的问题。调整节点大小时，画布会按可用空间缩放。
- 编辑器组件版本为**1.0.3**。

#### 文档

- 中英文README恢复展示截图，使用在ComfyUI中截取的新版编辑器面板。
- 补充说明：调整节点大小只改变画布的显示，不改变生成图像尺寸。

#### 兼容性

- 节点接口、已保存提示词、区域坐标、示例工作流和生成逻辑保持不变。

## 1.1.1

### Changed

- Example layouts now use descriptive names followed by their identifiers; the menu reads **Load example layout…**.
- The editor's descriptions use general coordinate and layout terminology. Editor component version: **1.0.2**.
- The three example workflows explain template choice by background content and describe the boxes as layout guidance. Their note text, two note-box heights and descriptive metadata were adjusted.
- English and Chinese quick-start pages now focus on installation and first use. Detailed controls, sampling, source identifiers and development tests have separate guides.

### Compatibility

- Node registration names, inputs, outputs, prompt contents, region geometry and sampling connections are unchanged. Existing saved layouts and workflows keep their generation settings.
- The five preserved source modules and the background-plate implementation are unchanged.

### 中文对应

#### 调整

- 示例布局改为“直观名称＋编号”，菜单显示**Load example layout…**。
- 编辑器说明使用通用坐标和布局术语，编辑器组件版本为**1.0.2**。
- 三个示例按背景内容说明模板选择，人物框表述为布局引导；调整注释文字、两个注释框高度和说明元数据。
- 中英文首页聚焦安装与首次使用；控件、采样、来源编号及开发测试分别放入详细说明。

#### 兼容性

- 节点注册名称、输入输出、提示内容、区域几何及采样连线不变，已保存布局和工作流保留原生成设置。
- 五份保留源码与背景底图实现不变。

## 1.1.0

### Added

- **PC: COUPLE Layout Anchor (Background Plate)** (component **1.0.0**): holds the area outside all character boxes and in the gutters at a background plate latent during the first sampling stage, using the same mask geometry as the v2 anchor.
- `COUPLE_Layout_Editor_Background_Plate.json`: a disjoint two-character layout with a meadow-and-sky background, a separate background prompt and an independent plate seed. The plate uses a full 30-step run before the two-stage main generation.
- `tests/test_plate.py`: real-tensor comparison with ComfyUI's InvertMask, LatentCompositeMasked and SetLatentNoiseMask; run with ComfyUI's Python and directory.
- English and Chinese instructions for sampled plates and connecting an existing picture through VAE Encode, plus guidance on colour estimation and seed settings.

### Unchanged

- PC: COUPLE Layout Editor **1.0.1**, PC: COUPLE Layout Anchor (v2) **2.0.0**, PC: COUPLE Layout Release (v2) **2.0.0**, and PC: Background Colour Estimate (v2.1) **2.1.0**.
- The Preview Colour and Fixed White example workflows from **1.0.0**.

### 中文对应

#### 新增

- **PC: COUPLE Layout Anchor (Background Plate)**（组件**1.0.0**）：第一阶段将所有人物框外及间隔带固定为背景底图潜变量，掩码几何规则与v2锚定相同。
- `COUPLE_Layout_Editor_Background_Plate.json`：相离双人物、草地与天空背景，设置独立的背景提示和底图种子；先完成30步底图采样，再进行两阶段主生成。
- `tests/test_plate.py`：以真实张量与ComfyUI的InvertMask、LatentCompositeMasked、SetLatentNoiseMask比较；使用ComfyUI的Python并传入其目录运行。
- 中英文的生成底图使用说明、已有图片经VAE Encode接入的方法，以及估色和种子设置说明。

#### 保持不变

- 编辑器**1.0.1**、v2纯色锚定**2.0.0**、v2释放**2.0.0**、背景取色v2.1 **2.1.0**。
- **1.0.0**中的Preview Colour和Fixed White两个示例工作流。

## 1.0.0

Initial public package combining the visual COUPLE editor with its layout anchoring nodes.

### Components

| Component | Version |
|---|---|
| PC: COUPLE Layout Editor | 1.0.1 |
| PC: COUPLE Layout Anchor (v2) | 2.0.0 |
| PC: COUPLE Layout Release (v2) | 2.0.0 |
| PC: Background Colour Estimate (v2.1) | 2.1.0 |

### Included

- Drag-and-resize character regions, per-character prompts, coordinate editing, undo, and COUPLE prompt import.
- Seven reference layouts with their global and character prompts.
- A layout preview showing outside areas, gutters and overlaps, plus a backend prompt-text check after running.
- Validation that keeps the editor and anchor node in agreement: weights in steps of 0.01, paired `[` and `]` within each prompt field, and at most three COUPLE arguments on import.
- Two example workflows: `COUPLE_Layout_Editor_Preview_Colour.json` and `COUPLE_Layout_Editor_Fixed_White.json`.
- Six Python test entry points, including Python–JavaScript parity checks.
- English and Chinese usage documentation and an editor-panel image.

The anchor/release and colour-estimation implementations retain the source contents published in comfyui-layout-anchoring. This release combines their installation with the editor.

### Installation note

Move any separate `comfyui-couple-layout-editor`, `comfyui-couple-layout-anchor` and `comfyui-couple-bgcolour` packages outside `custom_nodes` before installing this package. Keep comfyui-prompt-control installed.

## 中文对应

### 1.0.0

首次公开的合并节点包，将可视化COUPLE编辑器和布局锚定节点放在同一个安装目录中。

- 四个组件分别为：编辑器1.0.1、锚定2.0.0、释放2.0.0、背景取色2.1.0。
- 提供人物框拖动与缩放、逐人物提示、坐标编辑、撤销、COUPLE提示导入及七种参考布局。
- 提供框外、间隔带和重叠区预览，以及运行后的后端提示文字核对。
- 编辑器与锚定节点保持一致的校验：权重以0.01为单位，每个提示框内`[`与`]`成对，导入时COUPLE参数不超过三个。
- 附带预览取色和固定白色两个示例、六个Python测试入口、中英文说明和编辑器面板图。
- 锚定／释放及取色实现保留comfyui-layout-anchoring中已公开的源码内容，本版将它们与编辑器合并安装。

安装前将三个同名独立包移到`custom_nodes`之外，保留comfyui-prompt-control依赖。
