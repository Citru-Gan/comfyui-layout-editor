# comfyui-layout-editor

[English](README.md) · 版本 **1.1.2**

在画布上调整人物区域，为每个人物填写提示词，再选择背景内容。本ComfyUI节点包配合[Prompt Control](https://github.com/asagi4/comfyui-prompt-control)使用，提供三个可直接打开的示例工作流。

## 功能

- 拖动、缩放人物框，编辑坐标和各自的提示词。
- 载入双人物、五人物、七人物的示例布局，包括相接、相离和重叠的人物框。
- 选择固定颜色、从预览估计一种颜色，或生成背景底图。
- 在采样前段约束人物框外及间隔带的背景，再释放约束完成余下采样。

人物框用于引导布局，生成的人物仍可能越过框线。

![ComfyUI中的COUPLE布局编辑器](docs/images/editor-panel-c1.png)

## 安装

需要安装**ComfyUI**、**[comfyui-prompt-control](https://github.com/asagi4/comfyui-prompt-control)**，并准备一个**SDXL／Illustrious模型**。示例使用模型自带的VAE。

选择一种安装方式：

- **Git：** 在ComfyUI的`custom_nodes`目录打开终端，运行：

  ```sh
  git clone https://github.com/Citru-Gan/comfyui-layout-editor.git
  ```

- **ZIP：** 通过**Code → Download ZIP**下载，解压后将节点文件夹改名为`comfyui-layout-editor`，放入`custom_nodes`。`__init__.py`应直接位于`custom_nodes/comfyui-layout-editor`内。
- **ComfyUI-Manager：** 如果Manager提供**Install via Git URL**，填入`https://github.com/Citru-Gan/comfyui-layout-editor`。

重启ComfyUI，在浏览器按**Ctrl+F5**刷新。

## 选择示例

按希望得到的背景选择工作流。每个示例都可以修改人物框和提示词。

| 希望使用的背景 | 工作流 | 用途 |
|---|---|---|
| 白色 | [Fixed White](example_workflows/COUPLE_Layout_Editor_Fixed_White.json) | 以白色锚定背景，初始为两个相离框 |
| 根据图像估计的简单浅色 | [Preview Colour](example_workflows/COUPLE_Layout_Editor_Preview_Colour.json) | 从快速预览中估计一种颜色，初始为两个相接框 |
| 草地、天空等场景 | [Background Plate](example_workflows/COUPLE_Layout_Editor_Background_Plate.json) | 单独生成背景底图，以底图内容锚定背景 |

需要**指定某一种纯色**（包括黑色）时，可从Fixed White开始，在**④**中修改`fixed_color`，模式保持`fixed`，并将全局提示中的`white background`改为目标背景颜色。需要使用自己的图片时，见[背景图片接入说明](docs/USER_GUIDE_zh-CN.md#使用自己的背景图)。

## 首次生成

1. 将上表中的工作流JSON拖入ComfyUI，或从**Workflow → Browse Templates**打开示例。
2. 在**① Load Checkpoint**中选择自己安装的模型。
3. 在**② Layout Editor**中填写全局提示和各人物提示，拖动或缩放人物框。也可用**Load example layout…**载入预设；载入会替换当前人物和提示词。
4. 在编辑器中设置图像尺寸和`gutter`。首次运行可保持**③**的示例参数，也可修改主采样种子。
5. 使用Background Plate时，在全局提示与**④ Background prompt**中描述相同场景，背景提示中保留`no humans`。**Background plate seed**应与**Seed**不同；底图沿用主采样种子时，场景可能过锐、过饱和。
6. 运行工作流，查看**⑥ Result**中的最终图像、布局及锚定区域预览；Background Plate示例还显示底图。

## 常见问题

| 问题 | 处理方法 |
|---|---|
| 提示缺少模型或节点 | 重新选择本机已安装的模型；缺少`PCLazyTextEncode`或`PCLazyLoraLoader`时，安装或启用Prompt Control |
| 编辑器没有显示，或仍是旧菜单 | 重启ComfyUI，按**Ctrl+F5**，检查节点加载消息 |
| 提示节点重复 | 检查是否重复安装了同一组节点，见[重复节点排查](docs/USER_GUIDE_zh-CN.md#重复节点) |
| 写了场景提示，背景仍为白色或出现白条 | 检查取色模式和颜色块。估色只输出一种颜色，合格像素不足时会回退白色；场景背景使用Background Plate |
| 最终图的场景过锐或过饱和 | 底图与主采样使用不同种子，尝试其他底图种子，并查看底图预览 |
| 底图尺寸与画布不一致 | 按画布尺寸生成底图；使用自己的图片时，在VAE Encode前调整尺寸 |
| 人物越过框线 | 人物框引导生成，不裁切最终图像；调整人物框和提示词后检查结果 |
| 提示词导入报错 | 检查[支持的提示格式](docs/USER_GUIDE_zh-CN.md#提示格式与限制) |

更多说明：[详细使用](docs/USER_GUIDE_zh-CN.md) · [开发与测试](docs/DEVELOPMENT.md#中文说明) · [更新日志](CHANGELOG.md)。

本包采用**GPL-3.0**，见[LICENSE](LICENSE)及[来源与致谢](NOTICE.md)。软件引用信息见[CITATION.cff](CITATION.cff)。
