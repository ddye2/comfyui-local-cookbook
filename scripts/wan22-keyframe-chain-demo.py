# -*- coding: utf-8 -*-
"""动作拆解 + 关键帧约束的分段视频生成管线。

阶段 keyframes: 以 input/wan22_expr_first_frame.png 为人物参照，用 Qwen-Image
  reference 生图生成 3 个动作关键帧（同一人、同场景、不同动作）。
阶段 videos: 每个关键帧作为 Wan 2.2 i2v 的首帧各生成一段视频，最后 ffmpeg 拼接。

用法: python wan22-keyframe-chain-demo.py keyframes|videos|all
产出: output/Qwen_Keyframe_*.png, output/video/wan22_chain_seg*.mp4,
      output/video/wan22_chain_final.mp4
"""
import json, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8188"
ROOT = Path(__file__).parent
ANCHOR = "wan22_expr_first_frame.png"  # input/ 下的人物锚点图

KEYFRAME_PROMPTS = [
    # 关键帧 1：坐在窗边看书
    "以参考图中的女性为主体，完全保留她的长相、发型和衣着。场景为同一家咖啡馆的窗边座位，"
    "她坐姿放松地捧着一本打开的纸质书，目光落在书页上，表情平静专注。中景，暖色窗光，"
    "浅景深，真实摄影风格。",
    # 关键帧 2：合上书，望向窗外微笑
    "以参考图中的女性为主体，完全保留她的长相、发型和衣着。同一间咖啡馆窗边座位，"
    "书已合上放在桌上，她转头望向窗外，脸上带着温柔的微笑，眼神明亮。中景，暖色窗光，"
    "浅景深，真实摄影风格。",
    # 关键帧 3：起身站在窗边伸展
    "以参考图中的女性为主体，完全保留她的长相、发型和衣着。她已起身站在咖啡馆的大窗边，"
    "双臂向上舒展，面带满足的笑容，晨光洒在她身上。中景，暖色调，浅景深，真实摄影风格。",
]

SEGMENT_PROMPTS = [
    "She reads the book attentively, turns a page, then gently closes the book and rests it "
    "on the table, her gaze beginning to lift toward the window. Cozy cafe, warm window light, "
    "medium shot, natural motion, cinematic.",
    "She gazes out the window with growing delight, her expression softening into a warm "
    "smile, then she rises from her chair and steps toward the window. Cozy cafe, warm light, "
    "medium shot, natural motion, cinematic.",
    "Standing by the cafe window, she stretches her arms overhead with a contented smile, "
    "enjoying the morning light, hair swaying slightly. Warm light, medium shot, "
    "natural motion, cinematic.",
]

NEGATIVE = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，静止，整体发灰，最差质量，低质量，"
    "JPEG压缩残留，丑陋的，残缺的，多余的手指，畸形的，毁容的，手指融合，"
    "静止不动的画面，杂乱的背景，面无表情，僵硬的脸"
)


def post(workflow):
    req = urllib.request.Request(BASE + "/prompt",
        data=json.dumps({"prompt": workflow}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=60).read().decode())["prompt_id"]
    except urllib.error.HTTPError as e:
        print("[fail] HTTP", e.code, e.read().decode("utf-8", "ignore")[:2000])
        raise


def wait(pid, timeout_s=40 * 60):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        time.sleep(5)
        hist = json.loads(urllib.request.urlopen(BASE + f"/history/{pid}", timeout=30).read().decode("utf-8"))
        if pid not in hist:
            continue
        entry = hist[pid]
        if entry.get("status", {}).get("status_str") == "error":
            print("[fail]", json.dumps(entry["status"], ensure_ascii=False)[:2000])
            return None
        outs = {}
        for node_id, out in entry.get("outputs", {}).items():
            for v in out.get("images", []):
                outs.setdefault(node_id, []).append(v)
        if outs:
            print(f"[ok] {int(time.time()-t0)}s")
            return outs
    print("[fail] timeout", pid)
    return None


def gen_keyframes():
    wf = json.loads((ROOT / "workflows/qwen-image-2.1-turbo-reference-edit-api.json").read_text(encoding="utf-8"))
    wf["4"]["inputs"]["image"] = ANCHOR
    for i, prompt in enumerate(KEYFRAME_PROMPTS, 1):
        wf["5"]["inputs"]["prompt"] = prompt
        wf["8"]["inputs"]["noise_seed"] = 3000 + i
        print(f"== keyframe {i}/3 (Qwen reference edit) ==")
        outs = wait(post(wf))
        if not outs:
            raise SystemExit(f"[fail] keyframe {i}")
        for node_id, vs in outs.items():
            for v in vs:
                if v.get("type") == "output" and v["filename"].lower().endswith(".png"):
                    src = ROOT / "output" / v.get("subfolder", "") / v["filename"]
                    dst = ROOT / "input" / f"wan22_chain_key_{i}.png"
                    shutil.copy(src, dst)
                    print(f"[ok] {dst}")


def gen_videos():
    base = json.loads((ROOT / "workflows/wan2.2-ti2v-5b-api.json").read_text(encoding="utf-8"))
    base["7"]["inputs"]["text"] = NEGATIVE
    segs = []
    for i, prompt in enumerate(SEGMENT_PROMPTS, 1):
        wf = json.loads(json.dumps(base))
        wf["6"]["inputs"]["text"] = prompt
        wf["55"]["inputs"].update({"width": 832, "height": 480, "length": 49, "batch_size": 1})
        wf["55"]["inputs"]["start_image"] = ["70", 0]
        wf["70"] = {"class_type": "LoadImage", "inputs": {"image": f"wan22_chain_key_{i}.png"}}
        wf["3"]["inputs"]["seed"] = 4000 + i
        wf["58"]["inputs"]["filename_prefix"] = f"video/wan22_chain_seg{i}"
        print(f"== segment {i}/3 (Wan i2v) ==")
        outs = wait(post(wf))
        if not outs:
            raise SystemExit(f"[fail] segment {i}")
        for node_id, vs in outs.items():
            for v in vs:
                if v.get("type") == "output" and v["filename"].lower().endswith(".mp4"):
                    segs.append(ROOT / "output" / v.get("subfolder", "") / v["filename"])
    # 拼接
    final = ROOT / "output" / "video" / "wan22_chain_final.mp4"
    lst = ROOT / "output" / "video" / "concat_list.txt"
    lst.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(final)], check=True)
    print(f"[ok] final: {final} ({final.stat().st_size/1e6:.1f} MB, 3x49 frames)")
    # 每段抽首尾帧供 QC
    for i, s in enumerate(segs, 1):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(s),
                        "-vf", "select='eq(n\\,0)+eq(n\\,48)'",
                        "-fps_mode", "vfr", str(s.with_name(s.stem + "_qc_%d.png"))], check=False)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("keyframes", "all"):
        gen_keyframes()
    if stage in ("videos", "all"):
        gen_videos()
    print("[done]")
