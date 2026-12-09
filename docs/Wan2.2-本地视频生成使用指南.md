# Wan 2.2 TI2V-5B 本地视频生成使用指南

## 1. 当前环境

- 模型：Wan 2.2 TI2V-5B（文生视频 / 图生视频一体，FP16 权重，加载时按 FP8 计算）
- 文本编码器：UMT5-XXL FP8 E4M3FN Scaled
- VAE：Wan 2.2 VAE
- 运行界面：ComfyUI 0.47.0（原生 Wan 节点，无自定义节点）
- Conda 环境：`comfyui-qwen21`（与 Qwen-Image 共用，无需新建）
- 显卡：NVIDIA GeForce RTX 5070 12GB
- ComfyUI 目录：`C:\ddye-work\F-ddye\ComfyUI`

模型文件位于：

```text
C:\ddye-work\F-ddye\ComfyUI\models\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors   (9.31 GB)
C:\ddye-work\F-ddye\ComfyUI\models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors (6.27 GB)
C:\ddye-work\F-ddye\ComfyUI\models\vae\wan2.2_vae.safetensors                          (1.31 GB)
```

来源：Comfy-Org 官方重打包（HF 镜像 `hf-mirror.com/Comfy-Org/Wan-2.2`，ModelScope 同名仓库可互换）。

## 2. 启动 ComfyUI

与 Qwen-Image 使用同一个服务器，双击运行：

```text
C:\ddye-work\F-ddye\start-comfyui-qwen21.bat
```

看到 `To see the GUI go to: http://127.0.0.1:8188` 后，浏览器打开 <http://127.0.0.1:8188>。

注意：

- 图像工作流和视频工作流共用一个实例，切换只需换工作流，不用重启服务器。
- 生成视频前后不要同时跑 Qwen-Image 任务，12GB 显存经不起两个大模型同时占用。
- 服务器日志窗口保持打开；`Ctrl+C` 停止。

## 3. 加载工作流

推荐工作流（已按 12GB 显存调整）：

```text
C:\ddye-work\F-ddye\ComfyUI\workflows\wan2.2-ti2v-5b.json
```

加载方法：

1. 将工作流 JSON 拖入浏览器页面，或菜单 `Open`。
2. 确认无红色缺失节点。
3. 修改正向提示词（`CLIPTextEncode` 节点，英文效果最佳）。
4. 点击 `Queue` 开始生成。

节点链路：`UNETLoader(wan2.2_ti2v_5B_fp16, fp8_e4m3fn)` → `ModelSamplingSD3(shift=8)` → `KSampler(20步, cfg=5, uni_pc, simple)` → `VAEDecode` → `CreateVideo(24fps)` → `SaveVideo`，输出保存在 `output\video\wan22_5b_*.mp4`。

## 4. 文生视频与图生视频

- **文生视频**：直接用默认工作流，不连 `LoadImage`（`Wan22ImageToVideoLatent` 的 start_image 为可选）。
- **图生视频**：把 `LoadImage` 的输出连到 `Wan22ImageToVideoLatent` 的 `start_image` 输入，图片会被放大/裁切到工作流分辨率，首帧之后的画面由模型生成。
- **与 Qwen-Image 联动（推荐）**：先用 Qwen-Image 2.1 出高质量首帧存到 `input\` 目录，再用本工作流做图生视频，提示词遵循度和画质都明显好于纯文生视频。

## 5. 12GB 显存注意事项

默认参数 `832x480 / 81帧 / 20步` 是 12GB 显存的安全档（官方模板的 `1280x704 / 121帧` 需要更大显存）。

- 首次生成约 5–15 分钟（含模型加载），之后每次约 3–10 分钟，取决于分辨率和帧数。
- 显存不足（日志出现 `CUDA out of memory`）时依次尝试：
  1. 帧数 81 → 49 或 33（`length` 参数，必须是 4n+1）；
  2. 分辨率 832x480 → 640x480 或 512x320；
  3. 生成前重启 ComfyUI 服务器（清空残留显存缓存）。
- `UNETLoader` 的 `weight_dtype` 保持 `fp8_e4m3fn`；改成 `default`（FP16 计算）画质略升但 12GB 很容易 OOM。
- ComfyUI 会自动在显存与内存间搬移权重（日志里的 offloading 信息是正常现象，不是错误）。

## 6. 命令行冒烟测试

不开浏览器、纯命令行验证整条链路（ComfyUI 服务器需已启动）：

```text
cd C:\ddye-work\F-ddye\ComfyUI
C:\Users\Administrator\anaconda3\Scripts\activate.bat comfyui-qwen21
python wan22-video-smoke-test.py
```

脚本会提交 `workflows\wan2.2-ti2v-5b-api.json`，等待生成完成并校验 `output\video\` 下的视频文件；退出码 0 表示成功。

## 7. 参数速查

| 参数 | 推荐值 | 说明 |
| --- | --- | --- |
| 分辨率 | 832x480 | 显存富余后可试 1280x704 |
| 帧数 | 81（约 3.4 秒 @24fps） | 4n+1 规则；121 帧 ≈ 5 秒 |
| 步数 | 20 | 官方默认；追速度可降到 12–15 |
| CFG | 5.0 | 官方默认 |
| 采样器 | uni_pc / simple | 官方默认 |
| ModelSamplingSD3 shift | 8 | 官方默认 |
| fps | 24 | `CreateVideo` 节点，输出仅变播放速度，不影响生成 |

## 8. 常见问题

- **首次运行特别慢**：正常。加载 17GB 模型 + 权重转 FP8 + 首次 kernel 编译都算在内，第二次起明显变快。
- **生成到一半报错**：优先怀疑显存，按第 5 节降参数；重试前重启服务器。
- **想更快**：下载官方蒸馏 LoRA（`lightx2v 4steps`，见 Comfy-Org 仓库 `split_files/loras/`），步数可降到 4–8 步，需在 `ModelSamplingSD3` 之后串接 `LoraLoader`。
- **提示词写法**：主体 + 场景 + 运动 + 镜头，一句完整英文最稳；中文提示词质量不稳定（文本编码器是多语 UMT5，但训练以英文为主）。

## 9. 人物表情差怎么改善

实测有效的做法（按效果排序）：

1. **Qwen-Image 出特写首帧 + 图生视频（最有效）**：先用 Qwen-Image 生成一张带明确表情的近景/特写首帧（提示词写清表情：warm genuine smile, eyes crinkled 等），存入 `input\`，再连到 `Wan22ImageToVideoLatent` 的 `start_image`。表情和人物形象都被首帧锚定，效果远好于纯文生视频。2026-12-04 实测：同一段表演提示词，i2v 全程保持笑容与眼神戏，t2v 表情不稳定且人物长相随机。
2. **景别收紧**：全景/中远景里人脸只有几十像素，任何模型都做不好表情。提示词明确写 `medium close-up` / `close-up` + `shallow depth of field`。
3. **表演式提示词（分镜描述）**：把表情写成随时间展开的动作序列，例如 `She takes a sip, then her expression slowly brightens into a warm smile, eyes crinkling. She glances toward the window and lets out a small laugh.`。只写 smiling 一类静态词效果差。负向提示词加 `面无表情，僵硬的脸`。
4. **帧数降不降都行，但别用 4 步蒸馏 LoRA 出人脸**：蒸馏版对细微肌肉运动的损失最明显。

根因说明：TI2V-5B 是 Wan 家族最小档，人眼演技是先天弱项；以上方法是把“表情”从模型自由发挥变成由首帧和提示词显式控制。如果对表情控制有专业需求（如驱动虚拟角色口型/表情），需要 Animate-2-14B 级别的专用模型，12GB 显存跑不动。

复现实验脚本：`wan22-expression-demo.py`（生成首帧→i2v→t2v 对照→抽帧），视频在 `output\video\wan22_expr_*.mp4`。

## 10. 动作拆解 + 关键帧约束的分段视频（动作序列长视频）

把一段长动作拆成多个节拍，每个节拍先用 Qwen-Image（reference 图模式，保证同一个人）生成关键帧，再用 Wan 图生视频逐段生成，最后拼接。2026-12-04 实测三段式管线（看书→合书望窗→起身伸展）：

```text
① 拆解动作    写成 N 个节拍（每拍约 2 秒）
② 生成关键帧  Qwen-Image reference 生图，人物锚点图固定不变，
              每帧提示词只改动作/姿势，全部参考同一个人锚点（防止链式漂移）
③ 逐段 i2v    Wan 每段首帧 = 对应关键帧，段内提示词描述该拍动作，
              并让动作结尾对齐下一张关键帧的姿势（衔接更顺）
④ 拼接        ffmpeg concat 或 ComfyUI 原生 ConcatenateVideo 节点
```

实测效果：动作演进符合设计、表情全程在线（含大笑）；人物长相发型保持，但**衣着会漂移**（reference 生图保脸不保衣，第三段毛衣变成了蕾丝上衣）。需要严格换装一致时，在关键帧提示词里显式重申衣着描述，或对关键帧先做服装国定编辑。

复现脚本：`wan22-keyframe-chain-demo.py`（阶段 keyframes / videos 分开跑），关键帧在 `input\wan22_chain_key_*.png`，成品在 `output\video\wan22_chain_final.mp4`。

进阶方向：段间跳变敏感时，可抽上一段尾帧作下一段首帧（ffmpeg 抽帧 + LoadImage）平滑衔接，代价是误差会逐段累积；两种方式可以交替使用。
