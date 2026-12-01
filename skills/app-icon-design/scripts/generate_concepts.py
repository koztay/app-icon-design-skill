#!/usr/bin/env python3
"""Generate raster icon concepts with an image model through the kie.ai API.

  python3 generate_concepts.py --out icon-work/gen --name ribbon --prompt "..." [--n 2]
  python3 generate_concepts.py --out icon-work/gen --name ribbon --prompt-file prompt.txt --ref current-icon.png
  python3 generate_concepts.py --credits

Writes <out>/<name>-1.png, <name>-2.png ... as 1024 px full-bleed squares, ready for icon_audit.py and
icon_lineup.py, plus <name>.json with the prompt, model, task ids and credits used.

The key is read from $KIE_API_KEY, from --env-file, or from a .env file in the current folder or its parents.
It is never printed. Only the prompt and the files passed with --ref leave this machine.

Models (--model): gpt-image (GPT Image 2.6 Sunburst, default), nano-banana-pro, nano-banana-2-1,
gpt-image-economy, seedream (5.5), ideogram (V3), or any raw kie.ai model string with --input-json.

Cost: drafts are 1K at medium quality. Add --final only for the chosen icon (4K, high quality, several times the
price). The credits used are printed and saved per run; report them to the user.

Write the prompt as one or two short sentences describing a real physical object ("an origami letter M folded
from amber paper, studio photo on a near-black backdrop"). The script appends only the framing (square, full-bleed,
no text); pass --raw-prompt to send the prompt exactly as written.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

API = "https://api.kie.ai"
UPLOAD_HOSTS = ["https://kieai.redpandaai.co", API]

# Kept short on purpose: long lists of constraints and words like "vector", "clean", "app icon" push image
# models toward flat clip art. The prompt itself should describe a real object; this only fixes the framing.
SUFFIX = (
    " Square image. The backdrop fills the whole frame to every edge: no rounded corners, no border, no text, "
    "no watermark. The object is centred and fills about two thirds of the width."
)


def model_request(model, prompt, refs, resolution, quality="medium"):
    """Map a short model name to (kie model string, input dict)."""
    if model == "nano-banana-pro":
        return "nano-banana-pro", {"prompt": prompt, "image_input": refs, "aspect_ratio": "1:1",
                                   "resolution": resolution, "output_format": "png"}
    if model == "nano-banana-2-1":
        return "nano-banana-2-1", {"prompt": prompt, "image_input": refs, "aspect_ratio": "1:1",
                                   "resolution": resolution, "output_format": "png"}
    if model == "gpt-image":
        body = {"prompt": prompt, "aspect_ratio": "1:1", "resolution": resolution, "quality": quality,
                "background": "opaque", "output_format": "png"}
        if refs:
            body["input_urls"] = refs
            return "gpt-image-2-6/sunburst-image-to-image", body
        return "gpt-image-2-6/sunburst-text-to-image", body
    if model == "gpt-image-economy":
        body = {"prompt": prompt, "aspect_ratio": "1:1", "background": "opaque", "output_format": "png"}
        if refs:
            body["input_urls"] = refs
            return "gpt-image-2-6/economy-image-to-image", body
        return "gpt-image-2-6/economy-text-to-image", body
    if model == "seedream":
        body = {"prompt": prompt[:5000], "aspect_ratio": "1:1", "size": "2K", "output_format": "png",
                "background": "opaque"}
        if refs:
            body["image_urls"] = refs
            return "seedream/5-5-image-to-image", body
        return "seedream/5-5-text-to-image", body
    if model == "ideogram":
        return "ideogram/v3-text-to-image", {"prompt": prompt[:5000], "rendering_speed": "QUALITY",
                                             "style": "DESIGN", "expand_prompt": False,
                                             "image_size": "square_hd"}
    return model, {"prompt": prompt}


def find_key(env_file):
    key = os.environ.get("KIE_API_KEY") or os.environ.get("KIE_AI_API_KEY")
    if key:
        return key.strip()
    files = [env_file] if env_file else []
    if not env_file:
        d = os.getcwd()
        while True:
            for name in (".env", ".env.local"):
                files.append(os.path.join(d, name))
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    for path in files:
        if not path or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("export "):
                    line = line[7:]
                k, _, v = line.partition("=")
                if k.strip() in ("KIE_API_KEY", "KIE_AI_API_KEY", "KIEAI_API_KEY") and v.strip():
                    return v.strip().strip("'\"")
    sys.exit("No kie.ai key found. Set KIE_API_KEY, or pass --env-file <file containing KIE_API_KEY=...>.\n"
             "Do not fall back to another method: ask the user for the key.")


def call(key, method, url, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json",
        "User-Agent": "app-icon-design-skill"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                out = json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as err:
            try:
                out = json.loads(err.read().decode("utf-8", "replace"))
            except Exception:
                out = {"code": err.code, "msg": str(err)}
        except (urllib.error.URLError, TimeoutError) as err:
            out = {"code": 0, "msg": str(err)}
        code = out.get("code")
        if code in (429, 0, 500, 455) and attempt < 3:
            time.sleep(4 * (attempt + 1))
            continue
        return out
    return out


def fail(out, what):
    code, msg = out.get("code"), out.get("msg")
    hint = {401: "the key is invalid", 402: "the account is out of credits",
            422: "the request was rejected (wrong model name or parameter)"}.get(code, "")
    sys.exit(f"kie.ai {what} failed: code {code}: {msg}" + (f" ({hint})" if hint else ""))


def upload(key, path):
    path = iconlib.convert_to_png(path) if not path.lower().endswith(".png") else path
    with open(path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    body = {"base64Data": "data:image/png;base64," + b64, "uploadPath": "images/icon-refs",
            "fileName": f"ref-{int(time.time() * 1000)}.png"}
    out = {}
    for host in UPLOAD_HOSTS:
        out = call(key, "POST", host + "/api/file-base64-upload", body, timeout=120)
        url = (out.get("data") or {}).get("downloadUrl") if isinstance(out.get("data"), dict) else None
        if url:
            return url
    fail(out, "reference upload")


def wait(key, task_id, timeout):
    start, delay = time.time(), 3.0
    while time.time() - start < timeout:
        out = call(key, "GET", f"{API}/api/v1/jobs/recordInfo?taskId={task_id}")
        data = out.get("data") or {}
        state = data.get("state")
        if state == "success":
            result = data.get("resultJson") or "{}"
            urls = (json.loads(result) if isinstance(result, str) else result).get("resultUrls") or []
            return urls, data.get("creditsConsumed")
        if state == "fail":
            sys.exit(f"kie.ai task {task_id} failed: {data.get('failCode')} {data.get('failMsg')}")
        if out.get("code") not in (200, None) and state is None and time.time() - start > 30:
            fail(out, "status check")
        time.sleep(delay)
        delay = min(delay * 1.3, 10)
    sys.exit(f"kie.ai task {task_id} did not finish within {timeout} s")


def download(key, url, dest):
    def get(u):
        req = urllib.request.Request(u, headers={"User-Agent": "app-icon-design-skill"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    try:
        blob = get(url)
    except Exception:
        out = call(key, "POST", f"{API}/api/v1/common/download-url", {"url": url})
        link = out.get("data")
        if not isinstance(link, str):
            fail(out, "download")
        blob = get(link)
    raw = dest + ".raw"
    with open(raw, "wb") as fh:
        fh.write(blob)
    return raw


def normalise(raw, dest, size=1024):
    """Any image -> opaque, centre-cropped, size x size PNG."""
    with open(raw, "rb") as fh:
        is_png = fh.read(8) == b"\x89PNG\r\n\x1a\n"
    src = raw
    if not is_png:
        tmp = raw + ".png"
        for cmd in (["sips", "-s", "format", "png", raw, "--out", tmp], ["magick", raw, tmp],
                    ["convert", raw, tmp]):
            try:
                if subprocess.run(cmd, capture_output=True).returncode == 0 and os.path.isfile(tmp):
                    src = tmp
                    break
            except FileNotFoundError:
                continue
        else:
            sys.exit(f"{raw} is not a PNG and no converter (sips, ImageMagick) was found")
    w, h, px = iconlib.read_png(src)
    note = ""
    if w != h:
        side = min(w, h)
        x0, y0 = (w - side) // 2, (h - side) // 2
        px = [row[x0:x0 + side] for row in px[y0:y0 + side]]
        note = f"cropped {w}x{h} to a square"
        w = h = side
    if any(p[3] < 255 for row in px for p in row):
        px = iconlib.flatten(px, (0, 0, 0))
        px = [[(p[0], p[1], p[2], 255) for p in row] for row in px]
        note = (note + "; " if note else "") + "transparent pixels flattened onto black"
    if w != size:
        tmp_sq = raw + ".sq.png"
        iconlib.write_png(tmp_sq, w, h, px, alpha=False)
        for cmd in (["sips", "-z", str(size), str(size), tmp_sq, "--out", dest],
                    ["magick", tmp_sq, "-filter", "Lanczos", "-resize", f"{size}x{size}", dest]):
            try:
                if subprocess.run(cmd, capture_output=True).returncode == 0 and os.path.isfile(dest):
                    break
            except FileNotFoundError:
                continue
        else:
            if w > size:
                px = iconlib.downscale(w, h, px, size)
                iconlib.write_png(dest, size, size, px, alpha=False)
            else:
                iconlib.write_png(dest, w, h, px, alpha=False)
                note = (note + "; " if note else "") + f"kept at {w} px (no resizer found)"
        os.remove(tmp_sq)
    else:
        iconlib.write_png(dest, w, h, px, alpha=False)
    for f in (raw, raw + ".png"):
        if os.path.isfile(f):
            os.remove(f)
    return note


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", help="one or two short sentences: a real object, its material, the backdrop colour")
    ap.add_argument("--prompt-file", help="read the prompt from a file")
    ap.add_argument("--name", default="gen", help="base name of the output files")
    ap.add_argument("--out", default="gen", help="output folder")
    ap.add_argument("--n", type=int, default=2, help="number of variants (one task each; default 2)")
    ap.add_argument("--model", default="gpt-image")
    ap.add_argument("--resolution", choices=["1K", "2K", "4K"], help="default 1K (drafts); --final sets 4K")
    ap.add_argument("--final", action="store_true",
                    help="production quality (4K, high). Costs several times a draft: use only for the chosen icon")
    ap.add_argument("--ref", nargs="*", default=[], help="local reference images (uploaded to kie.ai for 24 h)")
    ap.add_argument("--input-json", help="raw JSON merged into the model input (for other models or parameters)")
    ap.add_argument("--raw-prompt", action="store_true", help="do not append the icon requirements")
    ap.add_argument("--env-file", help="file containing KIE_API_KEY=...")
    ap.add_argument("--timeout", type=int, default=600, help="seconds to wait per task")
    ap.add_argument("--credits", action="store_true", help="print the remaining credits and exit")
    args = ap.parse_args()

    key = find_key(args.env_file)
    if args.credits:
        out = call(key, "GET", f"{API}/api/v1/chat/credit")
        if out.get("code") != 200:
            fail(out, "credit check")
        print(f"credits  {out.get('data')}")
        return

    prompt = args.prompt or ""
    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as fh:
            prompt = fh.read().strip()
    if not prompt:
        ap.error("give --prompt or --prompt-file")
    full = prompt if args.raw_prompt else prompt.rstrip() + SUFFIX

    os.makedirs(args.out, exist_ok=True)
    refs = [upload(key, r) for r in args.ref]
    resolution = args.resolution or ("4K" if args.final else "1K")
    model, body = model_request(args.model, full, refs, resolution, "high" if args.final else "medium")
    if args.input_json:
        body.update(json.loads(args.input_json))

    tasks = []
    for _ in range(max(1, args.n)):
        out = call(key, "POST", f"{API}/api/v1/jobs/createTask", {"model": model, "input": body})
        task = (out.get("data") or {}).get("taskId") if isinstance(out.get("data"), dict) else None
        if not task:
            fail(out, "task creation")
        tasks.append(task)
    print(f"model    {model}   tasks {len(tasks)}   waiting ...")

    made, spent, index = [], 0.0, 0
    for task in tasks:
        urls, credits = wait(key, task, args.timeout)
        spent += float(credits or 0)
        for url in urls:
            index += 1
            dest = os.path.join(args.out, f"{args.name}-{index}.png")
            note = normalise(download(key, url, dest), dest)
            made.append(dest)
            print(f"image    {dest}" + (f"   ({note})" if note else ""))
    with open(os.path.join(args.out, f"{args.name}.json"), "w", encoding="utf-8") as fh:
        json.dump({"model": model, "prompt": full, "tasks": tasks, "files": made, "credits": spent,
                   "references": [os.path.basename(r) for r in args.ref]}, fh, indent=1, ensure_ascii=False)
    print(f"credits  {spent:g} used  (about ${spent * 0.005:.2f}; {spent / max(1, len(made)):g} per image)")
    print("next     open every image; run icon_audit.py and icon_lineup.py on them like any other candidate")


if __name__ == "__main__":
    main()
