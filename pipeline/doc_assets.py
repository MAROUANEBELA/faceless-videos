"""Asset sourcing for documentary videos: Wikimedia Commons (public domain / CC0 / CC-BY only), Pexels video + photos,
Cloudflare FLUX as last resort. Every pick is recorded with credit text so the description can attribute it."""
import json, os, re, io, time, hashlib, pathlib, html
import requests
from PIL import Image, ImageDraw, ImageFont

UA = {"User-Agent": "BriefwolfDocBot/1.0 (educational video research; https://github.com/MAROUANEBELA/faceless-videos)"}
PEXELS = os.environ.get("PEXELS_API_KEY", "")
PIXABAY = os.environ.get("PIXABAY_API_KEY", "")
CF_ACC = os.environ.get("CF_ACCOUNT_ID", "")
CF_TOK = os.environ.get("CF_API_TOKEN", "")
CACHE = pathlib.Path(os.environ.get("DOC_CACHE", "cache")); CACHE.mkdir(parents=True, exist_ok=True)
FONT = str(pathlib.Path(__file__).resolve().parent.parent / "assets/fonts/Montserrat.ttf")

OK_LICENSE = re.compile(r"(?i)^(public domain|pd[- ]|pd$|cc0|cc[- ]by[- ]\d|cc[- ]by$|cc[- ]zero|no restrictions|attribution)")
BAD_LICENSE = re.compile(r"(?i)(-sa|share ?alike|-nc|-nd|fair use|non-?free|gfdl)")


def _get(url, **kw):
    for i in range(4):
        try:
            r = requests.get(url, headers={**UA, **kw.pop("headers", {})}, timeout=60, **kw)
            if r.status_code in (429, 503):
                time.sleep(3 * (i + 1)); continue
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if i == 3:
                raise
            time.sleep(2 * (i + 1))


def _strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


# ---------------------------------------------------------------- Commons
def commons_search(q, n=6, cat=None):
    res = _commons_search(q, n, cat)
    words = q.split()
    while not res and len(words) > 2:
        words = words[:-1]
        res = _commons_search(" ".join(words), n, cat)
    return res


def _commons_search(q, n=6, cat=None):
    search = f"{q} filetype:bitmap" + (f' incategory:"{cat}"' if cat else "")
    r = _get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "generator": "search", "gsrsearch": search,
        "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 640, "iiextmetadatafilter": "LicenseShortName|Artist|Credit|ObjectName|Copyrighted"})
    pages = (r.json().get("query") or {}).get("pages") or {}
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if max(w, h) < 1500 or min(w, h) < 600:
            continue
        md = ii.get("extmetadata") or {}
        lic = _strip((md.get("LicenseShortName") or {}).get("value"))
        if not lic or BAD_LICENSE.search(lic) or not OK_LICENSE.search(lic):
            continue
        artist = _strip((md.get("Artist") or {}).get("value")) or _strip((md.get("Credit") or {}).get("value"))
        out.append({"src": "commons", "title": p["title"], "w": w, "h": h, "license": lic, "artist": artist[:120],
                    "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl")})
        if len(out) >= n:
            break
    return out


def commons_full(title, width=2400):
    r = _get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "titles": title, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": width, "iiextmetadatafilter": "LicenseShortName|Artist|Credit"})
    p = list(r.json()["query"]["pages"].values())[0]
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata") or {}
    return {"url": ii.get("thumburl") or ii["url"], "page": ii.get("descriptionurl"),
            "license": _strip((md.get("LicenseShortName") or {}).get("value")),
            "artist": (_strip((md.get("Artist") or {}).get("value")) or _strip((md.get("Credit") or {}).get("value")))[:120]}


# ---------------------------------------------------------------- Pexels
def pexels_video_search(q, n=6, min_dur=4):
    if not PEXELS:
        print("  PEXELS key missing"); return []
    r = _get("https://api.pexels.com/videos/search", headers={"Authorization": PEXELS},
             params={"query": q, "per_page": 15, "orientation": "landscape"})
    vids = r.json().get("videos", [])
    print(f"  pexels video '{q}': {len(vids)} results")
    out = []
    for v in vids:
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and 1200 <= (f.get("width") or 0) <= 2000]
        if not files or v.get("duration", 0) < min_dur:
            continue
        f = sorted(files, key=lambda f: -(f["width"]))[0]
        out.append({"src": "video", "title": f"pexels video {v['id']} by {v.get('user', {}).get('name', '')}",
                    "link": f["link"], "dur": v["duration"], "thumb": v.get("image"), "page": v.get("url"),
                    "license": "Pexels License", "artist": v.get("user", {}).get("name", "")})
        if len(out) >= n:
            break
    return out


def pexels_photo_search(q, n=6):
    if not PEXELS:
        return []
    r = _get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS},
             params={"query": q, "per_page": 12, "orientation": "landscape", "size": "large"})
    out = []
    for p in r.json().get("photos", [])[:n]:
        out.append({"src": "photo", "title": f"pexels photo {p['id']} by {p.get('photographer', '')}",
                    "link": p["src"]["large2x"], "thumb": p["src"]["medium"], "page": p.get("url"),
                    "license": "Pexels License", "artist": p.get("photographer", "")})
    return out



def pixabay_video_search(q, n=6, min_dur=4):
    if not PIXABAY:
        print("  PIXABAY key missing"); return []
    r = _get("https://pixabay.com/api/videos/", params={"key": PIXABAY, "q": q, "per_page": 20, "safesearch": "true"})
    hits = r.json().get("hits", [])
    print(f"  pixabay video '{q}': {len(hits)} results")
    out = []
    for h in hits:
        v = h.get("videos", {})
        f = v.get("large") if (v.get("large") or {}).get("url") else v.get("medium")
        if not f or not f.get("url") or h.get("duration", 0) < min_dur or (f.get("width") or 0) < 1200:
            continue
        out.append({"src": "video", "title": f"pixabay video {h['id']} by {h.get('user', '')}", "link": f["url"], "dur": h["duration"],
                    "thumb": None, "tiny": (v.get("tiny") or v.get("small") or {}).get("url"),
                    "page": h.get("pageURL"), "license": "Pixabay License", "artist": h.get("user", "")})
        if len(out) >= n:
            break
    return out


def pixabay_photo_search(q, n=6):
    if not PIXABAY:
        return []
    r = _get("https://pixabay.com/api/", params={"key": PIXABAY, "q": q, "image_type": "photo", "orientation": "horizontal", "min_width": 1600, "per_page": 20, "safesearch": "true"})
    return [{"src": "photo", "title": f"pixabay photo {h['id']} by {h.get('user', '')}", "link": h["largeImageURL"], "thumb": h.get("webformatURL"),
             "page": h.get("pageURL"), "license": "Pixabay License", "artist": h.get("user", "")} for h in r.json().get("hits", [])[:n]]


def flux(prompt, out):
    import base64
    if not (CF_ACC and CF_TOK):
        return None
    try:
        r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                          headers={"Authorization": f"Bearer {CF_TOK}"}, timeout=120,
                          json={"prompt": prompt + ", cinematic historical illustration, dramatic chiaroscuro lighting, painterly, highly detailed, wide shot, no text", "steps": 8})
        r.raise_for_status()
        pathlib.Path(out).write_bytes(base64.b64decode(r.json()["result"]["image"]))
        return out
    except Exception as e:
        print("flux failed", e); return None


# ---------------------------------------------------------------- resolve
def candidates(spec):
    """spec: {"src": commons|video|photo|flux, "q": "...", "file": optional exact Commons title}"""
    s, q = spec.get("src"), spec.get("q", "")
    try:
        if s == "commons":
            if spec.get("file"):
                f = commons_full(spec["file"], 640)
                return [{"src": "commons", "title": spec["file"], "thumb": f["url"], "license": f["license"], "artist": f["artist"], "page": f["page"], "w": 0, "h": 0}]
            return commons_search(q, cat=spec.get('cat'))
        if s == "video":
            return pexels_video_search(q) or pixabay_video_search(q)
        if s == "photo":
            return pexels_photo_search(q) or pixabay_photo_search(q)
        if s == "diagram":
            import doc_diagram, cv2
            fr = doc_diagram.Diagram(spec).frame(spec.get("preview", 9.0), 12.0)
            return [{"src": "diagram", "title": "diagram:" + spec.get("kind", ""), "thumb": None, "thumb_img": Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), "license": "original", "artist": "", "page": "", "spec": spec}]
        if s == "flux":
            return [{"src": "flux", "title": "AI illustration", "prompt": q, "thumb": None, "license": "AI-generated", "artist": "", "page": ""}]
    except Exception as e:
        print("candidate search failed:", spec, type(e).__name__, e)
    return []


def fetch(c, key):
    """Download chosen candidate in full quality. Returns dict(kind, path)."""
    h = hashlib.md5(key.encode()).hexdigest()[:12]
    if c["src"] == "commons":
        p = CACHE / f"{h}.jpg"
        if not p.exists():
            f = commons_full(c["title"])
            p.write_bytes(_get(f["url"]).content)
            c["license"], c["artist"], c["page"] = f["license"] or c["license"], f["artist"] or c["artist"], f["page"] or c.get("page")
        return {"kind": "still", "path": str(p)}
    if c["src"] == "photo":
        p = CACHE / f"{h}.jpg"
        if not p.exists():
            p.write_bytes(_get(c["link"]).content)
        return {"kind": "still", "path": str(p)}
    if c["src"] == "video":
        p = CACHE / f"{h}.mp4"
        if not p.exists():
            p.write_bytes(_get(c["link"]).content)
        return {"kind": "video", "path": str(p)}
    if c["src"] == "diagram":
        import doc_diagram
        p = CACHE / f"{h}.png"
        doc_diagram.Diagram(c["spec"]).preview(p)
        return {"kind": "diagram", "path": str(p)}
    if c["src"] == "flux":
        p = CACHE / f"{h}.jpg"
        if not p.exists() and not flux(c["prompt"], str(p)):
            return None
        return {"kind": "still", "path": str(p)}


def resolve_shot(i, shot):
    """Try primary spec then fallbacks. Returns (chosen_asset_or_None, [(spec, candidates)])"""
    specs = [shot["v"]] + shot.get("alt", [])
    seen = []
    for sp in specs:
        cs = candidates(sp)
        seen.append((sp, cs))
        if cs:
            pick = min(sp.get("pick", 0), len(cs) - 1)
            c = dict(cs[pick])
            try:
                got = fetch(c, f"{sp.get('src')}|{c.get('title')}|{c.get('link', '')}|{c.get('prompt', '')}|{json.dumps(sp, sort_keys=True) if sp.get('src') == 'diagram' else ''}")
            except Exception as e:
                print("fetch failed", i, c.get("title"), e); got = None
            if got:
                c.update(got); c["spec"] = sp
                return c, seen
    return None, seen


def video_frame(url):
    import cv2, tempfile
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(_get(url).content); name = f.name
    cap = cv2.VideoCapture(name); cap.set(cv2.CAP_PROP_POS_FRAMES, 25)
    ok, fr = cap.read(); cap.release(); os.unlink(name)
    if not ok:
        return None
    return Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))


def shot_specs(shot):
    return [shot["v"]] + shot.get("alt", [])


def contact_sheets(doc_id, shots, seen_all, outdir, chosen_spec, per_sheet=6):
    """Visual review: each row = one shot, candidates numbered; chosen one outlined."""
    TW, TH = 330, 186
    paths = []
    font = ImageFont.truetype(FONT, 17); fontb = ImageFont.truetype(FONT, 20)
    try:
        font.set_variation_by_name("SemiBold"); fontb.set_variation_by_name("Bold")
    except Exception:
        pass
    for s0 in range(0, len(shots), per_sheet):
        rows = list(range(s0, min(len(shots), s0 + per_sheet)))
        sheet = Image.new("RGB", (6 * (TW + 8) + 8, len(rows) * (TH + 70) + 8), (18, 18, 22))
        d = ImageDraw.Draw(sheet)
        for r, i in enumerate(rows):
            y = 8 + r * (TH + 70)
            shot = shots[i]
            d.text((8, y), f"#{i}  A={shot['v'].get('src')}:{shot['v'].get('q', '')[:40]}  | {'  '.join('BCD'[n] + '=' + a.get('src') + ':' + a.get('q', '')[:25] for n, a in enumerate(shot.get('alt', [])))}   | {shot['say'][:50]}", font=fontb, fill=(255, 190, 70))
            allc = []
            for spec, cs in (seen_all[i] or []):
                for k, c in enumerate(cs[:(3 if len(seen_all[i]) > 1 else 6)]):
                    allc.append((spec, k, c, k == min(spec.get("pick", 0), len(cs) - 1) and spec is chosen_spec[i]))
            for j, (spec, k, c, is_pick) in enumerate(allc[:6]):
                x = 8 + j * (TW + 8)
                try:
                    if c.get("tiny") and not c.get("thumb"):
                        c["thumb_img"] = video_frame(c["tiny"])
                    if c.get("thumb_img") is not None:
                        im = c["thumb_img"]; im.thumbnail((TW, TH))
                        sheet.paste(im, (x + (TW - im.width) // 2, y + 28 + (TH - im.height) // 2))
                    elif c.get("thumb"):
                        im = Image.open(io.BytesIO(_get(c["thumb"]).content)).convert("RGB"); im.thumbnail((TW, TH))
                        sheet.paste(im, (x + (TW - im.width) // 2, y + 28 + (TH - im.height) // 2))
                except Exception:
                    d.text((x + 10, y + 100), "thumb failed", font=font, fill=(200, 80, 80))
                col = (80, 220, 120) if is_pick else (200, 200, 200)
                d.rectangle([x, y + 28, x + TW, y + 28 + TH], outline=col, width=4 if is_pick else 1)
                lab = f"{'ABCD'[min(3, shot_specs(shot).index(spec) if spec in shot_specs(shot) else 0)]}{k}"
                d.text((x + 6, y + 30), lab, font=fontb, fill=col)
                d.text((x, y + 28 + TH + 4), (c["title"].replace("File:", "")[:32]), font=font, fill=(210, 210, 210))
                d.text((x, y + 28 + TH + 24), (c.get("license", "")[:14] + " | " + c.get("artist", ""))[:34], font=font, fill=(140, 140, 150))
        p = pathlib.Path(outdir) / f"{doc_id}_sheet{s0 // per_sheet + 1}.jpg"
        sheet.save(p, quality=82); paths.append(str(p))
    return paths
