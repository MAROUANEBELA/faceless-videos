"""Demand study for Briefwolf: for each query, collect top YouTube long-form results and compute demand/opportunity metrics.
Outputs out_study/study.json and out_study/report.md"""
import json, statistics, sys, time, subprocess, urllib.parse, urllib.request, datetime, concurrent.futures as cf
import yt_dlp

N = 15
cfg = json.load(open("study/queries.json"))
today = datetime.date.today()

def search(q):
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "ignoreerrors": True, "extract_flat": "in_playlist"}
    out, err = [], None
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"ytsearch{N}:{q}", download=False)
        for e in (info or {}).get("entries", []) or []:
            if not e: continue
            out.append({"id": e.get("id"), "title": e.get("title"), "channel": e.get("channel") or e.get("uploader"), "channel_follower_count": e.get("channel_follower_count"),
                        "view_count": e.get("view_count"), "duration": e.get("duration"), "upload_date": e.get("upload_date"), "like_count": e.get("like_count")})
    except Exception as ex:
        err = str(ex)[:200]
    return out, err

enrich_fail = {"n": 0, "ok": 0}
def enrich(v):
    """best effort: full extraction for subs + upload date; skipped if it keeps failing"""
    if enrich_fail["n"] >= 15 and enrich_fail["ok"] == 0: return
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "ignoreerrors": False}) as ydl:
            e = ydl.extract_info("https://www.youtube.com/watch?v=" + v["id"], download=False)
        v["channel_follower_count"] = e.get("channel_follower_count"); v["upload_date"] = e.get("upload_date"); v["like_count"] = e.get("like_count")
        enrich_fail["ok"] += 1
    except Exception:
        enrich_fail["n"] += 1

def autocomplete(q):
    try:
        u = "https://suggestqueries.google.com/complete/search?client=youtube&ds=yt&hl=en&q=" + urllib.parse.quote(q)
        raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf8", "ignore")
        s = raw[raw.index("(") + 1: raw.rindex(")")] if "(" in raw else raw
        return [x[0] for x in json.loads(s)[1]]
    except Exception as ex:
        return [f"ERR {ex}"]

def age_days(d):
    try: return (today - datetime.datetime.strptime(d, "%Y%m%d").date()).days
    except Exception: return None

def metrics(vids):
    L = [v for v in vids if (v.get("duration") or 0) >= 240 and v.get("view_count") is not None]
    if not L: return {"n": 0}
    views = sorted(v["view_count"] for v in L)
    ages = [a for a in (age_days(v.get("upload_date")) for v in L) if a is not None]
    small = [v for v in L if v.get("channel_follower_count") is not None and v["channel_follower_count"] < 50000 and v["view_count"] >= 50000]
    unknown_subs = sum(1 for v in L if v.get("channel_follower_count") is None)
    return {
        "n": len(L), "median_views": int(statistics.median(views)), "p75_views": views[int(len(views) * .75) - 1] if len(views) > 3 else views[-1],
        "max_views": views[-1], "share_ge_100k": round(sum(x >= 100000 for x in views) / len(views), 2),
        "n_ge_5M": sum(x >= 5_000_000 for x in views), "small_channel_wins": len(small), "unknown_subs": unknown_subs,
        "median_age_days": int(statistics.median(ages)) if ages else None,
        "share_older_2y": round(sum(a > 730 for a in ages) / len(ages), 2) if ages else None,
        "small_examples": [{"t": v["title"][:70], "ch": v["channel"], "subs": v["channel_follower_count"], "views": v["view_count"]} for v in sorted(small, key=lambda x: -x["view_count"])[:4]],
    }

jobs = []
for niche, qs in cfg["niches"].items():
    for q in qs: jobs.append(("niche", niche, q))
for t in cfg["topics"]: jobs.append(("topic", "topic", t))

results = []
def run(j):
    kind, grp, q = j
    vids, err = search(q)
    return {"kind": kind, "group": grp, "query": q, "error": err, "metrics": metrics(vids), "videos": vids, "autocomplete": autocomplete(q)}

with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for r in ex.map(run, jobs):
        results.append(r); print(r["kind"], r["query"], r["error"], r["metrics"].get("n"), flush=True)

cand = [v for r in results for v in r["videos"] if (v.get("duration") or 0) >= 240 and (v.get("view_count") or 0) >= 50000]
print("enriching", len(cand), flush=True)
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    list(ex.map(enrich, cand))
print("enrich ok/fail", enrich_fail, flush=True)
for r in results: r["metrics"] = metrics(r["videos"])
import os
os.makedirs("out_study", exist_ok=True)
json.dump(results, open("out_study/study.json", "w"), ensure_ascii=False, indent=1)

# niche-level aggregation
md = ["# Briefwolf demand study", f"date: {today}", ""]
md.append("## Niche level (all long-form results of the niche queries pooled)")
md.append("| niche | videos | median views | share >=100k | small-channel wins (<50k subs, >=50k views) | share of results from <20k-sub channels with >=50k views |")
md.append("|---|---|---|---|---|---|")
rows = []
for niche in cfg["niches"]:
    vs = [v for r in results if r["group"] == niche for v in r["videos"] if (v.get("duration") or 0) >= 240 and v.get("view_count") is not None]
    if not vs: rows.append((-1, f"| {niche} | 0 | - | - | - | - |")); continue
    views = [v["view_count"] for v in vs]
    sw = [v for v in vs if v.get("channel_follower_count") is not None and v["channel_follower_count"] < 50000 and v["view_count"] >= 50000]
    sw20 = [v for v in vs if v.get("channel_follower_count") is not None and v["channel_follower_count"] < 20000 and v["view_count"] >= 50000]
    rows.append((len(sw20)/len(vs), f"| {niche} | {len(vs)} | {int(statistics.median(views))} | {sum(x>=100000 for x in views)/len(views):.2f} | {len(sw)} | {len(sw20)/len(vs):.2f} |"))
md += [r[1] for r in sorted(rows, key=lambda x: -x[0])]
md += ["", "## Topic level", "| topic | n | median views | share >=100k | 5M+ videos | small wins | older than 2y | autocomplete hits |", "|---|---|---|---|---|---|---|---|"]
for r in results:
    if r["kind"] != "topic": continue
    m = r["metrics"]
    if not m.get("n"): md.append(f"| {r['query']} | 0 | err {r['error']} | | | | | |"); continue
    md.append(f"| {r['query']} | {m['n']} | {m['median_views']} | {m['share_ge_100k']} | {m['n_ge_5M']} | {m['small_channel_wins']} | {m['share_older_2y']} | {len([a for a in r['autocomplete'] if not a.startswith('ERR')])} |")
open("out_study/report.md", "w").write("\n".join(md))
print("\n".join(md))
