#!/usr/bin/env python3
"""
Interactive Starlette + Uvicorn web dashboard for EU Cross-Sector Open Data Intelligence.

Serves:
  - GET /                         Single-page dashboard UI
  - GET /api/insights             Pre-computed Top 5 insights from sample-outputs/benchmark_qa.json
  - GET /api/explorer             Full 2015-2024 macro indicators + 90 AI-enriched TED notices
  - POST /api/ask                 Live TabularAgent Q&A with trust score, EN/FI summary & LaTeX table
  - GET /api/pdf                  Download sample-outputs/benchmark_brief.pdf
  - GET /assets/demo_showcase.gif Animated Top 5 showcase GIF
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
    from solution.dashboard_ui import DASHBOARD_HTML
except ImportError:
    import benchmark as bm
    from dashboard_ui import DASHBOARD_HTML

DATA_ORIGIN_TEXT = (
    "Normalized open data from Eurostat (demo_pjan, demo_pjanind, gov_10a_exp, nama_10_pc, "
    "une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot), World Bank WGI, and TED Search API v3 "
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
            "answer": "Pre-computed insights not found. Click 'Analyse' to run live.",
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
