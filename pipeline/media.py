"""Images and voice for one video. Every step has a fallback so a render never fails on a missing service."""
import os, io, json, base64, asyncio, hashlib, pathlib, subprocess
import requests

PEXELS = os.environ.get("PEXELS_API_KEY", "")
CF_ACC = os.environ.get("CF_ACCOUNT_ID", "")
CF_TOK = os.environ.get("CF_API_TOKEN", "")
VOICE = os.environ.get("TTS_VOICE", "ar-SA-HamedNeural")
FLUX_STYLE = os.environ.get("FLUX_STYLE", ", vertical 9:16 food photography, natural light, high detail")
TTS_RATE = os.environ.get("TTS_RATE", "+12%")
ROOT = pathlib.Path(__file__).resolve().parent.parent


def pexels_photo(query, out):
    """Portrait photo from Pexels (free licence, commercial use OK). Returns path or None."""
    if not PEXELS:
        return None
    try:
        r = requests.get("https://api.pexels.com/v1/search", timeout=20,
                         headers={"Authorization": PEXELS},
                         params={"query": query, "orientation": "portrait", "per_page": 8, "size": "large"})
        r.raise_for_status()
        photos = r.json().get("photos", [])
        if not photos:
            return None
        # stable but varied pick per query
        p = photos[int(hashlib.md5(query.encode()).hexdigest(), 16) % len(photos)]
        img = requests.get(p["src"]["large2x"], timeout=30).content
        pathlib.Path(out).write_bytes(img)
        return out
    except Exception as e:
        print("pexels failed:", query, e)
        return None


def flux_image(prompt, out):
    """Cached FLUX image: an image already generated for the exact same prompt is reused (no quota)."""
    cache = os.environ.get("IMG_CACHE")
    if cache:
        import hashlib, shutil
        key = hashlib.sha1((prompt + FLUX_STYLE).encode()).hexdigest()[:16]
        hit = pathlib.Path(cache) / f"{key}.jpg"
        if hit.exists():
            shutil.copy(hit, out)
            return out
        if _flux_image(prompt, out):
            pathlib.Path(cache).mkdir(parents=True, exist_ok=True)
            shutil.copy(out, hit)
            return out
        return None
    return _flux_image(prompt, out)


def _flux_image(prompt, out):
    """AI image from Cloudflare Workers AI (free daily allocation)."""
    if not (CF_ACC and CF_TOK):
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        r = requests.post(url, timeout=90, headers={"Authorization": f"Bearer {CF_TOK}"},
                          json={"prompt": prompt + FLUX_STYLE, "steps": 6})
        if r.status_code != 200:
            print("flux error", r.status_code, r.text[:300])
        r.raise_for_status()
        b64 = r.json()["result"]["image"]
        pathlib.Path(out).write_bytes(base64.b64decode(b64))
        return out
    except Exception as e:
        print("flux failed:", prompt[:40], e)
        return None


CHARACTER_WORDS = ("girl", "boy", "grandmother", "mother", "father", "child", "kid", "lina", "jedda", "woman", "man")


def wants_people(scene):
    p = (scene.get("image_prompt") or "").lower()
    return any(w in p for w in CHARACTER_WORDS) or bool(scene.get("image_file"))


def detect_heads(path):
    """Face boxes (normalised 0-1: x0, y0, x1, y1), enlarged to cover hair and chin, found with
    OpenCV's YuNet detector running locally (free, no quota; works on illustrations).
    Returns [] when no face is found."""
    if os.environ.get("TEST_HEADS"):
        return json.loads(os.environ["TEST_HEADS"])
    import cv2
    im = cv2.imread(str(path))
    if im is None:
        return []
    H, W = im.shape[:2]
    det = cv2.FaceDetectorYN.create(str(ROOT / "assets/models/face_detection_yunet_2023mar.onnx"), "", (W, H), 0.6)
    _, faces = det.detect(im)
    boxes = []
    for f in (faces if faces is not None else []):
        x, y, w, h = [float(v) for v in f[:4]]
        if w * h < 0.002 * W * H:  # tiny background face
            continue
        b = [(x - 0.25 * w) / W, (y - 0.45 * h) / H, (x + 1.25 * w) / W, (y + 1.15 * h) / H]
        if any(abs(b[0] - o[0]) < 0.05 and abs(b[1] - o[1]) < 0.05 for o in boxes):  # duplicate
            continue
        boxes.append(b)
    return boxes


def head_ok(heads):
    """Every head whole: inside the picture, not cut by an edge, not a giant close-up."""
    return bool(heads) and all(h[0] > -0.01 and h[2] < 1.01 and h[1] > -0.01 and h[3] < 1.0
                               and (h[2] - h[0]) < 0.55 for h in heads)


def get_image_checked(scene, out, tries=3):
    """Image plus head boxes. For a scene with characters, regenerate (up to `tries` images) until
    every face is whole and visible, and keep the best candidate."""
    img = get_image(scene, out)
    if not img or not wants_people(scene):
        return img, None
    heads = detect_heads(img)
    if heads is None or head_ok(heads) or not scene.get("image_prompt"):
        return img, heads
    best = (img, heads)
    framing = [", characters shown from the waist up, whole faces fully visible and centred, empty space above their heads",
               ", medium shot, faces looking at the viewer, complete heads, nothing cropped"]
    for k in range(tries - 1):
        alt = out.replace(".jpg", f"_t{k}.jpg")
        if not flux_image(scene["image_prompt"] + framing[k % len(framing)], alt):
            continue
        h2 = detect_heads(alt)
        print(f"  retry {k + 1}: {len(h2 or [])} face(s), ok={head_ok(h2)}")
        if head_ok(h2):
            os.replace(alt, out)
            return out, h2
        if h2 and (not best[1] or len(h2) > len(best[1])):
            best = (alt, h2)
    if best[0] != out:
        os.replace(best[0], out)
    return out, best[1]


def get_image(scene, out):
    if os.environ.get("TEST_IMG"):
        import shutil; shutil.copy(os.environ["TEST_IMG"], out); return out
    if scene.get("image_file"):  # an image kept in the repo (e.g. a validated character illustration)
        import shutil; shutil.copy(ROOT / scene["image_file"], out); return out
    if scene.get("image_query"):
        p = pexels_photo(scene["image_query"], out)
        if p:
            return p
    if scene.get("image_prompt"):
        return flux_image(scene["image_prompt"], out)
    return None


def tts(text, out_mp3, voice=None):
    """Edge TTS (free). Returns (path, duration_s, words[(start,end,word)]) or (None, est, words_even)."""
    words = []
    try:
        import edge_tts

        async def go():
            c = edge_tts.Communicate(text, voice or VOICE, rate=TTS_RATE, boundary="WordBoundary")
            with open(out_mp3, "wb") as f:
                async for ch in c.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
                    elif ch["type"] == "WordBoundary":
                        s = ch["offset"] / 1e7
                        words.append([s, s + ch["duration"] / 1e7, ch["text"]])
        asyncio.run(go())
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", out_mp3]).decode().strip())
        return out_mp3, dur, words
    except Exception as e:
        print("tts failed (silent fallback):", e)
        ws = text.split()
        step = 0.36
        return None, max(1.6, len(ws) * step), [[i * step, (i + 1) * step, w] for i, w in enumerate(ws)]
