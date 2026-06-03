#!/usr/bin/env python3
"""Tour-wide -- v12: are rallies getting longer, and what's their quality? (2003-now)

Uses Jeff Sackmann's Match Charting Project (point-by-point shot data). Per year,
across all charted men's matches:

  * Rally length   -- average shots per point + the short/long-rally mix.
  * Rally quality  -- how points end: winner / forced error / unforced error.
    "Quality" = points decided by good shotmaking (winners + forced errors) vs.
    gifted by misses (unforced errors).

Pairs with v11 (which showed tour match length rising) to explain WHY.
Caveat: the charting sample is volunteer-selected and grows over time, so read
the trend as suggestive, not a census.

Outputs: index_v12.html, atp_rally_by_year.csv
Stdlib only.
"""

import csv
import json
import os

import analyze as v1

YEARS = range(2003, 2027)
BUCKETS = ["1-3", "4-6", "7-9", "10"]
MID = {"1-3": 2, "4-6": 5, "7-9": 8, "10": 12}


def build():
    rp = os.path.join(v1.DATA_DIR, "charting-m-stats-Rally.csv")
    if not os.path.exists(rp):
        import analyze_v3 as v3
        v3.download_mcp()
    agg = {y: {"pts": 0, "wpts": {b: 0 for b in BUCKETS},
               "winners": 0, "forced": 0, "unforced": 0, "matches": set()} for y in YEARS}
    with open(rp, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            mid = r["match_id"]
            if "-M-" not in mid or r["row"] not in BUCKETS:
                continue
            y = mid[:4]
            if not (y.isdigit() and int(y) in agg):
                continue
            y = int(y)
            pts = v1.as_int(r["pts"]) or 0
            a = agg[y]
            a["pts"] += pts
            a["wpts"][r["row"]] += pts
            a["matches"].add(mid)
            for side in ("pl1_", "pl2_"):
                a["winners"] += v1.as_int(r[side + "winners"]) or 0
                a["forced"] += v1.as_int(r[side + "forced"]) or 0
                a["unforced"] += v1.as_int(r[side + "unforced"]) or 0
    out = {}
    for y in YEARS:
        a = agg[y]
        if a["pts"] < 2000:        # skip thin years
            continue
        pts = a["pts"]
        out[y] = {
            "matches": len(a["matches"]), "pts": pts,
            "avg_rally": round(sum(MID[b] * a["wpts"][b] for b in BUCKETS) / pts, 2),
            "short_pct": round(100 * a["wpts"]["1-3"] / pts, 1),
            "long_pct": round(100 * a["wpts"]["10"] / pts, 1),
            "winner_pct": round(100 * a["winners"] / pts, 1),
            "forced_pct": round(100 * a["forced"] / pts, 1),
            "unforced_pct": round(100 * a["unforced"] / pts, 1),
            "wf_ue": round((a["winners"] + a["forced"]) / a["unforced"], 2) if a["unforced"] else None,
        }
    return out


def pace_by_year():
    """Tour-wide seconds-per-point per year from the full results data (atp_matches):
    total match minutes x60 / total points played. Rises iff each point eats more
    clock -- and since rally length is flat, that extra time is BETWEEN points."""
    v1.download()
    out = {}
    for y in YEARS:
        path = os.path.join(v1.DATA_DIR, f"atp_matches_{y}.csv")
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            continue
        tot_min = tot_pts = ml_sum = ml_n = 0
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if any(t in (r["score"] or "").upper() for t in ("RET", "W/O", "DEF", "WALKOVER")):
                    continue
                m = v1.as_int(r["minutes"])
                if m and m > 0:
                    ml_sum += m
                    ml_n += 1
                    sw, sl = v1.as_int(r["w_svpt"]), v1.as_int(r["l_svpt"])
                    if sw and sl:
                        tot_min += m
                        tot_pts += sw + sl
        if tot_pts > 5000:
            out[y] = {"sec_per_point": round(tot_min * 60 / tot_pts, 1),
                      "avg_min": round(ml_sum / ml_n)}
    return out


def main():
    print("Aggregating rally length & quality by year (Match Charting Project)...")
    data = build()
    pace = pace_by_year()
    for y in data:
        data[y]["sec_per_point"] = pace.get(y, {}).get("sec_per_point")
        data[y]["avg_min"] = pace.get(y, {}).get("avg_min")
    yrs = sorted(data)
    print(f"\n{'yr':>4} {'matches':>7} {'avgRally':>8} {'%1-3':>5} {'%10+':>5} "
          f"{'win%':>5} {'forc%':>6} {'unf%':>5} {'(W+F)/UE':>8}")
    for y in yrs:
        d = data[y]
        print(f"{y:>4} {d['matches']:>7} {d['avg_rally']:>8} {d['short_pct']:>5} {d['long_pct']:>5} "
              f"{d['winner_pct']:>5} {d['forced_pct']:>6} {d['unforced_pct']:>5} {str(d['wf_ue']):>8}")

    a, b = data[yrs[0]], data[yrs[-1]]
    print(f"\n--- {yrs[0]} -> {yrs[-1]} ---")
    for k in ("avg_rally", "long_pct", "winner_pct", "unforced_pct", "wf_ue"):
        print(f"  {k:12s}: {a[k]} -> {b[k]}")

    with open(os.path.join(v1.HERE, "atp_rally_by_year.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["year", "matches", "points", "avg_rally_shots", "short_1_3_pct", "long_10plus_pct",
                     "winner_pct", "forced_pct", "unforced_pct", "winner_forced_to_unforced"])
        for y in yrs:
            d = data[y]
            wr.writerow([y, d["matches"], d["pts"], d["avg_rally"], d["short_pct"], d["long_pct"],
                         d["winner_pct"], d["forced_pct"], d["unforced_pct"], d["wf_ue"]])

    payload = {str(y): data[y] for y in yrs}
    try:
        from render_v12 import render_html_v12
    except ImportError:
        print("\n(render_v12 not present yet)")
        with open(os.path.join(v1.HERE, "v12_data.json"), "w") as f:
            json.dump(payload, f, indent=2, default=str)
        return
    html = render_html_v12(data, yrs)
    out = os.path.join(v1.HERE, "index_v12.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}\nWrote {os.path.join(v1.HERE, 'atp_rally_by_year.csv')}")


if __name__ == "__main__":
    main()
