# The Big 3 in the Trenches — marathon-match analysis

Every ATP Tour match longer than **three hours** played by Roger Federer, Rafael Nadal,
and Novak Djokovic — and what those marathons reveal about their careers.

## 🎾 Live dashboards

- **[v1 — Overview](https://dadcod.github.io/big3-marathon-analysis/)** · every 3h+ match, win%, surfaces, head-to-head, the full match list
- **[v2 — Why the gap?](https://dadcod.github.io/big3-marathon-analysis/index_v2.html)** · pace (seconds per point), opponent Elo, competitiveness
- **[v3 — Anatomy of a point](https://dadcod.github.io/big3-marathon-analysis/index_v3.html)** · aces, rally length (number of shots), winners vs. errors
- **[Are matches getting longer?](https://dadcod.github.io/big3-marathon-analysis/match-length.html)** · tour-wide ATP match length 2003–now — longer matches, but from slower play *between* points, not longer rallies

## The story in one line

Federer played **69** 3h+ matches, Nadal **110**, Djokovic **143** — not because Federer was
less durable, but because his serve-and-first-strike game **ended points before the clock could**.
The chain holds at every level: more aces + more winners + shorter rallies (v3) → a faster tempo,
~37 vs ~44–47 seconds per point (v2) → fewer matches crossing three hours (v1).

## Data sources

- [Jeff Sackmann's **tennis_atp**](https://github.com/JeffSackmann/tennis_atp) — match results, durations, serve stats (1968–present)
- [Jeff Sackmann's **Match Charting Project**](https://github.com/JeffSackmann/tennis_MatchChartingProject) — point-by-point shot data (rally length, winners/errors)

Scope: ATP Tour main-draw matches (Slams, Masters 1000, ATP 500/250, Tour Finals, Olympics),
1998–2026; "marathon" = duration strictly &gt; 180 minutes. Davis Cup and exhibitions excluded.
Elo is computed from scratch over all ATP matches since 1985. Rally/shot figures come from a large
but partial charted sample. See each dashboard's footer for full caveats.

## Reproduce locally

Pure Python standard library — no dependencies. The scripts download and cache the source CSVs on
first run.

```bash
python3 analyze.py      # → index.html, big3_long_matches.csv
python3 analyze_v2.py   # → index_v2.html, big3_long_matches_v2.csv  (adds Elo + pace)
python3 analyze_v3.py   # → index_v3.html, big3_charting_summary.csv (adds rally/shot data)
```

| File | What it does |
|------|--------------|
| `analyze.py` / `render.py` | v1: filter 3h+ matches, core stats, overview dashboard |
| `analyze_v2.py` / `render_v2.py` | v2: chronological Elo model + point-level pace |
| `analyze_v3.py` / `render_v3.py` | v3: full-coverage serve stats + Match Charting Project rally/shot data |

Dashboards are self-contained static HTML (charts via the Chart.js CDN).
