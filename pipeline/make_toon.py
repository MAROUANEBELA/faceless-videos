"""Animated two-character (teacher/student) videos: SVG cut-out rig + lip-sync from the voice envelope.
Usage: python pipeline/make_toon.py [qissati/toon/*.json]   (TOON_PREVIEW=1: no TTS, fake envelope, quick check)"""
import sys, os, json, glob, pathlib, subprocess, shutil
import numpy as np
from playwright.sync_api import sync_playwright
from media import tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / os.environ.get("OUT_DIR", "out_toon"); OUT.mkdir(exist_ok=True)
TEMPLATE = ROOT / "qissati/toon.html"
MUSIC = ROOT / "qissati/music.py"
MUSIC_VOL = float(os.environ.get("MUSIC_VOL", "0.14"))
FPS = 30
PREVIEW = bool(os.environ.get("TOON_PREVIEW"))
VOICES = {  # who, lang -> edge-tts voice
    ("lina", "fr"): "fr-FR-EloiseNeural", ("jedda", "fr"): "fr-FR-DeniseNeural",
    ("lina", "ar"): "ar-MA-MounaNeural", ("jedda", "ar"): "ar-MA-MounaNeural",
    ("lina", "en"): "en-US-AnaNeural", ("jedda", "en"): "en-US-JennyNeural"}


def sh(*a): subprocess.run(a, check=True)


def envelope(mp3, dur):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", mp3, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"])
    x = np.frombuffer(raw, dtype=np.float32); w = 16000 // FPS
    n = max(1, len(x) // w); r = np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(1))
    r = r / (np.percentile(r, 95) + 1e-6); r = np.clip(r, 0, 1) ** 0.8
    r = np.convolve(r, [.25, .5, .25], mode="same")  # smooth, avoids jitter
    return [round(float(v), 2) for v in r]


def build(video):
    vid = video["id"]; work = ROOT / "build_toon" / vid
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    beats, audio, dings, t = [], [], [], 0.12
    for i, b in enumerate(video["beats"]):
        lang = b.get("lang", "fr"); voice = b.get("voice") or VOICES[(b["who"], lang)]
        if PREVIEW:
            dur, words, mp3 = 2.2, [[k * .35, k * .35 + .3, w] for k, w in enumerate(b["say"].split())], None
            env = [round(abs(np.sin(k * .9)) * .9, 2) for k in range(int(dur * FPS))]
        else:
            os.environ["TTS_RATE"] = b.get("rate", "+0%")
            import media; media.TTS_RATE = os.environ["TTS_RATE"]
            if video.get("require_audio") and not b.get("audio"):
                raise RuntimeError(f"{vid}: beat {i} has no AI Studio audio (voice rule: no TTS fallback)")
            if b.get("audio"):  # pre-recorded clip (e.g. Gemini Darija): trim silence, split words evenly
                src = ROOT / "qissati/toon/audio" / b["audio"]; mp3 = str(work / f"b{i}.wav")
                sh("ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af",
                   "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.12,areverse",
                   "-ar", "24000", "-ac", "1", mp3)
                dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3]))
                ws = b["say"].split(); step = dur / len(ws)
                words = [[k * step, (k + 1) * step, w] for k, w in enumerate(ws)]
            else:
                mp3, dur, words = tts(b.get("speak", b["say"]), str(work / f"b{i}.mp3"), voice)
                if b.get("speak") and len(b["say"].split()) == 1: words = [[0, dur, b["say"]]]
            if not mp3: raise RuntimeError(f"{vid}: beat {i} has no voice (TTS failed)")
            env = envelope(mp3, dur)
        beats.append({"who": b["who"], "t0": round(t, 3), "t1": round(t + dur, 3), "env": env,
                      "words": [[a, c, x] for a, c, x in words], "rtl": lang == "ar", "card": b.get("card"), "cheer": bool(b.get("cheer")), "mood": b.get("mood"), "count": b.get("count"), "gest2": b.get("gest2", False)})
        if mp3: audio.append((mp3, t))
        if b.get("cheer"): dings.append(t + (b.get("card") or {}).get("at", 0) + 0.05)
        t += dur + b.get("gap", 0.28)
    total = round(t + 0.5, 2)
    data = {"beats": beats, "headline": video.get("headline"), "teaser": video.get("teaser", "؟") if not video.get("no_teaser") else None, "teacher": video.get("teacher"), "dur": total}
    html = TEMPLATE.read_text().replace("<script>", "<script>window.DATA=" + json.dumps(data, ensure_ascii=False) + ";", 1)
    (work / "page.html").write_text(html.replace("../assets/", (ROOT / "assets").as_uri() + "/"))
    n = round(total * FPS); silent = work / "v.mp4"
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto((work / "page.html").as_uri()); pg.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
        st = pg.locator("#st")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(silent)], stdin=subprocess.PIPE)
        for i in range(n):
            pg.evaluate(f"render({i / FPS})")
            data_jpg = st.screenshot(type="jpeg", quality=92)
            ff.stdin.write(data_jpg)
            if PREVIEW and i in (3, 40, 80, 130): (work / f"f{i}.jpg").write_bytes(data_jpg)
        ff.stdin.close(); ff.wait(); br.close()
    out = OUT / f"{vid}.mp4"
    if PREVIEW: shutil.copy(silent, out); print("preview", out); return
    sh(sys.executable, str(MUSIC), str(work / "music.wav"), str(total), "")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(work / "music.wav")]
    for f, _ in audio: cmd += ["-i", f]
    ding = work / "ding.wav"
    sh("ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=1318:duration=0.5", "-f", "lavfi", "-i", "sine=frequency=1976:duration=0.5",
       "-filter_complex", "[0][1]amix=inputs=2:normalize=0,afade=t=out:st=0.06:d=0.44,volume=0.55", str(ding))
    nA = len(audio)
    for _ in dings: cmd += ["-i", str(ding)]
    fl = [f"[1:a]volume={MUSIC_VOL}[m]"]
    for j, off in enumerate(dings):
        ms = int(off * 1000); fl.append(f"[{nA+2+j}:a]adelay={ms}|{ms}[d{j}]")
    for j, (_, off) in enumerate(audio):
        ms = int(off * 1000); fl.append(f"[{j+2}:a]adelay={ms}|{ms},volume=1.6[a{j}]")
    ins = "[m]" + "".join(f"[a{j}]" for j in range(len(audio))) + "".join(f"[d{j}]" for j in range(len(dings)))
    fl.append(f"{ins}amix=inputs={len(audio)+1+len(dings)}:normalize=0,alimiter=limit=0.95[out]")
    cmd += ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    sh(*cmd); (OUT / f"{vid}.txt").write_text(video.get("caption", "")); print("done", out, total, "s")


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(glob.glob(str(ROOT / "qissati/toon/*.json")))
    failed = []
    for f in files:
        for v in json.loads(pathlib.Path(f).read_text()):
            if os.environ.get("FORCE") or not (OUT / f"{v['id']}.mp4").exists():
                try: build(v)
                except Exception as e:
                    print("FAILED", v["id"], e); failed.append(v["id"])
    if failed: sys.exit("not rendered: " + ", ".join(failed))
