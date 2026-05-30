#!/usr/bin/env python3
"""Big 3 marathon analysis -- v2 explanatory layer.

Builds on v1 (analyze.py) WITHOUT modifying any v1 file. Adds the data that
explains *why* the three players differ so much in number of 3h+ matches:

  * Pace / point length  -- seconds per point (match time / total points played),
    compared career-wide vs. in marathons. The single biggest structural driver
    of whether a competitive match crosses three hours.
  * Opponent Elo         -- a full chronological Elo model computed from scratch
    over the entire ATP history (warmed up from 1985), so every marathon carries
    the opponent's pre-match strength.
  * Competitiveness       -- points, games, tiebreaks and break points per match:
    how close the match was, which inflates length.

Outputs (all new; v1 files are left intact):
  * index_v2.html             -- the v2 dashboard
  * big3_long_matches_v2.csv  -- filtered matches with the new columns
Stdlib only.
"""

import csv
import json
import os
import statistics
from collections import defaultdict

import analyze as v1  # reuse helpers/constants; importing does not run v1.main()

WARMUP_YEARS = range(1985, 1998)          # Elo burn-in (older opponents' careers)
ALL_YEARS = range(1985, 2027)             # full chronological pass for Elo
ELO_BASE = 1500.0


# --------------------------------------------------------------------------- #
# Acquisition (warm-up years; v1.download() handles 1998-2026)
# --------------------------------------------------------------------------- #
def download_warmup():
    for year in WARMUP_YEARS:
        path = os.path.join(v1.DATA_DIR, f"atp_matches_{year}.csv")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        try:
            import urllib.request
            urllib.request.urlretrieve(v1.BASE_URL.format(year=year), path)
            print(f"  downloaded {year}")
        except Exception as e:  # noqa: BLE001
            print(f"  WARN {year}: {e}")


# --------------------------------------------------------------------------- #
# Score helpers
# --------------------------------------------------------------------------- #
def count_games(score):
    """Total games contested across all sets ('6-4 7-6(5)' -> 23)."""
    g = 0
    for tok in (score or "").split():
        core = tok.split("(")[0]
        a, _, b = core.partition("-")
        if a.isdigit() and b.isdigit():
            g += int(a) + int(b)
    return g


def count_tiebreaks(score):
    return sum(1 for tok in (score or "").split() if "(" in tok)


# --------------------------------------------------------------------------- #
# Elo
# --------------------------------------------------------------------------- #
def expected(a, b):
    return 1.0 / (1.0 + 10 ** ((b - a) / 400.0))


def k_factor(n):
    # FiveThirtyEight / Sackmann-style decaying K: high early, stabilising.
    return 250.0 / ((n + 5) ** 0.4)


# --------------------------------------------------------------------------- #
# Single chronological pass: maintain Elo, capture Big-3 data
# --------------------------------------------------------------------------- #
def build():
    v1.download()
    download_warmup()

    rows = []
    for year in ALL_YEARS:
        path = os.path.join(v1.DATA_DIR, f"atp_matches_{year}.csv")
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append(r)
    rows.sort(key=lambda r: (r["tourney_date"], v1.as_int(r["match_num"]) or 0))

    elo = defaultdict(lambda: ELO_BASE)
    played = defaultdict(int)
    peak = defaultdict(float)

    long_matches = []
    totals = {pid: {"all": 0, "with_min": 0} for pid in v1.PLAYERS}
    pace_all = {pid: [] for pid in v1.PLAYERS}      # sec/point over ALL matches
    opp_elo_all = {pid: [] for pid in v1.PLAYERS}   # opp pre-match Elo, ALL matches

    for r in rows:
        w = v1.as_int(r["winner_id"])
        l = v1.as_int(r["loser_id"])
        if w is None or l is None:
            continue
        we, le = elo[w], elo[l]                     # pre-match ratings
        year = int(r["tourney_date"][:4])
        involved = [pid for pid in (w, l) if pid in v1.PLAYERS]

        if involved and year >= 1998:
            mins = v1.as_int(r["minutes"])
            sw, sl = v1.as_int(r["w_svpt"]), v1.as_int(r["l_svpt"])
            pts = (sw + sl) if (sw is not None and sl is not None and sw + sl > 0) else None
            spp = round(mins * 60 / pts, 1) if (mins and pts) else None
            for pid in involved:
                totals[pid]["all"] += 1
                if mins is not None:
                    totals[pid]["with_min"] += 1
                if spp is not None:
                    pace_all[pid].append(spp)
                opp_elo_all[pid].append(le if pid == w else we)
            if mins is not None and mins > v1.THRESHOLD:
                score = r["score"] or ""
                bo = v1.as_int(r["best_of"])
                aces = (v1.as_int(r["w_ace"]) or 0) + (v1.as_int(r["l_ace"]) or 0)
                dfs = (v1.as_int(r["w_df"]) or 0) + (v1.as_int(r["l_df"]) or 0)
                bpf = (v1.as_int(r["w_bpFaced"]) or 0) + (v1.as_int(r["l_bpFaced"]) or 0)
                long_matches.append({
                    "year": year, "date": r["tourney_date"],
                    "tourney": r["tourney_name"], "level": r["tourney_level"],
                    "level_label": v1.LEVELS.get(r["tourney_level"], r["tourney_level"]),
                    "surface": r["surface"] or "Unknown",
                    "round": r["round"], "round_label": v1.ROUND_LABEL.get(r["round"], r["round"]),
                    "best_of": bo, "minutes": mins, "duration": v1.hm(mins),
                    "score": score,
                    "winner_id": w, "winner": r["winner_name"],
                    "loser_id": l, "loser": r["loser_name"],
                    "winner_age": v1.as_float(r["winner_age"]),
                    "loser_age": v1.as_float(r["loser_age"]),
                    "n_sets": v1.count_sets(score),
                    "went_distance": bo is not None and v1.count_sets(score) == bo,
                    "is_ret": any(t in score.upper() for t in ("RET", "W/O", "DEF", "WALKOVER")),
                    "big3": (w in v1.PLAYERS and l in v1.PLAYERS),
                    # --- v2 fields ---
                    "winner_elo": round(we), "loser_elo": round(le),
                    "points": pts, "sec_per_point": spp,
                    "games": count_games(score), "tiebreaks": count_tiebreaks(score),
                    "aces": aces, "dfs": dfs, "bp_faced": bpf,
                })

        # update Elo for every match (keeps the model calibrated)
        ew = expected(we, le)
        elo[w] = we + k_factor(played[w]) * (1 - ew)
        elo[l] = le + k_factor(played[l]) * (0 - (1 - ew))
        played[w] += 1
        played[l] += 1
        peak[w] = max(peak[w], elo[w])
        peak[l] = max(peak[l], elo[l])

    long_matches.sort(key=lambda m: (m["date"], m["tourney"]))
    return long_matches, totals, pace_all, opp_elo_all, peak


# --------------------------------------------------------------------------- #
# Aggregate: v1 base stats + v2 explanatory metrics
# --------------------------------------------------------------------------- #
def med(xs):
    return round(statistics.median(xs), 1) if xs else None


def mean(xs):
    return round(statistics.mean(xs), 1) if xs else None


def aggregate_v2(long_matches, totals, pace_all, opp_elo_all, peak):
    stats = v1.aggregate(long_matches, totals)   # base v1 metrics per player
    for pid in v1.ORDER:
        ms = v1.player_view(long_matches, pid)
        spp = [m["sec_per_point"] for m in ms if m["sec_per_point"] is not None]
        opp_elo = [(m["loser_elo"] if m["won"] else m["winner_elo"]) for m in ms]
        own_elo = [(m["winner_elo"] if m["won"] else m["loser_elo"]) for m in ms]
        pts = [m["points"] for m in ms if m["points"] is not None]
        s = stats[pid]
        s.update({
            "pace_career": med(pace_all[pid]),         # sec/point, all matches
            "pace_marathon": med(spp),                 # sec/point, marathons
            "pace_career_n": len(pace_all[pid]),
            "opp_elo_marathon": mean(opp_elo),
            "opp_elo_all": mean(opp_elo_all[pid]),
            "own_elo_marathon": mean(own_elo),
            "pct_vs_elite": v1.pct(sum(1 for e in opp_elo if e >= 2000), len(opp_elo)),
            "avg_points": round(statistics.mean(pts)) if pts else None,
            "avg_games": round(statistics.mean([m["games"] for m in ms])) if ms else None,
            "avg_tiebreaks": round(statistics.mean([m["tiebreaks"] for m in ms]), 1) if ms else None,
            "avg_bp_faced": round(statistics.mean([m["bp_faced"] for m in ms]), 1) if ms else None,
            "bo5_share": v1.pct(sum(1 for m in ms if m["best_of"] == 5), len(ms)),
            "peak_elo": round(peak[pid]),
        })
    return stats


# --------------------------------------------------------------------------- #
def write_csv(long_matches, path):
    cols = ["date", "year", "tourney", "level_label", "surface", "round_label",
            "best_of", "minutes", "duration", "points", "sec_per_point", "games",
            "tiebreaks", "aces", "bp_faced", "winner", "winner_elo", "loser",
            "loser_elo", "score", "big3"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(long_matches)


def main():
    print("Building Elo model + pace metrics (chronological pass from 1985)...")
    long_matches, totals, pace_all, opp_elo_all, peak = build()
    stats = aggregate_v2(long_matches, totals, pace_all, opp_elo_all, peak)

    print(f"\n{len(long_matches)} marathons. Peak Elo: " +
          ", ".join(f"{v1.PLAYERS[p]['short']} {stats[p]['peak_elo']}" for p in v1.ORDER))
    print(f"\n{'Player':9s} {'#':>4} {'pace(car)':>9} {'pace(mar)':>9} "
          f"{'pts':>4} {'games':>6} {'TB':>4} {'oppElo(mar)':>11} {'oppElo(all)':>11} "
          f"{'%elite':>6} {'Bo5%':>5}")
    for p in v1.ORDER:
        s = stats[p]
        print(f"{s['short']:9s} {s['n']:>4} {str(s['pace_career']):>9} {str(s['pace_marathon']):>9} "
              f"{str(s['avg_points']):>4} {str(s['avg_games']):>6} {str(s['avg_tiebreaks']):>4} "
              f"{str(s['opp_elo_marathon']):>11} {str(s['opp_elo_all']):>11} "
              f"{str(s['pct_vs_elite']):>6} {str(s['bo5_share']):>5}")

    write_csv(long_matches, os.path.join(v1.HERE, "big3_long_matches_v2.csv"))

    try:
        from render_v2 import render_html_v2
    except ImportError:
        print("\n(render_v2 not present yet -- dumping aggregates to v2_data.json)")
        with open(os.path.join(v1.HERE, "v2_data.json"), "w") as f:
            json.dump({p: stats[p] for p in v1.ORDER}, f, indent=2, default=str)
        return

    html = render_html_v2(long_matches, stats, totals)
    out = os.path.join(v1.HERE, "index_v2.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}")
    print(f"Wrote {os.path.join(v1.HERE, 'big3_long_matches_v2.csv')}")


if __name__ == "__main__":
    main()
