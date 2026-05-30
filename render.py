"""Render the marathon-analysis dashboard to a self-contained HTML file.

Charts are drawn client-side with Chart.js (CDN). The full match list is
embedded as inline JSON so the table can sort/filter without a server.
"""

import json

PLAYERS = {
    103819: {"short": "Federer", "color": "#DC2626"},
    104745: {"short": "Nadal", "color": "#D97706"},
    104925: {"short": "Djokovic", "color": "#2563EB"},
}
ORDER = [103819, 104745, 104925]


def _last(name):
    return name.split()[-1] if name else name


def render_html(long_matches, stats, h2h, h2h_games, union, threshold):
    # ---- chart payloads -------------------------------------------------- #
    shorts = [stats[p]["short"] for p in ORDER]
    colors = [stats[p]["color"] for p in ORDER]

    years = list(range(min(m["year"] for m in long_matches),
                        max(m["year"] for m in long_matches) + 1))
    year_series = [{
        "label": stats[p]["short"], "color": stats[p]["color"],
        "data": [stats[p]["by_year"].get(y, {}).get("n", 0) for y in years],
    } for p in ORDER]

    surf_order = ["Hard", "Clay", "Grass", "Carpet"]
    surfaces = [s for s in surf_order if any(s in stats[p]["by_surface"] for p in ORDER)]
    surf_datasets = [{
        "label": stats[p]["short"], "color": stats[p]["color"],
        "data": [stats[p]["by_surface"].get(s, {}).get("n", 0) for s in surfaces],
    } for p in ORDER]

    level_order = ["Grand Slam", "Masters 1000", "ATP 250/500", "Tour Finals", "Olympics", "Davis Cup"]
    levels = [lv for lv in level_order if any(lv in stats[p]["by_level"] for p in ORDER)]
    level_datasets = [{
        "label": stats[p]["short"], "color": stats[p]["color"],
        "data": [stats[p]["by_level"].get(lv, {}).get("n", 0) for lv in levels],
    } for p in ORDER]

    bo5 = [stats[p]["by_bestof"].get("Best of 5", {}).get("n", 0) for p in ORDER]
    bo3 = [stats[p]["by_bestof"].get("Best of 3", {}).get("n", 0) for p in ORDER]

    top = sorted(long_matches, key=lambda m: -m["minutes"])[:12]
    top_chart = {
        "labels": [f"{m['year']} {m['tourney']}: {_last(m['winner'])} d. {_last(m['loser'])}" for m in top],
        "hours": [round(m["minutes"] / 60, 2) for m in top],
        "meta": [f"{m['duration']}  •  {m['score']}" for m in top],
        "colors": [PLAYERS[m["winner_id"]]["color"] if m["winner_id"] in PLAYERS
                   else PLAYERS[m["loser_id"]]["color"] for m in top],
    }

    # surface win% (grouped) -- only surfaces with data
    surf_win_datasets = [{
        "label": stats[p]["short"], "color": stats[p]["color"],
        "data": [stats[p]["by_surface"].get(s, {}).get("winpct", 0) for s in surfaces],
    } for p in ORDER]

    charts = {
        "shorts": shorts, "colors": colors,
        "counts": [stats[p]["n"] for p in ORDER],
        "winpct": [stats[p]["winpct"] for p in ORDER],
        "years": years, "yearSeries": year_series,
        "surfaces": surfaces, "surfDatasets": surf_datasets, "surfWinDatasets": surf_win_datasets,
        "levels": levels, "levelDatasets": level_datasets,
        "bo5": bo5, "bo3": bo3,
        "top": top_chart,
    }

    # ---- table rows ------------------------------------------------------ #
    rows = []
    for m in long_matches:
        ps = [PLAYERS[pid]["short"] for pid in (m["winner_id"], m["loser_id"]) if pid in PLAYERS]
        rows.append({
            "year": m["year"], "tourney": m["tourney"], "level": m["level_label"],
            "surface": m["surface"], "round": m["round_label"], "bo": m["best_of"],
            "minutes": m["minutes"], "duration": m["duration"],
            "winner": m["winner"], "loser": m["loser"], "score": m["score"],
            "p": ps, "big3": m["big3"], "ret": m["is_ret"],
        })

    data_json = json.dumps({"charts": charts, "matches": rows}, ensure_ascii=False)

    # ---- KPI cards ------------------------------------------------------- #
    cards = []
    for p in ORDER:
        s = stats[p]
        lm = s["longest"]
        longest_txt = (f"{lm['duration']} — {_last(lm['winner'])} d. {_last(lm['loser'])}, "
                       f"{lm['year']} {lm['tourney']}") if lm else "—"
        cards.append(f"""
      <div class="card" style="--accent:{s['color']}">
        <h3>{s['name']}</h3>
        <div class="big">{s['n']}<span>marathons (3h+)</span></div>
        <table class="kpi">
          <tr><td>Record</td><td><b>{s['wins']}–{s['losses']}</b> ({s['winpct']}% won)</td></tr>
          <tr><td>Share of his matches</td><td>{s['share']}%</td></tr>
          <tr><td>Avg / median length</td><td>{_hm(s['avg_min'])} / {_hm(s['median_min'])}</td></tr>
          <tr><td>Total time on court</td><td>{s['total_hours']} hours</td></tr>
          <tr><td>Deciding-set record</td><td>{s['deciding_wins']}–{s['deciding_n']-s['deciding_wins']} ({s['deciding_winpct']}%)</td></tr>
          <tr><td>Before 30 / from 30</td><td>{s['young_winpct']}% ({s['young_n']}) / {s['old_winpct']}% ({s['old_n']})</td></tr>
          <tr><td>Longest</td><td>{longest_txt}</td></tr>
        </table>
      </div>""")

    # ---- head-to-head table --------------------------------------------- #
    h2h_html = _h2h_table(h2h, h2h_games)

    # ---- conclusions ----------------------------------------------------- #
    conclusions = _conclusions(stats, long_matches, h2h, h2h_games, union)

    meta = (f"Scope: ATP Tour main-draw matches (Grand Slams, Masters 1000, ATP 250/500, "
            f"Tour Finals, Olympics), 1998–2026. “Marathon” = match duration strictly &gt; "
            f"{threshold} minutes (3 hours). Davis Cup and exhibitions excluded. "
            f"Data: Jeff Sackmann’s <code>tennis_atp</code> dataset.")

    coverage = " &nbsp;|&nbsp; ".join(
        f"{stats[p]['short']}: {stats[p]['career_with_min']} matches with duration data"
        for p in ORDER)

    html = _TEMPLATE
    html = html.replace("__DATA__", data_json)
    html = html.replace("__CARDS__", "".join(cards))
    html = html.replace("__H2H__", h2h_html)
    html = html.replace("__CONCLUSIONS__", conclusions)
    html = html.replace("__META__", meta)
    html = html.replace("__COVERAGE__", coverage)
    html = html.replace("__UNION__", str(union))
    return html


def _hm(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}"


def _h2h_table(h2h, h2h_games):
    def cell(w, l):
        if w == l:
            return '<td class="diag">—</td>'
        n = h2h.get(w, {}).get(l, 0)
        return f'<td>{n}</td>'

    order = ["Federer", "Nadal", "Djokovic"]
    head = "".join(f"<th>over {o}</th>" for o in order)
    body = ""
    for w in order:
        cells = "".join(cell(w, l) for l in order)
        total = sum(h2h.get(w, {}).values())
        body += f"<tr><th>{w} wins…</th>{cells}<td class='tot'>{total}</td></tr>"
    games = "".join(
        f"<li><b>{_hm(m['minutes'])}</b> — {m['winner']} d. {m['loser']} "
        f"{m['score']} ({m['year']} {m['tourney']}, {m['round_label']})</li>"
        for m in sorted(h2h_games, key=lambda m: -m["minutes"]))
    return (f"<table class='h2h'><tr><th></th>{head}<th class='tot'>Total</th></tr>{body}</table>"
            f"<details class='games'><summary>All {len(h2h_games)} Big-3 vs Big-3 marathons "
            f"(longest first)</summary><ul>{games}</ul></details>")


def _conclusions(stats, long_matches, h2h, h2h_games, union):
    s = stats
    by_n = sorted(ORDER, key=lambda p: -s[p]["n"])
    by_win = sorted(ORDER, key=lambda p: -s[p]["winpct"])
    by_share = sorted(ORDER, key=lambda p: s[p]["share"])      # ascending = most efficient first
    by_hours = sorted(ORDER, key=lambda p: -s[p]["total_hours"])
    by_dec = sorted(ORDER, key=lambda p: -s[p]["deciding_winpct"])
    longest = max(long_matches, key=lambda m: m["minutes"])

    most = s[by_n[0]]
    fewest = s[by_n[-1]]
    eff = s[by_share[0]]
    grind = s[by_hours[0]]

    def name(p):
        return s[p]["short"]

    items = []

    items.append(
        f"<b>The marathon men.</b> Across their ATP careers the Big 3 contested "
        f"<b>{union}</b> distinct 3-hour-plus matches. "
        f"<span style='color:{most['color']}'><b>{most['short']}</b></span> leads the volume with "
        f"<b>{most['n']}</b> ({most['share']}% of all his matches with recorded duration), while "
        f"<span style='color:{fewest['color']}'><b>{fewest['short']}</b></span> sits lowest at "
        f"<b>{fewest['n']}</b> ({fewest['share']}%). The gap is the first fingerprint of three "
        f"different ways to win.")

    items.append(
        f"<b>Efficiency vs. attrition.</b> "
        f"<span style='color:{eff['color']}'><b>{eff['short']}</b></span> spent the smallest share of his "
        f"career in marathons ({eff['share']}%), averaging just {_hm(eff['avg_min'])} even in his long "
        f"matches — the data backs the reputation of a player who shortened points and closed quickly. "
        f"By contrast <span style='color:{grind['color']}'><b>{grind['short']}</b></span> logged the most "
        f"total marathon time on court (~<b>{grind['total_hours']} hours</b>), the signature of a grinder "
        f"who routinely dragged opponents into deep water.")

    items.append(
        f"<b>Who wins the wars.</b> Win percentage in marathons ranks "
        + ", ".join(f"<span style='color:{s[p]['color']}'><b>{name(p)} {s[p]['winpct']}%</b></span>"
                    for p in by_win)
        + f". And when those long matches reach a deciding set, "
        f"<span style='color:{s[by_dec[0]]['color']}'><b>{s[by_dec[0]]['short']}</b></span> is the most "
        f"reliable closer at <b>{s[by_dec[0]]['deciding_winpct']}%</b> "
        f"({s[by_dec[0]]['deciding_wins']}–{s[by_dec[0]]['deciding_n']-s[by_dec[0]]['deciding_wins']}). "
        f"Surviving — and winning — physical, drawn-out matches is exactly the trait that separates an "
        f"all-time great from a merely excellent player.")

    nad, djo, fed = s[104745], s[104925], s[103819]

    def sf(st, surface):
        d = st["by_surface"].get(surface, {})
        return d.get("n", 0), d.get("winpct", 0)

    hard_counts = ", ".join(
        f"<span style='color:{s[p]['color']}'>{s[p]['short']} {s[p]['by_surface'].get('Hard', {}).get('n', 0)}</span>"
        for p in ORDER)
    nc, nw = sf(nad, "Clay")
    _, dh_w = sf(djo, "Hard")
    _, dg_w = sf(djo, "Grass")
    fh_n, fh_w = sf(fed, "Hard")
    items.append(
        f"<b>Surface — calendar vs. identity.</b> Hard courts produce the most marathons for all three "
        f"(by count: {hard_counts}), but that is a scheduling artifact — two of four Slams and most Masters "
        f"are on hard — not a stylistic signature. Identity shows in <i>who wins</i> the long ones: "
        f"<span style='color:{nad['color']}'><b>Nadal turns clay marathons into a stranglehold</b></span> "
        f"({nc} of them, <b>{nw}%</b> won); "
        f"<span style='color:{djo['color']}'><b>Djokovic is near-untouchable</b></span> in hard- ({dh_w}%) "
        f"and grass-court ({dg_w}%) marathons; and "
        f"<span style='color:{fed['color']}'><b>Federer's</b></span> long-match win rate is both flatter and "
        f"lower — his most frequent marathon surface, hard ({fh_n} matches), is also his weakest "
        f"(<b>{fh_w}%</b>). The contrast mirrors each man's tactical home.")

    aging = "; ".join(
        f"<span style='color:{s[p]['color']}'><b>{s[p]['short']}</b></span> "
        f"{s[p]['young_winpct']}% before 30 vs {s[p]['old_winpct']}% from 30"
        for p in ORDER)
    items.append(
        f"<b>Longevity & aging.</b> Comparing marathon win% before vs. from age 30 — {aging}. "
        f"The players who held (or raised) their long-match win rate into their thirties are the ones who "
        f"extended their dominance deepest into the era; a steep drop signals the body, not the talent, "
        f"setting the ceiling.")

    items.append(
        f"<b>The single longest.</b> The longest match in the whole dataset is "
        f"<b>{_hm(longest['minutes'])}</b>: {longest['winner']} d. {longest['loser']} {longest['score']} "
        f"at the {longest['year']} {longest['tourney']} ({longest['round_label']}) — the kind of contest "
        f"that defines legacies and shortens careers in equal measure.")

    total_h2h = len(h2h_games)
    if total_h2h:
        ranked = sorted(((w, sum(v.values())) for w, v in h2h.items()), key=lambda x: -x[1])
        leader = ranked[0]
        items.append(
            f"<b>Against each other.</b> Of the {total_h2h} marathons the three played against one another, "
            f"<b>{leader[0]}</b> won the most ({leader[1]}). Their head-to-head marathons are a microcosm of "
            f"the rivalry: the matches were long precisely because they were so evenly matched, and the "
            f"player who edged these attrition battles often shifted the balance of the era.")

    return "".join(f"<p>{x}</p>" for x in items)


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Big 3 Marathon Matches — Federer · Nadal · Djokovic</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root{
    --fed:#DC2626; --nad:#D97706; --djo:#2563EB;
    --bg:#0f1115; --panel:#181b22; --panel2:#1f232c; --line:#2b303b;
    --ink:#e8eaed; --mut:#9aa3b2; --soft:#c7ccd6;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:48px 24px 28px;text-align:center;
    background:radial-gradient(900px 320px at 50% -40%,#23314d55,transparent),var(--bg);
    border-bottom:1px solid var(--line)}
  header h1{margin:0 0 8px;font-size:30px;letter-spacing:-.5px}
  header .sub{color:var(--mut);max-width:780px;margin:0 auto;font-size:14px}
  header a{color:#8ab4f8}
  .swatch{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 14px;vertical-align:middle}
  .legend{margin-top:12px;font-size:13px;color:var(--soft)}
  main{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
  section{margin:34px 0}
  h2{font-size:13px;text-transform:uppercase;letter-spacing:1.5px;color:var(--mut);
    border-bottom:1px solid var(--line);padding-bottom:8px;margin:0 0 18px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:16px}
  .card{background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--accent);
    border-radius:12px;padding:18px 18px 6px}
  .card h3{margin:0 0 6px;font-size:17px}
  .card .big{font-size:40px;font-weight:700;color:var(--accent);line-height:1}
  .card .big span{display:block;font-size:12px;font-weight:500;color:var(--mut);margin-top:4px}
  table.kpi{width:100%;border-collapse:collapse;margin-top:12px;font-size:13px}
  table.kpi td{padding:6px 0;border-top:1px solid var(--line);vertical-align:top}
  table.kpi td:first-child{color:var(--mut);width:48%}
  table.kpi td:last-child{text-align:right;color:var(--soft)}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  .grid1{display:grid;grid-template-columns:1fr;gap:18px}
  .chart-box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px 18px}
  .chart-box h4{margin:0 0 12px;font-size:14px;color:var(--soft);font-weight:600}
  .chart-wrap{position:relative;height:300px}
  .chart-wrap.tall{height:430px}
  table.h2h{border-collapse:collapse;width:100%;max-width:620px;font-size:14px}
  table.h2h th,table.h2h td{border:1px solid var(--line);padding:9px 12px;text-align:center}
  table.h2h th{background:var(--panel2);color:var(--soft);font-weight:600}
  table.h2h td{background:var(--panel);font-size:18px;font-weight:700}
  table.h2h td.diag{color:var(--mut);background:var(--panel2);font-weight:400}
  table.h2h td.tot,table.h2h th.tot{background:var(--panel2);font-size:15px}
  .games{margin-top:14px;color:var(--soft)}
  .games summary{cursor:pointer;color:var(--mut)}
  .games ul{margin:10px 0 0;padding-left:20px;font-size:13px;columns:1}
  .games li{margin:3px 0}
  .concl p{background:var(--panel);border:1px solid var(--line);border-left:3px solid #46506322;
    padding:13px 16px;border-radius:8px;margin:10px 0;color:var(--soft)}
  .concl b{color:var(--ink)}
  .controls{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
  .controls input,.controls select{background:var(--panel2);border:1px solid var(--line);color:var(--ink);
    padding:8px 10px;border-radius:8px;font-size:13px}
  .controls input{min-width:220px}
  .controls .count{color:var(--mut);font-size:13px;margin-left:auto}
  .tbl-wrap{max-height:560px;overflow:auto;border:1px solid var(--line);border-radius:10px}
  table.matches{border-collapse:collapse;width:100%;font-size:13px}
  table.matches th{position:sticky;top:0;background:var(--panel2);color:var(--soft);cursor:pointer;
    padding:9px 10px;text-align:left;white-space:nowrap;border-bottom:1px solid var(--line);user-select:none}
  table.matches th:hover{color:var(--ink)}
  table.matches td{padding:7px 10px;border-bottom:1px solid var(--line);color:var(--soft)}
  table.matches tr:hover td{background:var(--panel)}
  .pill{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:3px}
  .tag{font-size:10px;color:var(--mut);border:1px solid var(--line);border-radius:5px;padding:1px 4px;margin-left:5px}
  footer{color:var(--mut);font-size:12px;text-align:center;padding:26px 20px 50px;
    border-top:1px solid var(--line);max-width:900px;margin:0 auto}
  footer code{color:var(--soft)}
  @media(max-width:760px){.grid2{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>The Big 3 in the Trenches</h1>
  <div class="sub">Every ATP Tour match longer than three hours played by Roger Federer, Rafael Nadal,
  and Novak Djokovic — what their marathons reveal about endurance, clutch, surface identity, and longevity.</div>
  <div class="sub" style="margin-top:10px">Part 1 of 3 &nbsp;·&nbsp; <a href="index_v2.html">v2 → why the gap?</a>
  &nbsp;·&nbsp; <a href="index_v3.html">v3 → anatomy of a point</a></div>
  <div class="legend">
    <span class="swatch" style="background:var(--fed)"></span>Federer
    <span class="swatch" style="background:var(--nad)"></span>Nadal
    <span class="swatch" style="background:var(--djo)"></span>Djokovic
  </div>
</header>
<main>

  <section>
    <h2>Career marathon profiles</h2>
    <div class="cards">__CARDS__</div>
  </section>

  <section>
    <h2>How they compare</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Marathons played (3h+)</h4><div class="chart-wrap"><canvas id="cCounts"></canvas></div></div>
      <div class="chart-box"><h4>Win % in marathons</h4><div class="chart-wrap"><canvas id="cWin"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>Marathons per year — the shape of three eras</h2>
    <div class="grid1">
      <div class="chart-box"><div class="chart-wrap tall"><canvas id="cYear"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>Where the wars happened</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Marathons by surface</h4><div class="chart-wrap"><canvas id="cSurf"></canvas></div></div>
      <div class="chart-box"><h4>Win % by surface</h4><div class="chart-wrap"><canvas id="cSurfWin"></canvas></div></div>
      <div class="chart-box"><h4>Marathons by tournament level</h4><div class="chart-wrap"><canvas id="cLevel"></canvas></div></div>
      <div class="chart-box"><h4>Best-of-5 vs best-of-3</h4><div class="chart-wrap"><canvas id="cBo"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>The 12 longest matches in the dataset</h2>
    <div class="grid1">
      <div class="chart-box"><div class="chart-wrap tall"><canvas id="cTop"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>Head-to-head — Big 3 marathons against each other</h2>
    __H2H__
  </section>

  <section>
    <h2>What it says about their careers</h2>
    <div class="concl">__CONCLUSIONS__</div>
  </section>

  <section>
    <h2>Every marathon (__UNION__ matches) — sort &amp; filter</h2>
    <div class="controls">
      <input id="q" placeholder="Search player, tournament, score…">
      <select id="fp">
        <option value="">All players</option>
        <option>Federer</option><option>Nadal</option><option>Djokovic</option>
      </select>
      <select id="fs">
        <option value="">All surfaces</option>
        <option>Hard</option><option>Clay</option><option>Grass</option><option>Carpet</option>
      </select>
      <span class="count" id="cnt"></span>
    </div>
    <div class="tbl-wrap">
      <table class="matches" id="mt">
        <thead><tr>
          <th data-k="year">Year</th><th data-k="tourney">Tournament</th>
          <th data-k="level">Level</th><th data-k="surface">Surface</th>
          <th data-k="round">Round</th><th data-k="minutes">Duration</th>
          <th data-k="winner">Winner</th><th data-k="loser">Loser</th>
          <th data-k="score">Score</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>
</main>

<footer>
  __META__<br><br>
  Career sample sizes (matches with recorded duration): __COVERAGE__.<br>
  Generated locally from cached CSVs; charts via Chart.js. Data through the 2026 season as available.
</footer>

<script>
const DATA = __DATA__;
const C = DATA.charts, COL = {Federer:'#DC2626',Nadal:'#D97706',Djokovic:'#2563EB'};
Chart.defaults.color = '#9aa3b2';
Chart.defaults.borderColor = '#2b303b';
Chart.defaults.font.family = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";

const grouped = (datasets)=>datasets.map(d=>({label:d.label,data:d.data,backgroundColor:d.color,borderRadius:4}));

new Chart(cCounts,{type:'bar',data:{labels:C.shorts,
  datasets:[{data:C.counts,backgroundColor:C.colors,borderRadius:6}]},
  options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,title:{display:true,text:'matches'}}}}});

new Chart(cWin,{type:'bar',data:{labels:C.shorts,
  datasets:[{data:C.winpct,backgroundColor:C.colors,borderRadius:6}]},
  options:{plugins:{legend:{display:false},
    tooltip:{callbacks:{label:c=>c.raw+'% won'}}},
  scales:{y:{beginAtZero:true,max:100,title:{display:true,text:'% won'}}}}});

new Chart(cYear,{type:'line',data:{labels:C.years,
  datasets:C.yearSeries.map(s=>({label:s.label,data:s.data,borderColor:s.color,
    backgroundColor:s.color,tension:.3,borderWidth:2,pointRadius:2}))},
  options:{interaction:{mode:'index',intersect:false},
    plugins:{legend:{position:'top'}},
    scales:{y:{beginAtZero:true,title:{display:true,text:'marathons that year'}}}}});

new Chart(cSurf,{type:'bar',data:{labels:C.surfaces,datasets:grouped(C.surfDatasets)},
  options:{plugins:{legend:{position:'top'}},scales:{y:{beginAtZero:true}}}});

new Chart(cSurfWin,{type:'bar',data:{labels:C.surfaces,datasets:grouped(C.surfWinDatasets)},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+'%'}}},
    scales:{y:{beginAtZero:true,max:100,title:{display:true,text:'% won'}}}}});

new Chart(cLevel,{type:'bar',data:{labels:C.levels,datasets:grouped(C.levelDatasets)},
  options:{plugins:{legend:{position:'top'}},scales:{y:{beginAtZero:true}}}});

new Chart(cBo,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'Best of 5',data:C.bo5,backgroundColor:'#6366f1',borderRadius:4},
  {label:'Best of 3',data:C.bo3,backgroundColor:'#94a3b8',borderRadius:4}]},
  options:{plugins:{legend:{position:'top'}},
    scales:{x:{stacked:true},y:{stacked:true,beginAtZero:true}}}});

new Chart(cTop,{type:'bar',data:{labels:C.top.labels,
  datasets:[{data:C.top.hours,backgroundColor:C.top.colors,borderRadius:4}]},
  options:{indexAxis:'y',plugins:{legend:{display:false},
    tooltip:{callbacks:{label:c=>C.top.meta[c.dataIndex]}}},
  scales:{x:{beginAtZero:true,title:{display:true,text:'hours'}}}}});

// ---- table ----
const tbody = document.querySelector('#mt tbody');
const q = document.getElementById('q'), fp = document.getElementById('fp'),
      fs = document.getElementById('fs'), cnt = document.getElementById('cnt');
let sortK = 'year', sortDir = -1;

function pills(ps){return ps.map(s=>`<span class="pill" style="background:${COL[s]}" title="${s}"></span>`).join('');}

function render(){
  const term = q.value.toLowerCase(), pf = fp.value, sf = fs.value;
  let rows = DATA.matches.filter(m=>{
    if(pf && !m.p.includes(pf)) return false;
    if(sf && m.surface!==sf) return false;
    if(term){
      const hay = (m.winner+' '+m.loser+' '+m.tourney+' '+m.score+' '+m.level).toLowerCase();
      if(!hay.includes(term)) return false;
    }
    return true;
  });
  rows.sort((a,b)=>{
    let x=a[sortK], y=b[sortK];
    if(typeof x==='string'){x=x.toLowerCase();y=y.toLowerCase();}
    return x<y?-sortDir:x>y?sortDir:0;
  });
  tbody.innerHTML = rows.map(m=>`<tr>
    <td>${m.year}</td><td>${pills(m.p)}${m.tourney}</td>
    <td>${m.level}</td><td>${m.surface}</td><td>${m.round}</td>
    <td><b>${m.duration}</b>${m.ret?'<span class=tag>RET</span>':''}</td>
    <td>${m.winner}</td><td>${m.loser}</td><td>${m.score}</td></tr>`).join('');
  cnt.textContent = rows.length+' matches';
}
document.querySelectorAll('#mt th').forEach(th=>th.addEventListener('click',()=>{
  const k=th.dataset.k; if(k===sortK){sortDir*=-1;}else{sortK=k;sortDir=(k==='minutes'||k==='year')?-1:1;}
  render();
}));
[q,fp,fs].forEach(el=>el.addEventListener('input',render));
render();
</script>
</body>
</html>
"""
