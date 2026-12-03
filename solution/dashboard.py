#!/usr/bin/env python3
"""
Starlette + Uvicorn web dashboard for EU Cross-Sector Open Data Intelligence.

Serves:
  - GET  /                         Single-page interactive UI
  - GET  /api/insights             Pre-computed Top 5 insights from sample-outputs/benchmark_qa.json
  - POST /api/ask                  Live TabularAgent Q&A over macro + notices with trust scoring & FI summary
  - GET  /api/pdf                  Download sample-outputs/benchmark_brief.pdf
  - GET  /assets/demo_showcase.gif Serve sample-outputs/demo_showcase.gif
"""

from __future__ import annotations

import argparse
import csv
import json
from typing import Any

import uvicorn
from dotenv import load_dotenv
from gaik.software_components.llm import get_llm_config
from gaik.software_components.tabular_agent import TabularAgent
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Route

try:
    from solution import benchmark as bm
except ImportError:
    import benchmark as bm

DATA_ORIGIN_TEXT = (
    "Normalized open data from Eurostat (demo_pjan, gov_10a_exp, nama_10_pc, une_rt_a, "
    "ilc_peps01n, nrg_ind_ren, rd_e_gerdtot), World Bank WGI, and TED Search API v3 "
    "(cached locally in context-data/ and sample-outputs/)."
)
LIMITATIONS_TEXT = (
    "Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); "
    "AI-enriched TED procurement notices cover 15 recent notices per country (90 total)."
)
EXTRA_INSTRUCTIONS = (
    "Table `macro` has country_code in ('FIN','SWE','EST','DEU','NLD','FRA') "
    "and years 2015 through 2024 (10 years). "
    "Use `macro` for annual healthcare procurement counts (`ted_healthcare_notice_count`, "
    "`ted_healthcare_notices_per_million`, `ted_healthcare_notices_per_100k_65plus`), "
    "age structure (`pop_65_plus_pct`), and health expenditure (`gov_health_exp_per_capita_eur`, "
    "`gov_exp_health_pct_gdp`). "
    "Table `notices` contains 90 AI-enriched 2024 TED procurement notices; join on `country_code` "
    "when combining macro indicators with individual notice details."
)


def _enrich_item_for_ui(item: dict[str, Any]) -> dict[str, Any]:
    """Attach LaTeX table, data origin, and limitations metadata to a serialized Q&A item."""
    enriched = dict(item)
    columns = enriched.get("columns") or []
    rows = enriched.get("rows") or []
    if "latex_table" not in enriched:
        enriched["latex_table"] = bm._format_latex_table(
            columns,
            rows,
            caption=str(enriched.get("question", "EU Cross-Sector Benchmarking Results"))[:90],
        )
    enriched.setdefault("data_origin", DATA_ORIGIN_TEXT)
    enriched.setdefault("limitations", LIMITATIONS_TEXT)
    return enriched


def _run_live_question(question: str, provider: str) -> dict[str, Any]:
    """Execute a live TabularAgent query with trust scoring, Finnish summary, and LaTeX formatting."""
    load_dotenv(bm.PROJECT_DIR / ".env")

    if not bm.MACRO_CSV.exists():
        raise FileNotFoundError(f"Missing macro dataset: {bm.MACRO_CSV}")
    if not bm.ENRICHED_CSV.exists():
        raise FileNotFoundError(f"Missing enriched TED dataset: {bm.ENRICHED_CSV}")

    config = get_llm_config(provider)
    notices_review_share = bm._get_notices_review_share()
    tables = {
        "macro": bm.MACRO_CSV,
        "notices": bm.ENRICHED_CSV,
    }

    with TabularAgent(
        tables,
        config=config,
        extra_instructions=EXTRA_INSTRUCTIONS,
        temperature=0.0,
    ) as agent:
        res = agent.ask(question)

    trust = bm._compute_data_trust(res, notices_review_share)
    answer_fi = bm._translate_to_finnish(res.answer, config)
    item = bm._serialize_answer(
        res,
        trust=trust,
        answer_fi=answer_fi,
        approved=not trust["needs_review"],
    )
    return _enrich_item_for_ui(item)


async def homepage(_request: Request) -> HTMLResponse:
    """Serve the single-page EU Cross-Sector Open Data Intelligence dashboard."""
    return HTMLResponse(DASHBOARD_HTML)


async def get_insights(_request: Request) -> JSONResponse:
    """Return pre-computed Top 5 benchmark insights and asset availability."""
    qa_path = bm.OUTPUT_DIR / "benchmark_qa.json"
    gif_path = bm.OUTPUT_DIR / "demo_showcase.gif"
    pdf_path = bm.OUTPUT_DIR / "benchmark_brief.pdf"

    if qa_path.exists():
        payload = json.loads(qa_path.read_text(encoding="utf-8"))
        results = [_enrich_item_for_ui(item) for item in payload.get("results", [])]
        return JSONResponse(
            {
                "generated_at": payload.get("generated_at", ""),
                "provider": payload.get("provider", "openai"),
                "results": results,
                "has_demo_gif": gif_path.exists(),
                "has_pdf": pdf_path.exists(),
            }
        )

    fallback_results = [
        {
            "question": q,
            "answer": "Pre-computed insights not found. Click 'Ask Benchmarking Agent' to run live.",
            "answer_fi": "",
            "columns": [],
            "rows": [],
            "sql": "",
            "trust_score": 0,
            "trust_score_norm": 0.0,
            "trust_label": "LOW",
            "needs_review": True,
            "trust_reasons": ["Pre-computed benchmark_qa.json not found"],
            "approved": False,
            "sources": [],
            "latex_table": "% No tabular rows returned.",
            "data_origin": DATA_ORIGIN_TEXT,
            "limitations": LIMITATIONS_TEXT,
        }
        for q in bm.BENCHMARK_QUESTIONS
    ]
    return JSONResponse(
        {
            "generated_at": "",
            "provider": "openai",
            "results": fallback_results,
            "has_demo_gif": gif_path.exists(),
            "has_pdf": pdf_path.exists(),
        }
    )


async def ask_agent(request: Request) -> JSONResponse:
    """Run a live question through TabularAgent and return trust-scored bilingual output."""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON request body."}, status_code=400)

    question = str(body.get("question", "")).strip()
    provider = str(body.get("provider", "openai")).strip().lower()
    if not question:
        return JSONResponse({"error": "Question must not be empty."}, status_code=400)
    if provider not in {"openai", "aitta"}:
        return JSONResponse(
            {"error": "Provider must be 'openai' or 'aitta'."}, status_code=400
        )

    try:
        item = await run_in_threadpool(_run_live_question, question, provider)
        return JSONResponse(item)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)


async def download_pdf(_request: Request) -> FileResponse | JSONResponse:
    """Serve the exported benchmark_brief.pdf file."""
    pdf_path = bm.OUTPUT_DIR / "benchmark_brief.pdf"
    if not pdf_path.exists():
        return JSONResponse({"error": "benchmark_brief.pdf not found."}, status_code=404)
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename="benchmark_brief.pdf",
    )


async def serve_demo_gif(_request: Request) -> FileResponse | JSONResponse:
    """Serve the animated demo_showcase.gif asset."""
    gif_path = bm.OUTPUT_DIR / "demo_showcase.gif"
    if not gif_path.exists():
        return JSONResponse({"error": "demo_showcase.gif not found."}, status_code=404)
    return FileResponse(path=gif_path, media_type="image/gif")


async def get_explorer_data(_request: Request) -> JSONResponse:
    """Return full 2015-2024 macro indicators and AI-enriched TED notices for interactive filtering."""
    macro_rows: list[dict[str, Any]] = []
    if bm.MACRO_CSV.exists():
        with bm.MACRO_CSV.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                parsed: dict[str, Any] = {}
                for k, v in row.items():
                    if k in {"country_code", "country_name", "source_datasets"}:
                        parsed[k] = v
                    elif k == "year":
                        parsed[k] = int(v) if v else None
                    elif v == "" or v is None:
                        parsed[k] = None
                    else:
                        try:
                            parsed[k] = float(v)
                        except ValueError:
                            parsed[k] = v
                macro_rows.append(parsed)

    notice_rows: list[dict[str, Any]] = []
    if bm.ENRICHED_CSV.exists():
        with bm.ENRICHED_CSV.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                notice_rows.append(
                    {
                        "notice_id": row.get("notice_id", ""),
                        "country_code": row.get("country_code", ""),
                        "publication_date": row.get("publication_date", ""),
                        "english_title": row.get("english_title", ""),
                        "unified_category": row.get("unified_category", ""),
                        "buyer_type": row.get("buyer_type", ""),
                        "green_or_digital_signal": row.get("green_or_digital_signal", "None"),
                        "confidence": float(row["confidence"]) if row.get("confidence") else 0.0,
                        "evidence_quote": row.get("evidence_quote", ""),
                        "needs_human_review": str(row.get("needs_human_review", "")).lower() == "true",
                        "source_url": row.get("source_url", ""),
                    }
                )

    return JSONResponse({"macro": macro_rows, "notices": notice_rows})


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>EU Cross-Sector Open Data Intelligence | GAIK Toolkit</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --bg: #f4f7fb;
      --surface: #ffffff;
      --surface-alt: #f8fafc;
      --border: #dbe3ee;
      --navy: #0f3d5e;
      --navy-dark: #0a2a42;
      --accent: #1d6fa5;
      --accent-soft: #e8f2fa;
      --text: #172536;
      --muted: #5a6b7e;
      --high-bg: #e6f6ec;
      --high-fg: #136f3a;
      --med-bg: #fff5db;
      --med-fg: #925b00;
      --low-bg: #fdeaea;
      --low-fg: #a12020;
      --radius: 12px;
      --shadow: 0 4px 16px rgba(15, 61, 94, 0.06);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      overflow-x: hidden;
    }
    .container > *, .card, .grid-2 > *, .meta-grid > *, .summary-card, .result-header {
      min-width: 0;
    }
    .nav-tabs {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    .nav-tab {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--navy);
      padding: 9px 18px;
      border-radius: 8px;
      font-size: 0.92rem;
      font-weight: 600;
      cursor: pointer;
    }
    .nav-tab.active {
      background: var(--navy);
      color: #ffffff;
      border-color: var(--navy);
    }
    .summary-body table, .md-table {
      width: 100%;
      border-collapse: collapse;
      margin: 10px 0;
      font-size: 0.84rem;
      display: block;
      overflow-x: auto;
    }
    .summary-body th, .summary-body td, .md-table th, .md-table td {
      border: 1px solid var(--border);
      padding: 6px 8px;
      text-align: left;
      white-space: nowrap;
    }
    .summary-body th, .md-table th {
      background: #edf3f8;
      color: var(--navy);
      font-weight: 700;
    }
    .summary-body p { margin: 0 0 8px 0; }
    .summary-body p:last-child { margin-bottom: 0; }
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin: 14px 0;
    }
    .kpi-card {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 14px 16px;
    }
    .kpi-label { font-size: 0.8rem; color: var(--muted); font-weight: 600; text-transform: uppercase; }
    .kpi-val { font-size: 1.35rem; font-weight: 700; color: var(--navy); margin-top: 4px; }
    .kpi-sub { font-size: 0.82rem; color: var(--muted); margin-top: 2px; }
    .explorer-controls {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      margin-bottom: 12px;
    }
    .country-chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip-label {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 5px 10px;
      border: 1px solid var(--border);
      border-radius: 999px;
      background: var(--surface-alt);
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
    }
    .badge-review {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 700;
    }
    .badge-warn { background: var(--warn-bg); color: var(--warn-text); }
    .badge-ok { background: var(--ok-bg); color: var(--ok-text); }
    @media (max-width: 780px) { .kpi-grid { grid-template-columns: 1fr; } }
    .header {
      background: linear-gradient(135deg, var(--navy-dark), var(--navy));
      color: #ffffff;
      padding: 24px 32px;
      border-bottom: 3px solid #2b82bd;
    }
    .header-inner {
      max-width: 1240px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .header h1 {
      margin: 0 0 4px 0;
      font-size: 1.55rem;
      font-weight: 700;
      letter-spacing: -0.01em;
    }
    .header p {
      margin: 0;
      color: #cfe3f4;
      font-size: 0.95rem;
    }
    .btn-pdf {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: #ffffff;
      color: var(--navy-dark);
      text-decoration: none;
      font-weight: 600;
      font-size: 0.9rem;
      padding: 10px 16px;
      border-radius: 8px;
      transition: background 0.15s ease;
    }
    .btn-pdf:hover { background: #e8f2fa; }

    .container {
      max-width: 1240px;
      margin: 24px auto 48px;
      padding: 0 20px;
      display: grid;
      gap: 20px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 20px 24px;
    }
    .card-title {
      margin: 0 0 12px 0;
      font-size: 1.05rem;
      font-weight: 700;
      color: var(--navy);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .pill-list {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }
    .pill {
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 0.86rem;
      cursor: pointer;
      text-align: left;
      transition: all 0.15s ease;
      max-width: 100%;
    }
    .pill:hover {
      border-color: var(--accent);
      background: var(--accent-soft);
    }
    .pill.active {
      background: var(--navy);
      color: #ffffff;
      border-color: var(--navy);
    }

    .showcase-toggle {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      color: var(--navy);
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
    }
    .showcase-body {
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      text-align: center;
    }
    .showcase-body img {
      max-width: 100%;
      max-height: 460px;
      border-radius: 8px;
      border: 1px solid var(--border);
    }
    .hidden { display: none !important; }

    .ask-form {
      display: grid;
      grid-template-columns: 1fr auto auto;
      gap: 10px;
      align-items: stretch;
    }
    @media (max-width: 780px) {
      .ask-form { grid-template-columns: 1fr; }
    }
    .ask-input {
      width: 100%;
      padding: 11px 14px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
      font-family: inherit;
    }
    .ask-input:focus {
      outline: 2px solid var(--accent);
      border-color: var(--accent);
    }
    .provider-select {
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--surface);
      font-size: 0.92rem;
      color: var(--text);
    }
    .btn-primary {
      background: var(--navy);
      color: #ffffff;
      border: none;
      border-radius: 8px;
      padding: 11px 18px;
      font-size: 0.94rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    .btn-primary:hover:not(:disabled) { background: var(--accent); }
    .btn-primary:disabled { opacity: 0.6; cursor: wait; }

    .status-line {
      margin-top: 10px;
      font-size: 0.88rem;
      color: var(--muted);
    }
    .error-box {
      margin-top: 10px;
      padding: 10px 14px;
      background: var(--low-bg);
      color: var(--low-fg);
      border: 1px solid #f5c2c2;
      border-radius: 8px;
      font-size: 0.9rem;
    }

    .result-header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .result-question {
      margin: 0;
      font-size: 1.15rem;
      color: var(--navy-dark);
      flex: 1;
      min-width: 240px;
    }
    .trust-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      font-weight: 700;
      font-size: 0.86rem;
    }
    .trust-high { background: var(--high-bg); color: var(--high-fg); }
    .trust-medium { background: var(--med-bg); color: var(--med-fg); }
    .trust-low { background: var(--low-bg); color: var(--low-fg); }

    .review-banner {
      background: var(--med-bg);
      border: 1px solid #f0d080;
      color: #5e3b00;
      border-radius: 10px;
      padding: 14px 16px;
      margin-bottom: 16px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .review-banner.approved {
      background: var(--high-bg);
      border-color: #a9dfbf;
      color: var(--high-fg);
    }
    .review-banner.rejected {
      background: var(--low-bg);
      border-color: #f5b7b1;
      color: var(--low-fg);
    }
    .review-actions { display: flex; gap: 8px; }
    .btn-approve {
      background: #136f3a; color: #fff; border: none; border-radius: 6px;
      padding: 7px 14px; font-weight: 600; cursor: pointer;
    }
    .btn-reject {
      background: #a12020; color: #fff; border: none; border-radius: 6px;
      padding: 7px 14px; font-weight: 600; cursor: pointer;
    }

    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 18px;
    }
    @media (max-width: 860px) {
      .grid-2 { grid-template-columns: 1fr; }
    }
    .summary-card {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
    }
    .summary-card h3 {
      margin: 0 0 8px 0;
      font-size: 0.94rem;
      color: var(--navy);
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }
    .summary-body { font-size: 0.93rem; white-space: pre-wrap; }

    .chart-card {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      margin-bottom: 18px;
    }
    .chart-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 10px;
    }
    .chart-wrap {
      position: relative;
      height: 300px;
      width: 100%;
    }

    .tabs {
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid var(--border);
      margin-bottom: 12px;
      gap: 10px;
    }
    .tab-buttons { display: flex; gap: 6px; }
    .tab-btn {
      background: transparent;
      border: none;
      border-bottom: 2px solid transparent;
      padding: 8px 14px;
      font-weight: 600;
      font-size: 0.9rem;
      color: var(--muted);
      cursor: pointer;
    }
    .tab-btn.active {
      color: var(--navy);
      border-bottom-color: var(--navy);
    }
    .btn-copy {
      background: var(--accent-soft);
      color: var(--navy);
      border: 1px solid #c2dcf0;
      border-radius: 6px;
      padding: 6px 12px;
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
    }

    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }
    th, td {
      border: 1px solid var(--border);
      padding: 8px 10px;
      text-align: left;
    }
    th {
      background: #edf3f9;
      color: var(--navy-dark);
      font-weight: 600;
    }
    tr:nth-child(even) td { background: #fafcff; }
    pre.code-block {
      background: #0f172a;
      color: #e2e8f0;
      padding: 14px;
      border-radius: 8px;
      overflow-x: auto;
      font-size: 0.83rem;
      margin: 0;
      white-space: pre-wrap;
    }

    .meta-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-top: 18px;
    }
    @media (max-width: 860px) {
      .meta-grid { grid-template-columns: 1fr; }
    }
    .meta-box {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      font-size: 0.87rem;
    }
    .meta-box h4 {
      margin: 0 0 6px 0;
      color: var(--navy);
      font-size: 0.9rem;
    }
    .meta-box ol, .meta-box ul {
      margin: 0;
      padding-left: 18px;
    }
    .dimmed { opacity: 0.55; }
  </style>
</head>
<body>
  <header class="header">
    <div class="header-inner">
      <div>
        <h1>EU Cross-Sector Open Data Intelligence</h1>
        <p>7 Sectors &middot; 6 Countries &middot; 2015-2024 &middot; GAIK Toolkit</p>
      </div>
      <a class="btn-pdf" href="/api/pdf" download="benchmark_brief.pdf">
        Download benchmark_brief.pdf
      </a>
    </div>
  </header>

  <main class="container">
    <div class="nav-tabs">
      <button id="navQaBtn" class="nav-tab active" type="button">Live Q&amp;A &amp; Top 5 Insights</button>
      <button id="navExplorerBtn" class="nav-tab" type="button">Interactive Data Explorer (2015-2024)</button>
    </div>

    <div id="qaView" style="display:grid; gap:20px; min-width:0;">
    <section class="card">
      <div class="card-title">
        <span>Top 5 Insights &amp; Showcase</span>
        <button id="toggleShowcaseBtn" class="showcase-toggle" type="button">
          Show Top 5 Animated Showcase
        </button>
      </div>
      <div id="insightPills" class="pill-list"></div>
      <div id="showcaseBody" class="showcase-body hidden">
        <img
          id="showcaseImg"
          src="/assets/demo_showcase.gif"
          alt="Top 5 EU Open Data Animated Showcase"
          onerror="this.classList.add('hidden'); document.getElementById('showcaseMissing').classList.remove('hidden');"
        />
        <p id="showcaseMissing" class="status-line hidden">
          Animated showcase GIF (<code>sample-outputs/demo_showcase.gif</code>) is not yet available.
        </p>
      </div>
    </section>

    <section class="card">
      <h2 class="card-title">Interactive Live Q&amp;A (DuckDB TabularAgent)</h2>
      <form id="askForm" class="ask-form">
        <input
          id="questionInput"
          class="ask-input"
          type="text"
          placeholder="Ask a cross-sector question over macro indicators and enriched TED notices..."
          required
        />
        <select id="providerSelect" class="provider-select" aria-label="LLM Provider">
          <option value="openai" selected>openai</option>
          <option value="aitta">aitta</option>
        </select>
        <button id="askBtn" class="btn-primary" type="submit">Ask Benchmarking Agent</button>
      </form>
      <div id="askStatus" class="status-line hidden"></div>
      <div id="askError" class="error-box hidden"></div>
    </section>

    <section id="resultSection" class="card hidden">
      <div class="result-header">
        <h2 id="resQuestion" class="result-question"></h2>
        <span id="trustBadge" class="trust-badge"></span>
      </div>

      <div id="reviewBanner" class="review-banner hidden">
        <div>
          <strong>Researcher Review Gate:</strong>
          <span id="reviewText"></span>
          <div id="reviewReasons" style="font-size:0.84rem; margin-top:4px;"></div>
        </div>
        <div id="reviewButtons" class="review-actions">
          <button id="approveBtn" class="btn-approve" type="button">Approve</button>
          <button id="rejectBtn" class="btn-reject" type="button">Reject</button>
        </div>
      </div>

      <div id="resultContent">
        <div class="grid-2">
          <div class="summary-card">
            <h3>Summary (EN)</h3>
            <div id="summaryEn" class="summary-body"></div>
          </div>
          <div class="summary-card">
            <h3>Tiivistelm&auml; (FI)</h3>
            <div id="summaryFi" class="summary-body"></div>
          </div>
        </div>

        <div id="chartCard" class="chart-card hidden">
          <div class="chart-controls">
            <strong style="color:var(--navy); font-size:0.94rem;">Data Visualization</strong>
            <select id="metricSelect" class="provider-select" aria-label="Chart Metric"></select>
          </div>
          <div class="chart-wrap">
            <canvas id="resultChart"></canvas>
          </div>
        </div>

        <div class="tabs">
          <div class="tab-buttons">
            <button id="tabTableBtn" class="tab-btn active" type="button">Comparison Table</button>
            <button id="tabLatexBtn" class="tab-btn" type="button">LaTeX Table</button>
          </div>
          <button id="copyLatexBtn" class="btn-copy hidden" type="button">Copy LaTeX</button>
        </div>

        <div id="tablePanel" class="table-wrap"></div>
        <div id="latexPanel" class="hidden">
          <pre id="latexCode" class="code-block"></pre>
        </div>

        <div class="meta-grid">
          <div class="meta-box">
            <h4>Query Used (SQL)</h4>
            <pre id="sqlCode" class="code-block"></pre>
          </div>
          <div class="meta-box">
            <h4>Data Origin &amp; Limitations</h4>
            <p style="margin:0 0 8px 0;"><strong>Origin:</strong> <span id="dataOrigin"></span></p>
            <p style="margin:0;"><strong>Limitations:</strong> <span id="limitations"></span></p>
          </div>
        </div>

        <div class="meta-box" style="margin-top:16px;">
          <h4>Numbered References</h4>
          <ol id="referencesList"></ol>
        </div>
      </div>
    </section>
    </div>

    <div id="explorerView" class="hidden" style="display:grid; gap:20px; min-width:0;">
      <section class="card">
        <div class="card-title">
          <span>Interactive 7-Sector EU Explorer (2015-2024)</span>
        </div>
        <div class="explorer-controls">
          <select id="expMetricSelect" class="provider-select" aria-label="Explorer Metric">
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
          <select id="expYearSelect" class="provider-select" aria-label="KPI Year">
            <option value="2024" selected>KPI Year: 2024</option>
            <option value="2023">KPI Year: 2023</option>
            <option value="2022">KPI Year: 2022</option>
            <option value="2021">KPI Year: 2021</option>
            <option value="2020">KPI Year: 2020</option>
            <option value="2015">KPI Year: 2015</option>
          </select>
          <div id="expCountries" class="country-chips"></div>
        </div>
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Top Country (Selected Year)</div>
            <div id="kpiTopVal" class="kpi-val">-</div>
            <div id="kpiTopSub" class="kpi-sub">-</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Selected Countries Mean</div>
            <div id="kpiAvgVal" class="kpi-val">-</div>
            <div id="kpiAvgSub" class="kpi-sub">-</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">2015 to 2024 Trend (Mean)</div>
            <div id="kpiTrendVal" class="kpi-val">-</div>
            <div id="kpiTrendSub" class="kpi-sub">10-year change</div>
          </div>
        </div>
        <div class="chart-wrap" style="height:300px;">
          <canvas id="explorerChart"></canvas>
        </div>
      </section>

      <section class="card">
        <div class="card-title">
          <span>AI-Enriched TED Procurement Notices (90 Notices &amp; Human Review Queue)</span>
        </div>
        <div class="explorer-controls">
          <select id="noticeCountryFilter" class="provider-select">
            <option value="ALL">All Countries</option>
            <option value="FIN">FIN</option>
            <option value="SWE">SWE</option>
            <option value="EST">EST</option>
            <option value="DEU">DEU</option>
            <option value="NLD">NLD</option>
            <option value="FRA">FRA</option>
          </select>
          <select id="noticeCatFilter" class="provider-select">
            <option value="ALL">All Categories</option>
          </select>
          <label class="chip-label">
            <input type="checkbox" id="noticeReviewOnly" /> Flagged for Human Review Only
          </label>
        </div>
        <div id="noticesTableWrap" class="table-wrap"></div>
      </section>
    </div>
  </main>

  <script>
    let insightsData = [];
    let currentItem = null;
    let chartInstance = null;

    const pillListEl = document.getElementById("insightPills");
    const showcaseBtn = document.getElementById("toggleShowcaseBtn");
    const showcaseBody = document.getElementById("showcaseBody");
    const askForm = document.getElementById("askForm");
    const questionInput = document.getElementById("questionInput");
    const providerSelect = document.getElementById("providerSelect");
    const askBtn = document.getElementById("askBtn");
    const askStatus = document.getElementById("askStatus");
    const askError = document.getElementById("askError");
    const resultSection = document.getElementById("resultSection");
    const resultContent = document.getElementById("resultContent");
    const metricSelect = document.getElementById("metricSelect");
    const tabTableBtn = document.getElementById("tabTableBtn");
    const tabLatexBtn = document.getElementById("tabLatexBtn");
    const tablePanel = document.getElementById("tablePanel");
    const latexPanel = document.getElementById("latexPanel");
    const copyLatexBtn = document.getElementById("copyLatexBtn");
    const reviewBanner = document.getElementById("reviewBanner");
    const reviewButtons = document.getElementById("reviewButtons");
    const approveBtn = document.getElementById("approveBtn");
    const rejectBtn = document.getElementById("rejectBtn");

    showcaseBtn.addEventListener("click", () => {
      const hidden = showcaseBody.classList.toggle("hidden");
      showcaseBtn.textContent = hidden
        ? "Show Top 5 Animated Showcase"
        : "Hide Top 5 Animated Showcase";
    });

    tabTableBtn.addEventListener("click", () => {
      tabTableBtn.classList.add("active");
      tabLatexBtn.classList.remove("active");
      tablePanel.classList.remove("hidden");
      latexPanel.classList.add("hidden");
      copyLatexBtn.classList.add("hidden");
    });

    tabLatexBtn.addEventListener("click", () => {
      tabLatexBtn.classList.add("active");
      tabTableBtn.classList.remove("active");
      latexPanel.classList.remove("hidden");
      tablePanel.classList.add("hidden");
      copyLatexBtn.classList.remove("hidden");
    });

    copyLatexBtn.addEventListener("click", async () => {
      if (!currentItem || !currentItem.latex_table) return;
      try {
        await navigator.clipboard.writeText(currentItem.latex_table);
        copyLatexBtn.textContent = "Copied!";
        setTimeout(() => { copyLatexBtn.textContent = "Copy LaTeX"; }, 1800);
      } catch {
        copyLatexBtn.textContent = "Copy failed";
      }
    });

    approveBtn.addEventListener("click", () => {
      if (!currentItem) return;
      currentItem._explicitlyRejected = false;
      currentItem.approved = true;
      updateReviewBanner(currentItem);
    });

    rejectBtn.addEventListener("click", () => {
      if (!currentItem) return;
      currentItem._explicitlyRejected = true;
      currentItem.approved = false;
      updateReviewBanner(currentItem);
    });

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
        if (line.trim() === "") {
          i++;
          continue;
        }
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

    function updateReviewBanner(item) {
      if (!item.needs_review) {
        reviewBanner.classList.add("hidden");
        resultContent.classList.remove("dimmed");
        return;
      }
      reviewBanner.classList.remove("hidden", "approved", "rejected");
      const reasons = (item.trust_reasons || []).join(" · ");
      document.getElementById("reviewReasons").textContent = reasons;

      if (item.approved === true) {
        reviewBanner.classList.add("approved");
        document.getElementById("reviewText").textContent =
          "Approved by researcher after weak-trust review.";
        reviewButtons.classList.add("hidden");
        resultContent.classList.remove("dimmed");
      } else if (item.approved === false && item._explicitlyRejected) {
        reviewBanner.classList.add("rejected");
        document.getElementById("reviewText").textContent =
          "Rejected by researcher. Output flagged as unverified.";
        reviewButtons.classList.remove("hidden");
        resultContent.classList.add("dimmed");
      } else {
        document.getElementById("reviewText").textContent =
          "Trust score is below 0.80. Please approve or reject before citing.";
        reviewButtons.classList.remove("hidden");
        resultContent.classList.remove("dimmed");
      }
    }

    function renderTable(columns, rows) {
      if (!columns || !columns.length || !rows || !rows.length) {
        tablePanel.innerHTML = "<p class='status-line'>No tabular rows returned.</p>";
        return;
      }
      const head = columns.map(c => `<th>${escapeHtml(c)}</th>`).join("");
      const body = rows.slice(0, 25).map(r => {
        const cells = columns.map(c => `<td>${escapeHtml(r[c])}</td>`).join("");
        return `<tr>${cells}</tr>`;
      }).join("");
      tablePanel.innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
    }

    function detectChartColumns(columns, rows) {
      if (!columns || !columns.length || !rows || !rows.length) return { labelCol: null, numCols: [] };
      const numCols = [];
      let labelCol = null;
      for (const col of columns) {
        const vals = rows.map(r => r[col]).filter(v => v !== null && v !== undefined && v !== "");
        const allNumeric = vals.length > 0 && vals.every(v => typeof v === "number" || (!isNaN(Number(v)) && String(v).trim() !== ""));
        if (allNumeric && col.toLowerCase() !== "year") {
          numCols.push(col);
        } else if (!labelCol) {
          labelCol = col;
        }
      }
      if (!labelCol) labelCol = columns[0];
      return { labelCol, numCols };
    }

    function renderChart(columns, rows) {
      const chartCard = document.getElementById("chartCard");
      const { labelCol, numCols } = detectChartColumns(columns, rows);

      if (!labelCol || numCols.length === 0) {
        chartCard.classList.add("hidden");
        if (chartInstance) {
          chartInstance.destroy();
          chartInstance = null;
        }
        return;
      }

      chartCard.classList.remove("hidden");
      metricSelect.innerHTML = numCols
        .map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`)
        .join("");

      const draw = (metricCol) => {
        const ctx = document.getElementById("resultChart").getContext("2d");
        if (chartInstance) chartInstance.destroy();
        const labels = rows.slice(0, 20).map(r => String(r[labelCol] ?? ""));
        const dataVals = rows.slice(0, 20).map(r => Number(r[metricCol] ?? 0));
        const chartType = labelCol.toLowerCase().includes("year") ? "line" : "bar";

        chartInstance = new Chart(ctx, {
          type: chartType,
          data: {
            labels,
            datasets: [{
              label: metricCol,
              data: dataVals,
              backgroundColor: chartType === "bar" ? "rgba(29, 111, 165, 0.78)" : "rgba(29, 111, 165, 0.18)",
              borderColor: "#0f3d5e",
              borderWidth: 2,
              tension: 0.25,
              fill: chartType === "line",
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true } },
            scales: { y: { beginAtZero: false } }
          }
        });
      };

      metricSelect.onchange = () => draw(metricSelect.value);
      draw(numCols[0]);
    }

    function renderResult(item) {
      currentItem = item;
      resultSection.classList.remove("hidden");
      document.getElementById("resQuestion").textContent = item.question || "";

      const scoreNorm = Number(item.trust_score_norm ?? (item.trust_score || 0) / 100).toFixed(2);
      const label = String(item.trust_label || "low").toLowerCase();
      const badge = document.getElementById("trustBadge");
      badge.textContent = `Data-trust score: ${scoreNorm} (${label})`;
      badge.className = "trust-badge trust-" + (label === "high" ? "high" : (label === "medium" ? "medium" : "low"));

      updateReviewBanner(item);

      document.getElementById("summaryEn").innerHTML = renderMarkdown(item.answer || "No answer returned.");
      document.getElementById("summaryFi").innerHTML = renderMarkdown(item.answer_fi || "Ei suomenkielistä tiivistelmää.");

      renderChart(item.columns || [], item.rows || []);
      renderTable(item.columns || [], item.rows || []);

      document.getElementById("latexCode").textContent = item.latex_table || "% No tabular rows returned.";
      document.getElementById("sqlCode").textContent = (item.sql || "-- No SQL executed").trim();
      document.getElementById("dataOrigin").textContent = item.data_origin || "";
      document.getElementById("limitations").textContent = item.limitations || "";

      const refsList = document.getElementById("referencesList");
      const sources = item.sources || [];
      refsList.innerHTML = sources.length
        ? sources.map(s => `<li>${escapeHtml(s)}</li>`).join("")
        : "<li>No references recorded.</li>";
    }

    async function loadInsights() {
      try {
        const resp = await fetch("/api/insights");
        const data = await resp.json();
        insightsData = data.results || [];
        pillListEl.innerHTML = "";
        insightsData.forEach((item, idx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "pill" + (idx === 0 ? " active" : "");
          const shortQ = item.question.length > 88 ? item.question.slice(0, 85) + "..." : item.question;
          btn.textContent = `Q${idx + 1}: ${shortQ}`;
          btn.title = item.question;
          btn.addEventListener("click", () => {
            document.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
            btn.classList.add("active");
            renderResult(item);
          });
          pillListEl.appendChild(btn);
        });
        if (insightsData.length > 0) {
          renderResult(insightsData[0]);
        }
      } catch (err) {
        pillListEl.innerHTML = `<span class="status-line">Failed to load insights: ${escapeHtml(err.message)}</span>`;
      }
    }

    askForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const question = questionInput.value.trim();
      if (!question) return;

      askBtn.disabled = true;
      askError.classList.add("hidden");
      askStatus.textContent = "Querying DuckDB via TabularAgent and generating bilingual summary...";
      askStatus.classList.remove("hidden");

      try {
        const resp = await fetch("/api/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question, provider: providerSelect.value }),
        });
        const data = await resp.json();
        if (!resp.ok) {
          throw new Error(data.error || `HTTP ${resp.status}`);
        }
        document.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
        renderResult(data);
        askStatus.classList.add("hidden");
      } catch (err) {
        askStatus.classList.add("hidden");
        askError.textContent = `Error: ${err.message}`;
        askError.classList.remove("hidden");
      } finally {
        askBtn.disabled = false;
      }
    });

    loadInsights();

    // --- Interactive Data Explorer ---
    const navQaBtn = document.getElementById("navQaBtn");
    const navExplorerBtn = document.getElementById("navExplorerBtn");
    const qaView = document.getElementById("qaView");
    const explorerView = document.getElementById("explorerView");
    let explorerData = null;
    let explorerChart = null;
    const ALL_COUNTRIES = ["FIN", "SWE", "EST", "DEU", "NLD", "FRA"];
    const COUNTRY_COLORS = {
      FIN: "#0f3d5e", SWE: "#1d6fa5", EST: "#15803d",
      DEU: "#b45309", NLD: "#7c3aed", FRA: "#dc2626"
    };

    navQaBtn.addEventListener("click", () => {
      navQaBtn.classList.add("active");
      navExplorerBtn.classList.remove("active");
      qaView.classList.remove("hidden");
      explorerView.classList.add("hidden");
    });

    navExplorerBtn.addEventListener("click", async () => {
      navExplorerBtn.classList.add("active");
      navQaBtn.classList.remove("active");
      explorerView.classList.remove("hidden");
      qaView.classList.add("hidden");
      if (!explorerData) {
        const resp = await fetch("/api/explorer");
        explorerData = await resp.json();
        initExplorer();
      }
    });

    function initExplorer() {
      const chipsEl = document.getElementById("expCountries");
      chipsEl.innerHTML = ALL_COUNTRIES.map(c =>
        `<label class="chip-label"><input type="checkbox" class="exp-country-cb" value="${c}" checked /> ${c}</label>`
      ).join("");
      chipsEl.querySelectorAll("input").forEach(cb => cb.addEventListener("change", updateExplorerChart));
      document.getElementById("expMetricSelect").addEventListener("change", updateExplorerChart);
      document.getElementById("expYearSelect").addEventListener("change", updateExplorerChart);

      const cats = [...new Set((explorerData.notices || []).map(n => n.unified_category).filter(Boolean))].sort();
      const catSel = document.getElementById("noticeCatFilter");
      cats.forEach(c => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        catSel.appendChild(opt);
      });
      document.getElementById("noticeCountryFilter").addEventListener("change", updateNoticesTable);
      catSel.addEventListener("change", updateNoticesTable);
      document.getElementById("noticeReviewOnly").addEventListener("change", updateNoticesTable);

      updateExplorerChart();
      updateNoticesTable();
    }

    function updateExplorerChart() {
      if (!explorerData) return;
      const metric = document.getElementById("expMetricSelect").value;
      const kpiYear = Number(document.getElementById("expYearSelect").value);
      const selected = [...document.querySelectorAll(".exp-country-cb:checked")].map(el => el.value);
      const macro = explorerData.macro || [];
      const years = [...new Set(macro.map(r => r.year))].sort((a, b) => a - b);

      const datasets = selected.map(code => ({
        label: code,
        data: years.map(yr => {
          const row = macro.find(r => r.country_code === code && r.year === yr);
          return row ? row[metric] : null;
        }),
        borderColor: COUNTRY_COLORS[code] || "#0f3d5e",
        backgroundColor: "transparent",
        borderWidth: 2.5,
        tension: 0.25,
        spanGaps: true,
      }));

      if (explorerChart) explorerChart.destroy();
      explorerChart = new Chart(document.getElementById("explorerChart").getContext("2d"), {
        type: "line",
        data: { labels: years, datasets },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "top" } },
          scales: { y: { beginAtZero: false } }
        }
      });

      const yrRows = macro.filter(r => r.year === kpiYear && selected.includes(r.country_code) && r[metric] !== null);
      if (yrRows.length) {
        const top = yrRows.reduce((a, b) => (b[metric] > a[metric] ? b : a));
        const avg = yrRows.reduce((s, r) => s + r[metric], 0) / yrRows.length;
        document.getElementById("kpiTopVal").textContent = `${top.country_name}: ${Number(top[metric]).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
        document.getElementById("kpiTopSub").textContent = `Year ${kpiYear}`;
        document.getElementById("kpiAvgVal").textContent = avg.toLocaleString(undefined, { maximumFractionDigits: 2 });
        document.getElementById("kpiAvgSub").textContent = `${yrRows.length} selected countries (${kpiYear})`;
      } else {
        document.getElementById("kpiTopVal").textContent = "N/A";
        document.getElementById("kpiAvgVal").textContent = "N/A";
      }

      const r2015 = macro.filter(r => r.year === 2015 && selected.includes(r.country_code) && r[metric] !== null);
      const r2024 = macro.filter(r => r.year === 2024 && selected.includes(r.country_code) && r[metric] !== null);
      if (r2015.length && r2024.length) {
        const m15 = r2015.reduce((s, r) => s + r[metric], 0) / r2015.length;
        const m24 = r2024.reduce((s, r) => s + r[metric], 0) / r2024.length;
        const diff = m24 - m15;
        const pct = m15 !== 0 ? (diff / Math.abs(m15)) * 100 : 0;
        const sign = diff >= 0 ? "+" : "";
        document.getElementById("kpiTrendVal").textContent = `${sign}${diff.toFixed(2)} (${sign}${pct.toFixed(1)}%)`;
        document.getElementById("kpiTrendSub").textContent = `2015 (${m15.toFixed(2)}) -> 2024 (${m24.toFixed(2)})`;
      } else {
        document.getElementById("kpiTrendVal").textContent = "N/A";
        document.getElementById("kpiTrendSub").textContent = "Incomplete 2015-2024 coverage for this metric";
      }
    }

    function updateNoticesTable() {
      if (!explorerData) return;
      const cFilter = document.getElementById("noticeCountryFilter").value;
      const catFilter = document.getElementById("noticeCatFilter").value;
      const reviewOnly = document.getElementById("noticeReviewOnly").checked;
      const filtered = (explorerData.notices || []).filter(n =>
        (cFilter === "ALL" || n.country_code === cFilter) &&
        (catFilter === "ALL" || n.unified_category === catFilter) &&
        (!reviewOnly || n.needs_human_review)
      );
      const wrap = document.getElementById("noticesTableWrap");
      if (!filtered.length) {
        wrap.innerHTML = "<p class='status-line'>No notices match these filters.</p>";
        return;
      }
      const rowsHtml = filtered.map(n => {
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
      }).join("");
      wrap.innerHTML = `<table>
        <thead><tr>
          <th>Country</th><th>Notice ID</th><th>English Title</th><th>Category</th>
          <th>Signal</th><th>Conf.</th><th>Evidence Quote</th><th>Status</th>
        </tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>`;
    }
  </script>
</body>
</html>
"""


app = Starlette(
    debug=False,
    routes=[
        Route("/", homepage, methods=["GET"]),
        Route("/api/insights", get_insights, methods=["GET"]),
        Route("/api/explorer", get_explorer_data, methods=["GET"]),
        Route("/api/ask", ask_agent, methods=["POST"]),
        Route("/api/pdf", download_pdf, methods=["GET"]),
        Route("/assets/demo_showcase.gif", serve_demo_gif, methods=["GET"]),
    ],
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the EU Cross-Sector Open Data Intelligence Starlette dashboard."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
