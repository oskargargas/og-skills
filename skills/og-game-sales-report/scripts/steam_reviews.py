#!/usr/bin/env python3
"""Steam review counts for sales estimation.

Usage:
  steam_reviews.py APPID [APPID ...]                 current counts: all purchase types and Steam purchasers
  steam_reviews.py --at YYYY-MM-DD APPID [APPID ...] estimated Steam-purchaser count at the end of a past day
  steam_reviews.py --split YYYY-MM-DD APPID [...]    % positive before and after a date (reception trend)

The review histogram is the only dated source, and its totals match neither "All" nor
"Steam purchasers". `--at` therefore rescales it: purchasers_now x histogram(date) / histogram_total,
and prints the ratio so the workbook can show it. Bucket boundaries come from the histogram
itself; a bucket that straddles the date gives the lower/upper bound. The date is inclusive.

One JSON object per line; exit code 1 if any app failed. Run with `python3 -I`.
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0", "Cookie": "birthtime=0; lastagecheckage=1-0-1980; wants_mature_content=1"}


class SteamError(Exception):
    pass


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.geturl(), resp.read().decode("utf-8", "ignore")


def current(appid):
    final_url, page = fetch(f"https://store.steampowered.com/app/{appid}/?l=english&cc=us")
    if not re.search(rf"/app/{re.escape(str(appid))}(/|\?|$)", final_url):
        raise SteamError(f"store redirected to {final_url} (unknown or region-locked app)")
    page = html.unescape(page)
    m = re.search(r'"filter_options":(\{.*?\})\s*[,;]', page, re.S)
    if not m:
        raise SteamError("review summary not found on the store page")
    block = m.group(1)
    # the first nReviews* values in filter_options are the all-language summary
    def first(key):
        hit = re.search(rf'"{key}":(\d+)', block)
        return int(hit.group(1)) if hit else None
    pos, neg, buyers = first("nReviewsPositive"), first("nReviewsNegative"), first("nReviewsSteamPurchase")
    if pos is None or neg is None or buyers is None:
        raise SteamError("review counts missing from filter_options; the page layout may have changed")
    try:  # the histogram starts at the first review: the early-access start for early-access games
        hist = json.loads(fetch(f"https://store.steampowered.com/appreviewhistogram/{appid}?l=english&review_score_preference=1")[1])
        first = dt.datetime.fromtimestamp(hist["results"]["start_date"], dt.timezone.utc).date().isoformat()
    except Exception:
        first = None
    title = re.search(r'id="appHubAppName"[^>]*>([^<]*)<', page) or re.search(r"<title>([^<]*)", page)
    release = re.search(r'<div class="date">([^<]*)', page)
    total = pos + neg
    return {
        "appid": appid,
        "name": re.sub(r"^Save \d+% on |\s+on Steam$", "", title.group(1).strip()) if title else None,
        "release": release.group(1) if release else None,
        "reviews_all": total,
        "positive_pct_all": round(100 * pos / total, 1) if total else None,
        "reviews_steam_purchasers": buyers,
        "first_review_date": first,
        "note": "positive_pct_all covers all purchase types; Steam does not publish % positive for purchasers only",
        "source": f"https://store.steampowered.com/app/{appid}/",
        "place": "Customer reviews -> Purchase type: All / Steam purchasers (all languages)",
    }


def histogram(appid):
    url = f"https://store.steampowered.com/appreviewhistogram/{appid}?l=english&review_score_preference=1"
    _, body = fetch(url)
    data = json.loads(body)
    rollups = data.get("results", {}).get("rollups") or []
    if not rollups:
        raise SteamError("empty review histogram")
    return url, sorted(rollups, key=lambda b: b["date"])


def at_date(appid, day):
    now = current(appid)
    url, buckets = histogram(appid)
    cutoff = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(), tzinfo=dt.timezone.utc).timestamp()
    total = sum(b["recommendations_up"] + b["recommendations_down"] for b in buckets)
    lower = upper = 0
    for i, b in enumerate(buckets):
        start = b["date"]
        end = buckets[i + 1]["date"] if i + 1 < len(buckets) else time.time()
        n = b["recommendations_up"] + b["recommendations_down"]
        if end <= cutoff:
            lower += n
            upper += n
        elif start < cutoff:
            upper += n  # bucket straddles the date
    ratio = now["reviews_steam_purchasers"] / total
    return {
        "appid": appid,
        "date": day.isoformat(),
        "histogram_lower": lower,
        "histogram_upper": upper,
        "histogram_total_now": total,
        "purchasers_now": now["reviews_steam_purchasers"],
        "purchaser_ratio": round(ratio, 4),
        "purchasers_lower": round(lower * ratio),
        "purchasers_upper": round(upper * ratio),
        "purchasers_mid": round((lower + upper) / 2 * ratio),
        "source": url,
        "place": "JSON results.rollups (sum of recommendations_up + recommendations_down up to the date), "
                 "rescaled by purchasers_now / histogram_total_now",
    }


def split(appid, day):
    url, buckets = histogram(appid)
    cutoff = dt.datetime.combine(day, dt.time(), tzinfo=dt.timezone.utc).timestamp()
    sums = {"before": [0, 0], "after": [0, 0], "straddling": [0, 0]}
    straddle = None
    for i, b in enumerate(buckets):
        end = buckets[i + 1]["date"] if i + 1 < len(buckets) else time.time()
        if end <= cutoff:
            side = "before"
        elif b["date"] >= cutoff:
            side = "after"
        else:  # the bucket (week or month) contains the split date: report it separately
            side = "straddling"
            straddle = dt.datetime.fromtimestamp(b["date"], dt.timezone.utc).date().isoformat()
        sums[side][0] += b["recommendations_up"]
        sums[side][1] += b["recommendations_down"]
    out = {"appid": appid, "split_date": day.isoformat(), "straddling_bucket_start": straddle}
    for side, (up, down) in sums.items():
        out[f"{side}_reviews"] = up + down
        out[f"{side}_positive_pct"] = round(100 * up / (up + down), 1) if up + down else None
    out.update({"source": url, "place": "JSON results.rollups, recommendations_up / down by bucket start date; "
                "histogram counts (all purchase types, all languages), not the purchaser filter"})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("appids", nargs="+")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--at", type=dt.date.fromisoformat, help="inclusive date for the dated estimate")
    mode.add_argument("--split", type=dt.date.fromisoformat, help="date that splits the reception trend")
    args = ap.parse_args()
    failed = 0
    for appid in args.appids:
        try:
            out = at_date(appid, args.at) if args.at else split(appid, args.split) if args.split else current(appid)
        except Exception as exc:  # report, continue with the next app, fail at the end
            failed += 1
            out = {"appid": appid, "error": str(exc)}
        print(json.dumps(out, ensure_ascii=False), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
