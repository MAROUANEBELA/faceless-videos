"""Build one premium landing page + phone mockup (JPG) per prospect in sites/prospects.json.
Photos: Pixabay (free licence). Output: sites/out/<slug>/index.html and sites/out/<slug>.jpg"""
import os, sys, json, shutil, hashlib, pathlib, requests
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
KEY = os.environ.get("PIXABAY_API_KEY", "")
TEST = os.environ.get("TEST_IMG")

def photo(query, must, dest, salt):
    if TEST:
        shutil.copy(TEST, dest); return True
    try:
        r = requests.get("https://pixabay.com/api/", timeout=20, params={"key": KEY, "q": query, "image_type": "photo",
                         "safesearch": "true", "per_page": 30, "min_width": 1200})
        r.raise_for_status()
        hits = [h for h in r.json().get("hits", []) if any(m in h.get("tags", "").lower() for m in must)] or r.json().get("hits", [])
        if not hits: return False
        h = hits[int(hashlib.md5((query + salt).encode()).hexdigest(), 16) % len(hits)]
        pathlib.Path(dest).write_bytes(requests.get(h["largeImageURL"], timeout=30).content); return True
    except Exception as e:
        print("pixabay failed:", query, type(e).__name__); return False

def build(p, browser):
    d = OUT / p["slug"]; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    shutil.copytree(ROOT / "fonts", d / "fonts")
    photo(p["hero_query"][0], p["hero_query"][1], d / "hero.jpg", p["slug"])
    for i, (q, m) in enumerate(p["img_queries"], 1):
        photo(q, m, d / f"img{i}.jpg", p["slug"])
    html = (ROOT / "template.html").read_text()
    vals = {**p, "hero": "hero.jpg", "img1": "img1.jpg", "img2": "img2.jpg", "img3": "img3.jpg"}
    for k, v in vals.items():
        if isinstance(v, str): html = html.replace("{{" + k + "}}", v)
    (d / "index.html").write_text(html)
    # phone mockup
    frame = f"""<html><body style="margin:0;width:1080px;height:1350px;background:radial-gradient(circle at 50% 30%,#3a3029,#141110);display:flex;align-items:center;justify-content:center">
<div style="width:404px;height:876px;border-radius:60px;background:#0b0b0b;padding:12px;box-shadow:0 50px 90px rgba(0,0,0,.55),inset 0 0 0 2px #2a2a2a;transform:scale(1.42);position:relative">
<div style="position:absolute;top:22px;left:50%;width:110px;height:30px;margin-left:-55px;background:#000;border-radius:20px;z-index:3"></div>
<iframe src="index.html" style="width:380px;height:852px;border:0;border-radius:48px;background:#000"></iframe></div></body></html>"""
    (d / "frame.html").write_text(frame)
    pg = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
    pg.goto((d / "frame.html").as_uri()); pg.wait_for_timeout(1200)
    pg.screenshot(path=str(OUT / f"{p['slug']}.jpg"), type="jpeg", quality=90)
    pg.evaluate("document.querySelector('iframe').contentWindow.document.getElementById('carte').scrollIntoView()")
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(OUT / f"{p['slug']}-2.jpg"), type="jpeg", quality=90); pg.close()
    print("ok", p["slug"])

if __name__ == "__main__":
    P = json.loads((ROOT / "prospects.json").read_text())
    only = sys.argv[1:]
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for p in P:
            if not only or p["slug"] in only: build(p, b)
        b.close()
