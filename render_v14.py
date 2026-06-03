"""Render the combined, publishable page (match-length.html): are ATP matches
getting longer, and why? Merges v11 (length) + v12 (rallies, pace). Chart.js CDN."""

import json


def render_html_v14(c, years, strat):
    base = years[0]

    def col(k):
        return [c[y].get(k) for y in years]

    def idx(k):
        b = c[base][k]
        return [round(100 * c[y][k] / b, 1) if c[y].get(k) and b else None for y in years]

    sy = sorted(strat["all"])

    def sser(stratum, k):
        return [strat[stratum].get(y, {}).get(k) for y in sy]

    charts = {
        "years": years, "base": base,
        "avg": col("avg"), "bo3": col("avg_bo3"), "bo5": col("avg_bo5"),
        "mpg": col("mpg"), "sec": col("sec_per_point"), "rally": col("avg_rally"),
        "winner": col("winner_pct"), "forced": col("forced_pct"), "unforced": col("unforced_pct"),
        "idxLen": idx("avg"), "idxSec": idx("sec_per_point"), "idxRally": idx("avg_rally"),
        # v13 Grand Slam strata (2003-2025)
        "sYears": sy,
        "ralAll": sser("all", "avg_rally"), "ralSlam": sser("slam", "avg_rally"),
        "unfAll": sser("all", "unforced_pct"), "unfSlam": sser("slam", "unforced_pct"),
        "unfSlamBiz": sser("slam_biz", "unforced_pct"),
    }
    data_json = json.dumps({"charts": charts}, ensure_ascii=False)

    a, b = c[years[0]], c[years[-1]]
    y0, y1 = years[0], years[-1]
    html = _TEMPLATE
    html = html.replace("__DATA__", data_json)
    html = html.replace("__KPI__", _kpi(a, b, y0))
    html = html.replace("__TABLE__", _table(c, years))
    html = html.replace("__STRATTABLE__", _strat_table(strat))
    html = html.replace("__CONCLUSIONS__", _conclusions(a, b, y0, y1, strat))
    html = html.replace("__BASEYR__", str(base))
    html = html.replace("__Y0__", str(y0)).replace("__Y1__", str(y1))
    return html


def _strat_ends(stratum):
    yrs = sorted(stratum)
    return stratum[yrs[0]], stratum[yrs[-1]], yrs[0], yrs[-1]


def _strat_table(strat):
    labels = [("all", "All charted"), ("slam", "Grand Slams"), ("slam_biz", "Grand Slams QF+")]
    head = ("<tr><th>Sample (held constant)</th><th>Rally length</th>"
            "<th>Unforced-error %</th><th>(Winners+Forced) ÷ Unforced</th></tr>")
    body = ""
    for key, lab in labels:
        a, b, y0, y1 = _strat_ends(strat[key])
        body += (f"<tr><th>{lab}</th>"
                 f"<td>{a['avg_rally']} → {b['avg_rally']}</td>"
                 f"<td>{a['unforced_pct']}% → <b>{b['unforced_pct']}%</b></td>"
                 f"<td>{a['wf_ue']} → <b>{b['wf_ue']}</b></td></tr>")
    y0 = _strat_ends(strat["all"])[2]
    y1 = _strat_ends(strat["all"])[3]
    return (f"<table class='st'>{head}{body}</table>"
            f"<div class='mut' style='margin-top:6px'>Change {y0}→{y1}. The rally-quality trend "
            f"<b>survives — and steepens</b> as the sample is restricted to a constant elite level, so it is not an "
            f"artefact of which matches get charted.</div>")


def _kpi(a, b, y0):
    def card(label, va, vb, unit, note):
        return (f"<div class='kpi'><div class='lab'>{label}</div>"
                f"<div class='val'>{va}<span>→</span>{vb}<small>{unit}</small></div>"
                f"<div class='chg'>{note}</div></div>")
    return (card("Avg match length", a["avg"], b["avg"], " min", f"+{b['avg']-a['avg']} min since {y0}")
            + card("Seconds per point", a["sec_per_point"], b["sec_per_point"], "s",
                   f"+{round(b['sec_per_point']-a['sec_per_point'],1)}s · the driver")
            + card("Rally length", a["avg_rally"], b["avg_rally"], " shots", "essentially flat")
            + card("Minutes per game", a["mpg"], b["mpg"], "", f"+{round(b['mpg']-a['mpg'],2)} · slower play")
            + card("Unforced-error share", a["unforced_pct"], b["unforced_pct"], "%",
                   f"+{round(b['unforced_pct']-a['unforced_pct'],1)} pts"))


def _table(c, years):
    head = ("<tr><th>Year</th><th>Avg</th><th>Bo3</th><th>Bo5</th><th>min/game</th>"
            "<th>sec/point</th><th>rally (shots)</th><th>winner%</th><th>unforced%</th></tr>")
    body = ""
    for y in years:
        d = c[y]
        body += (f"<tr><td>{y}</td><td>{d['avg']}</td><td>{d['avg_bo3']}</td><td>{d['avg_bo5']}</td>"
                 f"<td>{d['mpg']}</td><td>{d['sec_per_point']}</td><td>{d['avg_rally']}</td>"
                 f"<td>{d['winner_pct']}</td><td>{d['unforced_pct']}</td></tr>")
    return f"<table class='dt'>{head}{body}</table>"


def _conclusions(a, b, y0, y1, strat):
    dsec = round(b["sec_per_point"] - a["sec_per_point"], 1)
    sb_a, sb_b, sy0, sy1 = _strat_ends(strat["slam_biz"])
    items = []
    items.append(
        f"<b>Yes — ATP matches have gotten meaningfully longer.</b> The tour-wide average rose from "
        f"<b>{a['avg']} minutes in {y0} to {b['avg']} in {y1}</b> (about {round(100*(b['avg']-a['avg'])/a['avg'])}%), "
        f"and it's not a format quirk: best-of-three climbed {a['avg_bo3']}→{b['avg_bo3']} and best-of-five "
        f"{a['avg_bo5']}→{b['avg_bo5']}. It peaked around 2023 and has eased slightly since — roughly when the "
        f"on-court shot clock (2018) and a standard final-set tiebreak (2022) started capping the extremes.")

    items.append(
        f"<b>It's not because the rallies got longer.</b> The average rally has barely moved — about "
        f"<b>{a['avg_rally']} shots per point in {y0}, {b['avg_rally']} in {y1}</b> — and the share of long, "
        f"10-plus-shot rallies is flat too. Whatever is adding time, it isn't longer exchanges.")

    items.append(
        f"<b>It's slower play <i>between</i> the points.</b> Seconds-per-point rose from <b>{a['sec_per_point']} to "
        f"{b['sec_per_point']}</b> (+{dsec}s, ~{round(100*dsec/a['sec_per_point'])}%), and minutes-per-game from "
        f"{a['mpg']} to {b['mpg']}. With rally length flat, that extra ~{dsec} seconds per point is dead time — "
        f"bouncing the ball, towelling, walking, changeovers. Multiply it by the ~150 points in a typical match and "
        f"you get roughly +{round(dsec*150/60)} minutes, almost exactly the observed increase. The minutes are in "
        f"the gaps, not the rallies.")

    items.append(
        f"<b>And the points end in errors a little more often.</b> The share decided by an unforced error rose "
        f"{a['unforced_pct']}%→{b['unforced_pct']}%, and clean winners became relatively scarcer. Crucially, this "
        f"isn't a quirk of which matches get charted: holding tournament level constant makes it <i>stronger</i>. "
        f"Within <b>Grand Slam quarterfinals onward</b> — the cleanest like-for-like sample — the unforced-error "
        f"share climbed <b>{sb_a['unforced_pct']}%→{sb_b['unforced_pct']}%</b> and the ratio of good-shot endings "
        f"(winners + forced errors) to unforced errors fell from <b>{sb_a['wf_ue']} to {sb_b['wf_ue']}</b> "
        f"({sy0}→{sy1}; see the panel above). It's the signature of the slower, more defensive modern game: on "
        f"slower courts against better movers, clean winners are harder to hit, so more points end when the "
        f"pressured player finally misses.")

    items.append(
        f"<b>Bottom line.</b> Tennis matches are longer and more attritional than they were twenty years ago — but "
        f"because of the tempo <i>between</i> points and a shade more grinding, not because the rallies themselves "
        f"are any longer. (Match length, seconds-per-point and minutes-per-game come from the complete results data; "
        f"rally length and shot quality from Jeff Sackmann's volunteer Match Charting Project, so read those as "
        f"well-supported but sampled.)")
    return "".join(f"<p>{x}</p>" for x in items)


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Are ATP tennis matches getting longer? (2003–now)</title>
<meta name="description" content="Tour-wide ATP match length 2003–now: matches got ~15% longer — because of slower play between points, not longer rallies.">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root{--bg:#0f1115;--panel:#181b22;--panel2:#1f232c;--line:#2b303b;--ink:#e8eaed;--mut:#9aa3b2;--soft:#c7ccd6;--acc:#38bdf8}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  header{padding:50px 24px 30px;text-align:center;
    background:radial-gradient(900px 340px at 50% -40%,#1f3a4d66,transparent),var(--bg);border-bottom:1px solid var(--line)}
  header .kicker{color:var(--mut);font-size:12px;letter-spacing:2px;text-transform:uppercase}
  header h1{margin:8px 0 10px;font-size:30px;letter-spacing:-.5px}
  header .sub{color:var(--soft);max-width:820px;margin:0 auto;font-size:14.5px}
  header a{color:#8ab4f8}
  main{max-width:1080px;margin:0 auto;padding:30px 20px 60px}
  section{margin:38px 0}
  h2{font-size:13px;text-transform:uppercase;letter-spacing:1.5px;color:var(--mut);
    border-bottom:1px solid var(--line);padding-bottom:8px;margin:0 0 18px}
  .kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
  .kpi{background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--acc);border-radius:12px;padding:14px;text-align:center}
  .kpi .lab{font-size:11.5px;color:var(--mut)}
  .kpi .val{font-size:21px;font-weight:700;color:var(--ink);margin:6px 0 2px}
  .kpi .val span{color:var(--mut);font-size:14px;margin:0 5px;font-weight:400}
  .kpi .val small{font-size:12px;color:var(--mut);font-weight:500}
  .kpi .chg{font-size:11px;color:var(--acc)}
  .chart-box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px 18px}
  .chart-box h4{margin:0 0 4px;font-size:14px;color:var(--soft)}
  .chart-box .cap{font-size:12px;color:var(--mut);margin:0 0 10px}
  .chart-wrap{position:relative;height:340px}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  .lead{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--acc);border-radius:10px;padding:14px 18px;color:var(--soft);font-size:14.5px}
  .lead b{color:var(--ink)}
  .concl p{background:var(--panel);border:1px solid var(--line);border-left:3px solid #1f6d8c66;
    padding:13px 16px;border-radius:8px;margin:10px 0;color:var(--soft)}
  .concl b{color:var(--ink)}
  .tbl-wrap{max-height:420px;overflow:auto;border:1px solid var(--line);border-radius:10px}
  table.dt{width:100%;border-collapse:collapse;font-size:12.5px}
  table.dt th{position:sticky;top:0;background:var(--panel2);color:var(--soft);padding:8px 9px;text-align:right;white-space:nowrap}
  table.dt th:first-child{text-align:left}
  table.dt td{padding:6px 9px;border-bottom:1px solid var(--line);color:var(--soft);text-align:right}
  table.dt td:first-child{text-align:left;color:var(--ink)}
  table.dt tr:hover td{background:var(--panel)}
  table.st{width:100%;border-collapse:collapse;font-size:13.5px}
  table.st th,table.st td{border:1px solid var(--line);padding:8px 11px;text-align:left}
  table.st th{background:var(--panel2);color:var(--soft);font-weight:600}
  table.st td{background:var(--panel);color:var(--ink)}
  table.st b{color:#fb7185}
  .mut{color:var(--mut);font-size:12px}
  footer{color:var(--mut);font-size:12px;text-align:center;padding:26px 20px 50px;border-top:1px solid var(--line);max-width:920px;margin:0 auto}
  footer code{color:var(--soft)}
  @media(max-width:860px){.kpis{grid-template-columns:1fr 1fr 1fr}.grid2{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <div class="kicker">ATP Tour · 2003–2026</div>
  <h1>Are tennis matches getting longer — and why?</h1>
  <div class="sub">Tour-wide match length, rally length, pace and shot quality, year by year. Short version: matches
  are ~15% longer than in 2003, and it's the time <i>between</i> points that grew — not the rallies.
  &nbsp;·&nbsp; <a href="index.html">Big 3 marathon analysis →</a></div>
</header>
<main>

  <section>
    <h2>The headline</h2>
    <div class="kpis">__KPI__</div>
    <p class="lead" style="margin-top:16px">From <b>__Y0__</b> to <b>__Y1__</b>, the average ATP match grew by about
    15% — yet the rallies are no longer than they were. The added time lives in the seconds between points and the
    minutes per game. Below: the trend, the mechanism, and the rallies themselves.</p>
  </section>

  <section>
    <h2>1 · Matches got longer</h2>
    <div class="chart-box"><h4>Average match duration by year (minutes)</h4><p class="cap">Overall and by format. Both best-of-3 and best-of-5 rose, so it isn't a changing mix of Slams. Retirements/walkovers excluded.</p>
      <div class="chart-wrap"><canvas id="cLen"></canvas></div></div>
  </section>

  <section>
    <h2>2 · Why — not the rallies, the gaps between points</h2>
    <div class="chart-box"><h4>Indexed to __BASEYR__ = 100</h4><p class="cap">Match length and seconds-per-point climb together; rally length (shots per point) stays flat. The extra minutes are between points.</p>
      <div class="chart-wrap"><canvas id="cIdx"></canvas></div></div>
  </section>

  <section>
    <h2>3 · The rallies themselves — and a Grand Slam control</h2>
    <div class="grid2">
      <div class="chart-box"><h4>Average rally length (shots per point)</h4><p class="cap">Flat for all charted matches <i>and</i> for Grand Slams alike — tightening the sample doesn't create longer rallies.</p><div class="chart-wrap"><canvas id="cRally"></canvas></div></div>
      <div class="chart-box"><h4>Points ending in an unforced error (%)</h4><p class="cap">The rally-quality signal, by tournament level. It rises in every stratum — and more steeply in the controlled, elite samples — so it's not a sampling artefact.</p><div class="chart-wrap"><canvas id="cUnf"></canvas></div></div>
    </div>
    <div style="margin-top:14px">__STRATTABLE__</div>
  </section>

  <section>
    <h2>4 · Every year, every metric</h2>
    <div class="tbl-wrap">__TABLE__</div>
  </section>

  <section>
    <h2>What it all means</h2>
    <div class="concl">__CONCLUSIONS__</div>
  </section>
</main>
<footer>
  Match length, minutes-per-game and seconds-per-point: the complete <code>tennis_atp</code> results data
  (retirements/walkovers excluded). Rally length and shot quality: Jeff Sackmann's <code>Match Charting Project</code>
  (volunteer-charted sample; rally length bucket-approximated, 10+ counted as 12 shots). Duration coverage is thin in
  2015 and seasons 2020/2026 are small/partial. Built with Python + Chart.js.
</footer>
<script>
const DATA=__DATA__,C=DATA.charts;
Chart.defaults.color='#9aa3b2';Chart.defaults.borderColor='#2b303b';
Chart.defaults.font.family="-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";

new Chart(cLen,{type:'line',data:{labels:C.years,datasets:[
  {label:'All matches',data:C.avg,borderColor:'#38bdf8',backgroundColor:'#38bdf8',borderWidth:3,tension:.3,pointRadius:2},
  {label:'Best of 3',data:C.bo3,borderColor:'#94a3b8',backgroundColor:'#94a3b8',borderWidth:2,tension:.3,pointRadius:2},
  {label:'Best of 5',data:C.bo5,borderColor:'#f59e0b',backgroundColor:'#f59e0b',borderWidth:2,tension:.3,pointRadius:2}]},
  options:{interaction:{mode:'index',intersect:false},plugins:{legend:{position:'top'},
    tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+' min'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'minutes'}}}}});

new Chart(cIdx,{type:'line',data:{labels:C.years,datasets:[
  {label:'Match length',data:C.idxLen,borderColor:'#38bdf8',backgroundColor:'#38bdf8',borderWidth:3,tension:.3,pointRadius:2},
  {label:'Seconds per point',data:C.idxSec,borderColor:'#f59e0b',backgroundColor:'#f59e0b',borderWidth:3,tension:.3,pointRadius:2},
  {label:'Rally length (shots)',data:C.idxRally,borderColor:'#94a3b8',backgroundColor:'#94a3b8',borderWidth:2,borderDash:[5,4],tension:.3,pointRadius:2}]},
  options:{interaction:{mode:'index',intersect:false},plugins:{legend:{position:'top'},
    tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+' (index)'}}},
    scales:{y:{title:{display:true,text:'index ('+C.base+'=100)'}}}}});

new Chart(cRally,{type:'line',data:{labels:C.sYears,datasets:[
  {label:'All charted',data:C.ralAll,borderColor:'#94a3b8',backgroundColor:'#94a3b8',borderWidth:3,tension:.3,pointRadius:2},
  {label:'Grand Slams',data:C.ralSlam,borderColor:'#38bdf8',backgroundColor:'#38bdf8',borderWidth:2,tension:.3,pointRadius:2}]},
  options:{interaction:{mode:'index',intersect:false},plugins:{legend:{position:'top'},
    tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+' shots/point'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'avg shots per point'}}}}});

new Chart(cUnf,{type:'line',data:{labels:C.sYears,datasets:[
  {label:'All charted',data:C.unfAll,borderColor:'#94a3b8',backgroundColor:'#94a3b8',borderWidth:2.5,tension:.3,pointRadius:2},
  {label:'Grand Slams',data:C.unfSlam,borderColor:'#38bdf8',backgroundColor:'#38bdf8',borderWidth:2.5,tension:.3,pointRadius:2},
  {label:'Grand Slams QF+',data:C.unfSlamBiz,borderColor:'#f59e0b',backgroundColor:'#f59e0b',borderWidth:2,borderDash:[5,3],tension:.3,pointRadius:2}]},
  options:{interaction:{mode:'index',intersect:false},plugins:{legend:{position:'top'},
    tooltip:{callbacks:{label:c=>c.dataset.label+': '+c.raw+'% UE'}}},
    scales:{y:{beginAtZero:false,title:{display:true,text:'% of points ending in UE'}}}}});
</script>
</body></html>
"""
