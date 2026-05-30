#!/usr/bin/env python3
"""Big 3 marathon-match analysis.

Finds every ATP Tour match longer than 3 hours played by Federer, Nadal, and
Djokovic across their careers (vs. anyone), computes statistics, and writes an
interactive HTML dashboard plus a CSV of the filtered matches.

Data: Jeff Sackmann's tennis_atp dataset (https://github.com/JeffSackmann/tennis_atp).
Stdlib only -- no third-party dependencies.
"""

import csv
import os
import statistics
import urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
BASE_URL = "https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master/atp_matches_{year}.csv"
YEARS = range(1998, 2027)          # Federer debut (1998) .. present (Djokovic active)
THRESHOLD = 180                    # minutes; "beyond 3 hours" = strictly greater

PLAYERS = {
    103819: {"name": "Roger Federer",  "short": "Federer",  "color": "#DC2626"},
    104745: {"name": "Rafael Nadal",   "short": "Nadal",    "color": "#D97706"},
    104925: {"name": "Novak Djokovic", "short": "Djokovic", "color": "#2563EB"},
}
ORDER = [103819, 104745, 104925]   # display order

LEVELS = {
    "G": "Grand Slam", "M": "Masters 1000", "F": "Tour Finals",
    "A": "ATP 250/500", "O": "Olympics", "D": "Davis Cup", "C": "Challenger",
}
ROUND_LABEL = {
    "F": "Final", "SF": "Semifinal", "QF": "Quarterfinal", "R16": "Round of 16",
    "R32": "Round of 32", "R64": "Round of 64", "R128": "Round of 128",
    "RR": "Round Robin", "BR": "Bronze",
}


# --------------------------------------------------------------------------- #
# Acquisition
# --------------------------------------------------------------------------- #
def download():
    os.makedirs(DATA_DIR, exist_ok=True)
    for year in YEARS:
        path = os.path.join(DATA_DIR, f"atp_matches_{year}.csv")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        try:
            urllib.request.urlretrieve(BASE_URL.format(year=year), path)
            print(f"  downloaded {year}")
        except Exception as e:  # noqa: BLE001 - best effort per file
            print(f"  WARN {year}: {e}")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def as_int(s):
    s = (s or "").strip()
    return int(s) if s.lstrip("-").isdigit() else None


def as_float(s):
    s = (s or "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def count_sets(score):
    """Number of completed set tokens in a score string ('6-4 7-6(5)' -> 2)."""
    n = 0
    for tok in (score or "").split():
        core = tok.split("(")[0]
        a, _, b = core.partition("-")
        if a.isdigit() and b.isdigit():
            n += 1
    return n


def hm(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}"


# --------------------------------------------------------------------------- #
# Parse + filter
# --------------------------------------------------------------------------- #
def parse():
    """Return (long_matches, career_totals)."""
    long_matches = []
    totals = {pid: {"all": 0, "with_min": 0} for pid in PLAYERS}

    for year in YEARS:
        path = os.path.join(DATA_DIR, f"atp_matches_{year}.csv")
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                w = as_int(row["winner_id"])
                l = as_int(row["loser_id"])
                involved = [pid for pid in (w, l) if pid in PLAYERS]
                if not involved:
                    continue
                mins = as_int(row["minutes"])
                for pid in involved:
                    totals[pid]["all"] += 1
                    if mins is not None:
                        totals[pid]["with_min"] += 1
                if mins is None or mins <= THRESHOLD:
                    continue

                score = row["score"] or ""
                bo = as_int(row["best_of"])
                n_sets = count_sets(score)
                long_matches.append({
                    "year": int(row["tourney_date"][:4]),
                    "date": row["tourney_date"],
                    "tourney": row["tourney_name"],
                    "level": row["tourney_level"],
                    "level_label": LEVELS.get(row["tourney_level"], row["tourney_level"]),
                    "surface": row["surface"] or "Unknown",
                    "round": row["round"],
                    "round_label": ROUND_LABEL.get(row["round"], row["round"]),
                    "best_of": bo,
                    "minutes": mins,
                    "duration": hm(mins),
                    "score": score,
                    "winner_id": w, "winner": row["winner_name"],
                    "loser_id": l, "loser": row["loser_name"],
                    "winner_age": as_float(row["winner_age"]),
                    "loser_age": as_float(row["loser_age"]),
                    "n_sets": n_sets,
                    "went_distance": bo is not None and n_sets == bo,
                    "is_ret": any(t in score.upper() for t in ("RET", "W/O", "DEF", "WALKOVER")),
                    "big3": (w in PLAYERS and l in PLAYERS),
                })
    long_matches.sort(key=lambda m: (m["date"], m["tourney"]))
    return long_matches, totals


# --------------------------------------------------------------------------- #
# Aggregate
# --------------------------------------------------------------------------- #
def pct(num, den):
    return round(100 * num / den, 1) if den else 0.0


def player_view(long_matches, pid):
    """All long matches involving pid, annotated from that player's POV."""
    out = []
    for m in long_matches:
        if pid not in (m["winner_id"], m["loser_id"]):
            continue
        won = m["winner_id"] == pid
        out.append({
            **m,
            "won": won,
            "opponent": m["loser"] if won else m["winner"],
            "player_age": m["winner_age"] if won else m["loser_age"],
        })
    return out


def bucket(matches, key):
    """{key_value: {'n': int, 'wins': int}} over a player view."""
    agg = defaultdict(lambda: {"n": 0, "wins": 0})
    for m in matches:
        k = key(m)
        agg[k]["n"] += 1
        agg[k]["wins"] += 1 if m["won"] else 0
    return {k: dict(v, winpct=pct(v["wins"], v["n"])) for k, v in agg.items()}


def aggregate(long_matches, totals):
    stats = {}
    for pid in ORDER:
        info = PLAYERS[pid]
        ms = player_view(long_matches, pid)
        n = len(ms)
        wins = sum(1 for m in ms if m["won"])
        mins = [m["minutes"] for m in ms]
        longest = max(ms, key=lambda m: m["minutes"]) if ms else None
        dist = [m for m in ms if m["went_distance"]]
        young = [m for m in ms if (m["player_age"] or 0) < 30]
        old = [m for m in ms if (m["player_age"] or 0) >= 30]
        stats[pid] = {
            "id": pid,
            "name": info["name"], "short": info["short"], "color": info["color"],
            "n": n, "wins": wins, "losses": n - wins, "winpct": pct(wins, n),
            "career_with_min": totals[pid]["with_min"],
            "career_all": totals[pid]["all"],
            "share": pct(n, totals[pid]["with_min"]),
            "avg_min": round(statistics.mean(mins)) if mins else 0,
            "median_min": round(statistics.median(mins)) if mins else 0,
            "total_min": sum(mins),
            "total_hours": round(sum(mins) / 60),
            "longest_min": longest["minutes"] if longest else 0,
            "longest": longest,
            "ret_count": sum(1 for m in ms if m["is_ret"]),
            "deciding_n": len(dist),
            "deciding_wins": sum(1 for m in dist if m["won"]),
            "deciding_winpct": pct(sum(1 for m in dist if m["won"]), len(dist)),
            "young_n": len(young), "young_winpct": pct(sum(1 for m in young if m["won"]), len(young)),
            "old_n": len(old), "old_winpct": pct(sum(1 for m in old if m["won"]), len(old)),
            "by_surface": bucket(ms, lambda m: m["surface"]),
            "by_level": bucket(ms, lambda m: m["level_label"]),
            "by_round": bucket(ms, lambda m: m["round_label"]),
            "by_bestof": bucket(ms, lambda m: f"Best of {m['best_of']}"),
            "by_year": bucket(ms, lambda m: m["year"]),
            "top10": sorted(ms, key=lambda m: -m["minutes"])[:10],
        }
    return stats


def head_to_head(long_matches):
    """Marathon record among the Big 3 (matches where both are Big 3)."""
    h2h = defaultdict(lambda: defaultdict(int))   # winner_short -> loser_short -> count
    games = []
    for m in long_matches:
        if not m["big3"]:
            continue
        ws = PLAYERS[m["winner_id"]]["short"]
        ls = PLAYERS[m["loser_id"]]["short"]
        h2h[ws][ls] += 1
        games.append(m)
    return {w: dict(v) for w, v in h2h.items()}, games


# --------------------------------------------------------------------------- #
# CSV output
# --------------------------------------------------------------------------- #
def write_csv(long_matches, path):
    cols = ["date", "year", "tourney", "level_label", "surface", "round_label",
            "best_of", "n_sets", "went_distance", "minutes", "duration",
            "winner", "loser", "score", "is_ret", "big3"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(long_matches)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    print("Downloading ATP match files (cached after first run)...")
    download()
    print("Parsing and filtering...")
    long_matches, totals = parse()
    stats = aggregate(long_matches, totals)
    h2h, h2h_games = head_to_head(long_matches)

    union = len(long_matches)
    print(f"\nFound {union} distinct ATP 3h+ matches involving the Big 3 "
          f"(threshold > {THRESHOLD} min).\n")
    for pid in ORDER:
        s = stats[pid]
        print(f"  {s['short']:9s}: {s['n']:3d} marathons | "
              f"{s['wins']}-{s['losses']} ({s['winpct']}%) | "
              f"avg {hm(s['avg_min'])} | longest {hm(s['longest_min'])} | "
              f"{s['share']}% of his matches | {s['total_hours']}h on court")

    write_csv(long_matches, os.path.join(HERE, "big3_long_matches.csv"))

    from render import render_html  # local module
    html = render_html(long_matches, stats, h2h, h2h_games, union, THRESHOLD)
    out = os.path.join(HERE, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nWrote {out}")
    print(f"Wrote {os.path.join(HERE, 'big3_long_matches.csv')}")


if __name__ == "__main__":
    main()
