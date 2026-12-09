# ComfyUI Local Cookbook

在 12GB 消费级显卡（RTX 5070）上本地跑通 ComfyUI 图像与视频生成的实操手册：**Qwen-Image 2.1 / Z-Image 量化图像 + Wan 2.2 视频**成对工作流，含冒烟测试、表情改善与关键帧分段长视频管线，全部经实测验证。

零自定义节点，纯 ComfyUI 原生部署，图像与视频模型共用同一个服务器实例。

## 实测数据（RTX 5070 12GB）

| 项目 | 配置 | 实测耗时 |
| --- | --- | --- |
| 图像生成（Qwen-Image 2.1 Turbo int8） | 1024×1024 | ~10–55 秒/张 |
| 视频生成（Wan 2.2 TI2V-5B，fp8 计算） | 832×480 / 81 帧 / 20 步 | ~80 秒/条 |
| 分段视频（关键帧链，49 帧/段） | 3 段全流程（含关键帧生图） | ~3 分钟 |

## 内容结构

```text
docs/        中文实操指南（原理、部署、图生图/参考图、视频、API 验证报告）
workflows/   ComfyUI 工作流，UI 版 + API 版成对（拖入浏览器即用 / 脚本调用）
scripts/     启动脚本与可复跑的验证脚本
```

- `docs/Wan2.2-本地视频生成使用指南.md`：Wan 2.2 部署与 12GB 显存调参、OOM 排查
- `docs/Qwen-Image-2.1-*`：Qwen-Image 2.1 量化部署、图生图与参考图（人物一致性）
- 表情改善（指南第 9 节）：Qwen-Image 特写首帧 + 表演式提示词，实测表情稳定性远好于纯文生视频
- 关键帧分段长视频（指南第 10 节）：动作拆解 → Qwen reference 关键帧约束 → 逐段 i2v → 拼接

## 快速开始

1. 部署 ComfyUI（本仓库指南基于 0.47.0，conda 环境 Python 3.12 + torch cu128 及以上，Blackwell 显卡需 sm_120 支持）
2. 按下表下载模型权重放入对应目录（权重不随仓库分发）：

| 模型 | 文件 | 放置目录 | 来源 |
| --- | --- | --- | --- |
| Qwen-Image 2.1 Turbo int8 | `qwen_image_2.1_turbo_int8_convrot.safetensors` | `models/diffusion_models/` | Comfy-Org 量化版 |
| Qwen3VL 8B W4A8 | `qwen3vl_8b_w4a8.safetensors` | `models/text_encoders/` | Comfy-Org 量化版 |
| Qwen-Image VAE | `qwen_image_2.1_vae_bf16.safetensors` | `models/vae/` | Comfy-Org |
| Wan 2.2 TI2V-5B | `wan2.2_ti2v_5B_fp16.safetensors`（9.31 GB） | `models/diffusion_models/` | Comfy-Org/Wan-2.2 |
| UMT5-XXL fp8 | `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | `models/text_encoders/` | Comfy-Org/Wan-2.2 |
| Wan 2.2 VAE | `wan2.2_vae.safetensors` | `models/vae/` | Comfy-Org/Wan-2.2 |

3. 启动：`scripts/start-comfyui-qwen21.bat`（按需改其中的 ComfyUI 路径与 conda 环境名）
4. 把 `workflows/*.json`（不带 `-api` 后缀的）拖入浏览器页面即可使用

## 冒烟测试

```bash
# ComfyUI 服务器启动后运行
python scripts/wan22-video-smoke-test.py
```

脚本会校验模型文件完整性、提交 `workflows/wan2.2-ti2v-5b-api.json`、等待生成并验证输出视频，退出码 0 表示全链路正常。

## 注意事项

- 各模型权重遵循其原始许可证（Wan 2.2 为 Apache 2.0；Qwen-Image 遵循其官方许可），请自行下载并遵守。
- 本仓库文档与脚本以 MIT 许可发布（见 LICENSE）。
- 低显存要点：Wan 2.2 用 `fp8_e4m3fn` 计算 + 832×480 起步；OOM 时先降帧数（4n+1 规则）再降分辨率，详见指南第 5 节。
