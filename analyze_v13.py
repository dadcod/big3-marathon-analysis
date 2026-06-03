#!/usr/bin/env python3
"""Tour-wide -- v13: making the rally trend TRUER by controlling sample mix.

v12's rally-quality trend was confounded: the Match Charting Project sample
shifted from mostly elite finals (2000s) to broad tour matches (2020s), which
alone would raise the error rate. Here we recompute rally length and quality
within fixed strata that hold tournament level (and round) constant:

  * All charted     (the confounded baseline)
  * Grand Slams     (level fixed -- Slams are charted every year)
  * Grand Slams QF+  (level AND round fixed -- the cleanest like-for-like)

If a trend survives in the controlled strata it's real; if it flattens, it was
a sample artifact. Outputs: index_v13.html, atp_rally_stratified.csv. Stdlib only.
"""

import csv
import json
import os

import analyze as v1

YEARS = range(2003, 2026)   # drop 2026 (partial) for the stratified trend
BUCKETS = ["1-3", "4-6", "7-9", "10"]
MID = {"1-3": 2, "4-6": 5, "7-9": 8, "10": 12}
SLAMS = {"Australian Open", "Roland Garros", "Wimbledon", "US Open"}
BIZ = {"QF", "SF", "F"}
STRATA = ["all", "slam", "slam_biz"]


def match_meta():
    mp = os.path.join(v1.DATA_DIR, "charting-m-matches.csv")
    meta = {}
    with open(mp, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            mid = r["match_id"]
            if "-M-" not in mid:
                continue
            t = (r.get("Tournament") or "").strip()
            rd = (r.get("Round") or "").strip()
            meta[mid] = {"slam": t in SLAMS, "biz": rd in BIZ}
    return meta


def blank():
    return {"pts": 0, "wpts": {b: 0 for b in BUCKETS}, "winners": 0, "forced": 0, "unforced": 0, "n": set()}


def build():
    meta = match_meta()
    rp = os.path.join(v1.DATA_DIR, "charting-m-stats-Rally.csv")
    agg = {s: {y: blank() for y in YEARS} for s in STRATA}
    with open(rp, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            mid = r["match_id"]
            if "-M-" not in mid or r["row"] not in BUCKETS:
                continue
            y = mid[:4]
            if not (y.isdigit() and int(y) in YEARS):
                continue
            y = int(y)
            m = meta.get(mid)
            if not m:
                continue
            strata = ["all"] + (["slam"] if m["slam"] else []) + (["slam_biz"] if (m["slam"] and m["biz"]) else [])
            pts = v1.as_int(r["pts"]) or 0
            wn = (v1.as_int(r["pl1_winners"]) or 0) + (v1.as_int(r["pl2_winners"]) or 0)
            fo = (v1.as_int(r["pl1_forced"]) or 0) + (v1.as_int(r["pl2_forced"]) or 0)
            uf = (v1.as_int(r["pl1_unforced"]) or 0) + (v1.as_int(r["pl2_unforced"]) or 0)
            for s in strata:
                a = agg[s][y]
                a["pts"] += pts
                a["wpts"][r["row"]] += pts
                a["winners"] += wn
                a["forced"] += fo
                a["unforced"] += uf
                a["n"].add(mid)
    out = {}
    for s in STRATA:
        out[s] = {}
        for y in YEARS:
            a = agg[s][y]
            if a["pts"] < 1500:
                continue
            pts = a["pts"]
            out[s][y] = {
                "n": len(a["n"]), "pts": pts,
                "avg_rally": round(sum(MID[b] * a["wpts"][b] for b in BUCKETS) / pts, 2),
                "long_pct": round(100 * a["wpts"]["10"] / pts, 1),
                "winner_pct": round(100 * a["winners"] / pts, 1),
                "unforced_pct": round(100 * a["unforced"] / pts, 1),
                "wf_ue": round((a["winners"] + a["forced"]) / a["unforced"], 2) if a["unforced"] else None,
            }
    return out


def chg(series):
    yrs = sorted(series)
    return series[yrs[0]], series[yrs[-1]], yrs[0], yrs[-1]


def main():
    print("Recomputing rally trends within fixed strata...")
    data = build()

    for s in STRATA:
        print(f"\n=== {s} ===")
        print(f"{'yr':>4} {'n':>4} {'avgRally':>8} {'%10+':>5} {'win%':>5} {'unf%':>5} {'(W+F)/UE':>8}")
        for y in sorted(data[s]):
            d = data[s][y]
            print(f"{y:>4} {d['n']:>4} {d['avg_rally']:>8} {d['long_pct']:>5} {d['winner_pct']:>5} "
                  f"{d['unforced_pct']:>5} {str(d['wf_ue']):>8}")

    print("\n=== change first->last year, by stratum (the truth test) ===")
    print(f"{'stratum':10s} {'avgRally':>18} {'unforced%':>18} {'(W+F)/UE':>18}")
    for s in STRATA:
        a, b, _, _ = chg(data[s])
        rally = f"{a['avg_rally']}->{b['avg_rally']}"
        unf = f"{a['unforced_pct']}->{b['unforced_pct']}"
        wfue = f"{a['wf_ue']}->{b['wf_ue']}"
        print(f"{s:10s} {rally:>18} {unf:>18} {wfue:>18}")

    with open(os.path.join(v1.HERE, "atp_rally_stratified.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["stratum", "year", "matches", "avg_rally", "long_pct", "winner_pct", "unforced_pct", "wf_ue"])
        for s in STRATA:
            for y in sorted(data[s]):
                d = data[s][y]
                wr.writerow([s, y, d["n"], d["avg_rally"], d["long_pct"], d["winner_pct"], d["unforced_pct"], d["wf_ue"]])

    payload = {s: {str(y): data[s][y] for y in data[s]} for s in STRATA}
    try:
        from render_v13 import render_html_v13
    except ImportError:
        print("\n(render_v13 not present yet)")
        with open(os.path.join(v1.HERE, "v13_data.json"), "w") as f:
            json.dump(payload, f, indent=2, default=str)
        return
    html = render_html_v13(data)
    out = os.path.join(v1.HERE, "index_v13.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}\nWrote {os.path.join(v1.HERE, 'atp_rally_stratified.csv')}")


if __name__ == "__main__":
    main()
