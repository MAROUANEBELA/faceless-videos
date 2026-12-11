"""Images and voice for one video. Every step has a fallback so a render never fails on a missing service."""
import os, io, json, base64, asyncio, hashlib, pathlib, subprocess
import requests

PEXELS = os.environ.get("PEXELS_API_KEY", "")
CF_ACC = os.environ.get("CF_ACCOUNT_ID", "")
CF_TOK = os.environ.get("CF_API_TOKEN", "")
VOICE = os.environ.get("TTS_VOICE", "ar-SA-HamedNeural")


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
                          json={"prompt": prompt + ", vertical 9:16 food photography, natural light, high detail", "steps": 6})
        r.raise_for_status()
        b64 = r.json()["result"]["image"]
        pathlib.Path(out).write_bytes(base64.b64decode(b64))
        return out
    except Exception as e:
        print("flux failed:", prompt[:40], e)
        return None


PIXABAY = os.environ.get("PIXABAY_API_KEY", "")


def pixabay_photo(query, out, must=None):
    """Portrait photo from Pixabay (free, commercial use OK, no attribution needed)."""
    if not PIXABAY:
        return None
    try:
        r = requests.get("https://pixabay.com/api/", timeout=20, params={
            "key": PIXABAY, "q": query, "image_type": "photo", "orientation": "vertical",
            "safesearch": "true", "per_page": 10, "min_height": 1600})
        r.raise_for_status()
        hits = r.json().get("hits", [])
        must = [m.lower() for m in (must or query.split()[:1])]
        hits = [h for h in hits if any(m in h.get("tags", "").lower() for m in must)]
        if not hits:
            return None
        h = hits[int(hashlib.md5(query.encode()).hexdigest(), 16) % len(hits)]
        pathlib.Path(out).write_bytes(requests.get(h["largeImageURL"], timeout=30).content)
        return out
    except Exception as e:
        print("pixabay failed:", query, type(e).__name__)
        return None


def get_image(scene, out):
    if os.environ.get("TEST_IMG"):
        import shutil; shutil.copy(os.environ["TEST_IMG"], out); return out
    if scene.get("image_query"):
        p = pexels_photo(scene["image_query"], out) or pixabay_photo(scene["image_query"], out, scene.get("must"))
        if p:
            return p
    if scene.get("image_prompt"):
        return flux_image(scene["image_prompt"], out)
    return None


def tts(text, out_mp3, voice=None, rate="+20%"):
    """Edge TTS (free). Returns (path, duration_s, words[(start,end,word)]) or (None, est, words_even)."""
    words = []
    try:
        import edge_tts

        async def go():
            c = edge_tts.Communicate(text, voice or VOICE, rate=rate, boundary="WordBoundary")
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


GEMINI = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODELS = [m for m in os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts,gemini-2.5-pro-preview-tts").split(",") if m]
GEMINI_VOICE = os.environ.get("GEMINI_VOICE", "Charon")


def gemini_voiceover(texts, workdir):
    """One Gemini TTS request for the whole video (free tier ~10 requests/day), split back into
    one wav per scene at the longest pauses. Returns list of (path, dur, words) or None."""
    if not GEMINI:
        return None
    import re
    prompt = ("اقرأ النص التالي بصوت راوٍ عربي واثق وحماسي، بإيقاع سريع مثل فيديوهات ريلز، "
              "وتوقف ثانية كاملة عند كل سطر جديد:\n\n" + "\n\n".join(texts))
    pcm = None
    for m in GEMINI_MODELS:
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                              headers={"x-goog-api-key": GEMINI}, timeout=180, json={
                                  "contents": [{"parts": [{"text": prompt}]}],
                                  "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                                      "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}}})
            r.raise_for_status()
            pcm = base64.b64decode(r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            print("gemini tts ok:", m); break
        except Exception as e:
            print("gemini tts failed:", m, type(e).__name__ + " " + str(getattr(getattr(e, "response", None), "status_code", "")))
    if not pcm:
        return None
    full = pathlib.Path(workdir) / "voice_full.wav"
    raw = pathlib.Path(workdir) / "voice.pcm"; raw.write_bytes(pcm)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(raw), str(full)], check=True)
    total = len(pcm) / 2 / 24000
    log = subprocess.run(["ffmpeg", "-i", str(full), "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    sil = [(e - s, (s + e) / 2) for s, e in zip(st, en) if 0.2 < s and e < total - 0.1]
    n = len(texts)
    if len(sil) < n - 1:
        print("gemini: not enough pauses to split, using edge tts"); return None
    cuts = sorted(c for _, c in sorted(sil, reverse=True)[: n - 1])
    bounds = [0.0] + cuts + [total]
    out = []
    for i, t in enumerate(texts):
        a, b = bounds[i], bounds[i + 1]
        seg = pathlib.Path(workdir) / f"v{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(full),
                        "-af", "silenceremove=start_periods=1:start_threshold=-40dB,areverse,silenceremove=start_periods=1:start_threshold=-40dB,areverse",
                        str(seg)], check=True)
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(seg)]).decode().strip())
        _, edur, ew = tts(t, str(pathlib.Path(workdir) / f"align{i}.mp3"))
        if ew and edur:
            last = ew[-1][1] or edur
            words = [[a * d / last, b * d / last, w] for a, b, w in ew]
        else:
            ws = t.split(); L = sum(len(w) + 1 for w in ws) or 1; c = 0; words = []
            for w in ws:
                s0 = d * c / L; c += len(w) + 1; words.append([s0, d * c / L, w])
        out.append((str(seg), d, words))
    return out
