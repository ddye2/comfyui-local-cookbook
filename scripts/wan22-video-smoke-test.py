# -*- coding: utf-8 -*-
"""Wan 2.2 TI2V-5B 本地冒烟测试：通过 ComfyUI API 提交工作流并等待视频产出。

用法（ComfyUI 服务器需已在 127.0.0.1:8188 运行）:
    python wan22-video-smoke-test.py [工作流api.json路径]

退出码 0 = 成功产出视频；非 0 = 失败（错误信息打印到 stdout）。
"""
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

BASE = "http://127.0.0.1:8188"
WF = sys.argv[1] if len(sys.argv) > 1 else r"workflows\wan2.2-ti2v-5b-api.json"
TIMEOUT_S = 45 * 60  # 模型首次加载 + 采样 + 解码的总预算


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def post_prompt(workflow):
    data = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/prompt", data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))["prompt_id"]


def main():
    wf_path = Path(WF)
    if not wf_path.is_absolute():
        wf_path = Path(__file__).parent / wf_path
    workflow = json.loads(wf_path.read_text(encoding="utf-8"))

    # 前置检查：服务器在线、所需模型文件已完整下载
    stats = get("/system_stats")
    print(f"[ok] server online, comfyui {stats.get('system', {}).get('comfyui_version', '?')}")

    models = {
        "diffusion_models/wan2.2_ti2v_5B_fp16.safetensors": 9_999_658_848,
        "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors": 6_735_906_897,
        "vae/wan2.2_vae.safetensors": 1_409_400_960,
    }
    root = Path(__file__).parent / "models"
    for rel, expected in models.items():
        p = root / rel
        if not p.exists():
            print(f"[fail] missing model file: {rel}")
            return 2
        if p.stat().st_size < expected - 1024 * 1024:
            print(f"[fail] incomplete model file: {rel} ({p.stat().st_size} < {expected})")
            return 2
    print("[ok] all 3 model files complete")

    pid = post_prompt(workflow)
    print(f"[ok] queued prompt_id={pid}")

    t0 = time.time()
    last_status = None
    while time.time() - t0 < TIMEOUT_S:
        time.sleep(10)
        try:
            hist = get(f"/history/{pid}")
        except urllib.error.URLError as e:
            print(f"[warn] history poll failed: {e}")
            continue
        if pid not in hist:
            continue
        entry = hist[pid]
        status = entry.get("status", {})
        last_status = status
        if status.get("status_str") == "error":
            print("[fail] execution error:")
            for m in status.get("messages", []):
                print("   ", m)
            return 3
        outputs = entry.get("outputs", {})
        if outputs:
            print(f"[ok] finished in {int(time.time() - t0)}s")
            ok = False
            for node_id, node_out in outputs.items():
                for video in (
                    node_out.get("gifs", [])
                    + node_out.get("videos", [])
                    + [v for v in node_out.get("images", []) if str(v.get("filename", "")).lower().endswith((".mp4", ".webm", ".mkv", ".mov"))]
                ):
                    fname = video.get("filename", "")
                    subdir = video.get("subfolder", "")
                    ftype = video.get("type", "output")
                    print(f"[ok] node {node_id} output: {ftype}/{subdir}/{fname}")
                    if ftype == "output":
                        f = (Path(__file__).parent / "output" / subdir / fname)
                        if f.exists():
                            print(f"[ok] file on disk: {f} ({f.stat().st_size / 1e6:.1f} MB)")
                            ok = True
            print("[result] SUCCESS" if ok else "[result] finished but no output video found")
            return 0 if ok else 4
    print(f"[fail] timeout after {TIMEOUT_S}s, last status: {last_status}")
    return 5


if __name__ == "__main__":
    sys.exit(main())
