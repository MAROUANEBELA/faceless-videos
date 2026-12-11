"""Render every personalised book described in BOOKS_GLOB (JSON) that has no PDF in OUT_DIR yet.

Book JSON:
{
  "id": "b001-lina-courage",
  "child": "Lina",
  "lang": "fr",                      # second language: fr or en
  "title_ar": "...", "title": "...",
  "cover_prompt": "...",             # FLUX prompt (scene only; style is added)
  "pages": [{"ar": "...", "txt": "...", "word_ar": "...", "word": "...", "image_prompt": "..."}]
}
Usage: python pipeline/make_book.py [books/file.json ...]
"""
import base64, glob, html, io, json, os, pathlib, sys

sys.path.insert(0, os.path.dirname(__file__))
from media import get_image_checked  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOKS = os.environ.get("BOOKS_GLOB", "qissati/books/*.json")
OUT = pathlib.Path(os.environ.get("OUT_DIR", "out_books"))
FORCE = os.environ.get("FORCE") == "1"
FONT_AR = ROOT / "assets/qissati/BalooBhaijaan2.ttf"
FONT_LAT = ROOT / "assets/qissati/Fredoka.ttf"

CSS = """
@font-face{font-family:Baloo;src:url(data:font/ttf;base64,%(ar)s)}
@font-face{font-family:Fredoka;src:url(data:font/ttf;base64,%(lat)s)}
@page{size:200mm 200mm;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Fredoka,sans-serif;color:#3b2a20}
.page{width:200mm;height:200mm;position:relative;overflow:hidden;page-break-after:always;background:#fff8ef}
.pic{position:absolute;left:0;top:0;width:200mm;height:134mm;object-fit:cover}
.txt{position:absolute;left:0;right:0;top:128mm;bottom:0;background:#fff8ef;border-radius:8mm 8mm 0 0;
     padding:7mm 12mm 0;text-align:center}
.ar{font-family:Baloo;direction:rtl;font-size:25pt;line-height:1.45;color:#1d4e89}
.lat{font-size:17pt;line-height:1.35;margin-top:2.5mm}
.word{position:absolute;right:8mm;top:8mm;background:#fff8efee;border-radius:5mm;padding:2.5mm 5mm;text-align:center;
      box-shadow:0 1mm 3mm #0002}
.word b{font-family:Baloo;font-size:26pt;color:#e4572e;display:block;line-height:1.1}
.word span{font-size:11pt}
.num{position:absolute;bottom:4mm;left:0;right:0;text-align:center;font-size:9pt;color:#b08d6e}
.cover .pic{height:200mm}
.cover .band{position:absolute;left:10mm;right:10mm;bottom:12mm;background:#fff8efef;border-radius:8mm;padding:7mm 8mm;text-align:center}
.cover h1{font-family:Baloo;direction:rtl;font-size:28pt;color:#1d4e89;line-height:1.3}
.cover h2{font-size:19pt;margin-top:1mm}
.cover p{font-size:11pt;margin-top:3mm;color:#e4572e}
.end{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:20mm}
.end .ar{font-size:24pt}
.end .lat{font-size:15pt;margin-top:4mm}
.end .brand{margin-top:14mm;font-size:11pt;color:#b08d6e}
"""


def b64(path):
    return base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def jpeg_data_uri(path):
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def esc(s):
    return html.escape(s or "")


def build_html(book, imgs):
    name = esc(book["child"])
    pages = [f"""<div class="page cover"><img class="pic" src="{imgs[0]}">
      <div class="band"><h1>{esc(book['title_ar'])}</h1><h2>{esc(book['title'])}</h2>
      <p>{'Une histoire écrite pour' if book.get('lang', 'fr') == 'fr' else 'A story written for'} {name} 💛</p></div></div>"""]
    for i, (p, src) in enumerate(zip(book["pages"], imgs[1:]), 1):
        word = ""
        if p.get("word_ar"):
            word = f'<div class="word"><b>{esc(p["word_ar"])}</b><span>{esc(p.get("word", ""))}</span></div>'
        pages.append(f"""<div class="page"><img class="pic" src="{src}">{word}
          <div class="txt"><div class="ar">{esc(p['ar'])}</div><div class="lat">{esc(p['txt'])}</div></div>
          <div class="num">{i}</div></div>""")
    fr = book.get("lang", "fr") == "fr"
    pages.append(f"""<div class="page end"><div class="ar">صُنِعَ هَذَا الكِتَابُ لِـ{esc(book.get('child_ar', book['child']))} بِكُلِّ حُبّ</div>
      <div class="lat">{'Ce livre a été créé pour' if fr else 'This book was made for'} {name}, {'avec amour' if fr else 'with love'} 💛</div>
      <div class="brand">قصتي · Qissati — @qissati.livres</div></div>""")
    css = CSS % {"ar": b64(FONT_AR), "lat": b64(FONT_LAT)}
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(pages)}</body></html>"


def render(book_path):
    book = json.loads(pathlib.Path(book_path).read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = OUT / f"{book['id']}.pdf"
    if pdf.exists() and not FORCE:
        print("skip", pdf)
        return True
    work = OUT / f"_{book['id']}"
    work.mkdir(exist_ok=True)
    prompts = [book["cover_prompt"]] + [p["image_prompt"] for p in book["pages"]]
    imgs = []
    for k, prompt in enumerate(prompts):
        out = str(work / f"{k:02d}.jpg")
        img, heads = get_image_checked({"image_prompt": prompt}, out)
        if not img:
            print("FAILED image", k, prompt[:60])
            return False
        print(f"image {k}: {len(heads or [])} face(s)")
        imgs.append(jpeg_data_uri(img))
    doc = build_html(book, imgs)
    (work / "book.html").write_text(doc)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page()
        pg.set_content(doc, wait_until="load")
        pg.wait_for_timeout(500)
        pg.pdf(path=str(pdf), width="200mm", height="200mm", print_background=True)
        # contact sheet for checking
        pg.set_viewport_size({"width": 756, "height": 756})
        shots = []
        for i in range(len(prompts) + 1):
            pg.evaluate(f"window.scrollTo(0, {i} * document.querySelector('.page').offsetHeight)")
            p = work / f"shot{i:02d}.png"
            pg.locator(".page").nth(i).screenshot(path=str(p))
            shots.append(Image.open(p).resize((378, 378)))
        br.close()
    cols = 5
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (378 * cols, 378 * rows), "white")
    for i, s in enumerate(shots):
        sheet.paste(s, ((i % cols) * 378, (i // cols) * 378))
    sheet.save(OUT / f"{book['id']}-preview.jpg", quality=85)
    print("done", pdf, pdf.stat().st_size // 1024, "KB")
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(glob.glob(BOOKS))
    ok = all([render(f) for f in files])
    sys.exit(0 if ok else 1)
