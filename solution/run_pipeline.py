#!/usr/bin/env python3
"""
End-to-end orchestrator for the GAIK EU Open Data Hackathon pipeline:
  1. solution/ingest.py     - Fetch/normalize Eurostat, World Bank WGI, and TED data
  2. solution/enrich.py     - AI enrichment + source_tracing + human-review flags
  3. solution/benchmark.py  - TabularAgent cross-sector QA + MD/DOCX brief export
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOLUTION_DIR = PROJECT_DIR / "solution"
MACRO_CSV = PROJECT_DIR / "context-data" / "country_macro_indicators.csv"
ENRICHED_CSV = PROJECT_DIR / "sample-outputs" / "ted_notices_enriched.csv"


def _run_step(script_name: str, extra_args: list[str]) -> None:
    """Execute a pipeline step script using the current Python interpreter."""
    script_path = SOLUTION_DIR / script_name
    if not script_path.exists():
        raise FileNotFoundError(f"Required pipeline script not found: {script_path}")
    cmd = [sys.executable, str(script_path), *extra_args]
    print(f"==> Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(PROJECT_DIR), check=True)


def main() -> None:
    load_dotenv(PROJECT_DIR / ".env")

    parser = argparse.ArgumentParser(
        description="Orchestrate ingest, enrich, and benchmark stages."
    )
    parser.add_argument(
        "--provider",
        choices=["openai", "aitta"],
        default="openai",
        help="LLM provider for enrich and benchmark stages (default: openai).",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        default=False,
        help="Force re-fetching raw API data in ingest.py and re-running all stages.",
    )
    parser.add_argument(
        "--ask",
        type=str,
        default=None,
        help="Run a single interactive benchmarking question via benchmark.py.",
    )
    args = parser.parse_args()

    skip_prep = bool(
        args.ask and not args.refresh and MACRO_CSV.exists() and ENRICHED_CSV.exists()
    )
    if not skip_prep:
        ingest_args = ["--refresh"] if args.refresh else ["--use-cache"]
        _run_step("ingest.py", ingest_args)
        _run_step("enrich.py", ["--provider", args.provider])

    benchmark_args = ["--provider", args.provider]
    if args.ask:
        benchmark_args.extend(["--ask", args.ask])
    _run_step("benchmark.py", benchmark_args)


if __name__ == "__main__":
    main()
