# Changelog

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
