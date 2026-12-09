# Qwen Image 2.1 Turbo 本地使用指南

## 1. 当前环境

- 模型：Qwen Image 2.1 Turbo INT8
- 文本编码器：Qwen3-VL 8B W4A8
- 运行界面：ComfyUI 0.47.0
- Conda 环境：`comfyui-qwen21`
- 显卡：NVIDIA GeForce RTX 5070 12GB
- ComfyUI 目录：`C:\ddye-work\F-ddye\ComfyUI`

模型文件位于：

```text
C:\ddye-work\F-ddye\ComfyUI\models\diffusion_models\qwen_image_2.1_turbo_int8_convrot.safetensors
C:\ddye-work\F-ddye\ComfyUI\models\text_encoders\qwen3vl_8b_w4a8.safetensors
C:\ddye-work\F-ddye\ComfyUI\models\vae\qwen_image_2.1_vae_bf16.safetensors
```

## 2. 启动 ComfyUI

双击运行：

```text
C:\ddye-work\F-ddye\start-comfyui-qwen21.bat
```

看到以下提示表示启动成功：

```text
To see the GUI go to: http://127.0.0.1:8188
```

然后在浏览器中打开：

```text
http://127.0.0.1:8188
```

注意：

- 启动后的命令行窗口需要保持打开。
- 不要重复启动多个 ComfyUI 实例，否则可能提示 8188 端口被占用。
- 停止服务时，在命令行窗口按 `Ctrl+C`，或者直接关闭该窗口。

## 3. 加载工作流

推荐工作流：

```text
C:\ddye-work\F-ddye\ComfyUI\workflows\qwen-image-2.1-turbo-w4a8.json
```

加载方法：

1. 打开 ComfyUI。
2. 将工作流 JSON 文件直接拖入浏览器页面；或者点击菜单中的 `Open` / `Load`。
3. 确认工作流没有红色缺失节点。
4. 修改 `Text Encode Qwen Image 2.1` 节点中的提示词。
5. 点击 `Queue` 或 `Run` 开始生成。

工作流已经配置好：

- Qwen Image 2.1 Turbo INT8 主模型
- Qwen3-VL 8B W4A8 文本编码器
- Qwen Image 2.1 BF16 VAE
- Euler 采样器
- Turbo 官方 8 步 Sigma 调度
- CFG 1.0
- INT8 KV Cache

## 4. 推荐生成参数

首次使用建议保持以下参数：

| 参数 | 推荐值 | 说明 |
|---|---:|---|
| Width | 1024 | 首次测试的稳定尺寸 |
| Height | 1024 | 首次测试的稳定尺寸 |
| Batch size | 1 | 12GB 显存不要同时生成多张 |
| Steps | 8 | Turbo 模型的官方步数 |
| CFG | 1.0 | 默认不使用负面提示词 |
| Sampler | Euler | 与官方 Turbo 工作流一致 |
| Cache device | Auto | 自动使用显存与内存 |
| Cache dtype | INT8 | 减少缓存占用 |

不要随意修改 `Manual Sigmas`：

```text
1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0
```

这组数值是 Turbo 模型可以使用 8 步生成的关键配置。

## 5. 常用分辨率

建议使用 32 的倍数，并保持单张生成：

| 用途 | 分辨率 |
|---|---:|
| 方形图片 | 1024 × 1024 |
| 横向配图 | 1216 × 832 |
| 竖向海报 | 832 × 1216 |
| 16:9 配图 | 1344 × 768 |
| 9:16 竖图 | 768 × 1344 |

Qwen Image 2.1 支持更高分辨率，但 RTX 5070 12GB 不建议一开始直接使用 2048×2048。先在 1024 级别确认构图，再尝试提高分辨率。

如果高分辨率出现显存不足：

1. 将 Batch size 保持为 1。
2. 降低 Width 和 Height。
3. 关闭其他占用显存的软件。
4. 重启 ComfyUI，释放已经缓存的模型。

## 6. 提示词写法

模型支持中文和英文。英文长描述通常更容易精确控制整体风格，图片中需要出现的中文可以保留中文原文。

### 基础结构

```text
图片类型 + 主体 + 场景 + 构图 + 光线 + 色彩 + 材质 + 风格 + 需要显示的准确文字
```

### 海报示例

```text
A clean editorial poster for a personal local AI studio, dark charcoal background,
precise white grid, vivid cyan and warm red accents. The large central headline reads
"LOCAL AI LAB", with a smaller Chinese subtitle reading "本地模型实验室". Include a
compact workstation and abstract model-node diagrams, crisp typography, balanced modern
Swiss graphic design, no watermark.
```

### 摄影示例

```text
A cinematic photograph of a quiet home workspace at night, a compact computer on a
wooden desk, soft cyan monitor light, warm desk lamp from the left, realistic materials,
subtle reflections, shallow depth of field, calm and focused atmosphere, no watermark.
```

### 中文示例

```text
一张现代科技杂志封面，深灰色背景，青色与红色作为点缀，中央是一套简洁的本地 AI
工作站，周围分布模型节点和连接线。顶部大标题准确显示“本地模型实验室”，排版清晰，
瑞士国际主义平面设计风格，构图规整，无水印。
```

## 7. 图片文字生成建议

Qwen Image 系列比较擅长生成图片文字，但仍应注意：

- 将必须准确显示的文字放在英文双引号中。
- 明确说明文字的位置、大小、颜色和行数。
- 一张图中不要放太多需要精确拼写的小号文字。
- 大标题通常比小号正文稳定。
- 中文标题可以较准确，但密集中文正文仍可能出现伪字。

例如：

```text
The large white headline across the top reads "本地模型实验室" exactly, in one line.
No other readable text appears in the image.
```

## 8. 负面提示词

当前工作流使用 CFG 1.0，默认可以将负面提示词留空。

如果确实需要负面提示词，可以提高 CFG，但这会改变官方 Turbo 的默认路径。建议先通过正向提示词直接描述需要避免的内容，例如：

```text
clean background, no watermark, no extra text, no duplicated objects
```

## 9. 随机种子

`Random Noise` 节点控制随机种子：

- 使用同一个种子和相同参数，可以复现相近结果。
- 设置为生成后随机化，可以每次获得不同构图。
- 找到满意构图后，固定种子，再小幅调整提示词。

推荐工作方式：

1. 先随机生成多次寻找构图。
2. 记录满意图片的种子。
3. 固定种子，调整颜色、文字、材质和细节。

## 10. 输出文件

默认生成目录：

```text
C:\ddye-work\F-ddye\ComfyUI\output
```

当前工作流的文件名前缀为：

```text
Qwen21_Turbo_W4A8
```

测试图片：

```text
C:\ddye-work\F-ddye\ComfyUI\output\Qwen21_Turbo_W4A8_00001_.png
```

PNG 文件通常包含工作流信息。将生成的 PNG 拖回 ComfyUI 页面，可以重新载入该图片对应的生成工作流和参数。

## 11. 命令行自动测试

ComfyUI 启动后，可以运行：

```powershell
conda run -n comfyui-qwen21 python C:\ddye-work\F-ddye\scripts\run_qwen21_test.py
```

API 工作流文件：

```text
C:\ddye-work\F-ddye\ComfyUI\workflows\qwen-image-2.1-turbo-w4a8-api.json
```

脚本会提交一次 1024×1024、8 步生成任务，等待任务完成，并打印输出图片路径和总耗时。

## 12. 常见问题

### 无法打开 127.0.0.1:8188

检查启动窗口中是否出现报错。如果端口被占用，可以先关闭已有 ComfyUI 进程，再重新运行启动脚本。

### 工作流提示模型不存在

检查三个模型文件是否仍在对应目录中，并刷新浏览器或重启 ComfyUI。

### CUDA Out of Memory

1. 将 Batch size 设置为 1。
2. 将分辨率降回 1024×1024 或更低。
3. 关闭浏览器硬件加速、游戏和其他 AI 程序。
4. 重启 ComfyUI。

### 首次生成比后续生成慢

首次任务需要读取模型、初始化 CUDA 和建立缓存，因此通常更慢。后续使用相同模型时可能更快。

### 小号文字出现乱码或伪字

减少图片中的文字数量，增大字号，并明确要求除标题外不要出现其他可读文字。需要完全准确的正文时，建议先生成无文字底图，再使用图像编辑软件添加正文。

## 13. 后续测试新模型的建议

以后引入新图像模型时，建议每个模型保留：

1. 独立的模型文件目录或明确的文件清单。
2. 一份可视化工作流 JSON。
3. 一份 API 工作流 JSON。
4. 固定的测试提示词、分辨率和种子。
5. 测试结果记录，包括速度、显存、文字能力、写实能力和风格表现。

这样可以逐步形成个人的本地图像模型测试工作台，并方便后续整理到 GitHub。
