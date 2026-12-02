# Development and tests

[Quick start](../README.md) · [中文说明](#中文说明)

## Versions and reference environment

Package version: **1.1.1**.

| Component | Version |
|---|---|
| PC: COUPLE Layout Editor | 1.0.2 |
| PC: COUPLE Layout Anchor (v2) | 2.0.0 |
| PC: COUPLE Layout Anchor (Background Plate) | 1.0.0 |
| PC: COUPLE Layout Release (v2) | 2.0.0 |
| PC: Background Colour Estimate (v2.1) | 2.1.0 |

The implementation reference is ComfyUI **0.8.0** (`fc0cb10`), Prompt Control **3.0.0-beta.4** (`f9c5da7`) and ComfyUI frontend **1.35.9**. Use the Python environment supplied with your ComfyUI installation. The nodes use NumPy, PyTorch and Pillow; Node.js is needed only for the Python–JavaScript parity and JavaScript syntax checks.

## Tests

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

The numerical and package tests do not check browser rendering. For a UI change, refresh ComfyUI with **Ctrl+F5**, inspect the menu and select an example layout to check that its prompts load.

## Source preservation

The five modules `nodes_anchor.py`, `couple_regions.py`, `layout.py`, `nodes_bgcolour.py` and `bgcolour.py` retain the source contents documented in [NOTICE](../NOTICE.md). Their original comments and notices remain, and the package tests check their hashes. Keep computational regression checks separate from changes to UI wording. Version history is in [CHANGELOG](../CHANGELOG.md).

## 中文说明

### 版本与参考环境

整包版本为**1.1.1**，上表列出五个组件的版本。

实现参考环境为ComfyUI **0.8.0**（`fc0cb10`）、Prompt Control **3.0.0-beta.4**（`f9c5da7`）及ComfyUI前端**1.35.9**。使用ComfyUI所带的Python环境；节点使用NumPy、PyTorch与Pillow。Node.js只用于Python与JavaScript一致性测试和JavaScript语法检查。

### 测试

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

`tests/test_plate.py`使用真实张量，将背景底图锚定节点与ComfyUI的**InvertMask → LatentCompositeMasked → SetLatentNoiseMask**逐项比较。请使用带PyTorch的ComfyUI Python，并传入包含`nodes.py`和`comfy_extras`的ComfyUI目录：

```text
<ComfyUI Python> -B tests/test_plate.py <ComfyUI目录>
```

不传目录参数时，测试打印`SKIP`并以状态码0退出。完整运行检查126组提示、画布尺寸、间隔带及batch组合，并检查尺寸错误和输入保护；使用替代VAE，不加载模型权重，不生成图像。

预期结果：节点包**22/22**、编辑器核心**57/57**、Python与JavaScript **400/400**个案例一致（**156**个有效）、区域解析**22/22**、布局**13/13**、估色**8/8**；传入ComfyUI目录时，底图测试的**5/5**组检查通过。`SKIP`不表示张量等价检查已通过。

数值和节点包测试不检查浏览器排版。界面文字更改后，可在ComfyUI中按**Ctrl+F5**，查看菜单并选择一个示例布局，检查提示是否载入。

### 源码保留

`nodes_anchor.py`、`couple_regions.py`、`layout.py`、`nodes_bgcolour.py`和`bgcolour.py`五个模块保留[NOTICE](../NOTICE.md)中说明的源码内容及原注释、来源声明，节点包测试会核对其哈希。计算回归检查与界面文字修改分别记录，版本历史见[CHANGELOG](../CHANGELOG.md)。
