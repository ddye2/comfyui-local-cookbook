# -*- coding: utf-8 -*-
"""表情改善对比实验：
A) 纯文生视频（对照组）：同一段表演提示词，无首帧
B) Qwen-Image 出特写首帧 + Wan 图生视频（实验组）
产出两条视频并抽取首/中/尾帧 PNG 供人工对比。
"""
import json, shutil, subprocess, time, urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8188"
ROOT = Path(__file__).parent

ACTING_PROMPT = (
    "A young woman sits in a cozy cafe holding a cup of tea. She takes a gentle sip, "
    "then her expression slowly brightens into a warm genuine smile, eyes crinkling softly. "
    "She glances toward the window and lets out a small laugh. Natural micro-movements, "
    "subtle head motion, golden window light, steam rising from the cup. "
    "Medium close-up, shallow depth of field, cinematic, photorealistic."
)
NEGATIVE = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，"
    "最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
    "画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，"
    "杂乱的背景，三条腿，背景人很多，倒着走，僵硬的脸，面无表情"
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


def wait(pid, timeout_s=45 * 60):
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
        results = {}
        for node_id, out in entry.get("outputs", {}).items():
            for v in out.get("images", []):
                results.setdefault(node_id, []).append(v)
        if results:
            print(f"[ok] {int(time.time()-t0)}s")
            return results
    print("[fail] timeout", pid)
    return None


# ---------- 1) Qwen-Image 生成特写首帧 ----------
qwen_wf = json.loads((ROOT / "workflows/qwen-image-2.1-turbo-w4a8-api.json").read_text(encoding="utf-8"))
qwen_wf["4"]["inputs"]["prompt"] = (
    "Medium close-up photograph of a young woman in a cozy cafe, holding a cup of tea close to her lips, "
    "warm genuine smile, eyes slightly crinkled, golden window light, soft steam, shallow depth of field, "
    "natural skin texture, photorealistic, no watermark."
)
qwen_wf["5"]["inputs"]["width"] = 1280
qwen_wf["5"]["inputs"]["height"] = 720
qwen_wf["8"]["inputs"]["noise_seed"] = 77

print("== A0: generating first frame with Qwen-Image ==")
imgs = wait(post(qwen_wf))
first_frame = None
if imgs:
    for node_id, vs in imgs.items():
        for v in vs:
            if v.get("type") == "output" and v["filename"].lower().endswith(".png"):
                src = ROOT / "output" / v.get("subfolder", "") / v["filename"]
                first_frame = ROOT / "input" / "wan22_expr_first_frame.png"
                shutil.copy(src, first_frame)
                print(f"[ok] first frame: {first_frame} ({first_frame.stat().st_size/1e6:.1f} MB)")
if first_frame is None:
    raise SystemExit("[fail] no first frame generated")

# ---------- 2) Wan 图生视频（实验组）与纯文生视频（对照组） ----------
wan_base = json.loads((ROOT / "workflows/wan2.2-ti2v-5b-api.json").read_text(encoding="utf-8"))
wan_base["6"]["inputs"]["text"] = ACTING_PROMPT
wan_base["7"]["inputs"]["text"] = NEGATIVE

i2v = json.loads(json.dumps(wan_base))
i2v["55"]["inputs"]["start_image"] = ["70", 0]
i2v["70"] = {"class_type": "LoadImage", "inputs": {"image": "wan22_expr_first_frame.png"}}
i2v["3"]["inputs"]["seed"] = 202612
i2v["58"]["inputs"]["filename_prefix"] = "video/wan22_expr_i2v"

t2v = json.loads(json.dumps(wan_base))
t2v["3"]["inputs"]["seed"] = 202612
t2v["58"]["inputs"]["filename_prefix"] = "video/wan22_expr_t2v"

print("== A1: Wan i2v with expressive first frame ==")
wait(post(i2v))
print("== A2: Wan t2v baseline (same prompt, no image) ==")
wait(post(t2v))

# ---------- 3) 抽帧 ----------
for tag in ("i2v", "t2v"):
    vids = sorted((ROOT / "output" / "video").glob(f"wan22_expr_{tag}_*.mp4"))
    if not vids:
        print(f"[fail] no video for {tag}")
        continue
    v = vids[-1]
    print(f"[video] {tag}: {v}")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v),
                    "-vf", "select='eq(n\\,0)+eq(n\\,40)+eq(n\\,80)'",
                    "-fps_mode", "vfr", str(v.with_name(v.stem + "_frame_%d.png"))], check=False)
print("[done] all artifacts in output/video/")
