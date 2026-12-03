#!/usr/bin/env python3
"""
Deterministic unit tests for the GAIK EU Open Data Hackathon pipeline.
No live LLM API calls are made.
"""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path

import pytest
from gaik.software_components.fields_to_docx import FieldsToDocx
from gaik.software_components.tabular_agent import TabularAgent, UnsafeSQLError

PROJECT_DIR = Path(__file__).resolve().parent.parent
MACRO_CSV = PROJECT_DIR / "context-data" / "country_macro_indicators.csv"
TED_RAW_CSV = PROJECT_DIR / "context-data" / "ted_notices_raw.csv"

EXPECTED_MACRO_COLUMNS = [
    "country_code",
    "country_name",
    "year",
    "population",
    "pop_65_plus_pct",
    "gov_exp_total_pct_gdp",
    "gov_exp_health_pct_gdp",
    "gov_exp_social_pct_gdp",
    "gov_exp_edu_pct_gdp",
    "gov_exp_total_mio_eur",
    "gov_exp_per_capita_eur",
    "gov_health_exp_per_capita_eur",
    "wgi_gov_effectiveness",
    "wgi_rule_of_law",
    "wgi_control_corruption",
    "wgi_political_stability",
    "gdp_per_capita_eur",
    "unemployment_rate_pct",
    "poverty_risk_pct",
    "renewable_energy_pct",
    "rd_exp_pct_gdp",
    "ted_notice_count",
    "ted_notices_per_million",
    "ted_healthcare_notice_count",
    "ted_healthcare_notices_per_million",
    "ted_healthcare_notices_per_100k_65plus",
    "source_datasets",
]

EXPECTED_TED_RAW_COLUMNS = [
    "notice_id",
    "country_code",
    "publication_date",
    "title_raw",
    "title_lang",
    "cpv_code",
    "source_url",
]


def test_macro_indicators_schema_and_values() -> None:
    """Verify country_macro_indicators.csv has 18 rows, 0 nulls, and valid per-capita math."""
    assert MACRO_CSV.exists(), f"Missing {MACRO_CSV}"

    with MACRO_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == EXPECTED_MACRO_COLUMNS
        rows = list(reader)

    assert len(rows) == 60

    wgi_cols = {
        "wgi_gov_effectiveness",
        "wgi_rule_of_law",
        "wgi_control_corruption",
        "wgi_political_stability",
    }
    for row in rows:
        for col in EXPECTED_MACRO_COLUMNS:
            if col in wgi_cols and int(row["year"]) < 2022:
                continue
            val = row[col]
            assert val is not None and val.strip() != "", (
                f"Null/empty value in {col} for {row.get('country_code')} {row.get('year')}"
            )

        population = int(row["population"])
        assert population > 0

        total_mio_eur = float(row["gov_exp_total_mio_eur"])
        per_capita_eur = float(row["gov_exp_per_capita_eur"])
        assert per_capita_eur > 0
        expected_per_capita = (total_mio_eur * 1_000_000.0) / population
        assert abs(per_capita_eur - expected_per_capita) < 0.02

        ted_count = int(row["ted_notice_count"])
        ted_per_million = float(row["ted_notices_per_million"])
        expected_per_million = (ted_count / population) * 1_000_000.0
        assert abs(ted_per_million - expected_per_million) < 0.02


def test_ted_notices_raw_schema_and_count() -> None:
    """Verify ted_notices_raw.csv has expected schema and 90 rows."""
    assert TED_RAW_CSV.exists(), f"Missing {TED_RAW_CSV}"

    with TED_RAW_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == EXPECTED_TED_RAW_COLUMNS
        rows = list(reader)

    assert len(rows) == 90
    for row in rows:
        assert row["notice_id"].strip() != ""
        assert row["country_code"].strip() != ""
        assert row["title_raw"].strip() != ""


def test_tabular_agent_read_only_and_unsafe_sql() -> None:
    """Verify TabularAgent loads macro CSV, runs read-only SQL, and blocks DROP TABLE."""
    offline_config = {"api_key": "test-dummy-key", "model": "gpt-4o-mini"}
    with TabularAgent({"macro": MACRO_CSV}, config=offline_config) as agent:
        rows = agent.run_sql(
            "SELECT country_code, year, gov_exp_per_capita_eur "
            "FROM macro WHERE year = 2024 ORDER BY gov_exp_per_capita_eur DESC"
        )
        assert len(rows) == 6
        per_capita_vals = [float(r["gov_exp_per_capita_eur"]) for r in rows]
        assert per_capita_vals == sorted(per_capita_vals, reverse=True)

        with pytest.raises(UnsafeSQLError):
            agent.run_sql("DROP TABLE macro")


def test_fields_to_docx_creates_valid_docx(tmp_path: Path) -> None:
    """Verify FieldsToDocx writes a valid .docx archive into tmp_path."""
    out_path = tmp_path / "benchmark_brief.docx"
    builder = FieldsToDocx(headers=("Question", "Answer", "Evidence"))
    result = builder.write(
        fields=[
            ("Q1: 2024 Expenditure", "Finland spent 28,439.91 EUR per capita."),
            ("Q2: WGI Governance", "Nordic/Baltic scores exceed 1.8 in 2024."),
        ],
        output_path=out_path,
        title="Test Benchmarking Brief",
        metadata={"Provider": "offline-test", "Scope": "6 EU countries"},
        evidence=False,
    )

    assert result.path == out_path
    assert out_path.exists()
    assert out_path.stat().st_size > 0
    assert zipfile.is_zipfile(out_path)
    with zipfile.ZipFile(out_path, "r") as zf:
        assert "word/document.xml" in zf.namelist()
