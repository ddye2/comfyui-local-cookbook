# 第一阶段：本地 ComfyUI API 冒烟验证

## 结论

本地 ComfyUI API 链路已经跑通。

本次验证没有修改现有工作流和测试脚本，只做了服务启动和一次端到端调用。

## 验证对象

- ComfyUI 地址：`http://127.0.0.1:8188`
- 测试脚本：`scripts/run_qwen21_test.py`
- 工作流：`ComfyUI/workflows/qwen-image-2.1-turbo-w4a8-api.json`
- 模型：Qwen Image 2.1 Turbo INT8

## 验证流程

1. 启动 ComfyUI。
2. 调用 `/system_stats` 确认服务就绪。
3. 通过脚本提交 `/prompt`。
4. 轮询 `/history/{prompt_id}`。
5. 等待任务完成。
6. 确认输出 PNG 文件存在。

## 启动命令

```powershell
Start-Process -FilePath "C:\ddye-work\F-ddye\ComfyUI\start-comfyui-qwen21.bat" -WorkingDirectory "C:\ddye-work\F-ddye\ComfyUI" -WindowStyle Hidden
```

## 执行命令

```powershell
python scripts\run_qwen21_test.py
```

## 本次结果

```text
Submitted prompt: c9ccb300-c635-4615-9566-cb99ac486aab
Completed in 9.1 seconds
C:\ddye-work\F-ddye\ComfyUI\output\Qwen21_Turbo_W4A8_00007_.png
```

输出文件：

```text
C:\ddye-work\F-ddye\ComfyUI\output\Qwen21_Turbo_W4A8_00007_.png
```

文件大小约为 `1.0 MB`。

## 第一阶段验收项

| 验收项 | 状态 |
|---|---|
| ComfyUI 可启动 | 通过 |
| API 服务可访问 | 通过 |
| 工作流可提交 | 通过 |
| 任务可完成 | 通过 |
| 可获取生成结果 | 通过 |
| 不修改现有代码 | 通过 |

## 下一步

第一阶段完成后，后续可以进入第二阶段：

```text
写一个最小云端任务服务，只负责创建任务和保存状态。
```

第二阶段仍然不需要把模型部署到云端，也不需要暴露本机 ComfyUI 端口。
