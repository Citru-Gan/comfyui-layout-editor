# comfyui-layout-editor

[English](README.md)

用于ComfyUI的可视化COUPLE区域编辑器与布局锚定节点，配合[Prompt Control](https://github.com/asagi4/comfyui-prompt-control)使用。

节点包版本为**1.0.0**，其中编辑器组件为**1.0.1**；其他组件版本列在下文。

在画布上调整人物框、填写各自提示词，把同一套布局传给文本编码和布局锚定。本包包括编辑器、背景取色、锚定、释放节点及两个示例工作流。编辑器定义的是输入区域，并不保证生成的人物轮廓严格落在框内。

![包含两个相离人物区域的编辑器面板](docs/images/editor-panel-c1.png)

*载入C1参考布局的编辑器面板。这是界面预览，不是生成图像。*

## 运行要求

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI)和[comfyui-prompt-control](https://github.com/asagi4/comfyui-prompt-control)。示例使用Prompt Control提供的`PCLazyTextEncode`和`PCLazyLoraLoader`。
- SDXL／Illustrious检查点。示例使用检查点自带的VAE。打开示例后选择自己安装的模型；本包不含模型权重。
- ComfyUI所用的Python环境及其中的NumPy、PyTorch、Pillow；本包不需要在这些依赖之外安装额外Python包。
- 只有运行Python与JavaScript一致性测试时才需要`PATH`中有Node.js；在ComfyUI中使用节点不需要Node.js。

实现参考版本为ComfyUI **0.8.0**（`fc0cb10`）和Prompt Control **3.0.0-beta.4**（`f9c5da7`），记录的前端版本为**1.35.9**。下文的Python检查不验证前端集成。

## 安装

**同名节点只保留一份。** 安装合并包之前，先关闭ComfyUI，将已有的独立包`comfyui-couple-layout-editor`、`comfyui-couple-layout-anchor`和`comfyui-couple-bgcolour`移到`custom_nodes`之外，作为备份保留。**comfyui-prompt-control仍需安装，不要移走。**

选择下列一种安装方式。

### Git

在ComfyUI的`custom_nodes`目录打开终端，运行：

```sh
git clone https://github.com/Citru-Gan/comfyui-layout-editor.git comfyui-layout-editor
```

### ZIP

通过仓库的**Code → Download ZIP**下载，解压后将节点文件夹改名为`comfyui-layout-editor`，放入`custom_nodes`。`__init__.py`应直接位于`custom_nodes/comfyui-layout-editor`内，避免多套一层文件夹。

### ComfyUI-Manager

如果你的Manager提供**Install via Git URL**，填入：

```text
https://github.com/Citru-Gan/comfyui-layout-editor
```

如果当前Manager配置不提供URL安装，使用上面的Git或ZIP方式。这两种手动安装方式不要求节点已登记到Registry。

重启ComfyUI，在浏览器按**Ctrl+F5**强制刷新。四个节点位于`promptcontrol/couple_bg_anchor`菜单下。

## 快速开始

1. 从**Workflow → Browse Templates**打开示例，实际菜单文字随前端版本略有不同。也可直接将下列JSON拖入ComfyUI。示例放在[`example_workflows`](example_workflows)内，由ComfyUI模板浏览器发现，见[模板说明](https://docs.comfy.org/custom-nodes/workflow_templates)。
2. 在**① Load Checkpoint**中选择自己安装的SDXL／Illustrious模型。示例保存的模型名为`Illustrious\WAI_v17_illustrious.safetensors`；它只是模型选择值，不表示包内包含该模型。
3. 在**② Layout Editor**中修改全局提示和各人物提示，移动或缩放人物框。`width`、`height`和`gutter`都在这里设置，输出已连到其他节点。
4. 首次运行可保持示例参数，也可在**③**调整共用种子和采样设置。
5. 运行工作流。**⑥ Result**显示最终图像、布局预览、锚定掩码、取色预览图和实际采用的颜色块。
6. 运行成功后，编辑器会核对界面提示和后端生成的提示。两者一致时显示：`✓ The prompt the backend generated in the last run matches the editor.`。这检查的是提示文字，不是图像效果。

| 示例 | 初始布局 | 锚定颜色 |
|---|---|---|
| [COUPLE_Layout_Editor_Preview_Colour.json](example_workflows/COUPLE_Layout_Editor_Preview_Colour.json) | A：两个相接半幅框 | `estimate`，从独立预览取色 |
| [COUPLE_Layout_Editor_Fixed_White.json](example_workflows/COUPLE_Layout_Editor_Fixed_White.json) | C1：两个相离窄框 | `fixed`，白色`#FFFFFF` |

两个示例的初始设置均为**1024×1024**、batch size **1**、种子**50960261244645**、主采样**30步**、**Euler／simple**、**CFG 5**、空负向提示及`gutter = 0.03`。

取色预览采用**30步调度的前段进行6次更新**，不施加锚定；**第6次更新直接降到零噪声**，然后解码。它不是单独建立的6步调度。主生成随后从同一种子重新开始，在**0—10步**施加锚定，再解除约束，且不添加新噪声，完成余下**20步**。预览更新不计入主采样的30步。

Fixed White示例仍会执行已连接的预览分支；`fixed`模式选择颜色时不使用预览图。

## 使用编辑器

| 操作 | 控件 |
|---|---|
| 移动人物框 | 拖动框内部 |
| 改变大小 | 选中后拖动边缘或角上的控制点 |
| 输入精确坐标 | 修改人物卡片的`x1`、`x2`、`y1`、`y2`；坐标为0—1的画布比例 |
| 添加人物 | **+ Add character**，或双击画布空白处 |
| 复制或删除人物 | 选中后点**Duplicate**或**Delete** |
| 调整提示顺序 | 使用人物卡片的**↑／↓** |
| 临时排除人物 | 取消人物的启用勾选；其提示和区域均不参与输出 |
| 撤销修改 | **↶ Undo** |
| 载入参考布局 | **Load reference layout…** |
| 导入提示 | 展开**Import from an existing COUPLE prompt**，粘贴后点**Import** |
| 改画布尺寸或间隔带 | 使用节点的`width`、`height`、`gutter` |

人物名称和卡片颜色仅用于界面，不写进提示。勾选**Snap 0.01**时，拖动按0.01对齐；取消后按0.001对齐。生成的坐标保留两位小数，必要时保留三位。

下拉菜单提供七种参考布局：**A**、**B · 5 characters**、**B · 7 characters**、**C1**及**C2 · overlap 25%／50%／75%**。载入参考布局也会替换全局和人物提示。

画布图例分别表示：

- **灰色：** 所有启用人物框以外的部分，在第一阶段锚定。
- **红色：** 人物框相接处的间隔带，也在第一阶段锚定。
- **深色重叠标记：** 共享区，不锚定。
- **框内：** 除被锚定的间隔带外，自由生成。

统计行显示画布尺寸、间隔带宽度、锚定面积（框外加间隔带）和重叠面积。单独的`free_mask`图中，**白色表示自由生成，黑色表示锚定**，与编辑器的彩色显示不同。

左右相接时，`gutter`按画布宽度的比例计算；上下相接时按高度比例计算。设为`0`可关闭间隔带，但仍保留所有人物框外的锚定。

## 节点参考

四个节点均位于`promptcontrol/couple_bg_anchor`菜单。

| 节点 | 组件版本 | 输入 → 输出 | 用途 |
|---|---|---|---|
| **PC: COUPLE Layout Editor** | 1.0.1 | `layout_config`、`width`、`height`、`gutter` → `prompt`、`width`、`height`、`gutter`、`layout_preview` | 编辑区域并输出共用COUPLE提示；`layout_config`由画布管理 |
| **PC: COUPLE Layout Anchor (v2)** | 2.0.0 | `latent`、`vae`、`text`、`color`、`gutter` → `latent`、`free_mask` | 编码常色背景，为第一阶段准备锚定潜变量和噪声掩码 |
| **PC: COUPLE Layout Release (v2)** | 2.0.0 | `latent` → `latent` | 在第二阶段前将整个画布恢复为自由生成 |
| **PC: Background Colour Estimate (v2.1)** | 2.1.0 | `image`、`mode`、`fixed_color` → `color`、`swatch` | 从预览估色，或直接输出固定颜色 |

编辑器本身不施加锚定。示例将它的同一条提示连接到Prompt Control的文本节点、LoRA节点和锚定节点。锚定持续到哪一步由两段采样器控制，不由锚定节点内部计时。

## 锚定颜色怎么选

- **`estimate`：** 读取预览图顶部和两侧上部边缘，选出明亮、通道颜色差异较小的像素，逐通道取中位数；合格像素不足时回退白色。相接区域、简单浅色背景可从Preview Colour示例开始。
- **`fixed`：** 直接输出`fixed_color`。白色背景上的相离人物框可从Fixed White示例开始，也可为自己的背景指定其他常色。

`fixed_color`不改变`estimate`的回退颜色，后者固定回退白色。可以在**⑥ Result**的颜色块中检查实际采用的颜色。

## 提示格式与限制

使用编辑器的比例坐标格式：

```text
2girls, simple background, white background, COUPLE(0.00 0.50, 0.00 1.00, 1.00) (girlA, red hair, blue sweater), COUPLE(0.50 1.00, 0.00 1.00, 1.00) (girlB, blue hair, red sweater)
```

每个区域为`COUPLE(x1 x2, y1 y2, weight)`，坐标满足`0 ≤ x1 < x2 ≤ 1`及`0 ≤ y1 < y2 ≤ 1`。权重须为0.01的正整数倍（默认`1.00`）。Prompt Control按两位小数读取COUPLE权重，所以`0.005`、`0.125`这类数值会被编辑器拒绝。

本编辑器支持Prompt Control语法的一个子集。导入时拒绝像素坐标、超过三个的COUPLE参数，以及`AND`、`MASK`、`IMASK`、`MASKW`、`MASK_SIZE`、`FEATHER`、`AREA`、`FILL`。调度可以写在单个提示框内，例如人物提示中的`[girl:boy:0.5]`，但每个提示框内的`[`与`]`必须成对：COUPLE区域不能放进调度。全局和人物文本框不能嵌入额外的区域命令。编辑器检查布局和格式约束，不完整验证Prompt Control语法；组装提示文字时会去除首尾空白及末尾逗号。此格式使用Prompt Control默认的512×512掩码网格。

## 常见问题

| 现象 | 检查方法 |
|---|---|
| 出现节点已注册的`[comfyui-layout-editor] WARNING` | 关闭ComfyUI，将重复独立包移到`custom_nodes`之外后重启。即使没有警告，也应检查文件夹；警告能否发现重复与加载顺序有关 |
| 界面还是旧版，或没有画布 | 重启ComfyUI、按**Ctrl+F5**，检查节点加载信息和浏览器扩展设置 |
| 缺少`PCLazyTextEncode`或`PCLazyLoraLoader` | 安装／启用**comfyui-prompt-control**后重启；这两个节点由该依赖提供 |
| `No COUPLE regions found` | 将编辑器的`prompt`输出连接到锚定节点的`text`，并至少保留一个提示非空的启用人物 |
| 锚定节点提示`WARNING: nothing to anchor`，或编辑器提示`no area to anchor` | 布局没有留下可约束的框外部分或有效间隔带。检查布局预览和`gutter`；此时仍可进行无锚定采样 |
| 提示与后端上次输出不一致 | 修改后重新运行；若仍不一致，检查是否同时安装了多份编辑器 |
| 导入或后端格式错误 | 按上方支持的格式填写，并在运行前查看生成的提示 |

## 本地测试

在节点包目录中，使用包含NumPy和Pillow的Python环境运行；一致性测试还需要`PATH`中有Node.js：

```sh
python -B tests/test_package.py
python -B tests/test_editor_core.py
python -B tests/test_parity.py
python -B tests/test_couple_regions.py
python -B tests/test_layout.py
python -B tests/test_bgcolour.py
```

这些检查涉及节点注册、源码一致性、示例连线、提示处理、掩码计算、估色及Python与JavaScript的一致性，不加载模型或执行扩散采样。节点包导入测试用轻量替代模块代替PyTorch和ComfyUI接口，不能代替在ComfyUI中加载节点并运行示例。

## 来源与许可

锚定／释放和取色模块来自[comfyui-layout-anchoring](https://github.com/Citru-Gan/comfyui-layout-anchoring/tree/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/4_layout_anchoring/custom_nodes)，文件内容保持不变，仅调整节点模块文件名以便合并到本包。

七套参考提示与[公开实验配置](https://github.com/Citru-Gan/comfyui-layout-anchoring/blob/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/5_inputs_and_records/experiment_configuration.md)一致。本仓库提供可安装节点与示例，不收录实验记录或模型权重。

许可为**GPL-3.0**，见[LICENSE](LICENSE)、[NOTICE.md](NOTICE.md)及[CHANGELOG.md](CHANGELOG.md)。软件引用信息见[CITATION.cff](CITATION.cff)。感谢ComfyUI和Prompt Control的作者；本包保留的解析辅助函数也来自Prompt Control。
