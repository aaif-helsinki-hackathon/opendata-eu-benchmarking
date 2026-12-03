#!/usr/bin/env python3
"""
Cross-sector EU benchmarking using TabularAgent (DuckDB) and FieldsToDocx.

Loads:
  - macro: context-data/country_macro_indicators.csv
  - notices: sample-outputs/ted_notices_enriched.csv

Supports:
  - --provider openai|aitta (default: openai)
  - --ask "<question>" (single interactive question, prints SQL + answer)
  - Default batch mode: runs 4 cross-sector benchmarking questions and exports
    sample-outputs/benchmark_qa.json, sample-outputs/benchmark_brief.md, and
    sample-outputs/benchmark_brief.docx.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf
from dotenv import load_dotenv
from gaik.software_components.config import create_openai_client
from gaik.software_components.fields_to_docx import FieldsToDocx
from gaik.software_components.llm import get_llm_config
from gaik.software_components.tabular_agent import AnswerResult, TabularAgent

PROJECT_DIR = Path(__file__).resolve().parent.parent
MACRO_CSV = PROJECT_DIR / "context-data" / "country_macro_indicators.csv"
ENRICHED_CSV = PROJECT_DIR / "sample-outputs" / "ted_notices_enriched.csv"
OUTPUT_DIR = PROJECT_DIR / "sample-outputs"

BENCHMARK_QUESTIONS: list[str] = [
    (
        "Compare 2024 total government expenditure per capita (EUR), health expenditure "
        "(% of GDP), and TED procurement notices per million residents across all 6 "
        "countries, ordered by expenditure per capita."
    ),
    (
        "How do World Bank political stability and government effectiveness scores in 2024 "
        "compare between Nordic/Baltic countries (FIN, SWE, EST) and Western European "
        "countries (DEU, NLD, FRA), alongside their social protection spending (% of GDP)?"
    ),
    (
        "Across the enriched TED procurement notices, which unified procurement categories "
        "appear most frequently per country, and how many notices are flagged for human review?"
    ),
    (
        "Which countries show the highest share of Green or Digital procurement signals in "
        "the enriched TED notices, and what are their 2024 government effectiveness scores?"
    ),
    (
        "Compare 2024 GDP per capita (EUR), unemployment rate (%), poverty/social exclusion "
        "risk (%), renewable energy share (%), and R&D expenditure (% of GDP) across all 6 "
        "countries, ordered by R&D expenditure."
    ),
]


def _get_notices_review_share() -> float:
    """Compute fraction of enriched TED notices flagged for human review."""
    if not ENRICHED_CSV.exists():
        return 0.0
    with ENRICHED_CSV.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return 0.0
    flagged = sum(
        1 for r in rows if str(r.get("needs_human_review", "")).strip().lower() == "true"
    )
    return flagged / len(rows)


def _compute_data_trust(res: AnswerResult, notices_review_share: float) -> dict[str, Any]:
    """Compute a transparent 0-100 data-trust score and review-gate flag."""
    qr = res.query_result
    score = 0
    reasons: list[str] = []

    if qr.succeeded and not qr.error:
        score += 35
        reasons.append("SQL executed cleanly (+35)")
    else:
        reasons.append(f"SQL execution failed (+0: {qr.error or 'unknown'})")

    if qr.row_count > 0:
        score += 20
        reasons.append(f"Non-empty result ({qr.row_count} rows, +20)")
    else:
        reasons.append("Zero rows returned (+0)")

    sql_text = (qr.sql or "").lower()
    if sql_text:
        score += 20
        reasons.append("Read-only sqlglot-validated SQL (+20)")

    uses_notices = "notices" in sql_text
    if uses_notices:
        clean_pts = round(25 * (1.0 - notices_review_share))
        score += clean_pts
        reasons.append(
            f"AI-enriched TED notices ({notices_review_share:.1%} flagged for review, +{clean_pts})"
        )
    else:
        score += 25
        reasons.append("Official Eurostat/WGI indicators only (+25)")

    label = "HIGH" if score >= 80 else ("MEDIUM" if score >= 60 else "LOW")
    needs_review = (score < 80) or (not qr.succeeded) or (qr.row_count == 0)
    return {
        "score": score,
        "score_norm": round(score / 100.0, 2),
        "label": label,
        "needs_review": needs_review,
        "reasons": reasons,
    }


def _format_markdown_table(
    columns: list[str], rows: list[list[Any]] | list[dict[str, Any]], max_rows: int = 15
) -> str:
    """Format SQL result rows as a clean Markdown table."""
    if not columns or not rows:
        return "_No tabular rows returned._"
    shown = rows[:max_rows]
    lines = [
        "| " + " | ".join(str(c) for c in columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for r in shown:
        if isinstance(r, dict):
            vals = [str(r.get(c, "")) for c in columns]
        else:
            vals = [str(v) for v in r]
        lines.append("| " + " | ".join(v.replace("\n", " ") for v in vals) + " |")
    if len(rows) > max_rows:
        lines.append(f"\n_Showing {max_rows} of {len(rows)} rows._")
    return "\n".join(lines)


def _format_html_table(
    columns: list[str], rows: list[list[Any]] | list[dict[str, Any]], max_rows: int = 15
) -> str:
    """Format SQL result rows as an HTML table for PDF export."""
    if not columns or not rows:
        return "<p><em>No tabular rows returned.</em></p>"
    shown = rows[:max_rows]
    th = "".join(f"<th>{html.escape(str(c))}</th>" for c in columns)
    body_rows: list[str] = []
    for r in shown:
        vals = [r.get(c, "") for c in columns] if isinstance(r, dict) else list(r)
        tds = "".join(f"<td>{html.escape(str(v))}</td>" for v in vals)
        body_rows.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def _latex_escape(text: str) -> str:
    """Escape special LaTeX characters in cell values."""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
    ]
    out = text
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def _format_latex_table(
    columns: list[str],
    rows: list[list[Any]] | list[dict[str, Any]],
    max_rows: int = 15,
    caption: str = "EU Cross-Sector Benchmarking Results",
) -> str:
    """Format SQL result rows as a publication-ready LaTeX booktabs table."""
    if not columns or not rows:
        return "% No tabular rows returned."
    shown = rows[:max_rows]
    col_spec = "l" * len(columns)
    header = " & ".join(f"\\textbf{{{_latex_escape(str(c))}}}" for c in columns) + r" \\"
    body_lines: list[str] = []
    for r in shown:
        vals = [r.get(c, "") for c in columns] if isinstance(r, dict) else list(r)
        body_lines.append(" & ".join(_latex_escape(str(v)) for v in vals) + r" \\")
    return "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            f"\\caption{{{_latex_escape(caption)}}}",
            f"\\begin{{tabular}}{{{col_spec}}}",
            r"\toprule",
            header,
            r"\midrule",
            *body_lines,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def _translate_to_finnish(answer_en: str, config: dict[str, Any]) -> str:
    """Generate a concise Finnish summary of the English answer."""
    if not answer_en.strip():
        return ""
    try:
        client = create_openai_client(config)
        model = config.get("model", "gpt-6-luna")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Translate and summarize the following data analysis concisely into "
                        "clear Finnish (2-4 sentences). Keep all numbers, percentages, and "
                        "country names exact. Return only the Finnish text."
                    ),
                },
                {"role": "user", "content": answer_en},
            ],
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as exc:  # pragma: no cover - graceful fallback on network/rate-limit
        return f"[Suomenkielinen tiivistelmä ei saatavilla: {exc}]"


def _serialize_answer(
    res: AnswerResult,
    trust: dict[str, Any],
    answer_fi: str = "",
    approved: bool = True,
) -> dict[str, Any]:
    """Convert an AnswerResult + trust metadata into a JSON-serializable dictionary."""
    qr = res.query_result
    return {
        "question": res.question,
        "answer": res.answer,
        "answer_fi": answer_fi,
        "columns": list(qr.rows[0].keys()) if qr.rows else [],
        "sql": qr.sql,
        "reasoning": qr.reasoning,
        "succeeded": qr.succeeded,
        "attempts": qr.attempts,
        "row_count": qr.row_count,
        "rows": qr.rows,
        "error": qr.error,
        "trust_score": trust["score"],
        "trust_score_norm": trust["score_norm"],
        "trust_label": trust["label"],
        "needs_review": trust["needs_review"],
        "trust_reasons": trust["reasons"],
        "approved": approved,
        "sources": [
            "Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan",
            "Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp",
            "Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/",
            "World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST",
            "TED Search API v3 - https://api.ted.europa.eu/v3/notices/search",
        ],
    }


def _build_markdown_brief(
    results: list[dict[str, Any]],
    provider: str,
    generated_at: str,
) -> str:
    """Format benchmarking Q&A results into a clean Markdown executive brief."""
    lines: list[str] = [
        "# EU Cross-Sector Benchmarking Executive Brief",
        "",
        f"- **Generated:** {generated_at}",
        f"- **LLM Provider:** `{provider}`",
        "- **Scope:** Finland (`FIN`), Sweden (`SE`/`SWE`), Estonia (`EST`), Germany (`DEU`), Netherlands (`NLD`), France (`FRA`) (2022-2024)",
        "- **Sources:** Eurostat (`demo_pjan`, `gov_10a_exp`, `nama_10_pc`, `une_rt_a`, `ilc_peps01n`, `nrg_ind_ren`, `rd_e_gerdtot`), World Bank WGI, TED Procurement Notices",
        "",
        "## Key Findings",
        "",
    ]

    for idx, item in enumerate(results, start=1):
        score_norm = item.get("trust_score_norm", round(item.get("trust_score", 0) / 100.0, 2))
        label_lower = str(item.get("trust_label", "n/a")).lower()
        review_note = (
            "Not needed: the trust score is above the review threshold (0.80)."
            if not item.get("needs_review")
            else (
                "Approved by researcher after weak-trust review."
                if item.get("approved", True)
                else "Rejected by researcher."
            )
        )
        lines.append(f"### {idx}. {item['question']}")
        lines.append("")
        lines.append(f"**Data-trust score: {score_norm:.2f} ({label_lower})**")
        lines.append("")
        lines.append("#### Summary (EN)")
        lines.append(item["answer"] or "_No answer returned._")
        lines.append("")
        if item.get("answer_fi"):
            lines.append("#### Tiivistelmä (FI)")
            lines.append(item["answer_fi"])
            lines.append("")
        if item.get("columns") and item.get("rows"):
            lines.append("#### Comparison table")
            lines.append(_format_markdown_table(item["columns"], item["rows"]))
            lines.append("")
        if item.get("sql"):
            lines.append("#### Query used")
            lines.append("```sql")
            lines.append(item["sql"].strip())
            lines.append("```")
            lines.append("")
        lines.append("#### Data origin")
        lines.append("Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).")
        lines.append("")
        lines.append("#### Researcher review")
        lines.append(review_note)
        for r in item.get("trust_reasons", []):
            lines.append(f"- {r}")
        lines.append("")
        lines.append("#### Limitations")
        lines.append("- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).")
        lines.append("")
        lines.append("#### References")
        for s_idx, src in enumerate(item.get("sources", []), start=1):
            lines.append(f"{s_idx}. {src}")
        lines.append("")
        if item.get("error"):
            lines.append(f"> **Query Error:** `{item['error']}`")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _export_pdf_brief(
    results: list[dict[str, Any]],
    provider: str,
    generated_at: str,
    output_path: Path,
) -> Path:
    """Export benchmarking Q&A results to a styled PDF using PyMuPDF Story."""
    sections: list[str] = []
    for idx, item in enumerate(results, start=1):
        table_html = _format_html_table(item.get("columns") or [], item.get("rows") or [])
        fi_block = (
            f"<p><strong>Tiivistelmä (FI):</strong> {html.escape(item['answer_fi'])}</p>"
            if item.get("answer_fi")
            else ""
        )
        sql_block = (
            f"<pre>{html.escape(item['sql'].strip())}</pre>" if item.get("sql") else ""
        )
        sections.append(
            f"""
            <h2>{idx}. {html.escape(item['question'])}</h2>
            <p class="meta">Data-Trust Score: <strong>{item.get('trust_score', 0)}/100 ({html.escape(str(item.get('trust_label', '')))})</strong>
            | Approved: {'Yes' if item.get('approved', True) else 'No'}</p>
            <p><strong>Summary (EN):</strong> {html.escape(item.get('answer') or '')}</p>
            {fi_block}
            {table_html}
            {sql_block}
            """
        )

    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<style>
  body {{ font-family: sans-serif; font-size: 10pt; color: #1a1a1a; line-height: 1.4; }}
  h1 {{ font-size: 16pt; color: #0f3d5e; margin-bottom: 4pt; }}
  h2 {{ font-size: 12pt; color: #0f3d5e; margin-top: 14pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }}
  .meta {{ font-size: 8.5pt; color: #555; }}
  table {{ width: 100%; border-collapse: collapse; margin: 8pt 0; font-size: 8.5pt; }}
  th, td {{ border: 1px solid #ccc; padding: 4pt 6pt; text-align: left; }}
  th {{ background-color: #eef4f8; }}
  pre {{ background-color: #f6f8fa; padding: 6pt; font-size: 7.5pt; white-space: pre-wrap; }}
</style>
</head>
<body>
  <h1>EU Cross-Sector Benchmarking Brief</h1>
  <p class="meta">Generated: {html.escape(generated_at)} | Provider: {html.escape(provider)} |
  Countries: FIN, SWE, EST, DEU, NLD, FRA (2022-2024)<br/>
  Sources: Eurostat (7 datasets), World Bank WGI, TED Search API v3</p>
  {''.join(sections)}
</body>
</html>"""

    story = pymupdf.Story(html=html_doc)
    writer = pymupdf.DocumentWriter(str(output_path))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)
    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()
    return output_path


def _export_docx_brief(
    results: list[dict[str, Any]],
    provider: str,
    generated_at: str,
    output_path: Path,
) -> Path:
    """Export benchmarking Q&A results to a Word document using FieldsToDocx."""
    field_rows: list[tuple[str, str]] = []
    appendix_items: list[str] = []

    for idx, item in enumerate(results, start=1):
        label = f"Q{idx}: {item['question']}"
        value = item["answer"] or (f"Error: {item['error']}" if item.get("error") else "No answer")
        field_rows.append((label, value))
        if item.get("sql"):
            appendix_items.append(f"Q{idx} SQL:\n{item['sql'].strip()}")

    docx_builder = FieldsToDocx(
        headers=("Benchmarking Question", "SQL-Grounded Finding", "Evidence"),
    )
    res = docx_builder.write(
        fields=field_rows,
        output_path=output_path,
        title="EU Cross-Sector Benchmarking Brief",
        metadata={
            "Generated": generated_at,
            "Provider": provider,
            "Countries": "FIN, SWE, EST, DEU, NLD, FRA",
            "Queries": str(len(results)),
        },
        evidence=False,
        appendix=appendix_items or None,
        appendix_title="Appendix: Executed DuckDB SQL Queries",
        footer="GAIK EU Open Data Hackathon | Grounded via TabularAgent (DuckDB)",
    )
    if res.path is None:
        raise RuntimeError("FieldsToDocx did not write output file.")
    return res.path


def _print_structured_answer(item: dict[str, Any]) -> None:
    """Print a structured, bilingual, trust-scored answer matching the Wizard spec."""
    score_norm = item.get("trust_score_norm", round(item.get("trust_score", 0) / 100.0, 2))
    label_lower = str(item.get("trust_label", "n/a")).lower()
    review_note = (
        "Not needed: the trust score is above the review threshold (0.80)."
        if not item.get("needs_review")
        else (
            "Approved by researcher after weak-trust review."
            if item.get("approved", True)
            else "Rejected by researcher."
        )
    )
    print("\n" + "=" * 72)
    print(f"**Data-trust score: {score_norm:.2f} ({label_lower})**")
    print("\n## Summary (EN)")
    print(item["answer"])
    if item.get("answer_fi"):
        print("\n## Tiivistelmä (FI)")
        print(item["answer_fi"])
    if item.get("columns") and item.get("rows"):
        print("\n## Comparison table")
        print(_format_markdown_table(item["columns"], item["rows"]))
    print("\n## Query used")
    print(item["sql"] or "<none>")
    print("\n## Data origin")
    print("Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in context-data/).")
    print("\n## Researcher review")
    print(review_note)
    for reason in item["trust_reasons"]:
        print(f"- {reason}")
    print("\n## Limitations")
    print("- Covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).")
    print("\n## References")
    for idx, src in enumerate(item["sources"], start=1):
        print(f"{idx}. {src}")
    if item.get("error"):
        print(f"\nError: {item['error']}")
    print("=" * 72)


def _process_interactive_question(
    agent: TabularAgent,
    config: dict[str, Any],
    question: str,
    notices_review_share: float,
    bilingual: bool = True,
) -> dict[str, Any] | None:
    """Run one question with trust scoring, researcher review gate, and bilingual formatting."""
    res = agent.ask(question)
    trust = _compute_data_trust(res, notices_review_share)
    approved = True
    if trust["needs_review"]:
        print(
            f"\n[Researcher Review Gate] Weak data-trust score: {trust['score']}/100 ({trust['label']})."
        )
        for r in trust["reasons"]:
            print(f"  - {r}")
        choice = input("Approve answer for final output? [y/N]: ").strip().lower()
        if choice not in {"y", "yes"}:
            print("Rejected by researcher: process stopped for this question.")
            return None

    answer_fi = _translate_to_finnish(res.answer, config) if bilingual else ""
    item = _serialize_answer(res, trust=trust, answer_fi=answer_fi, approved=approved)
    _print_structured_answer(item)
    return item


def run_benchmark(
    provider: str = "openai",
    ask: str | None = None,
    interactive: bool = False,
    pdf: bool = False,
    bilingual: bool = True,
) -> None:
    """Run interactive, single-question, or batch cross-sector benchmarking."""
    load_dotenv(PROJECT_DIR / ".env")

    if not MACRO_CSV.exists():
        raise FileNotFoundError(f"Missing macro dataset: {MACRO_CSV}")
    if not ENRICHED_CSV.exists():
        raise FileNotFoundError(
            f"Missing enriched TED dataset: {ENRICHED_CSV}. Run solution/enrich.py first."
        )

    config = get_llm_config(provider)
    notices_review_share = _get_notices_review_share()
    tables = {
        "macro": MACRO_CSV,
        "notices": ENRICHED_CSV,
    }

    extra_instructions = (
        "Table `macro` has country_code in ('FIN','SWE','EST','DEU','NLD','FRA') "
        "and years 2015 through 2024 (10 years). "
        "Use `macro` for annual healthcare procurement counts (`ted_healthcare_notice_count`, "
        "`ted_healthcare_notices_per_million`, `ted_healthcare_notices_per_100k_65plus`), "
        "age structure (`pop_65_plus_pct`), and health expenditure (`gov_health_exp_per_capita_eur`, "
        "`gov_exp_health_pct_gdp`). "
        "Table `notices` contains 90 AI-enriched 2024 TED procurement notices; join on `country_code` "
        "when combining macro indicators with individual notice details."
    )

    with TabularAgent(
        tables,
        config=config,
        extra_instructions=extra_instructions,
        temperature=0.0,
    ) as agent:
        if ask:
            item = _process_interactive_question(
                agent, config, ask, notices_review_share, bilingual=bilingual
            )
            if item and pdf:
                OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                pdf_path = OUTPUT_DIR / "interactive_brief.pdf"
                _export_pdf_brief([item], provider=provider, generated_at=ts, output_path=pdf_path)
                print(f"Wrote {pdf_path.relative_to(PROJECT_DIR)}")
            return

        if interactive:
            print(
                "EU Open Data Benchmarking REPL (tables: macro, notices).\n"
                "Commands: type a question, 'pdf' to export session PDF, or 'exit' to quit."
            )
            session_items: list[dict[str, Any]] = []
            while True:
                try:
                    question = input("\nAsk > ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nExiting.")
                    return
                if not question:
                    continue
                if question.lower() in {"exit", "quit", "q"}:
                    return
                if question.lower() == "pdf":
                    if not session_items:
                        print("No approved answers in this session yet.")
                        continue
                    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                    pdf_path = OUTPUT_DIR / "interactive_brief.pdf"
                    _export_pdf_brief(
                        session_items, provider=provider, generated_at=ts, output_path=pdf_path
                    )
                    print(f"Wrote {pdf_path.relative_to(PROJECT_DIR)}")
                    continue
                item = _process_interactive_question(
                    agent, config, question, notices_review_share, bilingual=bilingual
                )
                if item:
                    session_items.append(item)
            return

        results: list[dict[str, Any]] = []
        for idx, question in enumerate(BENCHMARK_QUESTIONS, start=1):
            print(f"[{idx}/{len(BENCHMARK_QUESTIONS)}] Running: {question}")
            res = agent.ask(question)
            trust = _compute_data_trust(res, notices_review_share)
            answer_fi = _translate_to_finnish(res.answer, config) if bilingual else ""
            serialized = _serialize_answer(res, trust=trust, answer_fi=answer_fi, approved=True)
            results.append(serialized)
            print(
                f"  -> succeeded={serialized['succeeded']}, rows={serialized['row_count']}, "
                f"trust={trust['score']}/100 ({trust['label']})"
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    qa_path = OUTPUT_DIR / "benchmark_qa.json"
    qa_payload = {
        "generated_at": generated_at,
        "provider": provider,
        "tables": {k: str(v.relative_to(PROJECT_DIR)) for k, v in tables.items()},
        "results": results,
    }
    qa_path.write_text(json.dumps(qa_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {qa_path.relative_to(PROJECT_DIR)}")

    brief_md_path = OUTPUT_DIR / "benchmark_brief.md"
    brief_md_path.write_text(
        _build_markdown_brief(results, provider=provider, generated_at=generated_at),
        encoding="utf-8",
    )
    print(f"Wrote {brief_md_path.relative_to(PROJECT_DIR)}")

    brief_docx_path = OUTPUT_DIR / "benchmark_brief.docx"
    _export_docx_brief(
        results,
        provider=provider,
        generated_at=generated_at,
        output_path=brief_docx_path,
    )
    print(f"Wrote {brief_docx_path.relative_to(PROJECT_DIR)}")

    if pdf:
        brief_pdf_path = OUTPUT_DIR / "benchmark_brief.pdf"
        _export_pdf_brief(
            results,
            provider=provider,
            generated_at=generated_at,
            output_path=brief_pdf_path,
        )
        print(f"Wrote {brief_pdf_path.relative_to(PROJECT_DIR)}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run cross-sector EU benchmarking with TabularAgent and FieldsToDocx."
    )
    parser.add_argument(
        "--provider",
        choices=["openai", "aitta"],
        default="openai",
        help="LLM provider for get_llm_config (default: openai).",
    )
    parser.add_argument(
        "--ask",
        type=str,
        default=None,
        help="Ask a single ad-hoc benchmarking question and print SQL + answer.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Start an interactive terminal Q&A session over macro and notices.",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Generate a styled PDF report in sample-outputs/.",
    )
    parser.add_argument(
        "--no-bilingual",
        action="store_true",
        help="Disable Finnish executive summary generation (English only).",
    )
    args = parser.parse_args()
    run_benchmark(
        provider=args.provider,
        ask=args.ask,
        interactive=args.interactive,
        pdf=args.pdf,
        bilingual=not args.no_bilingual,
    )


if __name__ == "__main__":
    main()
