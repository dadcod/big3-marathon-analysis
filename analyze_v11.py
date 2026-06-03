#!/usr/bin/env python3
"""Tour-wide -- v11: is match length increasing? (2003-now)

Average/median match duration across ALL ATP Tour matches by year, split by
best-of-3 vs best-of-5 to control for format, plus minutes-per-game as a pace
indicator (is a match longer because of MORE games, or SLOWER play per game?).
Retirements/walkovers excluded; only completed matches with recorded duration.

Outputs: index_v11.html, atp_match_length_by_year.csv
Stdlib only.
"""

import csv
import json
import os
import statistics

import analyze as v1

YEARS = range(2003, 2027)


def count_games(score):
    g = 0
    for tok in (score or "").split():
        core = tok.split("(")[0]
        a, _, b = core.partition("-")
        if a.isdigit() and b.isdigit():
            g += int(a) + int(b)
    return g


def build():
    v1.download()
    per_year = {}
    for y in YEARS:
        path = os.path.join(v1.DATA_DIR, f"atp_matches_{y}.csv")
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            continue
        allm, bo3, bo5, mpg = [], [], [], []
        total = ret = nomin = 0
        for r in _read(path):
            total += 1
            score = r["score"] or ""
            if any(t in score.upper() for t in ("RET", "W/O", "DEF", "WALKOVER")):
                ret += 1
                continue
            m = v1.as_int(r["minutes"])
            if not m or m <= 0:
                nomin += 1
                continue
            allm.append(m)
            bo = v1.as_int(r["best_of"])
            if bo == 3:
                bo3.append(m)
            elif bo == 5:
                bo5.append(m)
            g = count_games(score)
            if g >= 6:
                mpg.append(m / g)
        if not allm:
            continue
        per_year[y] = {
            "n": len(allm), "total": total, "ret": ret,
            "coverage": round(100 * len(allm) / (total - ret), 1) if total - ret else 0,
            "avg": round(statistics.mean(allm)), "median": round(statistics.median(allm)),
            "avg_bo3": round(statistics.mean(bo3)) if bo3 else None, "n_bo3": len(bo3),
            "avg_bo5": round(statistics.mean(bo5)) if bo5 else None, "n_bo5": len(bo5),
            "mpg": round(statistics.mean(mpg), 2) if mpg else None,
        }
    return per_year


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def trend(per_year, key, a, b):
    va = per_year.get(a, {}).get(key)
    vb = per_year.get(b, {}).get(key)
    return (vb - va) if (va is not None and vb is not None) else None


def main():
    print("Aggregating ATP match length by year (2003-2026)...")
    per_year = build()
    yrs = sorted(per_year)

    print(f"\n{'year':>4} {'n':>5} {'cov%':>5} {'avg':>4} {'med':>4} {'Bo3':>4} {'Bo5':>4} {'min/game':>8}")
    for y in yrs:
        d = per_year[y]
        print(f"{y:>4} {d['n']:>5} {d['coverage']:>5} {d['avg']:>4} {d['median']:>4} "
              f"{str(d['avg_bo3']):>4} {str(d['avg_bo5']):>4} {str(d['mpg']):>8}")

    print("\n--- change 2003 -> 2025 ---")
    for k, lab in [("avg", "avg match min"), ("avg_bo3", "Bo3 min"), ("avg_bo5", "Bo5 min"), ("mpg", "min/game")]:
        print(f"  {lab:14s}: {per_year[2003][k]} -> {per_year[2025][k]}  ({trend(per_year,k,2003,2025):+})")

    with open(os.path.join(v1.HERE, "atp_match_length_by_year.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["year", "matches", "coverage_pct", "avg_min", "median_min", "avg_bo3", "avg_bo5", "min_per_game"])
        for y in yrs:
            d = per_year[y]
            wr.writerow([y, d["n"], d["coverage"], d["avg"], d["median"], d["avg_bo3"], d["avg_bo5"], d["mpg"]])

    payload = {str(y): per_year[y] for y in yrs}
    try:
        from render_v11 import render_html_v11
    except ImportError:
        print("\n(render_v11 not present yet)")
        with open(os.path.join(v1.HERE, "v11_data.json"), "w") as f:
            json.dump(payload, f, indent=2, default=str)
        return
    html = render_html_v11(per_year, yrs)
    out = os.path.join(v1.HERE, "index_v11.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}\nWrote {os.path.join(v1.HERE, 'atp_match_length_by_year.csv')}")


if __name__ == "__main__":
    main()
