"""Render the v2 explanatory dashboard (index_v2.html).

Focus: *why* the three differ so much in marathon count. Headline driver is
pace (seconds per point); supported by opponent Elo and competitiveness.
Self-contained except the Chart.js CDN tag. Does not touch any v1 file.
"""

import json

PLAYERS = {
    103819: {"short": "Federer", "color": "#DC2626"},
    104745: {"short": "Nadal", "color": "#D97706"},
    104925: {"short": "Djokovic", "color": "#2563EB"},
}
ORDER = [103819, 104745, 104925]


def _last(n):
    return n.split()[-1] if n else n


def render_html_v2(long_matches, stats, totals):
    shorts = [stats[p]["short"] for p in ORDER]
    colors = [stats[p]["color"] for p in ORDER]

    # ---- scatter: points (x) vs minutes (y), one cloud per player -------- #
    scatter = []
    for p in ORDER:
        pts = []
        for m in long_matches:
            if p in (m["winner_id"], m["loser_id"]) and m["points"]:
                opp = m["loser"] if m["winner_id"] == p else m["winner"]
                pts.append({"x": m["points"], "y": m["minutes"],
                            "t": f"{m['year']} {m['tourney']} vs {_last(opp)} — {m['duration']}, {m['points']} pts"})
        scatter.append({"label": stats[p]["short"], "color": stats[p]["color"], "points": pts})

    charts = {
        "shorts": shorts, "colors": colors,
        "paceCareer": [stats[p]["pace_career"] for p in ORDER],
        "paceMarathon": [stats[p]["pace_marathon"] for p in ORDER],
        "oppEloMar": [stats[p]["opp_elo_marathon"] for p in ORDER],
        "oppEloAll": [stats[p]["opp_elo_all"] for p in ORDER],
        "pctElite": [stats[p]["pct_vs_elite"] for p in ORDER],
        "avgGames": [stats[p]["avg_games"] for p in ORDER],
        "avgTb": [stats[p]["avg_tiebreaks"] for p in ORDER],
        "avgPoints": [stats[p]["avg_points"] for p in ORDER],
        "counts": [stats[p]["n"] for p in ORDER],
        "scatter": scatter,
    }

    rows = []
    for m in long_matches:
        ps = [PLAYERS[pid]["short"] for pid in (m["winner_id"], m["loser_id"]) if pid in PLAYERS]
        rows.append({
            "year": m["year"], "tourney": m["tourney"], "level": m["level_label"],
            "surface": m["surface"], "round": m["round_label"],
            "minutes": m["minutes"], "duration": m["duration"],
            "points": m["points"], "spp": m["sec_per_point"], "games": m["games"],
            "tb": m["tiebreaks"],
            "winner": m["winner"], "welo": m["winner_elo"],
            "loser": m["loser"], "lelo": m["loser_elo"],
            "score": m["score"], "p": ps,
        })

    data_json = json.dumps({"charts": charts, "matches": rows}, ensure_ascii=False)

    table = _decomp_table(stats, totals)
    conclusions = _conclusions(stats, totals)

    html = _TEMPLATE
    html = html.replace("__DATA__", data_json)
    html = html.replace("__TABLE__", table)
    html = html.replace("__CONCLUSIONS__", conclusions)
    html = html.replace("__UNION__", str(len(long_matches)))
    return html


def _decomp_table(stats, totals):
    rowdefs = [
        ("Marathons (3h+)", lambda s: f"<b>{s['n']}</b>", "How many 3-hour-plus matches he played"),
        ("Career matches", lambda s: f"{totals[s['id']]['all']:,}", "Total tour matches (context for the count)"),
        ("Pace — career (sec/point)", lambda s: f"<b>{s['pace_career']}</b>", "Median seconds per point across ALL his matches — his natural tempo"),
        ("Pace — in marathons", lambda s: f"{s['pace_marathon']}", "Seconds per point inside the 3h+ matches"),
        ("Avg points / marathon", lambda s: f"{s['avg_points']:,}", "Total points played in a typical marathon"),
        ("Avg games / marathon", lambda s: f"{s['avg_games']}", "Games contested — a closeness/length measure"),
        ("Avg tiebreaks / marathon", lambda s: f"{s['avg_tiebreaks']}", "Tiebreaks per marathon — tightness on serve"),
        ("Avg break pts faced", lambda s: f"{s['avg_bp_faced']}", "Break points faced per marathon"),
        ("Best-of-5 share", lambda s: f"{s['bo5_share']}%", "Share of marathons that were best-of-5 (Slams)"),
        ("Opp. Elo — in marathons", lambda s: f"<b>{s['opp_elo_marathon']}</b>", "Average opponent strength (Elo) in marathons"),
        ("Opp. Elo — all matches", lambda s: f"{s['opp_elo_all']}", "Average opponent strength across all matches"),
        ("% marathons vs Elo ≥ 2000", lambda s: f"{s['pct_vs_elite']}%", "Share of marathons against elite (top-tier) opponents"),
        ("Peak Elo", lambda s: f"{s['peak_elo']}", "Highest career Elo reached in this model"),
    ]
    head = "".join(
        f"<th style='color:{stats[p]['color']}'>{stats[p]['short']}</th>" for p in ORDER)
    body = ""
    for label, fn, tip in rowdefs:
        cells = "".join(f"<td>{fn(stats[p])}</td>" for p in ORDER)
        body += f"<tr><th title='{tip}'>{label}</th>{cells}</tr>"
    return f"<table class='decomp'><tr><th></th>{head}</tr>{body}</table>"


def _conclusions(stats, totals):
    s = stats
    fed, nad, djo = s[103819], s[104745], s[104925]

    # pace ratio Nadal vs Federer
    pace_gap = round((nad["pace_career"] / fed["pace_career"] - 1) * 100)
    djo_gap = round((djo["pace_career"] / fed["pace_career"] - 1) * 100)

    items = []
    items.append(
        f"<b>Pace is the master variable.</b> Career-wide, "
        f"<span style='color:{fed['color']}'><b>Federer played at {fed['pace_career']} seconds per point</b></span>, "
        f"versus <span style='color:{nad['color']}'><b>Nadal {nad['pace_career']}</b></span> "
        f"(~{pace_gap}% slower) and <span style='color:{djo['color']}'><b>Djokovic {djo['pace_career']}</b></span> "
        f"(~{djo_gap}% slower). Match length ≈ points × seconds-per-point, so at Federer's tempo a normally "
        f"competitive match simply <i>ends</i> before three hours. Nadal's and Djokovic's slower, longer points "
        f"push even moderately tight matches across the line. This single difference goes a long way toward "
        f"explaining {fed['n']} marathons vs {nad['n']} and {djo['n']}.")

    items.append(
        f"<b>Federer's marathons were a different, rarer animal.</b> Because he closed points so fast, only the "
        f"most extreme matches reached 3h — his marathons average <b>{fed['avg_games']} games</b> and "
        f"<b>{fed['avg_tiebreaks']} tiebreaks</b> (vs {nad['avg_games']}/{nad['avg_tiebreaks']} for Nadal and "
        f"{djo['avg_games']}/{djo['avg_tiebreaks']} for Djokovic) and are <b>{fed['bo5_share']}% best-of-5</b>. "
        f"In other words Federer essentially only went long in serve-heavy, fine-margin Grand Slam epics; "
        f"Nadal and Djokovic also ground out 3h matches in best-of-three and on slow courts where the points "
        f"themselves ate the clock.")

    items.append(
        f"<b>Long matches happen against the elite — for all three.</b> Average opponent Elo jumps from ~"
        f"{round((fed['opp_elo_all']+nad['opp_elo_all']+djo['opp_elo_all'])/3)} across all matches to ~"
        f"{round((fed['opp_elo_marathon']+nad['opp_elo_marathon']+djo['opp_elo_marathon'])/3)} in marathons — "
        f"a competitive-balance effect: closely matched players play longer. Federer's marathons were the most "
        f"'elite-gated' ({fed['pct_vs_elite']}% vs Elo ≥ 2000, the highest), reinforcing that it took a top "
        f"opponent to extend him; Nadal's were the least ({nad['pct_vs_elite']}%), because his attritional clay "
        f"game produced marathons even against lesser opponents.")

    items.append(
        f"<b>Volume and longevity amplify the gap.</b> Djokovic ({totals[104925]['all']:,} career matches) and "
        f"Nadal ({totals[104745]['all']:,}) not only played slower but sustained deep Grand-Slam runs for two "
        f"decades, accumulating best-of-five exposure. Federer ({totals[103819]['all']:,} matches) had comparable "
        f"longevity but his faster, first-strike game kept converting that exposure into <i>quick</i> wins rather "
        f"than marathons. Count = (matches played) × (how often a match goes long), and pace dominates the "
        f"second term.")

    items.append(
        f"<b>The bottom line.</b> The marathon-count gap is mostly a <i>style</i> signature, not a quality one. "
        f"Federer's tennis was built to shorten matches; Nadal's and Djokovic's to prolong and survive them. "
        f"Pace explains the bulk of the difference, opponent quality explains <i>when</i> marathons occur, and "
        f"career length scales the totals — together they turn three similarly dominant careers into 69, 110 "
        f"and 143 three-hour wars.")
    return "".join(f"<p>{x}</p>" for x in items)


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Big 3 Marathons v2 — Why the difference?</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root{--fed:#DC2626;--nad:#D97706;--djo:#2563EB;
    --bg:#0f1115;--panel:#181b22;--panel2:#1f232c;--line:#2b303b;
    --ink:#e8eaed;--mut:#9aa3b2;--soft:#c7ccd6}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:48px 24px 28px;text-align:center;
    background:radial-gradient(900px 320px at 50% -40%,#3a2a4d55,transparent),var(--bg);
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
  .note{color:var(--mut);font-size:13px;margin-top:10px}
  table.decomp{border-collapse:collapse;width:100%;font-size:13.5px}
  table.decomp th,table.decomp td{border:1px solid var(--line);padding:9px 12px;text-align:center}
  table.decomp tr th:first-child{text-align:left;background:var(--panel2);color:var(--soft);
    font-weight:500;width:30%;cursor:help}
  table.decomp th{background:var(--panel2);font-size:15px}
  table.decomp td{background:var(--panel);color:var(--soft)}
  table.decomp tr:hover td{background:var(--panel2)}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  .grid1{display:grid;grid-template-columns:1fr;gap:18px}
  .chart-box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px 18px}
  .chart-box h4{margin:0 0 4px;font-size:14px;color:var(--soft)}
  .chart-box .cap{font-size:12px;color:var(--mut);margin:0 0 10px}
  .chart-wrap{position:relative;height:320px}
  .chart-wrap.tall{height:440px}
  .concl p{background:var(--panel);border:1px solid var(--line);border-left:3px solid #6d5a8c66;
    padding:13px 16px;border-radius:8px;margin:10px 0;color:var(--soft)}
  .concl b{color:var(--ink)}
  .controls{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
  .controls input,.controls select{background:var(--panel2);border:1px solid var(--line);color:var(--ink);
    padding:8px 10px;border-radius:8px;font-size:13px}
  .controls input{min-width:220px}.controls .count{color:var(--mut);font-size:13px;margin-left:auto}
  .tbl-wrap{max-height:560px;overflow:auto;border:1px solid var(--line);border-radius:10px}
  table.matches{border-collapse:collapse;width:100%;font-size:12.5px}
  table.matches th{position:sticky;top:0;background:var(--panel2);color:var(--soft);cursor:pointer;
    padding:9px 8px;text-align:left;white-space:nowrap;border-bottom:1px solid var(--line);user-select:none}
  table.matches th:hover{color:var(--ink)}
  table.matches td{padding:6px 8px;border-bottom:1px solid var(--line);color:var(--soft);white-space:nowrap}
  table.matches tr:hover td{background:var(--panel)}
  .pill{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:3px}
  footer{color:var(--mut);font-size:12px;text-align:center;padding:26px 20px 50px;
    border-top:1px solid var(--line);max-width:900px;margin:0 auto}
  footer code{color:var(--soft)}
  @media(max-width:760px){.grid2{grid-template-columns:1fr}.hero{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <div class="kicker">Big 3 Marathons · v2</div>
  <h1>Why does Djokovic have 143 marathons and Federer only 69?</h1>
  <div class="sub">The v1 dashboard counted every 3-hour-plus match. This one explains the gap — using point-level
  pace (“how long are the points?”), opponent Elo computed across all of ATP history, and how close the matches were.
  &nbsp;·&nbsp; <a href="index.html">← back to the v1 overview</a></div>
  <div class="legend">
    <span class="swatch" style="background:var(--fed)"></span>Federer
    <span class="swatch" style="background:var(--nad)"></span>Nadal
    <span class="swatch" style="background:var(--djo)"></span>Djokovic
  </div>
</header>
<main>

  <section>
    <h2>The headline: tempo</h2>
    <div class="hero">
      <div class="stat" style="--accent:var(--fed)"><div class="name">Federer</div><div class="num" id="h0"></div><div class="lab">seconds per point (career) — the fastest, so his matches end soonest</div></div>
      <div class="stat" style="--accent:var(--nad)"><div class="name">Nadal</div><div class="num" id="h1"></div><div class="lab">seconds per point — slow, grinding, clay-forged points</div></div>
      <div class="stat" style="--accent:var(--djo)"><div class="name">Djokovic</div><div class="num" id="h2"></div><div class="lab">seconds per point — long rallies, deep returns</div></div>
    </div>
    <p class="note">Seconds per point = match minutes × 60 ÷ total points played. It bundles rally length and the
    time taken between points (and changeovers) — i.e. “how long the points are.” A slower tempo means the same
    number of points eats more clock, so competitive matches tip past three hours far more often.</p>
  </section>

  <section>
    <h2>Everything that explains the gap, side by side</h2>
    __TABLE__
    <p class="note">Hover a row label for its definition. Elo is computed from scratch over every ATP match since 1985
    (decaying K-factor), so opponent strength is measured at the moment each marathon was played.</p>
  </section>

  <section>
    <h2>The pace fingerprint</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Seconds per point</h4><p class="cap">Career tempo vs. tempo inside marathons. Federer is in another gear.</p><div class="chart-wrap"><canvas id="cPace"></canvas></div></div>
      <div class="chart-box"><h4>Points vs. minutes — every marathon</h4><p class="cap">Same minutes, different point counts. Federer (red) needs many more points to reach 3h; the flatter his cloud, the faster his pace.</p><div class="chart-wrap"><canvas id="cScatter"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>Opponent quality — when marathons happen</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Average opponent Elo</h4><p class="cap">In marathons vs. across all matches. Long matches cluster against far stronger opponents.</p><div class="chart-wrap"><canvas id="cElo"></canvas></div></div>
      <div class="chart-box"><h4>% of marathons vs. elite (Elo ≥ 2000)</h4><p class="cap">Federer only went long against the very best; Nadal also ground out marathons vs. lesser foes.</p><div class="chart-wrap"><canvas id="cElite"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>How close were they? Competitiveness drivers</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Avg games &amp; tiebreaks per marathon</h4><p class="cap">Federer's marathons are longer in games &amp; tiebreaks — fine-margin serving battles.</p><div class="chart-wrap"><canvas id="cComp"></canvas></div></div>
      <div class="chart-box"><h4>Avg points played per marathon</h4><p class="cap">Federer plays the most points per marathon yet has the fewest marathons — because each point is so quick.</p><div class="chart-wrap"><canvas id="cPoints"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2>What the data concludes</h2>
    <div class="concl">__CONCLUSIONS__</div>
  </section>

  <section>
    <h2>Every marathon with the new data (__UNION__ matches)</h2>
    <div class="controls">
      <input id="q" placeholder="Search player, tournament, score…">
      <select id="fp"><option value="">All players</option><option>Federer</option><option>Nadal</option><option>Djokovic</option></select>
      <select id="fs"><option value="">All surfaces</option><option>Hard</option><option>Clay</option><option>Grass</option><option>Carpet</option></select>
      <span class="count" id="cnt"></span>
    </div>
    <div class="tbl-wrap">
      <table class="matches" id="mt"><thead><tr>
        <th data-k="year">Year</th><th data-k="tourney">Tournament</th><th data-k="surface">Surf</th>
        <th data-k="round">Round</th><th data-k="minutes">Time</th><th data-k="points">Pts</th>
        <th data-k="spp">s/pt</th><th data-k="games">Gms</th><th data-k="tb">TB</th>
        <th data-k="winner">Winner</th><th data-k="welo">Elo</th>
        <th data-k="loser">Loser</th><th data-k="lelo">Elo</th><th data-k="score">Score</th>
      </tr></thead><tbody></tbody></table>
    </div>
  </section>
</main>
<footer>
  Scope: ATP Tour main-draw matches, 1998–2026; “marathon” = duration &gt; 180 min. Data: Jeff Sackmann’s
  <code>tennis_atp</code>. Elo: computed here from all ATP matches since 1985, decaying K = 250/(n+5)<sup>0.4</sup>,
  base 1500 (surface-blind). Seconds/point uses recorded service-point totals; matches missing serve data are
  excluded from pace figures only. This v2 adds to — and does not replace — the v1 files.
</footer>
<script>
const DATA = __DATA__, C = DATA.charts, COL={Federer:'#DC2626',Nadal:'#D97706',Djokovic:'#2563EB'};
Chart.defaults.color='#9aa3b2';Chart.defaults.borderColor='#2b303b';
Chart.defaults.font.family="-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
h0.textContent=C.paceCareer[0];h1.textContent=C.paceCareer[1];h2.textContent=C.paceCareer[2];
const grp=ds=>ds.map(d=>({label:d.label,data:d.data,backgroundColor:d.color,borderRadius:4}));

new Chart(cPace,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'Career (all matches)',data:C.paceCareer,backgroundColor:C.colors,borderRadius:5},
  {label:'In marathons',data:C.paceMarathon,backgroundColor:C.colors.map(c=>c+'66'),borderRadius:5}]},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+' s/pt'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'seconds per point'}}}}});

new Chart(cScatter,{type:'scatter',data:{datasets:C.scatter.map(s=>({label:s.label,
  data:s.points,backgroundColor:s.color+'cc',pointRadius:3,pointHoverRadius:5}))},
  options:{plugins:{legend:{position:'top'},tooltip:{callbacks:{label:c=>c.raw.t}}},
    scales:{x:{title:{display:true,text:'total points played'}},
      y:{title:{display:true,text:'match minutes'}}}}});

new Chart(cElo,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'In marathons',data:C.oppEloMar,backgroundColor:C.colors,borderRadius:5},
  {label:'All matches',data:C.oppEloAll,backgroundColor:C.colors.map(c=>c+'66'),borderRadius:5}]},
  options:{plugins:{legend:{position:'top'}},
    scales:{y:{beginAtZero:false,min:1800,title:{display:true,text:'opponent Elo'}}}}});

new Chart(cElite,{type:'bar',data:{labels:C.shorts,datasets:[{data:C.pctElite,backgroundColor:C.colors,borderRadius:6}]},
  options:{plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>c.raw+'% vs Elo ≥ 2000'}}},
    scales:{y:{beginAtZero:true,max:100,title:{display:true,text:'% of marathons'}}}}});

new Chart(cComp,{type:'bar',data:{labels:C.shorts,datasets:[
  {label:'Avg games',data:C.avgGames,backgroundColor:'#6366f1',borderRadius:4,yAxisID:'y'},
  {label:'Avg tiebreaks',data:C.avgTb,backgroundColor:'#94a3b8',borderRadius:4,yAxisID:'y1'}]},
  options:{plugins:{legend:{position:'top'}},
    scales:{y:{position:'left',beginAtZero:true,title:{display:true,text:'games'}},
      y1:{position:'right',beginAtZero:true,grid:{drawOnChartArea:false},title:{display:true,text:'tiebreaks'}}}}});

new Chart(cPoints,{type:'bar',data:{labels:C.shorts,datasets:[{data:C.avgPoints,backgroundColor:C.colors,borderRadius:6}]},
  options:{plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>c.raw+' points'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'points per marathon'}}}}});

// ---- table ----
const tb=document.querySelector('#mt tbody'),q=document.getElementById('q'),
  fp=document.getElementById('fp'),fs=document.getElementById('fs'),cnt=document.getElementById('cnt');
let sk='minutes',sd=-1;
const pills=ps=>ps.map(s=>`<span class="pill" style="background:${COL[s]}" title="${s}"></span>`).join('');
function render(){
  const t=q.value.toLowerCase(),pf=fp.value,sf=fs.value;
  let r=DATA.matches.filter(m=>{
    if(pf&&!m.p.includes(pf))return false;
    if(sf&&m.surface!==sf)return false;
    if(t&&!(m.winner+' '+m.loser+' '+m.tourney+' '+m.score).toLowerCase().includes(t))return false;
    return true;});
  r.sort((a,b)=>{let x=a[sk],y=b[sk];if(x==null)x=-1;if(y==null)y=-1;
    if(typeof x==='string'){x=x.toLowerCase();y=y.toLowerCase();}return x<y?-sd:x>y?sd:0;});
  tb.innerHTML=r.map(m=>`<tr><td>${m.year}</td><td>${pills(m.p)}${m.tourney}</td><td>${m.surface}</td>
    <td>${m.round}</td><td><b>${m.duration}</b></td><td>${m.points??'–'}</td><td>${m.spp??'–'}</td>
    <td>${m.games}</td><td>${m.tb}</td><td>${m.winner}</td><td>${m.welo}</td>
    <td>${m.loser}</td><td>${m.lelo}</td><td>${m.score}</td></tr>`).join('');
  cnt.textContent=r.length+' matches';}
document.querySelectorAll('#mt th').forEach(th=>th.addEventListener('click',()=>{
  const k=th.dataset.k;if(k===sk)sd*=-1;else{sk=k;sd=(['minutes','points','games','tb','year','welo','lelo','spp'].includes(k))?-1:1;}render();}));
[q,fp,fs].forEach(e=>e.addEventListener('input',render));render();
</script>
</body></html>
"""
