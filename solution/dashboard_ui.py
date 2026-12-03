"""Self-contained HTML/CSS/JS UI for the EU Cross-Sector Open Data Intelligence dashboard."""

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Open Data Intelligence | GAIK Cross-Sector Benchmarking</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  :root {
    --ink: #172844;
    --muted: #64748b;
    --line: #e2e8f0;
    --teal: #1d6f70;
    --teal-soft: #e8f4f2;
    --navy: #142543;
    --bg: #f4f7fb;
    --ok-bg: #dcfce7;
    --ok-text: #166534;
    --warn-bg: #fef3c7;
    --warn-text: #92400e;
    --bad-bg: #fee2e2;
    --bad-text: #991b1b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    font-family: "Plus Jakarta Sans", "DejaVu Sans", "Liberation Sans", Arial, sans-serif;
    color: var(--ink);
    line-height: 1.5;
    overflow-x: hidden;
  }
  button, input, select, textarea {
    font-family: "Plus Jakarta Sans", "DejaVu Sans", "Liberation Sans", Arial, sans-serif;
  }
  .shell {
    display: grid;
    grid-template-columns: 245px minmax(0, 1fr);
    min-height: 100vh;
  }
  aside {
    background: #111d35;
    color: #eef3ff;
    padding: 24px 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    align-self: start;
  }
  .brand { font-size: 18px; font-weight: 800; letter-spacing: -0.4px; margin-bottom: 4px; }
  .subbrand { font-size: 11px; color: #aab8cf; margin-bottom: 24px; }
  .navlabel {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #8798b5;
    margin: 20px 0 8px;
  }
  .nav a {
    display: block;
    color: #c7d2e4;
    text-decoration: none;
    padding: 9px 12px;
    border-radius: 8px;
    font-size: 13px;
    margin: 3px 0;
    cursor: pointer;
  }
  .nav a:hover { background: #1c2e4f; color: #fff; }
  .nav a.active { background: #263b5d; color: #fff; font-weight: 700; }
  .sidefoot {
    margin-top: 28px;
    padding-top: 14px;
    border-top: 1px solid #2a3953;
    color: #98a8c0;
    font-size: 11px;
    line-height: 1.6;
  }
  .btn-pdf-side {
    display: block;
    text-align: center;
    margin-top: 12px;
    background: #1d6f70;
    color: #fff;
    text-decoration: none;
    font-weight: 700;
    font-size: 12px;
    padding: 9px 12px;
    border-radius: 8px;
  }
  .btn-pdf-side:hover { background: #16595a; }

  main {
    padding: 24px 28px 40px;
    max-width: 1440px;
    width: 100%;
    margin: 0 auto;
    min-width: 0;
  }
  .hero {
    background: linear-gradient(115deg, #142543 0%, #1d4162 58%, #236b72 100%);
    border-radius: 18px;
    padding: 24px 28px;
    color: #fff;
    margin-bottom: 16px;
    box-shadow: 0 10px 26px rgba(20, 37, 67, 0.14);
  }
  .eyebrow { font-size: 10px; letter-spacing: 1.8px; font-weight: 800; color: #a8c9d8; margin-bottom: 6px; }
  .hero h1 { font-size: 26px; letter-spacing: -0.6px; margin: 0 0 6px; font-weight: 800; }
  .hero p { margin: 0; color: #d7e5f2; font-size: 13px; }

  .filters {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin: 0 0 16px;
  }
  .filters label { font-size: 11px; color: var(--muted); font-weight: 700; text-transform: uppercase; }
  select, input[type="text"] {
    border: 1px solid var(--line);
    border-radius: 8px;
    background: #fff;
    padding: 8px 11px;
    color: var(--ink);
    font: inherit;
    font-size: 12.5px;
  }
  .chip-label {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 5px 10px;
    border: 1px solid var(--line);
    border-radius: 999px;
    background: #fff;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }

  .grid { display: grid; gap: 14px; }
  .kpis { grid-template-columns: repeat(4, minmax(0, 1fr)); margin-bottom: 16px; }
  .two { grid-template-columns: 1.45fr 1fr; margin-bottom: 16px; }
  .compare { grid-template-columns: 1.15fr 1fr; margin-bottom: 16px; }
  .card {
    background: #fff;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 16px 18px;
    box-shadow: 0 4px 12px rgba(23, 40, 68, 0.04);
    min-width: 0;
  }
  .metric-label { font-size: 10px; text-transform: uppercase; letter-spacing: 0.8px; color: #78869b; font-weight: 800; }
  .metric-value { font-size: 24px; font-weight: 800; letter-spacing: -0.6px; margin: 6px 0 2px; color: var(--navy); }
  .metric-note { font-size: 11px; color: #64748b; }
  .section-title { font-size: 15px; font-weight: 800; letter-spacing: -0.2px; margin: 0 0 3px; color: var(--navy); }
  .section-sub { font-size: 11.5px; color: var(--muted); margin: 0 0 12px; }
  .chartbox { height: 250px; position: relative; }

  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th {
    text-align: left;
    color: #64748b;
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 8px 8px;
    border-bottom: 1px solid var(--line);
    background: #f8fafc;
  }
  td { padding: 8px 8px; border-bottom: 1px solid #f0f3f7; }
  tr:last-child td { border-bottom: 0; }
  .table-wrap { overflow-x: auto; max-height: 360px; overflow-y: auto; border: 1px solid var(--line); border-radius: 10px; }

  .pill-list { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 14px; }
  .pill {
    border: 1px solid var(--line);
    background: #f8fafc;
    color: var(--ink);
    border-radius: 999px;
    padding: 7px 13px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    max-width: 100%;
    text-align: left;
  }
  .pill:hover { border-color: var(--teal); background: var(--teal-soft); }
  .pill.active { background: var(--navy); color: #fff; border-color: var(--navy); }

  .askrow { display: flex; gap: 9px; flex-wrap: wrap; margin-top: 8px; }
  .askrow input { flex: 1; min-width: 240px; padding: 11px 12px; font-size: 13px; }
  .btn-primary {
    background: var(--teal);
    border: 0;
    border-radius: 8px;
    color: #fff;
    font-weight: 700;
    font-size: 13px;
    padding: 10px 18px;
    cursor: pointer;
  }
  .btn-primary:hover { background: #16595a; }
  .btn-primary:disabled { opacity: 0.6; cursor: wait; }
  .btn-ghost {
    background: #f1f5f9;
    border: 1px solid var(--line);
    border-radius: 8px;
    color: var(--navy);
    font-weight: 600;
    font-size: 12px;
    padding: 6px 12px;
    cursor: pointer;
  }
  .btn-ghost:hover { background: #e2e8f0; }

  .result-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 12px;
  }
  .trust-badge {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
  }
  .trust-high { background: var(--ok-bg); color: var(--ok-text); }
  .trust-medium { background: var(--warn-bg); color: var(--warn-text); }
  .trust-low { background: var(--bad-bg); color: var(--bad-text); }

  .review-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 12px 14px;
    border-radius: 10px;
    background: var(--warn-bg);
    color: var(--warn-text);
    border: 1px solid #f59e0b;
    margin-bottom: 14px;
    font-size: 12.5px;
  }
  .review-banner.approved { background: var(--ok-bg); color: var(--ok-text); border-color: #22c55e; }
  .review-banner.rejected { background: var(--bad-bg); color: var(--bad-text); border-color: #ef4444; }
  .btn-approve { background: #166534; color: #fff; border: 0; padding: 6px 12px; border-radius: 6px; font-weight: 700; cursor: pointer; }
  .btn-reject { background: #991b1b; color: #fff; border: 0; padding: 6px 12px; border-radius: 6px; font-weight: 700; cursor: pointer; }

  .bilingual { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-bottom: 16px; }
  .summary-box {
    background: #f8fafc;
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 14px 16px;
    min-width: 0;
  }
  .summary-box h4 {
    margin: 0 0 8px;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    color: var(--navy);
  }
  .summary-body { font-size: 12.5px; line-height: 1.55; }
  .summary-body p { margin: 0 0 8px; }
  .summary-body p:last-child { margin-bottom: 0; }
  .summary-body table, .md-table { display: block; overflow-x: auto; border: 1px solid var(--line); border-radius: 8px; margin: 8px 0; }

  .viz-header {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 12px;
  }
  .viz-controls {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .tabs { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin: 14px 0 8px; flex-wrap: wrap; }
  .tab-btn {
    border: 1px solid var(--line);
    background: #f8fafc;
    color: var(--ink);
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }
  .tab-btn.active { background: var(--navy); color: #fff; border-color: var(--navy); }
  .code-block {
    background: #0f172a;
    color: #e2e8f0;
    padding: 12px 14px;
    border-radius: 8px;
    font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace;
    font-size: 11.5px;
    overflow-x: auto;
    white-space: pre-wrap;
    margin: 0;
  }
  .meta-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 14px; }
  .status-line { font-size: 12px; color: var(--muted); margin-top: 8px; }
  .error-box { background: var(--bad-bg); color: var(--bad-text); padding: 10px 12px; border-radius: 8px; font-size: 12.5px; margin-top: 8px; }
  .hidden { display: none !important; }
  .dimmed { opacity: 0.45; pointer-events: none; }
  .badge-review { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .badge-warn { background: var(--warn-bg); color: var(--warn-text); }
  .badge-ok { background: var(--ok-bg); color: var(--ok-text); }

  @media (max-width: 960px) {
    .shell { grid-template-columns: 1fr; }
    aside { display: none; }
    .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .two, .compare, .bilingual, .meta-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="shell">
  <aside>
    <div>
      <div class="brand">Open Data<br/>Intelligence</div>
      <div class="subbrand">EU Cross-Sector Benchmarking · GAIK</div>
      <div class="navlabel">Workspace</div>
      <nav class="nav">
        <a class="active" href="#overview">Overview &amp; Explorer</a>
        <a href="#procurement">Procurement &amp; Trends</a>
        <a href="#ask">Ask the Data (Live AI)</a>
        <a href="#notices">Enriched TED Notices</a>
      </nav>
      <div class="navlabel">Dataset Scope</div>
      <div style="font-size:12px; line-height:1.85; color:#c7d2e4;">
        <b>Countries:</b> FI · SE · EE · DE · NL · FR<br/>
        <b>Period:</b> 2015–2024 (10 yrs)<br/>
        <b>Sectors:</b> 7 EU Policy Sectors<br/>
        <b>Sources:</b> Eurostat · TED v3 · WGI
      </div>
    </div>
    <div>
      <a class="btn-pdf-side" href="/api/pdf" download="benchmark_brief.pdf">Download PDF Brief</a>
      <div class="sidefoot">
        Team OpenData · GAIK Toolkit<br/>
        TabularAgent (DuckDB + sqlglot)<br/>
        DataExtractor + Human Review
      </div>
    </div>
  </aside>

  <main id="overview">
    <section class="hero">
      <div class="eyebrow">PUBLIC DATA · COMPARATIVE INTELLIGENCE · 2015–2024</div>
      <h1>See the bigger picture across 7 EU open data sectors.</h1>
      <p>Live Eurostat macro indicators, World Bank governance scores, and AI-enriched TED procurement notices — harmonised into DuckDB for SQL-grounded benchmarking.</p>
    </section>

    <div class="filters">
      <label>Metric</label>
      <select id="expMetricSelect" aria-label="Explorer Metric">
        <option value="gov_exp_per_capita_eur">Gov. Expenditure per Capita (EUR)</option>
        <option value="gov_health_exp_per_capita_eur">Health Spend per Capita (EUR)</option>
        <option value="pop_65_plus_pct">Population Aged 65+ (%)</option>
        <option value="ted_healthcare_notices_per_100k_65plus">Healthcare TED Notices / 100k 65+</option>
        <option value="ted_notices_per_million">Total TED Notices / Million</option>
        <option value="gdp_per_capita_eur">GDP per Capita (EUR)</option>
        <option value="unemployment_rate_pct">Unemployment Rate (%)</option>
        <option value="poverty_risk_pct">Poverty / Social Exclusion Risk (%)</option>
        <option value="renewable_energy_pct">Renewable Energy Share (%)</option>
        <option value="rd_exp_pct_gdp">R&amp;D Expenditure (% GDP)</option>
        <option value="wgi_gov_effectiveness">WGI Government Effectiveness</option>
        <option value="wgi_political_stability">WGI Political Stability</option>
      </select>
      <label>Year</label>
      <select id="expYearSelect" aria-label="KPI Year">
        <option value="2024" selected>2024</option>
        <option value="2023">2023</option>
        <option value="2022">2022</option>
        <option value="2021">2021</option>
        <option value="2020">2020</option>
        <option value="2015">2015</option>
      </select>
      <label>Countries</label>
      <div id="expCountries" style="display:flex; flex-wrap:wrap; gap:6px;"></div>
    </div>

    <div class="grid kpis">
      <div class="card">
        <div class="metric-label">Top Country</div>
        <div id="kpiTopVal" class="metric-value">-</div>
        <div id="kpiTopSub" class="metric-note">-</div>
      </div>
      <div class="card">
        <div class="metric-label">Selected Mean</div>
        <div id="kpiAvgVal" class="metric-value">-</div>
        <div id="kpiAvgSub" class="metric-note">-</div>
      </div>
      <div class="card">
        <div class="metric-label">10-Year Shift (2015–2024)</div>
        <div id="kpiTrendVal" class="metric-value">-</div>
        <div id="kpiTrendSub" class="metric-note">-</div>
      </div>
      <div class="card">
        <div class="metric-label">AI-Enriched TED Notices</div>
        <div id="kpiNoticesVal" class="metric-value">90</div>
        <div id="kpiNoticesSub" class="metric-note">Cross-checked against CPV taxonomy</div>
      </div>
    </div>

    <div class="grid two" id="procurement">
      <section class="card">
        <h2 class="section-title">10-Year Cross-Country Trend (2015–2024)</h2>
        <p class="section-sub">Interactive Eurostat &amp; TED series for selected countries and metric</p>
        <div class="chartbox"><canvas id="explorerTrendChart"></canvas></div>
      </section>
      <section class="card">
        <h2 class="section-title">AI-Enriched Procurement Mix</h2>
        <p class="section-sub">90 multilingual TED notices classified via GAIK DataExtractor</p>
        <div class="chartbox"><canvas id="mixDoughnutChart"></canvas></div>
      </section>
    </div>

    <div class="grid compare">
      <section class="card">
        <h2 class="section-title">Country Spread &amp; Gap vs. Mean</h2>
        <p id="deltaSubtitle" class="section-sub">Deviation from selected-country mean in the chosen year</p>
        <div class="chartbox"><canvas id="countryDeltaChart"></canvas></div>
        <div id="deltaCalloutBox" style="margin-top:10px; padding:10px 12px; background:#f8fafc; border:1px solid var(--line); border-radius:8px; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;">
          <div id="deltaCallout" style="font-size:12px; color:var(--ink); flex:1; min-width:220px;"></div>
          <button id="explainGapBtn" class="btn-ghost" type="button" style="white-space:nowrap;">Explain Gap with AI &rarr;</button>
        </div>
      </section>
      <section class="card">
        <h2 class="section-title">Country Snapshot (Selected Year)</h2>
        <p class="section-sub">Sorted highest to lowest for the active indicator</p>
        <div id="snapshotTableWrap" class="table-wrap" style="max-height:250px;"></div>
      </section>
    </div>

    <section class="card" id="ask" style="margin-bottom:16px;">
      <div class="viz-header">
        <div>
          <h2 class="section-title">Ask the Data (Live DuckDB TabularAgent)</h2>
          <p class="section-sub" style="margin-bottom:0;">Select a Top 5 insight or ask any free-text cross-sector question — charts animate for the chosen question.</p>
        </div>
        <button id="toggleGifBtn" class="btn-ghost" type="button">Show Top 5 Video GIF</button>
      </div>

      <div id="gifBox" class="hidden" style="margin:12px 0; text-align:center;">
        <img src="/assets/demo_showcase.gif" alt="Top 5 Animated Showcase" style="max-width:100%; max-height:420px; border-radius:10px; border:1px solid var(--line);" />
      </div>

      <div id="insightPills" class="pill-list"></div>

      <form id="askForm" class="askrow">
        <input id="questionInput" type="text" placeholder="e.g. Compare 2024 healthcare procurement per 100k 65+ and health spending across FI, SE, NL..." required />
        <select id="providerSelect" aria-label="LLM Provider">
          <option value="openai" selected>openai</option>
          <option value="aitta">aitta</option>
        </select>
        <button id="askBtn" class="btn-primary" type="submit">Analyse &rarr;</button>
      </form>
      <div id="askStatus" class="status-line hidden"></div>
      <div id="askError" class="error-box hidden"></div>

      <div id="resultSection" class="hidden" style="margin-top:18px; padding-top:16px; border-top:1px solid var(--line);">
        <div class="result-head">
          <h3 id="resQuestion" style="margin:0; font-size:15px; color:var(--navy);"></h3>
          <span id="trustBadge" class="trust-badge"></span>
        </div>

        <div id="reviewBanner" class="review-banner hidden">
          <div>
            <strong>Researcher Review Gate:</strong> <span id="reviewText"></span>
            <div id="reviewReasons" style="font-size:11.5px; margin-top:3px;"></div>
          </div>
          <div id="reviewButtons" style="display:flex; gap:8px;">
            <button id="approveBtn" class="btn-approve" type="button">Approve</button>
            <button id="rejectBtn" class="btn-reject" type="button">Reject</button>
          </div>
        </div>

        <div id="resultContent">
          <div class="bilingual">
            <div class="summary-box">
              <h4>Summary (EN)</h4>
              <div id="summaryEn" class="summary-body"></div>
            </div>
            <div class="summary-box">
              <h4>Tiivistelm&auml; (FI)</h4>
              <div id="summaryFi" class="summary-body"></div>
            </div>
          </div>

          <div id="chartCard" class="summary-box hidden" style="margin-bottom:14px;">
            <div class="viz-header">
              <div>
                <h4 style="margin:0;">Animated Difference Visualization</h4>
                <span id="vizSubtitle" style="font-size:11px; color:var(--muted);">Values &amp; spread across entities for this question</span>
              </div>
              <div class="viz-controls">
                <select id="metricSelect" aria-label="Primary Chart Metric"></select>
                <select id="metricSelect2" class="hidden" aria-label="Secondary Chart Metric"></select>
                <select id="vizModeSelect" aria-label="Visualization Mode">
                  <option value="delta">Difference vs. Mean</option>
                  <option value="grouped">Multi-Metric Comparison</option>
                  <option value="raw">Absolute Values</option>
                  <option value="dual">Side-by-Side Dual View (Showcase)</option>
                </select>
                <button id="replayAnimBtn" class="btn-ghost" type="button">Replay Animation</button>
              </div>
            </div>
            <div id="singleChartWrap" class="chartbox" style="height:280px;"><canvas id="resultChart"></canvas></div>
            <div id="dualChartWrap" class="hidden" style="display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:14px;">
              <div style="background:#fff; border:1px solid var(--line); border-radius:10px; padding:12px;">
                <div id="dualTitle1" style="font-size:13px; font-weight:800; color:var(--navy);"></div>
                <div id="dualSub1" style="font-size:11px; color:var(--muted); margin-bottom:8px;"></div>
                <div class="chartbox" style="height:240px;"><canvas id="resultChartDual1"></canvas></div>
              </div>
              <div style="background:#fff; border:1px solid var(--line); border-radius:10px; padding:12px;">
                <div id="dualTitle2" style="font-size:13px; font-weight:800; color:var(--navy);"></div>
                <div id="dualSub2" style="font-size:11px; color:var(--muted); margin-bottom:8px;"></div>
                <div class="chartbox" style="height:240px;"><canvas id="resultChartDual2"></canvas></div>
              </div>
            </div>
          </div>

          <div class="tabs">
            <div style="display:flex; gap:8px;">
              <button id="tabTableBtn" class="tab-btn active" type="button">Comparison Table</button>
              <button id="tabLatexBtn" class="tab-btn" type="button">LaTeX Table</button>
            </div>
            <button id="copyLatexBtn" class="btn-ghost hidden" type="button">Copy LaTeX</button>
          </div>
          <div id="tablePanel" class="table-wrap"></div>
          <div id="latexPanel" class="hidden"><pre id="latexCode" class="code-block"></pre></div>

          <div class="meta-grid">
            <div class="summary-box">
              <h4>Query Used (SQL)</h4>
              <pre id="sqlCode" class="code-block"></pre>
            </div>
            <div class="summary-box">
              <h4>Data Origin, Limitations &amp; References</h4>
              <p style="margin:0 0 6px; font-size:12px;"><b>Origin:</b> <span id="dataOrigin"></span></p>
              <p style="margin:0 0 8px; font-size:12px;"><b>Limitations:</b> <span id="limitations"></span></p>
              <ol id="referencesList" style="margin:0; padding-left:18px; font-size:11.5px; color:var(--muted);"></ol>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="card" id="notices">
      <div class="viz-header">
        <div>
          <h2 class="section-title">AI-Enriched TED Procurement Notices (Human-in-the-Loop Audit)</h2>
          <p class="section-sub" style="margin-bottom:0;">90 multilingual notices translated, classified, and cross-checked against CPV codes with verbatim evidence quotes</p>
        </div>
        <div class="viz-controls">
          <select id="noticeCountryFilter">
            <option value="ALL">All Countries</option>
            <option value="FIN">FIN</option>
            <option value="SWE">SWE</option>
            <option value="EST">EST</option>
            <option value="DEU">DEU</option>
            <option value="NLD">NLD</option>
            <option value="FRA">FRA</option>
          </select>
          <select id="noticeCatFilter"><option value="ALL">All Categories</option></select>
          <label class="chip-label"><input type="checkbox" id="noticeReviewOnly" /> Review Flagged Only</label>
        </div>
      </div>
      <div id="noticesTableWrap" class="table-wrap"></div>
    </section>
  </main>
</div>

<script>
  if (window.Chart) {
    Chart.defaults.font.family = '"Plus Jakarta Sans", "DejaVu Sans", "Liberation Sans", Arial, sans-serif';
  }
  const ALL_COUNTRIES = ["FIN", "SWE", "EST", "DEU", "NLD", "FRA"];
  const COLORS = {
    FIN: "#1d6f70", SWE: "#2b6cb0", EST: "#15803d",
    DEU: "#d97706", NLD: "#7c3aed", FRA: "#dc2626"
  };
  const METRIC_META = {
    gov_exp_per_capita_eur: { label: "Gov. Expenditure per Capita", unit: "€", prefix: true, deltaUnit: "€", decimals: 0 },
    gov_health_exp_per_capita_eur: { label: "Health Spend per Capita", unit: "€", prefix: true, deltaUnit: "€", decimals: 0 },
    pop_65_plus_pct: { label: "Population Aged 65+", unit: "%", prefix: false, deltaUnit: " pp", decimals: 1 },
    ted_healthcare_notices_per_100k_65plus: { label: "Healthcare TED Notices / 100k 65+", unit: " notices/100k 65+", prefix: false, deltaUnit: " notices", decimals: 1 },
    ted_notices_per_million: { label: "Total TED Notices / Million", unit: " notices/M", prefix: false, deltaUnit: " notices/M", decimals: 0 },
    gdp_per_capita_eur: { label: "GDP per Capita", unit: "€", prefix: true, deltaUnit: "€", decimals: 0 },
    unemployment_rate_pct: { label: "Unemployment Rate", unit: "%", prefix: false, deltaUnit: " pp", decimals: 1 },
    poverty_risk_pct: { label: "Poverty / Exclusion Risk", unit: "%", prefix: false, deltaUnit: " pp", decimals: 1 },
    renewable_energy_pct: { label: "Renewable Energy Share", unit: "%", prefix: false, deltaUnit: " pp", decimals: 1 },
    rd_exp_pct_gdp: { label: "R&D Expenditure", unit: "% of GDP", prefix: false, deltaUnit: " pp", decimals: 2 },
    wgi_gov_effectiveness: { label: "WGI Gov. Effectiveness", unit: " (score)", prefix: false, deltaUnit: " pts", decimals: 2 },
    wgi_political_stability: { label: "WGI Political Stability", unit: " (score)", prefix: false, deltaUnit: " pts", decimals: 2 },
  };

  function fmtMetric(val, meta) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "N/A";
    const num = Number(val).toLocaleString(undefined, {
      minimumFractionDigits: meta.decimals,
      maximumFractionDigits: meta.decimals,
    });
    return meta.prefix ? `${meta.unit}${num}` : `${num}${meta.unit}`;
  }

  function fmtDelta(diff, meta) {
    const sign = diff >= 0 ? "+" : "";
    const num = Number(diff).toLocaleString(undefined, {
      minimumFractionDigits: meta.decimals,
      maximumFractionDigits: meta.decimals,
    });
    return meta.prefix ? `${sign}${meta.deltaUnit}${num}` : `${sign}${num}${meta.deltaUnit}`;
  }

  function prettyColName(col) {
    const map = {
      gov_exp_per_capita_eur: "Gov. Spend / Capita (€)",
      gov_health_exp_per_capita_eur: "Health Spend / Capita (€)",
      gov_exp_health_pct_gdp: "Health Spend (% GDP)",
      gov_exp_social_pct_gdp: "Social Spend (% GDP)",
      pop_65_plus_pct: "Population 65+ (%)",
      ted_notices_per_million: "TED Notices / Million",
      ted_healthcare_notices_per_million: "Healthcare Notices / Million",
      ted_healthcare_notices_per_100k_65plus: "Healthcare Notices / 100k 65+",
      gdp_per_capita_eur: "GDP / Capita (€)",
      unemployment_rate_pct: "Unemployment (%)",
      poverty_risk_pct: "Poverty Risk (%)",
      renewable_energy_pct: "Renewables (%)",
      rd_exp_pct_gdp: "R&D Spend (% GDP)",
      wgi_gov_effectiveness: "Gov. Effectiveness (WGI)",
      wgi_political_stability: "Political Stability (WGI)",
    };
    if (map[col]) return map[col];
    let s = String(col);
    const yrMatch = s.match(/_(20\d\d)$/);
    const yrSuffix = yrMatch ? ` (${yrMatch[1]})` : "";
    if (yrMatch) s = s.slice(0, -5);
    if (s.startsWith("change_") && s.endsWith("_points")) {
      s = s.replace(/^change_/, "").replace(/_points$/, "") + " Change (pp)";
    }
    return s
      .replace(/^pop_65_plus_pct$/, "Share Aged 65+ (%)")
      .replace(/pop_65_plus_pct/g, "Share Aged 65+ (%)")
      .replace(/_pct_gdp$/, " (% of GDP)")
      .replace(/_pct$/, " (%)")
      .replace(/_eur$/, " (€)")
      .replace(/_count$/, " (notices)")
      .replace(/_/g, " ")
      .replace(/\b\w/g, c => c.toUpperCase())
      .replace(/\bPct\b/g, "%")
      .replace(/\bPp\b/g, "pp") + yrSuffix;
  }

  let explorerData = { macro: [], notices: [] };
  let insightsData = [];
  let currentItem = null;
  let trendChart = null;
  let mixChart = null;
  let deltaChart = null;
  let resultChart = null;
  let resultChartDual1 = null;
  let resultChartDual2 = null;

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatInlineMd(escaped) {
    return escaped
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  function renderMarkdown(md) {
    const text = String(md || "").trim();
    if (!text) return "";
    const lines = text.split(/\r?\n/);
    const out = [];
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (line.trim().startsWith("|") && i + 1 < lines.length && lines[i + 1].trim().startsWith("|") && lines[i + 1].includes("---")) {
        const parseRow = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => formatInlineMd(escapeHtml(c.trim())));
        const headers = parseRow(line);
        i += 2;
        const bodyRows = [];
        while (i < lines.length && lines[i].trim().startsWith("|")) {
          bodyRows.push(parseRow(lines[i]));
          i++;
        }
        out.push(
          "<table class='md-table'><thead><tr>" +
          headers.map(h => `<th>${h}</th>`).join("") +
          "</tr></thead><tbody>" +
          bodyRows.map(r => "<tr>" + r.map(c => `<td>${c}</td>`).join("") + "</tr>").join("") +
          "</tbody></table>"
        );
        continue;
      }
      if (line.trim() === "") { i++; continue; }
      if (/^[-*]\s+/.test(line.trim())) {
        const items = [];
        while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
          items.push(formatInlineMd(escapeHtml(lines[i].trim().replace(/^[-*]\s+/, ""))));
          i++;
        }
        out.push("<ul>" + items.map(it => `<li>${it}</li>`).join("") + "</ul>");
        continue;
      }
      if (/^\d+\.\s+/.test(line.trim())) {
        const items = [];
        while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
          items.push(formatInlineMd(escapeHtml(lines[i].trim().replace(/^\d+\.\s+/, ""))));
          i++;
        }
        out.push("<ol>" + items.map(it => `<li>${it}</li>`).join("") + "</ol>");
        continue;
      }
      const para = [];
      while (i < lines.length && lines[i].trim() !== "" && !lines[i].trim().startsWith("|") && !/^[-*]\s+/.test(lines[i].trim()) && !/^\d+\.\s+/.test(lines[i].trim())) {
        para.push(formatInlineMd(escapeHtml(lines[i])));
        i++;
      }
      out.push("<p>" + para.join("<br/>") + "</p>");
    }
    return out.join("");
  }

  async function initDashboard() {
    try {
      const [expResp, insResp] = await Promise.all([
        fetch("/api/explorer"),
        fetch("/api/insights")
      ]);
      explorerData = await expResp.json();
      const insJson = await insResp.json();
      insightsData = insJson.results || [];

      initExplorerControls();
      updateExplorerVisuals();
      initNoticeFilters();
      renderNoticesTable();
      renderInsightPills();
      if (insightsData.length > 0) {
        renderResult(insightsData[0]);
      }
    } catch (err) {
      console.error("Failed to initialize dashboard:", err);
    }
  }

  function initExplorerControls() {
    const chips = document.getElementById("expCountries");
    chips.innerHTML = ALL_COUNTRIES.map(c =>
      `<label class="chip-label"><input type="checkbox" class="exp-cb" value="${c}" checked /> ${c}</label>`
    ).join("");
    chips.querySelectorAll("input").forEach(cb => cb.addEventListener("change", updateExplorerVisuals));
    document.getElementById("expMetricSelect").addEventListener("change", updateExplorerVisuals);
    document.getElementById("expYearSelect").addEventListener("change", updateExplorerVisuals);
  }

  function updateExplorerVisuals() {
    const metric = document.getElementById("expMetricSelect").value;
    const meta = METRIC_META[metric] || { label: metric, unit: "", prefix: false, deltaUnit: "", decimals: 2 };
    const yr = Number(document.getElementById("expYearSelect").value);
    const selected = [...document.querySelectorAll(".exp-cb:checked")].map(el => el.value);
    const macro = explorerData.macro || [];
    const years = [...new Set(macro.map(r => r.year))].sort((a, b) => a - b);

    const yrRows = macro
      .filter(r => r.year === yr && selected.includes(r.country_code) && r[metric] !== null)
      .sort((a, b) => b[metric] - a[metric]);

    let meanVal = 0;
    let stdVal = 0;
    if (yrRows.length) {
      const top = yrRows[0];
      meanVal = yrRows.reduce((s, r) => s + r[metric], 0) / yrRows.length;
      const variance = yrRows.reduce((s, r) => s + Math.pow(r[metric] - meanVal, 2), 0) / yrRows.length;
      stdVal = Math.sqrt(variance);
      document.getElementById("kpiTopVal").textContent = `${top.country_code}: ${fmtMetric(top[metric], meta)}`;
      document.getElementById("kpiTopSub").textContent = `${top.country_name} (${yr})`;
      document.getElementById("kpiAvgVal").textContent = fmtMetric(meanVal, meta);
      document.getElementById("kpiAvgSub").textContent = `${yrRows.length} countries in ${yr}`;
    } else {
      document.getElementById("kpiTopVal").textContent = "N/A";
      document.getElementById("kpiAvgVal").textContent = "N/A";
    }

    const r15 = macro.filter(r => r.year === 2015 && selected.includes(r.country_code) && r[metric] !== null);
    const r24 = macro.filter(r => r.year === 2024 && selected.includes(r.country_code) && r[metric] !== null);
    if (r15.length && r24.length) {
      const m15 = r15.reduce((s, r) => s + r[metric], 0) / r15.length;
      const m24 = r24.reduce((s, r) => s + r[metric], 0) / r24.length;
      const diff = m24 - m15;
      const pct = m15 !== 0 ? (diff / Math.abs(m15)) * 100 : 0;
      const sign = diff >= 0 ? "+" : "";
      document.getElementById("kpiTrendVal").textContent = `${sign}${pct.toFixed(1)}%`;
      document.getElementById("kpiTrendSub").textContent = `${fmtMetric(m15, meta)} -> ${fmtMetric(m24, meta)}`;
    } else {
      document.getElementById("kpiTrendVal").textContent = "N/A";
      document.getElementById("kpiTrendSub").textContent = "Partial 2015-2024 data";
    }

    const flaggedCnt = (explorerData.notices || []).filter(n => n.needs_human_review).length;
    document.getElementById("kpiNoticesVal").textContent = String((explorerData.notices || []).length);
    document.getElementById("kpiNoticesSub").textContent = `${flaggedCnt} flagged for human review`;

    if (trendChart) trendChart.destroy();
    trendChart = new Chart(document.getElementById("explorerTrendChart"), {
      type: "line",
      data: {
        labels: years,
        datasets: selected.map(code => ({
          label: code,
          data: years.map(y => {
            const row = macro.find(r => r.country_code === code && r.year === y);
            return row ? row[metric] : null;
          }),
          borderColor: COLORS[code] || "#1d6f70",
          backgroundColor: "transparent",
          borderWidth: 2.5,
          tension: 0.25,
          spanGaps: true
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 750 },
        plugins: {
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${fmtMetric(ctx.parsed.y, meta)}`
            }
          }
        },
        scales: {
          y: {
            ticks: { callback: (v) => fmtMetric(v, meta) }
          }
        }
      }
    });

    document.getElementById("deltaSubtitle").textContent =
      `Deviation from ${yr} mean (${fmtMetric(meanVal, meta)}) · hover bars for outlier notes`;

    if (deltaChart) deltaChart.destroy();
    deltaChart = new Chart(document.getElementById("countryDeltaChart"), {
      type: "bar",
      data: {
        labels: yrRows.map(r => {
          const z = stdVal > 0 ? Math.abs(r[metric] - meanVal) / stdVal : 0;
          return z >= 1.1 ? `${r.country_name} *` : r.country_name;
        }),
        datasets: [{
          label: "Difference vs. Mean",
          data: yrRows.map(r => Number((r[metric] - meanVal).toFixed(2))),
          backgroundColor: yrRows.map(r => (r[metric] - meanVal) >= 0 ? "rgba(29, 111, 112, 0.85)" : "rgba(217, 119, 6, 0.82)"),
          borderRadius: 6
        }]
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 750 },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const row = yrRows[ctx.dataIndex];
                const diff = row[metric] - meanVal;
                const z = stdVal > 0 ? (diff / stdVal) : 0;
                const note = Math.abs(z) >= 1.1
                  ? (diff >= 0 ? " (notably above mean)" : " (notably below mean)")
                  : "";
                return `Actual: ${fmtMetric(row[metric], meta)} | Gap: ${fmtDelta(diff, meta)}${note}`;
              }
            }
          }
        },
        scales: {
          x: {
            ticks: { callback: (v) => fmtDelta(v, meta) }
          }
        }
      }
    });

    const callout = document.getElementById("deltaCallout");
    const explainBtn = document.getElementById("explainGapBtn");
    if (yrRows.length >= 2) {
      const hi = yrRows[0];
      const lo = yrRows[yrRows.length - 1];
      const spread = hi[metric] - lo[metric];
      const outliers = yrRows.filter(r => stdVal > 0 && Math.abs(r[metric] - meanVal) / stdVal >= 1.1);
      const outlierText = outliers.length
        ? " Notable gaps (*): " + outliers.map(r => `${r.country_name} (${fmtDelta(r[metric] - meanVal, meta)})`).join(", ") + "."
        : "";
      callout.textContent = `* ${yr} spread: ${fmtMetric(spread, meta)} between ${hi.country_name} (${fmtMetric(hi[metric], meta)}) and ${lo.country_name} (${fmtMetric(lo[metric], meta)}).${outlierText}`;
      explainBtn.onclick = () => {
        const focus = outliers.length ? outliers[0] : lo;
        const gap = fmtDelta(focus[metric] - meanVal, meta);
        const q = `Why is ${focus.country_name} (${fmtMetric(focus[metric], meta)}, ${gap} vs mean) so different from ${hi.country_name} (${fmtMetric(hi[metric], meta)}) in ${meta.label} in ${yr}, when compared with GDP per capita, population, and governance scores?`;
        document.getElementById("questionInput").value = q;
        document.getElementById("ask").scrollIntoView({ behavior: "smooth" });
        document.getElementById("askForm").dispatchEvent(new Event("submit"));
      };
    } else {
      callout.textContent = "";
    }

    const catCounts = {};
    (explorerData.notices || []).filter(n => selected.includes(n.country_code)).forEach(n => {
      catCounts[n.unified_category] = (catCounts[n.unified_category] || 0) + 1;
    });
    const catEntries = Object.entries(catCounts).sort((a, b) => b[1] - a[1]);
    if (mixChart) mixChart.destroy();
    mixChart = new Chart(document.getElementById("mixDoughnutChart"), {
      type: "doughnut",
      data: {
        labels: catEntries.map(e => e[0]),
        datasets: [{
          data: catEntries.map(e => e[1]),
          backgroundColor: ["#1d6f70", "#2b6cb0", "#d97706", "#7c3aed", "#15803d", "#dc2626", "#0f3d5e", "#64748b"],
          borderWidth: 1
        }]
      },
      options: { responsive: true, maintainAspectRatio: false, cutout: "60%", plugins: { legend: { position: "bottom", labels: { boxWidth: 10, font: { size: 10 } } } } }
    });

    const snapWrap = document.getElementById("snapshotTableWrap");
    snapWrap.innerHTML = `<table><thead><tr><th>Country</th><th>Value (${yr})</th><th>vs. Mean</th></tr></thead><tbody>` +
      yrRows.map(r => {
        const diff = r[metric] - meanVal;
        return `<tr><td><b>${escapeHtml(r.country_name)}</b> (${escapeHtml(r.country_code)})</td><td>${escapeHtml(fmtMetric(r[metric], meta))}</td><td>${escapeHtml(fmtDelta(diff, meta))}</td></tr>`;
      }).join("") +
      "</tbody></table>";
  }

  function initNoticeFilters() {
    const cats = [...new Set((explorerData.notices || []).map(n => n.unified_category).filter(Boolean))].sort();
    const sel = document.getElementById("noticeCatFilter");
    cats.forEach(c => {
      const opt = document.createElement("option");
      opt.value = c;
      opt.textContent = c;
      sel.appendChild(opt);
    });
    document.getElementById("noticeCountryFilter").addEventListener("change", renderNoticesTable);
    sel.addEventListener("change", renderNoticesTable);
    document.getElementById("noticeReviewOnly").addEventListener("change", renderNoticesTable);
  }

  function renderNoticesTable() {
    const cf = document.getElementById("noticeCountryFilter").value;
    const catf = document.getElementById("noticeCatFilter").value;
    const revOnly = document.getElementById("noticeReviewOnly").checked;
    const rows = (explorerData.notices || []).filter(n =>
      (cf === "ALL" || n.country_code === cf) &&
      (catf === "ALL" || n.unified_category === catf) &&
      (!revOnly || n.needs_human_review)
    );
    const wrap = document.getElementById("noticesTableWrap");
    if (!rows.length) {
      wrap.innerHTML = "<p class='status-line' style='padding:12px;'>No notices match these filters.</p>";
      return;
    }
    wrap.innerHTML = `<table><thead><tr>
      <th>Country</th><th>Notice ID</th><th>English Title</th><th>Category</th>
      <th>Signal</th><th>Conf.</th><th>Evidence Quote</th><th>Status</th>
    </tr></thead><tbody>` +
      rows.map(n => {
        const badge = n.needs_human_review
          ? "<span class='badge-review badge-warn'>Review</span>"
          : "<span class='badge-review badge-ok'>Verified</span>";
        return `<tr>
          <td>${escapeHtml(n.country_code)}</td>
          <td><a href="${escapeHtml(n.source_url)}" target="_blank" rel="noopener">${escapeHtml(n.notice_id)}</a></td>
          <td>${escapeHtml(n.english_title)}</td>
          <td>${escapeHtml(n.unified_category)}</td>
          <td>${escapeHtml(n.green_or_digital_signal)}</td>
          <td>${Number(n.confidence).toFixed(2)}</td>
          <td><code>${escapeHtml(n.evidence_quote)}</code></td>
          <td>${badge}</td>
        </tr>`;
      }).join("") +
      "</tbody></table>";
  }

  function renderInsightPills() {
    const pills = document.getElementById("insightPills");
    pills.innerHTML = "";
    insightsData.forEach((item, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill" + (idx === 0 ? " active" : "");
      const shortQ = item.question.length > 78 ? item.question.slice(0, 75) + "..." : item.question;
      btn.textContent = `Q${idx + 1}: ${shortQ}`;
      btn.addEventListener("click", () => {
        pills.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        renderResult(item);
      });
      pills.appendChild(btn);
    });
  }

  function drawResultChart(columns, rows) {
    const chartCard = document.getElementById("chartCard");
    const metricSelect = document.getElementById("metricSelect");
    const metricSelect2 = document.getElementById("metricSelect2");
    const modeSelect = document.getElementById("vizModeSelect");
    const singleWrap = document.getElementById("singleChartWrap");
    const dualWrap = document.getElementById("dualChartWrap");
    if (!columns.length || !rows.length) {
      chartCard.classList.add("hidden");
      return;
    }
    const numCols = columns.filter(c =>
      c !== "year" && rows.some(r => typeof r[c] === "number" && !Number.isNaN(r[c]))
    );
    if (!numCols.length) {
      chartCard.classList.add("hidden");
      return;
    }

    const preferredLabelCols = ["country_name", "country_code", "region_group", "unified_category"];
    const labelCol = columns.find(c => preferredLabelCols.includes(c))
      || (rows.length > 1 ? columns.find(c => !numCols.includes(c)) : null);

    if (rows.length === 1 && numCols.length >= 2 && modeSelect.value === "delta") {
      modeSelect.value = "grouped";
    }

    metricSelect.innerHTML = "";
    metricSelect2.innerHTML = "";
    numCols.forEach((c, idx) => {
      const opt1 = document.createElement("option");
      opt1.value = c;
      opt1.textContent = prettyColName(c);
      metricSelect.appendChild(opt1);

      const opt2 = document.createElement("option");
      opt2.value = c;
      opt2.textContent = prettyColName(c);
      if (idx === (numCols.length > 1 ? 1 : 0)) opt2.selected = true;
      metricSelect2.appendChild(opt2);
    });
    chartCard.classList.remove("hidden");

    const renderNow = () => {
      const metric = metricSelect.value;
      const metric2 = metricSelect2.value || metric;
      const prettyMetric = prettyColName(metric);
      const prettyMetric2 = prettyColName(metric2);
      const mode = modeSelect.value;
      const labels = rows.map((r, i) => {
        if (!labelCol) return rows.length === 1 ? "Comparison" : `Row ${i + 1}`;
        return r.year ? `${r[labelCol]} (${r.year})` : String(r[labelCol] ?? "");
      });
      const palette = ["#1d6f70", "#2b6cb0", "#d97706", "#7c3aed", "#15803d"];

      if (mode === "dual") {
        singleWrap.classList.add("hidden");
        dualWrap.classList.remove("hidden");
        metricSelect2.classList.remove("hidden");
        document.getElementById("vizSubtitle").textContent =
          `Side-by-side showcase view: ${prettyMetric} vs. ${prettyMetric2} in their exact units`;

        const buildDualPanel = (col, pretty, titleId, subId, canvasId, color, prevChart) => {
          const vals = rows.map(r => Number(r[col] || 0));
          const maxIdx = vals.indexOf(Math.max(...vals));
          const minIdx = vals.indexOf(Math.min(...vals));
          document.getElementById(titleId).textContent = pretty;
          document.getElementById(subId).textContent =
            rows.length > 1
              ? `Peak: ${labels[maxIdx]} (${vals[maxIdx].toLocaleString()}) · Low: ${labels[minIdx]} (${vals[minIdx].toLocaleString()})`
              : `Value: ${vals[0].toLocaleString()}`;
          if (prevChart) prevChart.destroy();
          return new Chart(document.getElementById(canvasId), {
            type: "bar",
            data: {
              labels,
              datasets: [{ label: pretty, data: vals, backgroundColor: color, borderRadius: 6 }]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              animation: { duration: 1100, easing: "easeOutQuart" },
              plugins: { legend: { display: false } },
              scales: { y: { beginAtZero: true } }
            }
          });
        };

        resultChartDual1 = buildDualPanel(metric, prettyMetric, "dualTitle1", "dualSub1", "resultChartDual1", "rgba(29, 111, 112, 0.85)", resultChartDual1);
        resultChartDual2 = buildDualPanel(metric2, prettyMetric2, "dualTitle2", "dualSub2", "resultChartDual2", "rgba(43, 108, 176, 0.85)", resultChartDual2);
        return;
      }

      singleWrap.classList.remove("hidden");
      dualWrap.classList.add("hidden");
      metricSelect2.classList.add("hidden");

      let datasets = [];

      if (mode === "delta") {
        const vals = rows.map(r => Number(r[metric] || 0));
        const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
        const deltas = vals.map(v => Number((v - mean).toFixed(2)));
        document.getElementById("vizSubtitle").textContent = `Difference vs. Mean (${mean.toFixed(2)}) for ${prettyMetric}`;
        datasets = [{
          label: `${prettyMetric} (vs. mean)`,
          data: deltas,
          _rawVals: vals,
          backgroundColor: deltas.map(d => d >= 0 ? "rgba(29, 111, 112, 0.85)" : "rgba(217, 119, 6, 0.82)"),
          borderRadius: 6
        }];
      } else if (mode === "grouped") {
        const topCols = numCols.slice(0, 3);
        const prettyList = topCols.map(prettyColName).join(" vs. ");
        document.getElementById("vizSubtitle").textContent = `Business view: each bar is scaled 0–100% of the highest country so different units (${prettyList}) fit on one chart. Hover any bar for the exact number.`;
        datasets = topCols.map((col, idx) => {
          const rawVals = rows.map(r => Number(r[col] || 0));
          const maxVal = Math.max(...rawVals.map(v => Math.abs(v)), 1);
          return {
            label: prettyColName(col),
            data: rawVals.map(v => Number(((v / maxVal) * 100).toFixed(1))),
            _rawVals: rawVals,
            backgroundColor: palette[idx % palette.length],
            borderRadius: 5
          };
        });
      } else {
        const rawVals = rows.map(r => Number(r[metric] || 0));
        document.getElementById("vizSubtitle").textContent = `Actual values for ${prettyMetric}`;
        datasets = [{
          label: prettyMetric,
          data: rawVals,
          _rawVals: rawVals,
          backgroundColor: "rgba(29, 111, 112, 0.82)",
          borderRadius: 6
        }];
      }

      if (resultChart) resultChart.destroy();
      resultChart = new Chart(document.getElementById("resultChart"), {
        type: "bar",
        data: { labels, datasets },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: { duration: 1100, easing: "easeOutQuart" },
          plugins: {
            legend: { position: "top" },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const raw = ctx.dataset._rawVals ? ctx.dataset._rawVals[ctx.dataIndex] : ctx.parsed.y;
                  if (mode === "grouped") {
                    return `${ctx.dataset.label}: ${raw.toLocaleString()} (${ctx.parsed.y}% of peak)`;
                  }
                  if (mode === "delta") {
                    const sign = ctx.parsed.y >= 0 ? "+" : "";
                    return `${ctx.dataset.label}: ${sign}${ctx.parsed.y} (actual: ${raw.toLocaleString()})`;
                  }
                  return `${ctx.dataset.label}: ${raw.toLocaleString()}`;
                }
              }
            }
          },
          scales: {
            y: {
              beginAtZero: mode !== "raw",
              title: {
                display: true,
                text: mode === "grouped" ? "% of Peak Country (0–100%)" : (mode === "delta" ? "Gap vs. Mean" : prettyMetric)
              }
            }
          }
        }
      });
    };

    metricSelect.onchange = renderNow;
    metricSelect2.onchange = renderNow;
    modeSelect.onchange = renderNow;
    document.getElementById("replayAnimBtn").onclick = renderNow;
    renderNow();
  }

  function renderResult(item) {
    currentItem = item;
    document.getElementById("resultSection").classList.remove("hidden");
    document.getElementById("resQuestion").textContent = item.question || "";

    const scoreNorm = Number(item.trust_score_norm ?? (item.trust_score || 0) / 100).toFixed(2);
    const label = String(item.trust_label || "low").toLowerCase();
    const badge = document.getElementById("trustBadge");
    badge.textContent = `Data-trust score: ${scoreNorm} (${label})`;
    badge.className = "trust-badge trust-" + (label === "high" ? "high" : (label === "medium" ? "medium" : "low"));

    const reviewBanner = document.getElementById("reviewBanner");
    const resultContent = document.getElementById("resultContent");
    if (!item.needs_review) {
      reviewBanner.classList.add("hidden");
      resultContent.classList.remove("dimmed");
    } else {
      reviewBanner.classList.remove("hidden", "approved", "rejected");
      document.getElementById("reviewReasons").textContent = (item.trust_reasons || []).join(" · ");
      if (item.approved === true) {
        reviewBanner.classList.add("approved");
        document.getElementById("reviewText").textContent = "Approved by researcher.";
        resultContent.classList.remove("dimmed");
      } else if (item._rejected) {
        reviewBanner.classList.add("rejected");
        document.getElementById("reviewText").textContent = "Rejected by researcher: output withheld.";
        resultContent.classList.add("dimmed");
      } else {
        document.getElementById("reviewText").textContent = `Weak data-trust (${scoreNorm}). Approve or reject:`;
        resultContent.classList.add("dimmed");
      }
    }

    document.getElementById("summaryEn").innerHTML = renderMarkdown(item.answer || "No answer returned.");
    document.getElementById("summaryFi").innerHTML = renderMarkdown(item.answer_fi || "Ei suomenkielistä tiivistelmää.");

    drawResultChart(item.columns || [], item.rows || []);

    const cols = item.columns || [];
    const rows = item.rows || [];
    document.getElementById("tablePanel").innerHTML = (!cols.length || !rows.length)
      ? "<p class='status-line' style='padding:10px;'>No tabular rows returned.</p>"
      : `<table><thead><tr>${cols.map(c => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead><tbody>` +
        rows.map(r => `<tr>${cols.map(c => `<td>${escapeHtml(r[c])}</td>`).join("")}</tr>`).join("") +
        "</tbody></table>";

    document.getElementById("latexCode").textContent = item.latex_table || "% No tabular rows returned.";
    document.getElementById("sqlCode").textContent = (item.sql || "-- No SQL").trim();
    document.getElementById("dataOrigin").textContent = item.data_origin || "";
    document.getElementById("limitations").textContent = item.limitations || "";
    document.getElementById("referencesList").innerHTML = (item.sources || []).map(s => `<li>${escapeHtml(s)}</li>`).join("");
  }

  document.getElementById("toggleGifBtn").addEventListener("click", () => {
    const box = document.getElementById("gifBox");
    box.classList.toggle("hidden");
    document.getElementById("toggleGifBtn").textContent = box.classList.contains("hidden")
      ? "Show Top 5 Video GIF"
      : "Hide Top 5 Video GIF";
  });

  document.getElementById("tabTableBtn").addEventListener("click", () => {
    document.getElementById("tabTableBtn").classList.add("active");
    document.getElementById("tabLatexBtn").classList.remove("active");
    document.getElementById("tablePanel").classList.remove("hidden");
    document.getElementById("latexPanel").classList.add("hidden");
    document.getElementById("copyLatexBtn").classList.add("hidden");
  });

  document.getElementById("tabLatexBtn").addEventListener("click", () => {
    document.getElementById("tabLatexBtn").classList.add("active");
    document.getElementById("tabTableBtn").classList.remove("active");
    document.getElementById("latexPanel").classList.remove("hidden");
    document.getElementById("tablePanel").classList.add("hidden");
    document.getElementById("copyLatexBtn").classList.remove("hidden");
  });

  document.getElementById("copyLatexBtn").addEventListener("click", async () => {
    if (!currentItem || !currentItem.latex_table) return;
    await navigator.clipboard.writeText(currentItem.latex_table);
    const btn = document.getElementById("copyLatexBtn");
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = "Copy LaTeX"; }, 1500);
  });

  document.getElementById("approveBtn").addEventListener("click", () => {
    if (!currentItem) return;
    currentItem.approved = true;
    currentItem._rejected = false;
    renderResult(currentItem);
  });

  document.getElementById("rejectBtn").addEventListener("click", () => {
    if (!currentItem) return;
    currentItem.approved = false;
    currentItem._rejected = true;
    renderResult(currentItem);
  });

  document.getElementById("askForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const q = document.getElementById("questionInput").value.trim();
    const provider = document.getElementById("providerSelect").value;
    if (!q) return;
    const btn = document.getElementById("askBtn");
    const status = document.getElementById("askStatus");
    const errBox = document.getElementById("askError");
    btn.disabled = true;
    errBox.classList.add("hidden");
    status.textContent = "Running DuckDB TabularAgent + bilingual summary...";
    status.classList.remove("hidden");
    try {
      const resp = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, provider })
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || "Request failed");
      document.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
      renderResult(data);
      status.classList.add("hidden");
    } catch (err) {
      status.classList.add("hidden");
      errBox.textContent = `Error: ${err.message}`;
      errBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
    }
  });

  document.querySelectorAll("aside .nav a").forEach(link => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      document.querySelectorAll("aside .nav a").forEach(a => a.classList.remove("active"));
      link.classList.add("active");
      const target = document.querySelector(link.getAttribute("href"));
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  initDashboard();
</script>
</body>
</html>
"""
