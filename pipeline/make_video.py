"""Render every video described in scripts/*.json that is not in out/ yet.
Usage: python pipeline/make_video.py [scripts/file.json ...]"""
import sys, os, json, glob, pathlib, subprocess, shutil
from playwright.sync_api import sync_playwright
from media import get_image, tts, gemini_voiceover

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
FPS = 30


def sh(*a):
    subprocess.run(a, check=True)


def build(video):
    vid = video["id"]; work = ROOT / "build" / vid
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    scenes, words, audio, t = [], [], [], 0.0
    says = [s.get("say", "") for s in video["scenes"]]
    en = video.get("lang") == "en"
    gem = gemini_voiceover(says, work) if (all(says) and not en) else None
    for i, s in enumerate(video["scenes"]):
        if gem:
            mp3, vdur, w = gem[i]
        else:
            mp3, vdur, w = tts(s["say"], str(work / f"v{i}.mp3"), video.get("voice"), video.get("rate", "+20%")) if s.get("say") else (None, 0, [])
        dur = max(s.get("min", 1.8), vdur + 0.35)
        img = get_image(s, str(work / f"img{i}.jpg"))
        scenes.append({**{k: v for k, v in s.items() if k not in ("say", "image_query", "image_prompt")},
                       "idx": i, "start": round(t, 3), "end": round(t + dur, 3),
                       "bg": f"img{i}.jpg" if img else None})
        words += [[t + a + 0.1, t + b + 0.1, x] for a, b, x in w]
        if mp3: audio.append((mp3, t + 0.1))
        t += dur
    data = {"scenes": scenes, "words": words, "dur": round(t, 3)}
    html = (ROOT / ("pipeline/template_en.html" if en else "pipeline/template.html")).read_text().replace("<script>", "<script>window.DATA=" + json.dumps(data, ensure_ascii=False) + ";", 1)
    # page lives in build/<id>/ so ../assets must point to repo assets
    (work / "page.html").write_text(html.replace("../assets/", (ROOT / "assets").as_uri() + "/"))
    # frames -> one file per scene
    parts = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto((work / "page.html").as_uri()); pg.evaluate("document.fonts.ready.then(()=>1)")
        pg.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
        st = pg.locator("#st")
        for k, s in enumerate(scenes):
            n = round((s["end"] - s["start"]) * FPS); tmp = work / f"s{k}.tmp.mp4"; fin = work / f"s{k}.mp4"
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
            for i in range(n):
                pg.evaluate(f"render({s['start'] + i / FPS})"); pg.wait_for_timeout(0)
                ff.stdin.write(st.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait() == 0: os.replace(tmp, fin)
            parts.append(fin)
        b.close()
    (work / "list.txt").write_text("".join(f"file '{x}'\n" for x in parts))
    sh("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy", str(work / "v.mp4"))
    cuts = ",".join(str(s["start"]) for s in scenes[1:])
    sh(sys.executable, str(ROOT / "pipeline/beat.py"), str(work / "music.wav"), str(round(t, 2)), cuts)
    # mix: voice on top, music ducked under it
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "v.mp4"), "-i", str(work / "music.wav")]
    for f, _ in audio: cmd += ["-i", f]
    fl = [f"[1:a]volume={0.35 if audio else 0.9}[m]"]
    for j, (_, off) in enumerate(audio):
        ms = int(off * 1000); fl.append(f"[{j+2}:a]adelay={ms}|{ms},volume=1.6[a{j}]")
    ins = "[m]" + "".join(f"[a{j}]" for j in range(len(audio)))
    fl.append(f"{ins}amix=inputs={len(audio)+1}:normalize=0,alimiter=limit=0.95[out]")
    out = OUT / f"{vid}.mp4"
    cmd += ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    sh(*cmd)
    (OUT / f"{vid}.txt").write_text(video.get("caption", ""))
    print("done", out, round(t, 1), "s")


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(glob.glob(str(ROOT / "scripts/*.json")))
    for f in files:
        for v in json.loads(pathlib.Path(f).read_text()):
            if os.environ.get("FORCE") or not (OUT / f"{v['id']}.mp4").exists():
                build(v)
