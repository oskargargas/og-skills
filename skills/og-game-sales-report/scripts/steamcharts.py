#!/usr/bin/env python3
"""Monthly Steam player averages and peaks from SteamCharts, aligned to full months after launch.

Usage: steamcharts.py --launch YYYY-MM-DD APPID [--months 13]

Prints one JSON object: all calendar months (oldest first) and `aligned`, which starts at the
first full calendar month after the Steam launch date, so curves of different games can share
an x axis. One app per call, because every app has its own Steam launch date (a game can reach
Steam later than other platforms). `all_time_peak` is read from the page header (it can be higher
than any monthly peak). Exit code 1 on failure. Run with `python3 -I`.
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.request

ROW = re.compile(
    r'<td class="month-cell left[^"]*">\s*([^<]+?)\s*</td>\s*'
    r'<td class="right num-f[^"]*">([\d.,]+)</td>.*?<td class="right num[^"]*">([\d,]+)</td>',
    re.S,
)
PEAK = re.compile(r'<span class="num">([\d,]+)</span>\s*<br\s*/?>\s*all-time peak', re.I)


def fetch(appid):
    req = urllib.request.Request(f"https://steamcharts.com/app/{appid}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def months(page):
    rows = []
    for m, a, p in ROW.findall(page):
        try:
            month = dt.datetime.strptime(m.strip(), "%B %Y").date()
        except ValueError:
            continue  # "Last 30 Days" and similar summary rows
        rows.append([month.isoformat()[:7], float(a.replace(",", "")), int(p.replace(",", ""))])
    return sorted(rows)  # oldest first


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("appid")
    ap.add_argument("--launch", type=dt.date.fromisoformat, required=True, help="Steam launch date")
    ap.add_argument("--months", type=int, default=13)
    args = ap.parse_args()
    try:
        page = fetch(args.appid)
        rows = months(page)
        if not rows:
            raise RuntimeError("no monthly rows on the page (app not tracked or layout changed)")
        first = args.launch.replace(day=1)
        if args.launch.day > 3:  # partial launch month: start at the next month
            first = (first + dt.timedelta(days=32)).replace(day=1)
        aligned = [r for r in rows if r[0] >= first.isoformat()[:7]][:args.months]
        peak = PEAK.search(page)
        if not peak:
            raise RuntimeError("all-time peak not found in the page header (layout changed?)")
        out = {"appid": args.appid, "source": f"https://steamcharts.com/app/{args.appid}",
               "place": "Header: all-time peak; monthly table: Avg. Players, Peak Players", "all": rows,
               "aligned": [{"month": i + 1, "label": r[0], "avg": r[1], "peak": r[2]} for i, r in enumerate(aligned)],
               "all_time_peak": int(peak.group(1).replace(",", "")),
               "max_monthly_peak": max(r[2] for r in rows)}
        print(json.dumps(out, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"appid": args.appid, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
