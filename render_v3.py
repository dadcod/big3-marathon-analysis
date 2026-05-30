"""Render the v3 dashboard (index_v3.html): the anatomy of a point.

Shows shot-level data -- aces, serve/return, rally length (number of shots),
winners/unforced errors -- that explains why the rallies (hence the matches)
ran long. Self-contained except the Chart.js CDN tag. Touches no v1/v2 file.
"""

import json

PLAYERS = {
    103819: {"short": "Federer", "color": "#DC2626"},
    104745: {"short": "Nadal", "color": "#D97706"},
    104925: {"short": "Djokovic", "color": "#2563EB"},
}
ORDER = [103819, 104745, 104925]
BUCKETS = ["1-3", "4-6", "7-9", "10"]
BLAB = {"1-3": "1–3 shots", "4-6": "4–6 shots", "7-9": "7–9 shots", "10": "10+ shots"}
BCOL = {"1-3": "#34d399", "4-6": "#60a5fa", "7-9": "#a78bfa", "10": "#f472b6"}


def render_html_v3(serve, chart):
    shorts = [PLAYERS[p]["short"] for p in ORDER]
    colors = [PLAYERS[p]["color"] for p in ORDER]

    charts = {
        "shorts": shorts, "colors": colors,
        "aceMar": [serve[p]["mar"]["ace_rate"] for p in ORDER],
        "aceAll": [serve[p]["all"]["ace_rate"] for p in ORDER],
        "serveWon": [serve[p]["mar"]["serve_won"] for p in ORDER],
        "returnWon": [serve[p]["mar"]["return_won"] for p in ORDER],
        "meanRally": [chart[p]["mean_rally"] for p in ORDER],
        # rally distribution: one dataset per bucket, stacked across players
        "rallyDist": [{"label": BLAB[b], "color": BCOL[b],
                       "data": [chart[p]["rally_dist"][b] for p in ORDER]} for b in BUCKETS],
        # win% by rally length: x = buckets, one dataset per player
        "rallyWinLabels": [BLAB[b] for b in BUCKETS],
        "rallyWin": [{"label": PLAYERS[p]["short"], "color": PLAYERS[p]["color"],
                      "data": [chart[p]["rally_winpct"][b] for b in BUCKETS]} for p in ORDER],
        "winnersPm": [chart[p]["winners_pm"] for p in ORDER],
        "unforcedPm": [chart[p]["unforced_pm"] for p in ORDER],
    }
    data_json = json.dumps({"charts": charts}, ensure_ascii=False)

    serve_table = _serve_table(serve)
    chart_meta = " &nbsp;·&nbsp; ".join(
        f"{PLAYERS[p]['short']}: {chart[p]['charted_matches']} charted matches, "
        f"{chart[p]['rally_points']:,} points" for p in ORDER)
    conclusions = _conclusions(serve, chart)

    html = _TEMPLATE
    html = html.replace("__DATA__", data_json)
    html = html.replace("__SERVETABLE__", serve_table)
    html = html.replace("__CHARTMETA__", chart_meta)
    html = html.replace("__CONCLUSIONS__", conclusions)
    return html


def _serve_table(serve):
    rows = [
        ("Aces per 100 service points", "ace_rate"),
        ("Double faults per 100 sp", "df_rate"),
        ("1st serves in %", "first_in"),
        ("1st-serve points won %", "first_won"),
        ("2nd-serve points won %", "second_won"),
        ("Service points won %", "serve_won"),
        ("Return points won %", "return_won"),
    ]
    head = "".join(f"<th style='color:{PLAYERS[p]['color']}' colspan='2'>{PLAYERS[p]['short']}</th>" for p in ORDER)
    sub = "".join("<th>marathon</th><th>career</th>" for _ in ORDER)
    body = ""
    for label, k in rows:
        cells = ""
        for p in ORDER:
            cells += f"<td><b>{serve[p]['mar'][k]}</b></td><td class='car'>{serve[p]['all'][k]}</td>"
        body += f"<tr><th>{label}</th>{cells}</tr>"
    return (f"<table class='serve'><tr><th></th>{head}</tr>"
            f"<tr><th></th>{sub}</tr>{body}</table>")


def _conclusions(serve, chart):
    fed, nad, djo = 103819, 104745, 104925
    s, c = serve, chart

    items = []
    items.append(
        f"<b>Federer ended points; the others extended them.</b> Federer served "
        f"<span style='color:#DC2626'><b>{s[fed]['mar']['ace_rate']} aces per 100 service points</b></span> in "
        f"his marathons — more than double <span style='color:#D97706'><b>Nadal's {s[nad]['mar']['ace_rate']}</b></span> "
        f"and well above <span style='color:#2563EB'><b>Djokovic's {s[djo]['mar']['ace_rate']}</b></span> — and won "
        f"{s[fed]['mar']['first_won']}% of first-serve points (the highest). Every ace and serve-winner is a point "
        f"that never becomes a rally, so Federer's matches accumulate fewer, shorter exchanges.")

    items.append(
        f"<b>The rallies are literally shorter.</b> Across charted matches Federer's average rally is "
        f"<b>{c[fed]['mean_rally']} shots</b> versus <b>{c[nad]['mean_rally']}</b> for Nadal and "
        f"<b>{c[djo]['mean_rally']}</b> for Djokovic. <b>{c[fed]['short_share']}%</b> of Federer's points end in "
        f"1–3 shots (vs {c[nad]['short_share']}% / {c[djo]['short_share']}%), and only "
        f"<b>{c[fed]['long_share']}%</b> stretch to 10+ shots — against {c[nad]['long_share']}% for Nadal and "
        f"{c[djo]['long_share']}% for Djokovic, i.e. the two grinders play roughly <b>70% more</b> long rallies.")

    items.append(
        f"<b>It wasn't that Federer lost the long ones.</b> All three win 10+ shot rallies at almost exactly the "
        f"same rate (~54%: {c[fed]['win_long']}% / {c[nad]['win_long']}% / {c[djo]['win_long']}%). Federer simply "
        f"<i>played</i> far fewer of them — a design choice, not a weakness. His game was built to shorten points "
        f"(more winners: {c[fed]['winners_pm']} per match vs {c[nad]['winners_pm']}/{c[djo]['winners_pm']}; "
        f"winner-to-error ratio {c[fed]['w_ufe']} vs {c[nad]['w_ufe']}/{c[djo]['w_ufe']}); theirs to prolong and "
        f"outlast.")

    items.append(
        f"<b>Return games are where time is made.</b> Nadal and Djokovic won more return points "
        f"({s[nad]['mar']['return_won']}% and {s[djo]['mar']['return_won']}%) than Federer "
        f"({s[fed]['mar']['return_won']}%) in marathons. Better returning means more break points, more deuce "
        f"games and more balls put back in play — every one a longer rally and more clock. Federer held more "
        f"cheaply on serve and broke less often, so his matches resolved before three hours more frequently.")

    items.append(
        f"<b>Tie-together.</b> The chain is consistent across all three versions of this analysis: "
        f"<i>more aces + more winners + shorter rallies</i> (v3) → <i>a faster tempo, ~37 vs ~44–47 seconds per "
        f"point</i> (v2) → <i>fewer matches crossing three hours</i> (v1). Federer played 69 marathons not because "
        f"he was less durable, but because the very shot-making that defined him kept ending points before the "
        f"clock could. Nadal and Djokovic turned points into wars of attrition — and so racked up 110 and 143.")
    return "".join(f"<p>{x}</p>" for x in items)


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Big 3 Marathons v3 — Anatomy of a point</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root{--fed:#DC2626;--nad:#D97706;--djo:#2563EB;
    --bg:#0f1115;--panel:#181b22;--panel2:#1f232c;--line:#2b303b;
    --ink:#e8eaed;--mut:#9aa3b2;--soft:#c7ccd6}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:48px 24px 28px;text-align:center;
    background:radial-gradient(900px 320px at 50% -40%,#2a4d3a55,transparent),var(--bg);
    border-bottom:1px solid var(--line)}
  header .kicker{color:var(--mut);font-size:12px;letter-spacing:2px;text-transform:uppercase}
  header h1{margin:6px 0 8px;font-size:30px;letter-spacing:-.5px}
  header .sub{color:var(--soft);max-width:820px;margin:0 auto;font-size:14px}
  header a{color:#8ab4f8}
  .legend{margin-top:12px;font-size:13px;color:var(--soft)}
  .swatch{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 14px;vertical-align:middle}
  main{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
  section{margin:36px 0}
  h2{font-size:13px;text-transform:uppercase;letter-spacing:1.5px;color:var(--mut);
    border-bottom:1px solid var(--line);padding-bottom:8px;margin:0 0 18px}
  .hero{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:8px}
  .hero .stat{background:var(--panel);border:1px solid var(--line);border-radius:12px;
    padding:18px;text-align:center;border-top:3px solid var(--accent)}
  .hero .stat .num{font-size:40px;font-weight:700;color:var(--accent);line-height:1}
  .hero .stat .lab{font-size:12px;color:var(--mut);margin-top:6px}
  .hero .stat .name{font-weight:600;margin-bottom:8px}
  .hero .stat .sub2{font-size:12px;color:var(--soft);margin-top:8px}
  .note{color:var(--mut);font-size:13px;margin-top:10px}
  .badge{display:inline-block;font-size:10px;letter-spacing:1px;text-transform:uppercase;border:1px solid var(--line);
    border-radius:5px;padding:2px 7px;color:var(--mut);vertical-align:middle;margin-left:8px}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  .chart-box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px 18px}
  .chart-box h4{margin:0 0 4px;font-size:14px;color:var(--soft)}
  .chart-box .cap{font-size:12px;color:var(--mut);margin:0 0 10px}
  .chart-wrap{position:relative;height:320px}
  table.serve{border-collapse:collapse;width:100%;font-size:13.5px;text-align:center}
  table.serve th,table.serve td{border:1px solid var(--line);padding:8px 10px}
  table.serve tr th:first-child{text-align:left;background:var(--panel2);color:var(--soft);font-weight:500;width:28%}
  table.serve th{background:var(--panel2)}
  table.serve td{background:var(--panel);color:var(--ink)}
  table.serve td.car{color:var(--mut);font-size:12px}
  table.serve tr:hover td{background:var(--panel2)}
  .concl p{background:var(--panel);border:1px solid var(--line);border-left:3px solid #3a6d5a66;
    padding:13px 16px;border-radius:8px;margin:10px 0;color:var(--soft)}
  .concl b{color:var(--ink)}
  footer{color:var(--mut);font-size:12px;text-align:center;padding:26px 20px 50px;
    border-top:1px solid var(--line);max-width:920px;margin:0 auto}
  footer code{color:var(--soft)}
  @media(max-width:760px){.grid2{grid-template-columns:1fr}.hero{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <div class="kicker">Big 3 Marathons · v3</div>
  <h1>Anatomy of a point: aces, rallies &amp; shots</h1>
  <div class="sub">v2 showed Federer's faster tempo drove his lower marathon count. This digs into <i>why</i> the
  points are shorter — aces, serve dominance, rally length (number of shots) and shot-making.
  &nbsp;·&nbsp; <a href="index.html">v1 overview</a> &nbsp;·&nbsp; <a href="index_v2.html">v2 why-the-gap</a></div>
  <div class="legend">
    <span class="swatch" style="background:var(--fed)"></span>Federer
    <span class="swatch" style="background:var(--nad)"></span>Nadal
    <span class="swatch" style="background:var(--djo)"></span>Djokovic
  </div>
</header>
<main>

  <section>
    <h2>The serve ends points <span class="badge">full coverage · all marathons</span></h2>
    <div class="hero">
      <div class="stat" style="--accent:var(--fed)"><div class="name">Federer</div><div class="num" id="h0"></div><div class="lab">aces per 100 service points (in marathons)</div><div class="sub2">the fastest way to end a point — and he did it most</div></div>
      <div class="stat" style="--accent:var(--nad)"><div class="name">Nadal</div><div class="num" id="h1"></div><div class="lab">aces per 100 service points</div><div class="sub2">fewer free points → more rallies to play out</div></div>
      <div class="stat" style="--accent:var(--djo)"><div class="name">Djokovic</div><div class="num" id="h2"></div><div class="lab">aces per 100 service points</div><div class="sub2">elite returner, moderate ace count</div></div>
    </div>
    <div class="grid2" style="margin-top:18px">
      <div class="chart-box"><h4>Ace rate — marathons vs. career</h4><p class="cap">Aces per 100 service points. Federer is in a different tier.</p><div class="chart-wrap"><canvas id="cAce"></canvas></div></div>
      <div class="chart-box"><h4>Serve vs. return points won (in marathons)</h4><p class="cap">Federer dominates on serve; Nadal &amp; Djokovic win more return points — which is where long matches are made.</p><div class="chart-wrap"><canvas id="cSR"></canvas></div></div>
    </div>
    <div style="margin-top:18px">__SERVETABLE__</div>
    <p class="note">Bold = inside 3h+ marathons; grey = full-career average. Computed from every ATP match with serve data — full coverage, no sampling.</p>
  </section>

  <section>
    <h2>How long are the rallies? <span class="badge">charted sample · Match Charting Project</span></h2>
    <div class="grid2">
      <div class="chart-box"><h4>Rally-length distribution</h4><p class="cap">Share of points ending in 1–3, 4–6, 7–9, or 10+ shots. Federer's points skew short; the grinders' skew long.</p><div class="chart-wrap"><canvas id="cDist"></canvas></div></div>
      <div class="chart-box"><h4>Average rally length (shots per point)</h4><p class="cap">Approx. mean number of shots per point (10+ counted as 12). Small per-point gaps compound over 300 points.</p><div class="chart-wrap"><canvas id="cMean"></canvas></div></div>
    </div>
    <p class="note">Match Charting Project = a large but partial, volunteer-charted sample of each player's matches
    (career-wide, not only marathons). Sample sizes: __CHARTMETA__.</p>
  </section>

  <section>
    <h2>Who wins short vs. long rallies — and how they make points <span class="badge">charted sample</span></h2>
    <div class="grid2">
      <div class="chart-box"><h4>Win % by rally length</h4><p class="cap">All three win 10+ shot rallies at ~54% — Federer doesn't lose long rallies, he just plays fewer of them.</p><div class="chart-wrap"><canvas id="cWin"></canvas></div></div>
      <div class="chart-box"><h4>Winners vs. unforced errors per match</h4><p class="cap">Federer is the most aggressive shot-maker; Djokovic the most break-even (lets rallies develop).</p><div class="chart-wrap"><canvas id="cWU"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>What the shot data concludes</h2>
    <div class="concl">__CONCLUSIONS__</div>
  </section>
</main>
<footer>
  Full-coverage serve/return: every ATP Tour match 1998–2026 with serve data (Jeff Sackmann’s <code>tennis_atp</code>).
  Rally length, win-by-rally and winners/errors: Jeff Sackmann’s <code>Match Charting Project</code> — a
  volunteer-charted sample (includes some exhibitions), career-wide rather than marathon-only; mean rally length is
  approximate (bucketed, 10+ counted as 12 shots). This v3 adds to — and does not replace — the v1/v2 files.
</footer>
<script>
const DATA=__DATA__,C=DATA.charts;
Chart.defaults.color='#9aa3b2';Chart.defaults.borderColor='#2b303b';
Chart.defaults.font.family="-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
h0.textContent=C.aceMar[0];h1.textContent=C.aceMar[1];h2.textContent=C.aceMar[2];

new Chart(cAce,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'In marathons',data:C.aceMar,backgroundColor:C.colors,borderRadius:5},
  {label:'Career',data:C.aceAll,backgroundColor:C.colors.map(c=>c+'66'),borderRadius:5}]},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+' aces/100sp'}}},
    scales:{y:{beginAtZero:true,title:{display:true,text:'aces per 100 service points'}}}}});

new Chart(cSR,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'Serve points won %',data:C.serveWon,backgroundColor:'#22c55e',borderRadius:4},
  {label:'Return points won %',data:C.returnWon,backgroundColor:'#eab308',borderRadius:4}]},
  options:{plugins:{legend:{position:'top'}},scales:{y:{beginAtZero:false,title:{display:true,text:'% of points won'}}}}});

new Chart(cDist,{type:'bar',data:{labels:C.shorts,datasets:C.rallyDist.map(d=>({label:d.label,data:d.data,backgroundColor:d.color}))},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+'%'}}},
    scales:{x:{stacked:true},y:{stacked:true,beginAtZero:true,max:100,title:{display:true,text:'% of points'}}}}});

new Chart(cMean,{type:'bar',data:{labels:C.shorts,datasets:[{data:C.meanRally,backgroundColor:C.colors,borderRadius:6}]},
  options:{indexAxis:'y',plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>c.raw+' shots/point'}}},
    scales:{x:{beginAtZero:true,title:{display:true,text:'avg shots per point'}}}}});

new Chart(cWin,{type:'bar',data:{labels:C.rallyWinLabels,datasets:C.rallyWin.map(d=>({label:d.label,data:d.data,backgroundColor:d.color,borderRadius:4}))},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+'%'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'% of those rallies won'}}}}});

new Chart(cWU,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'Winners / match',data:C.winnersPm,backgroundColor:'#38bdf8',borderRadius:4},
  {label:'Unforced errors / match',data:C.unforcedPm,backgroundColor:'#fb7185',borderRadius:4}]},
  options:{plugins:{legend:{position:'top'}},scales:{y:{beginAtZero:true,title:{display:true,text:'per match'}}}}});
</script>
</body></html>
"""
