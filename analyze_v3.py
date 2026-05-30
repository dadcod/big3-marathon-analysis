#!/usr/bin/env python3
"""Big 3 marathon analysis -- v3: the anatomy of a point.

Adds shot-level data explaining *why* the rallies (and matches) ran long, on top
of v1/v2. Two coverage levels, kept clearly separate:

  FULL COVERAGE -- from the ATP match CSVs (every match), per Big-3 player:
    ace rate, double-fault rate, 1st-serve %, 1st/2nd-serve points won,
    service points won %, return points won %. Computed for marathons AND career.

  CHARTED SAMPLE -- from Jeff Sackmann's Match Charting Project (point-by-point,
    a large but partial sample of each player's matches):
    rally-length distribution (1-3 / 4-6 / 7-9 / 10+ shots), approx mean rally
    length (shots per point), win% by rally length, winners and unforced errors.

Outputs (all new; v1/v2 files untouched):
  * index_v3.html
  * big3_charting_summary.csv
Stdlib only.
"""

import csv
import json
import os
import urllib.request
from collections import defaultdict

import analyze as v1  # reuse download/helpers/constants

MCP_BASE = "https://raw.githubusercontent.com/JeffSackmann/tennis_MatchChartingProject/master"
MCP_FILES = ["charting-m-matches.csv", "charting-m-stats-Rally.csv", "charting-m-stats-Overview.csv"]
NAMES = {"Roger Federer": 103819, "Rafael Nadal": 104745, "Novak Djokovic": 104925}
BUCKETS = ["1-3", "4-6", "7-9", "10"]
BUCKET_LABEL = {"1-3": "1–3 shots", "4-6": "4–6 shots", "7-9": "7–9 shots", "10": "10+ shots"}
BUCKET_MID = {"1-3": 2, "4-6": 5, "7-9": 8, "10": 12}   # approx midpoints for mean (10+ open-ended)


# --------------------------------------------------------------------------- #
# FULL-COVERAGE serve/return stats from ATP match CSVs
# --------------------------------------------------------------------------- #
def serve_stats():
    """Per player -> {'mar': sums, 'all': sums} of raw serve/return counts."""
    keys = ["svpt", "ace", "df", "fstIn", "fstWon", "sndWon", "opp_svpt", "opp_srv_won", "n"]
    acc = {pid: {"mar": dict.fromkeys(keys, 0), "all": dict.fromkeys(keys, 0)} for pid in v1.PLAYERS}

    for year in v1.YEARS:
        path = os.path.join(v1.DATA_DIR, f"atp_matches_{year}.csv")
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                w, l = v1.as_int(r["winner_id"]), v1.as_int(r["loser_id"])
                for pid in (p for p in (w, l) if p in v1.PLAYERS):
                    won = pid == w
                    pre = "w_" if won else "l_"
                    opre = "l_" if won else "w_"
                    svpt = v1.as_int(r[pre + "svpt"])
                    osvpt = v1.as_int(r[opre + "svpt"])
                    if not svpt or not osvpt:
                        continue
                    o1, o2 = v1.as_int(r[opre + "1stWon"]) or 0, v1.as_int(r[opre + "2ndWon"]) or 0
                    row = {
                        "svpt": svpt, "ace": v1.as_int(r[pre + "ace"]) or 0,
                        "df": v1.as_int(r[pre + "df"]) or 0,
                        "fstIn": v1.as_int(r[pre + "1stIn"]) or 0,
                        "fstWon": v1.as_int(r[pre + "1stWon"]) or 0,
                        "sndWon": v1.as_int(r[pre + "2ndWon"]) or 0,
                        "opp_svpt": osvpt, "opp_srv_won": o1 + o2, "n": 1,
                    }
                    mins = v1.as_int(r["minutes"])
                    for scope in (["all", "mar"] if (mins and mins > v1.THRESHOLD) else ["all"]):
                        for k in keys:
                            acc[pid][scope][k] += row[k]
    return acc


def serve_rates(s):
    """Derive percentages from raw sums."""
    if not s["n"]:
        return {}
    svpt = s["svpt"] or 1
    snd = (s["svpt"] - s["fstIn"]) or 1
    fin = s["fstIn"] or 1
    osvpt = s["opp_svpt"] or 1
    return {
        "matches": s["n"],
        "ace_rate": round(100 * s["ace"] / svpt, 1),
        "df_rate": round(100 * s["df"] / svpt, 1),
        "first_in": round(100 * s["fstIn"] / svpt, 1),
        "first_won": round(100 * s["fstWon"] / fin, 1),
        "second_won": round(100 * s["sndWon"] / snd, 1),
        "serve_won": round(100 * (s["fstWon"] + s["sndWon"]) / svpt, 1),
        "return_won": round(100 * (s["opp_svpt"] - s["opp_srv_won"]) / osvpt, 1),
        "aces_per_match": round(s["ace"] / s["n"], 1),
    }


# --------------------------------------------------------------------------- #
# CHARTED SAMPLE: Match Charting Project
# --------------------------------------------------------------------------- #
def download_mcp():
    for fn in MCP_FILES:
        path = os.path.join(v1.DATA_DIR, fn)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        try:
            urllib.request.urlretrieve(f"{MCP_BASE}/{fn}", path)
            print(f"  downloaded {fn}")
        except Exception as e:  # noqa: BLE001
            print(f"  WARN {fn}: {e}")


def charting_stats():
    download_mcp()
    mpath = os.path.join(v1.DATA_DIR, "charting-m-matches.csv")
    rpath = os.path.join(v1.DATA_DIR, "charting-m-stats-Rally.csv")
    opath = os.path.join(v1.DATA_DIR, "charting-m-stats-Overview.csv")

    # match_id -> (player1, player2)
    mindex = {}
    with open(mpath, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            p1, p2 = r.get("Player 1", ""), r.get("Player 2", "")
            if p1 in NAMES or p2 in NAMES:
                mindex[r["match_id"]] = (p1, p2)

    # rally-length: per player -> bucket -> {pts, won}
    rally = {pid: {b: {"pts": 0, "won": 0} for b in BUCKETS} for pid in v1.PLAYERS}
    seen_match = {pid: set() for pid in v1.PLAYERS}
    with open(rpath, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            mid = r["match_id"]
            if mid not in mindex or r["row"] not in BUCKETS:
                continue
            p1, p2 = mindex[mid]
            pts = v1.as_int(r["pts"]) or 0
            pl1, pl2 = v1.as_int(r["pl1_won"]) or 0, v1.as_int(r["pl2_won"]) or 0
            for name, won in ((p1, pl1), (p2, pl2)):
                if name in NAMES:
                    pid = NAMES[name]
                    rally[pid][r["row"]]["pts"] += pts
                    rally[pid][r["row"]]["won"] += won
                    seen_match[pid].add(mid)

    # overview: per player -> aggregated counts
    ov = {pid: defaultdict(int) for pid in v1.PLAYERS}
    ovn = {pid: 0 for pid in v1.PLAYERS}
    with open(opath, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r.get("set") != "Total" or r.get("player") not in NAMES:
                continue
            pid = NAMES[r["player"]]
            ovn[pid] += 1
            for k in ("serve_pts", "aces", "dfs", "first_in", "first_won", "second_in",
                      "second_won", "return_pts", "return_pts_won", "winners", "unforced"):
                ov[pid][k] += v1.as_int(r.get(k)) or 0

    out = {}
    for pid in v1.PLAYERS:
        total_pts = sum(rally[pid][b]["pts"] for b in BUCKETS) or 1
        dist = {b: round(100 * rally[pid][b]["pts"] / total_pts, 1) for b in BUCKETS}
        winpct = {b: (round(100 * rally[pid][b]["won"] / rally[pid][b]["pts"], 1)
                      if rally[pid][b]["pts"] else 0) for b in BUCKETS}
        mean_rally = round(sum(BUCKET_MID[b] * rally[pid][b]["pts"] for b in BUCKETS) / total_pts, 1)
        o = ov[pid]
        n = ovn[pid] or 1
        out[pid] = {
            "charted_matches": ovn[pid],
            "rally_points": sum(rally[pid][b]["pts"] for b in BUCKETS),
            "rally_dist": dist, "rally_winpct": winpct, "mean_rally": mean_rally,
            "short_share": dist["1-3"], "long_share": dist["10"],
            "win_short": winpct["1-3"], "win_long": winpct["10"],
            "aces_pm": round(o["aces"] / n, 1),
            "winners_pm": round(o["winners"] / n, 1),
            "unforced_pm": round(o["unforced"] / n, 1),
            "w_ufe": round(o["winners"] / o["unforced"], 2) if o["unforced"] else 0,
            "ret_won_charted": round(100 * o["return_pts_won"] / o["return_pts"], 1) if o["return_pts"] else 0,
        }
    return out


# --------------------------------------------------------------------------- #
def main():
    print("Computing full-coverage serve/return stats from ATP match CSVs...")
    v1.download()
    acc = serve_stats()
    serve = {pid: {"mar": serve_rates(acc[pid]["mar"]), "all": serve_rates(acc[pid]["all"])}
             for pid in v1.PLAYERS}

    print("Downloading + parsing Match Charting Project (rally/shot data)...")
    chart = charting_stats()

    print("\n=== FULL COVERAGE: serve in marathons (career in parens) ===")
    print(f"{'Player':9s} {'aces/100sp':>10} {'svc_won%':>9} {'ret_won%':>9} {'1st_in%':>8} {'1st_won%':>9}")
    for pid in v1.ORDER:
        m, a = serve[pid]["mar"], serve[pid]["all"]
        print(f"{v1.PLAYERS[pid]['short']:9s} {m['ace_rate']:>6}({a['ace_rate']}) "
              f"{m['serve_won']:>8} {m['return_won']:>9} {m['first_in']:>8} {m['first_won']:>9}")

    print("\n=== CHARTED SAMPLE: rally length & shots ===")
    print(f"{'Player':9s} {'charted':>7} {'meanRally':>9} {'%1-3':>6} {'%10+':>6} "
          f"{'win%1-3':>7} {'win%10+':>7} {'win/match':>9} {'W/UFE':>6}")
    for pid in v1.ORDER:
        c = chart[pid]
        print(f"{v1.PLAYERS[pid]['short']:9s} {c['charted_matches']:>7} {c['mean_rally']:>9} "
              f"{c['short_share']:>6} {c['long_share']:>6} {c['win_short']:>7} {c['win_long']:>7} "
              f"{c['winners_pm']:>9} {c['w_ufe']:>6}")

    # CSV summary
    with open(os.path.join(v1.HERE, "big3_charting_summary.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["player", "scope", "metric", "value"])
        for pid in v1.ORDER:
            sh = v1.PLAYERS[pid]["short"]
            for scope in ("mar", "all"):
                for k, val in serve[pid][scope].items():
                    wr.writerow([sh, f"serve_{scope}", k, val])
            for k, val in chart[pid].items():
                if isinstance(val, dict):
                    for b, v in val.items():
                        wr.writerow([sh, "charted", f"{k}_{b}", v])
                else:
                    wr.writerow([sh, "charted", k, val])

    try:
        from render_v3 import render_html_v3
    except ImportError:
        print("\n(render_v3 not present yet)")
        with open(os.path.join(v1.HERE, "v3_data.json"), "w") as f:
            json.dump({"serve": {str(k): v for k, v in serve.items()},
                       "chart": {str(k): v for k, v in chart.items()}}, f, indent=2)
        return

    html = render_html_v3(serve, chart)
    out = os.path.join(v1.HERE, "index_v3.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}")
    print(f"Wrote {os.path.join(v1.HERE, 'big3_charting_summary.csv')}")


if __name__ == "__main__":
    main()
