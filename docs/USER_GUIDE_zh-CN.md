# 详细使用说明

[返回快速开始](../README_zh-CN.md) · [English](USER_GUIDE.md)

## 编辑器操作

调整节点大小时，画布会随可用空间缩放，为提示区上方的统计行和图例留出位置。这不会改变`width`和`height`设置的生成图像尺寸。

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
| 载入示例布局 | **Load example layout…** |
| 导入提示 | 展开**Import from an existing COUPLE prompt**，粘贴后点**Import** |
| 改画布尺寸或间隔带 | 使用节点的`width`、`height`、`gutter` |

人物名称和卡片颜色仅用于界面，不写进提示。勾选**Snap 0.01**时，拖动按0.01对齐；取消后按0.001对齐。生成的坐标保留两位小数，必要时保留三位。

下拉菜单提供七种示例布局，完整名称见下方的来源与编号对照。载入示例会替换当前人物，以及全局和人物提示。

画布图例分别表示：

- **灰色：** 所有启用人物框以外的部分，在第一阶段锚定。
- **红色：** 人物框相接处的间隔带，也在第一阶段锚定。
- **深色重叠标记：** 共享区，不锚定。
- **框内：** 除被锚定的间隔带外，自由生成。

统计行显示画布尺寸、间隔带宽度、锚定面积（框外加间隔带）和重叠面积。单独的`free_mask`图中，**白色表示自由生成，黑色表示锚定**，与编辑器的彩色显示不同。

左右相接时，`gutter`按画布宽度的比例计算；上下相接时按高度比例计算。设为`0`可关闭间隔带，但仍保留所有人物框外的锚定。

## 采样与预览

示例的初始设置为**1024×1024**、batch size **1**、主采样种子**50960261244645**、主采样**30步**、**Euler／simple**、**CFG 5**、空负向提示及`gutter = 0.03`。运行时选择自己安装的模型；示例保存的`Illustrious\WAI_v17_illustrious.safetensors`是相对模型名称。

Preview Colour和Fixed White的取色预览使用**30步调度的前段，执行6次更新**，不施加锚定。第6次更新直接降到零噪声后解码。主生成随后用同一种子重新开始，在**0—10步**施加锚定，再释放约束，且不添加新噪声，完成余下**20步**。预览更新不计入主采样的30步。Fixed White仍运行已连接的预览分支，但固定颜色选择不使用预览图。

Background Plate采用独立的**完整30步**背景采样分支，使用自己的种子（默认**1**）和只描述场景的提示。主分支随后在**0—10步**施加锚定，释放后不添加新噪声，完成余下**20步**。完整底图采样在主采样30步之外执行，与6次更新的取色预览不同。

成功运行后，编辑器比较界面提示与后端输出，一致时显示`✓ The prompt the backend generated in the last run matches the editor.`。该状态确认提示文字一致，生成效果需查看图像。

## 节点连接

五个节点均位于`promptcontrol/couple_bg_anchor`菜单。

| 节点 | 输入 → 输出 | 用途 |
|---|---|---|
| **PC: COUPLE Layout Editor** | `layout_config`、`width`、`height`、`gutter` → `prompt`、`width`、`height`、`gutter`、`layout_preview` | 编辑区域并输出共用COUPLE提示；`layout_config`由画布管理 |
| **PC: COUPLE Layout Anchor (v2)** | `latent`、`vae`、`text`、`color`、`gutter` → `latent`、`free_mask` | 编码常色背景，为第一阶段准备锚定潜变量和噪声掩码 |
| **PC: COUPLE Layout Anchor (Background Plate)** | `latent`、`plate`、`text`、`gutter` → `latent`、`free_mask` | 第一阶段将所有人物框外及间隔带固定为背景底图潜变量；第二阶段前用v2释放节点解除约束 |
| **PC: COUPLE Layout Release (v2)** | `latent` → `latent` | 在第二阶段前将整个画布恢复为自由生成 |
| **PC: Background Colour Estimate (v2.1)** | `image`、`mode`、`fixed_color` → `color`、`swatch` | 从预览估色，或直接输出固定颜色 |

编辑器本身不施加锚定。示例将它的同一条提示连接到Prompt Control的文本节点、LoRA节点和锚定节点。锚定持续到哪一步由两段采样器控制，不由锚定节点内部计时。

## 锚定内容的选择

- **Background plate（背景底图）：** 在所有人物框外及间隔带中使用场景内容。草地、天空等背景可从Background Plate示例开始，相离框和相接框都可使用。底图也支持深色背景；需要黑色背景时，可将背景提示写为`simple background, black background, no humans`。
- **`estimate`：** 读取预览图顶部和两侧上部边缘，选出明亮、通道颜色差异较小的像素，逐通道取中位数；合格像素不足时回退白色。它只输出一种颜色，不能提供场景的空间细节。深色或饱和背景可能使合格像素不足，白色锚定因而可能表现为白色背景或相接框之间的白色条带。简单浅色背景可从Preview Colour示例开始。
- **`fixed`：** 直接输出`fixed_color`。需要指定纯色时使用，包括黑色（`#000000`）或饱和色；Fixed White示例的初始值为白色（`#FFFFFF`），改色时还应将全局提示中的`white background`改为目标背景颜色。

`fixed_color`不改变`estimate`的回退颜色，后者固定回退白色。可在两个纯色示例的**⑥ Result**中查看颜色块，确认实际采用的颜色。

## 背景底图

Background Plate示例先用只描述场景的提示生成背景，再在第一阶段用该底图的潜变量锚定所有人物框外及间隔带。锚定掩码的几何规则与v2纯色锚定相同。v2释放节点解除约束后，第二阶段使用包含全局提示和人物提示的完整COUPLE条件，在整个画布上继续去噪。

- 在编辑器的全局提示与**④ Background prompt**中描述相同的场景，并在背景提示中保留`no humans`。使用底图前先查看底图预览。
- 如果人物框没有延伸到画布底边，框下方在第一阶段会锚定为底图。需要为人物下半身留出生成空间时，可将人物框向底边延伸。
- 底图使用**自己的种子**，与主采样的**③ Seed**分开。示例的**③ Background plate seed = 1**。底图沿用③ Seed时，场景可能过锐、过饱和。如果场景过锐或过饱和，可以更换底图种子，并将底图预览与最终图一起检查。
- 底图潜变量的高、宽和通道数必须与画布潜变量一致；不一致时节点会报错，不自动缩放底图。
- 该示例在主生成流程之外增加一条完整的背景采样分支。

### 使用自己的背景图

连接**Load Image** → 缩放到画布尺寸（例如用**Upscale Image**缩放到1024×1024）→ 用检查点自带的VAE做**VAE Encode** → 将潜变量接到锚定节点的`plate`输入。原画布潜变量仍接到`latent`输入。此时**④**的背景提示和底图采样器都不再需要；若要避免这条闲置分支继续采样，还应断开或删除**⑥**中原底图采样分支的预览输出。

- 锚定节点只将图片潜变量复制到所有人物框外及间隔带。自由生成区域内仍按示例从噪声开始生成人物。
- 图片在第一阶段，即第0步到*anchor until step*之间被固定。第二阶段解除约束后从现有潜变量继续采样，背景的布局、颜色和细节仍可改变。请在全局提示中描述图片场景，使主生成也受到相应条件引导。
- 编码前将图片尺寸调整为画布尺寸，并使用检查点自带的VAE，保持潜变量格式兼容。
- 独立底图种子的设置只适用于采样生成的底图；载入自己的图片不需要底图采样器。

## 提示格式与限制

使用编辑器的比例坐标格式：

```text
2girls, simple background, white background, COUPLE(0.00 0.50, 0.00 1.00, 1.00) (girlA, red hair, blue sweater), COUPLE(0.50 1.00, 0.00 1.00, 1.00) (girlB, blue hair, red sweater)
```

每个区域为`COUPLE(x1 x2, y1 y2, weight)`，坐标满足`0 ≤ x1 < x2 ≤ 1`及`0 ≤ y1 < y2 ≤ 1`。权重须为0.01的正整数倍（默认`1.00`）。Prompt Control按两位小数读取COUPLE权重，所以`0.005`、`0.125`这类数值会被编辑器拒绝。

本编辑器支持Prompt Control语法的一个子集。导入时拒绝像素坐标、超过三个的COUPLE参数，以及`AND`、`MASK`、`IMASK`、`MASKW`、`MASK_SIZE`、`FEATHER`、`AREA`、`FILL`。调度可以写在单个提示框内，例如人物提示中的`[girl:boy:0.5]`，但每个提示框内的`[`与`]`必须成对：COUPLE区域不能放进调度。全局和人物文本框不能嵌入额外的区域命令。编辑器检查布局和格式约束，不完整验证Prompt Control语法；组装提示文字时会去除首尾空白及末尾逗号。此格式使用Prompt Control默认的512×512掩码网格。

## 重复节点

如果ComfyUI报告节点重复注册，先关闭ComfyUI，检查是否安装了同一组节点的其他副本。旧独立包可能名为`comfyui-couple-layout-editor`、`comfyui-couple-layout-anchor`或`comfyui-couple-bgcolour`。将重复包移到`custom_nodes`之外作为备份，再重启。**comfyui-prompt-control仍是依赖，需要保留。**重复检测与加载顺序有关；怀疑重复但没有警告时，也应检查文件夹。

## 来源与预设编号

括号里的编号用于对应[已公开的参考配置](https://github.com/Citru-Gan/comfyui-layout-anchoring/blob/3c5a2f4c4aa6cf15731266d60cc9bf2516577414/5_inputs_and_records/experiment_configuration.md)。名称前半部分说明布局，载入预设也会载入相应提示。

| 菜单名称 | 编号 | 布局 |
|---|---|---|
| `Two characters · boxes touching (A)` | `A` | 两个相接半幅框 |
| `Five characters · side by side (B5)` | `B5` | 五个并排框 |
| `Seven characters · side by side (B7)` | `B7` | 七个并排框 |
| `Two characters · boxes apart (C1)` | `C1` | 两个相离窄框 |
| `Two characters · overlap 25% (C2_25)` | `C2_25` | 两个重叠25%的框 |
| `Two characters · overlap 50% (C2_50)` | `C2_50` | 两个重叠50%的框 |
| `Two characters · overlap 75% (C2_75)` | `C2_75` | 两个重叠75%的框 |


重叠预设的百分比以单个人物框的宽度为分母。源码归属保留在[NOTICE](../NOTICE.md)中。组件版本、参考环境与测试命令见[开发与测试](DEVELOPMENT.md#中文说明)。
