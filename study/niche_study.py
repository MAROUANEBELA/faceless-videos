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
            out.append({"id": e.get("id"), "title": e.get("title"), "channel": e.get("channel") or e.get("uploader"), "channel_id": e.get("channel_id"), "channel_follower_count": e.get("channel_follower_count"),
                        "view_count": e.get("view_count"), "duration": e.get("duration"), "upload_date": e.get("upload_date"), "like_count": e.get("like_count")})
    except Exception as ex:
        err = str(ex)[:200]
    return out, err

subs_cache = {}
enrich_fail = {"n": 0, "ok": 0}
def channel_subs(cid):
    """subscriber count via the channel tab (browse API, no player request, so no bot check)"""
    if cid in subs_cache: return subs_cache[cid]
    val = None
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True, "playlistend": 1, "ignoreerrors": True}) as ydl:
            e = ydl.extract_info(f"https://www.youtube.com/channel/{cid}/videos", download=False)
        val = (e or {}).get("channel_follower_count")
    except Exception as ex:
        if enrich_fail["n"] < 3: print("channel err", cid, str(ex)[:150], flush=True)
    enrich_fail["ok" if val is not None else "n"] += 1
    subs_cache[cid] = val
    return val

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
for g, ts in cfg["topics"].items():
    for t in ts: jobs.append(("topic", g, t))

results = []
def run(j):
    kind, grp, q = j
    vids, err = search(q)
    return {"kind": kind, "group": grp, "query": q, "error": err, "metrics": metrics(vids), "videos": vids, "autocomplete": autocomplete(q)}

with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for r in ex.map(run, jobs):
        results.append(r); print(r["kind"], r["query"], r["error"], r["metrics"].get("n"), flush=True)

cids = sorted({v["channel_id"] for r in results for v in r["videos"] if v.get("channel_id") and (v.get("duration") or 0) >= 240})
print("channels to look up", len(cids), flush=True)
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    list(ex.map(channel_subs, cids))
retry = [c for c in cids if subs_cache.get(c) is None]
print("retrying", len(retry), flush=True)
for c in retry: subs_cache.pop(c, None)
with cf.ThreadPoolExecutor(max_workers=2) as ex:
    list(ex.map(channel_subs, retry))
print("subs lookups ok/fail", enrich_fail, flush=True)
for r in results:
    for v in r["videos"]:
        if v.get("channel_id") in subs_cache: v["channel_follower_count"] = subs_cache[v["channel_id"]]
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
md += ["", "## Topic level (sorted by median views)", "| group | topic | n | median views | share >=100k | 5M+ videos | small wins | autocomplete | best small-channel example |", "|---|---|---|---|---|---|---|---|---|"]
trs = [r for r in results if r["kind"] == "topic" and r["metrics"].get("n")]
for r in sorted(trs, key=lambda r: -r["metrics"]["median_views"]):
    m = r["metrics"]; ex_ = m["small_examples"][0] if m["small_examples"] else None
    exs = f"{ex_['views']} views, {ex_['subs']} subs ({ex_['ch']})" if ex_ else "-"
    md.append(f"| {r['group']} | {r['query']} | {m['n']} | {m['median_views']} | {m['share_ge_100k']} | {m['n_ge_5M']} | {m['small_channel_wins']} | {len([a for a in r['autocomplete'] if not a.startswith('ERR')])} | {exs} |")
open("out_study/report.md", "w").write("\n".join(md))
print("\n".join(md))
