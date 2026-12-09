# Qwen Image 2.1 图生图与参考图生成指南

## 1. 先区分四种需求

“根据图片生成图片”通常包含四种不同任务：

| 任务 | 目标 | 推荐方式 |
|---|---|---|
| 图生图重绘 | 保留大致构图，整体换风格或内容 | VAE Encode + 加噪采样 |
| 参考图编辑 | 理解参考图中的人物、物体、服装或风格后生成 | Qwen Image 2.1 原生参考图输入 |
| 结构控制 | 严格保留姿势、轮廓、深度或边缘 | ControlNet / Fun Control |
| 局部重绘 | 只修改遮罩覆盖的区域 | Inpaint 工作流 |

当前已安装的 Qwen Image 2.1 Turbo 最适合先使用“原生参考图编辑”。

## 2. 当前推荐方案：Qwen 原生参考图编辑

Qwen Image 2.1 的 `Text Encode Qwen Image 2.1` 节点可以直接接收参考图。图片会同时参与：

1. 视觉文本编码，让模型理解图片中的人物、物体、颜色和场景。
2. VAE 编码，形成模型编辑时使用的参考 latent。
3. 输出与第一张参考图尺寸匹配的空 latent，交给采样器生成。

这不是传统的“把原图加一点噪声再重画”，而是模型原生的多模态图像编辑方式。

### 节点连接

```text
Load Image ───────────────────────────┐
                                     ↓ image_1
CLIP Loader ───────────────→ Text Encode Qwen Image 2.1
VAE Loader ──────────────────────────┘
                                     ├→ positive / negative → CFG Guider
                                     └→ latent → Sampler Custom Advanced

UNET Loader → Qwen Image 2.1 Cache → CFG Guider
Random Noise ───────────────────────→ Sampler Custom Advanced
Euler + Manual Sigmas ──────────────→ Sampler Custom Advanced
Sampler → VAE Decode → Save Image
```

关键点：

- `Load Image` 输出连接到 `TextEncodeQwenImage21` 的 `image_1`。
- `VAE Loader` 必须连接到 `TextEncodeQwenImage21` 的 `vae`。
- 采样器的 `latent_image` 使用文本编码节点的第三个输出 `latent`。
- 参考图编辑时不要继续使用原来的 `Empty Latent Image` 输出。

## 3. 在 ComfyUI 中操作

已经准备好适配本机模型的界面工作流：

```text
ComfyUI/workflows/qwen-image-2.1-turbo-reference-edit-official.json
```

操作步骤：

1. 打开 ComfyUI。
2. 将上述 JSON 拖入浏览器画布，或者通过 `Workflow → Open` 加载。
3. 在 `Load Image` 中选择参考图。
4. 保持 `refine_prompt` 关闭。本机没有安装额外的 Qwen 3.5 提示词增强模型。
5. 在正向提示词中明确写出“保留什么”和“修改什么”。
6. 保持 `custom_size` 关闭，让输出尺寸跟随第一张参考图。
7. 点击 `Queue` 生成。

当前模型设置已经替换为：

```text
扩散模型：qwen_image_2.1_turbo_int8_convrot.safetensors
文本编码器：qwen3vl_8b_w4a8.safetensors
VAE：qwen_image_2.1_vae_bf16.safetensors
采样器：Euler
步数：8
CFG：1.0
缓存：Auto + INT8
```

## 4. 提示词写法

参考图编辑的提示词最好按照以下顺序：

```text
参考对象 + 必须保留的内容 + 要修改的内容 + 最终视觉效果
```

### 换背景

```text
以图1为基础，保持人物身份、五官、发型、服装、姿势和镜头构图不变。
只将背景替换为雨夜中的上海街道，路面有霓虹灯倒影，写实电影摄影，光线自然。
```

### 换服装

```text
保持图1人物的脸部特征、发型、身体比例、姿势、背景和构图不变。
只把人物服装改为深灰色商务西装、白衬衫和黑色领带，真实布料质感。
```

### 风格转换

```text
保留图1中的人物、姿势、建筑布局、镜头角度和所有物体位置。
将整张图片转换为细腻的日系动画电影风格，柔和光照，干净线条，丰富背景细节。
```

### 产品图

```text
严格保留图1产品的外形、比例、结构、品牌标识和材质。
将背景改为纯白摄影棚，增加柔和顶光和自然接触阴影，商业产品摄影，画面干净。
```

提示词原则：

- 先写“保持不变”的内容，再写修改目标。
- 一次尽量只修改一类内容。
- 使用“只修改”“保持不变”“位置不变”等明确指令。
- 不要同时要求保留背景又要求彻底替换整个环境。

## 5. 多张参考图

`Text Encode Qwen Image 2.1` 支持继续增加 `image_2`、`image_3` 等输入。

典型用法：

```text
图1：人物身份和姿势
图2：服装款式
图3：环境与配色
```

对应提示词：

```text
使用图1中的人物身份、五官、发型和姿势；让人物穿上图2中的服装；
采用图3中的室内环境、灯光和配色。保持自然的人体比例，写实摄影效果。
```

建议先从 1～2 张参考图开始。参考图越多，视觉编码和缓存占用越高，而且多张图片之间的冲突也更难控制。

## 6. 与传统图生图的区别

传统图生图通常是：

```text
Load Image → VAE Encode → KSampler latent_image
```

然后通过 `denoise` 控制改动幅度：

| Denoise | 常见效果 |
|---:|---|
| 0.15～0.30 | 小幅润色，较强保留原图 |
| 0.35～0.55 | 保留构图，明显改变风格和细节 |
| 0.60～0.80 | 大幅重绘，只保留部分结构 |
| 0.85～1.00 | 接近重新生成 |

这种方法适合 SDXL 等带标准 `KSampler denoise` 工作流的模型。当前 Qwen Image 2.1 Turbo 使用官方 8 步手动 Sigma 调度，优先使用它的原生参考图编辑方式，不建议为了得到一个 `denoise` 滑块而替换官方采样设置。

## 7. 为什么有时不能严格保留姿势或人脸

原生参考图输入属于“语义和视觉参考”，不是逐像素复制。模型会在以下目标之间权衡：

- 参考图内容。
- 编辑提示词。
- 新场景的合理性。
- 模型自身的生成先验。

因此，即使提示词写了“保持姿势不变”，大幅更换场景或服装时仍可能改变姿态、脸部细节或镜头构图。

如果要求更严格，应使用：

- **姿势保持**：OpenPose ControlNet。
- **轮廓保持**：Canny、Lineart 或 SoftEdge ControlNet。
- **空间保持**：Depth ControlNet。
- **人物身份保持**：兼容当前模型的 FaceID/IP-Adapter，或训练人物 LoRA。
- **产品结构保持**：边缘/深度控制加参考图编辑。
- **只改一小块**：Inpaint 遮罩。

这些方案通常需要额外模型，并会增加显存占用。RTX 5070 12GB 建议一次只增加一种控制能力。

## 8. 已验证的本地结果

精简 API 工作流：

```text
ComfyUI/workflows/qwen-image-2.1-turbo-reference-edit-api.json
```

测试输入：

```text
ComfyUI/input/reference.png
```

测试输出：

```text
ComfyUI/output/Qwen21_Reference_Edit_00001_.png
```

本次测试使用单张 1024×1024 参考图，在现有 12GB 显存配置上成功完成，没有 OOM。

## 9. 当前推荐的推进顺序

1. 先使用单张参考图测试换背景、换服装和风格转换。
2. 再测试双参考图，例如“人物图 + 服装图”。
3. 如果人物姿势变化太大，再增加姿势或深度控制。
4. 如果只想修改局部区域，再建立 Inpaint 工作流。
5. 最后才考虑 FaceID、LoRA 和多控制模块叠加。

