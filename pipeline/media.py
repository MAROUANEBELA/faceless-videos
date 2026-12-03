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
    """AI image from Cloudflare Workers AI (free daily allocation)."""
    if not (CF_ACC and CF_TOK):
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        r = requests.post(url, timeout=90, headers={"Authorization": f"Bearer {CF_TOK}"},
                          json={"prompt": prompt + FLUX_STYLE, "steps": 6})
        r.raise_for_status()
        b64 = r.json()["result"]["image"]
        pathlib.Path(out).write_bytes(base64.b64decode(b64))
        return out
    except Exception as e:
        print("flux failed:", prompt[:40], e)
        return None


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
