#!/usr/bin/env python3
"""Combined page (v14): "Are tennis matches getting longer, and why?"

Merges v11 (tour-wide match length by year, by format, minutes-per-game) and
v12 (rally length, rally quality, seconds-per-point) into one self-contained,
publishable page. Reuses v11/v12 builders so the numbers are identical.

Outputs: match-length.html (the publishable page), atp_length_and_rallies.csv
Stdlib only.
"""

import csv
import json
import os

import analyze as v1
import analyze_v11 as v11
import analyze_v12 as v12
import analyze_v13 as v13


def build():
    length = v11.build()        # year -> avg/median/avg_bo3/avg_bo5/mpg (full data)
    rally = v12.build()         # year -> avg_rally/long_pct/winner_pct/forced_pct/unforced_pct/wf_ue (MCP)
    pace = v12.pace_by_year()   # year -> {sec_per_point, avg_min} (full data)

    years = sorted(set(length) & set(rally))   # years with both length and rally data
    combined = {}
    for y in years:
        c = {}
        for k in ("avg", "median", "avg_bo3", "avg_bo5", "mpg"):
            c[k] = length[y].get(k)
        for k in ("avg_rally", "long_pct", "winner_pct", "forced_pct", "unforced_pct", "wf_ue", "matches"):
            c[k] = rally[y].get(k)
        c["sec_per_point"] = pace.get(y, {}).get("sec_per_point")
        combined[y] = c
    return combined, years


def main():
    print("Combining v11 (match length) + v12 (rallies, pace) + v13 (Grand Slam strata)...")
    combined, years = build()
    strat = v13.build()   # {stratum: {year: {...}}} for all / slam / slam_biz

    print(f"\n{'yr':>4} {'avg':>4} {'Bo3':>4} {'Bo5':>4} {'min/gm':>6} {'sec/pt':>6} {'rally':>5} {'unf%':>5}")
    for y in years:
        c = combined[y]
        print(f"{y:>4} {c['avg']:>4} {str(c['avg_bo3']):>4} {str(c['avg_bo5']):>4} {c['mpg']:>6} "
              f"{str(c['sec_per_point']):>6} {c['avg_rally']:>5} {c['unforced_pct']:>5}")

    with open(os.path.join(v1.HERE, "atp_length_and_rallies.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        cols = ["year", "avg_min", "median_min", "avg_bo3", "avg_bo5", "min_per_game",
                "sec_per_point", "avg_rally_shots", "long_rally_pct", "winner_pct",
                "forced_pct", "unforced_pct", "winner_forced_to_unforced"]
        wr.writerow(cols)
        for y in years:
            c = combined[y]
            wr.writerow([y, c["avg"], c["median"], c["avg_bo3"], c["avg_bo5"], c["mpg"],
                         c["sec_per_point"], c["avg_rally"], c["long_pct"], c["winner_pct"],
                         c["forced_pct"], c["unforced_pct"], c["wf_ue"]])

    try:
        from render_v14 import render_html_v14
    except ImportError:
        print("\n(render_v14 not present yet)")
        with open(os.path.join(v1.HERE, "v14_data.json"), "w") as f:
            json.dump({str(y): combined[y] for y in years}, f, indent=2, default=str)
        return
    html = render_html_v14(combined, years, strat)
    out = os.path.join(v1.HERE, "match-length.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}\nWrote {os.path.join(v1.HERE, 'atp_length_and_rallies.csv')}")


if __name__ == "__main__":
    main()
