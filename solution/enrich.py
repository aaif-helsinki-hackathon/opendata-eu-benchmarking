#!/usr/bin/env python3
"""
Enrich raw EU TED procurement notices using GAIK DataExtractor + multi-provider LLM config.

Reads:
  - context-data/ted_notices_raw.csv
  - context-data/reference-data/procurement_taxonomy.json

Writes:
  - sample-outputs/ted_notices_enriched.csv
  - sample-outputs/human_review_queue.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from gaik.software_components.extractor import DataExtractor, ExtractionRequirements, FieldSpec
from gaik.software_components.llm import get_llm_config

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_CSV_PATH = PROJECT_DIR / "context-data" / "ted_notices_raw.csv"
TAXONOMY_PATH = PROJECT_DIR / "context-data" / "reference-data" / "procurement_taxonomy.json"
OUTPUT_DIR = PROJECT_DIR / "sample-outputs"
ENRICHED_CSV_PATH = OUTPUT_DIR / "ted_notices_enriched.csv"
REVIEW_CSV_PATH = OUTPUT_DIR / "human_review_queue.csv"

UnifiedCategory = Literal[
    "Healthcare & Medical",
    "IT & Digital",
    "Infrastructure & Construction",
    "Transport & Fleet",
    "Energy & Environment",
    "Consulting & Professional Services",
    "Defense & Security",
    "General Administration & Supplies",
]

BuyerType = Literal[
    "Central Government",
    "Regional/Local Authority",
    "Healthcare/Hospital",
    "Public Utility/Agency",
    "Other",
]

SignalType = Literal["Green", "Digital", "Both", "None"]

UNIFIED_CATEGORIES: list[str] = [
    "Healthcare & Medical",
    "IT & Digital",
    "Infrastructure & Construction",
    "Transport & Fleet",
    "Energy & Environment",
    "Consulting & Professional Services",
    "Defense & Security",
    "General Administration & Supplies",
]

BUYER_TYPES: list[str] = [
    "Central Government",
    "Regional/Local Authority",
    "Healthcare/Hospital",
    "Public Utility/Agency",
    "Other",
]

SIGNAL_TYPES: list[str] = ["Green", "Digital", "Both", "None"]

CONFIDENCE_REVIEW_THRESHOLD = 0.75


class EnrichedNotice(BaseModel):
    """Structured enrichment for a single TED procurement notice."""

    notice_id: str = Field(description="Exact notice_id from the input record.")
    english_title: str = Field(description="Concise, accurate English translation of title_raw.")
    unified_category: UnifiedCategory = Field(
        description="Best matching category from the 8-category EU procurement taxonomy."
    )
    buyer_type: BuyerType = Field(
        description="Inferred contracting authority type from title_raw."
    )
    green_or_digital_signal: SignalType = Field(
        description="Whether the notice signals Green/sustainability, Digital/IT, Both, or None."
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Classification confidence score between 0.0 and 1.0.",
    )
    evidence_quote: str = Field(
        description="Verbatim substring copied directly from the input title_raw or cpv_code."
    )


class NoticeBatchExtraction(BaseModel):
    """Batch container of enriched procurement notices."""

    items: list[EnrichedNotice] = Field(
        description="One EnrichedNotice per input notice in the batch, in the same order."
    )


def build_extraction_requirements() -> ExtractionRequirements:
    """Build ExtractionRequirements matching EnrichedNotice for DataExtractor."""
    return ExtractionRequirements(
        use_case_name="ted_notice_enrichment",
        fields=[
            FieldSpec(
                field_name="notice_id",
                field_type="str",
                description="Exact notice_id from input.",
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="english_title",
                field_type="str",
                description="English translation of title_raw.",
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="unified_category",
                field_type="str",
                description="One of the 8 unified procurement taxonomy categories.",
                enum=UNIFIED_CATEGORIES,
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="buyer_type",
                field_type="str",
                description="Contracting authority type.",
                enum=BUYER_TYPES,
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="green_or_digital_signal",
                field_type="str",
                description="Green, Digital, Both, or None.",
                enum=SIGNAL_TYPES,
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="confidence",
                field_type="float",
                description="Confidence score from 0.0 to 1.0.",
                required_in_output=True,
                nullable=False,
            ),
            FieldSpec(
                field_name="evidence_quote",
                field_type="str",
                description="Verbatim substring from input title_raw or cpv_code.",
                required_in_output=True,
                nullable=False,
            ),
        ],
    )


def load_taxonomy(path: Path) -> tuple[dict[str, str], str]:
    """Load taxonomy JSON and return (cpv_2digit_to_name, prompt_taxonomy_summary)."""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    cpv_map: dict[str, str] = {}
    lines: list[str] = []
    for cat in data["categories"]:
        name = cat["name"]
        divs = cat["cpv_divisions"]
        for div in divs:
            cpv_map[str(div).zfill(2)] = name
        lines.append(f"- {name} (CPV divisions {', '.join(divs)}): {cat['description']}")
    return cpv_map, "\n".join(lines)


def load_raw_notices(path: Path) -> list[dict[str, str]]:
    """Load raw TED notices CSV."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def format_batch_document(batch: list[dict[str, str]]) -> str:
    """Format a batch of raw notices into a structured document string for extraction."""
    blocks: list[str] = []
    for idx, row in enumerate(batch, start=1):
        blocks.append(
            f"[{idx}] notice_id: {row['notice_id']}\n"
            f"country_code: {row['country_code']}\n"
            f"title_lang: {row['title_lang']}\n"
            f"cpv_code: {row['cpv_code']}\n"
            f"title_raw: {row['title_raw']}"
        )
    return "\n\n".join(blocks)


def build_user_requirements(taxonomy_summary: str) -> str:
    """Build clear extraction instructions for the LLM."""
    return (
        "Enrich every EU TED procurement notice in the batch and return one item per input notice "
        "in `items` with the exact `notice_id`.\n\n"
        "Taxonomy categories:\n"
        f"{taxonomy_summary}\n\n"
        "Rules for each notice:\n"
        "1. `notice_id`: Copy the exact notice_id.\n"
        "2. `english_title`: Translate `title_raw` into clear, concise English.\n"
        "3. `unified_category`: Choose the single best category from the 8 taxonomy categories above "
        "based on the notice subject and CPV code.\n"
        "4. `buyer_type`: Classify into one of: Central Government, Regional/Local Authority, "
        "Healthcare/Hospital, Public Utility/Agency, Other.\n"
        "5. `green_or_digital_signal`: 'Green' for environmental/clean energy/sustainability, "
        "'Digital' for IT/software/telecom/digital systems, 'Both' if both apply, 'None' otherwise.\n"
        "6. `confidence`: Float between 0.0 and 1.0 reflecting classification certainty.\n"
        "7. `evidence_quote`: Copy a short verbatim substring directly from `title_raw` or `cpv_code` "
        "that justifies the category and signal."
    )


def enrich_notices(
    raw_rows: list[dict[str, str]],
    cpv_map: dict[str, str],
    taxonomy_summary: str,
    provider: str,
    batch_size: int,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Run batched DataExtractor enrichment and return (enriched_rows, review_rows)."""
    config = get_llm_config(provider)
    extractor = DataExtractor(config=config)
    requirements = build_extraction_requirements()
    user_requirements = build_user_requirements(taxonomy_summary)

    batches = [raw_rows[i : i + batch_size] for i in range(0, len(raw_rows), batch_size)]
    batch_docs = [format_batch_document(b) for b in batches]

    print(
        f"Running enrichment with provider={provider!r}, model={extractor.model!r}, "
        f"notices={len(raw_rows)}, batches={len(batches)} (batch_size={batch_size})"
    )
    extraction = extractor.extract_with_usage(
        extraction_model=NoticeBatchExtraction,
        requirements=requirements,
        user_requirements=user_requirements,
        documents=batch_docs,
    )

    if extraction.usage is not None:
        print(
            f"Token usage: total={extraction.usage.total_tokens} "
            f"(prompt={extraction.usage.input_tokens}, completion={extraction.usage.output_tokens}), "
            f"duration={extraction.duration_s}s"
        )

    extracted_by_id: dict[str, dict[str, object]] = {}
    for batch_result in extraction.data:
        for item in batch_result.get("items", []):
            nid = str(item.get("notice_id", "")).strip()
            if nid:
                extracted_by_id[nid] = item

    # Retry any missing notices individually if a batch omitted any item
    missing_rows = [r for r in raw_rows if r["notice_id"] not in extracted_by_id]
    if missing_rows:
        print(f"Warning: {len(missing_rows)} notice(s) missing from batch output; retrying individually...")
        for row in missing_rows:
            retry_res = extractor.extract(
                extraction_model=NoticeBatchExtraction,
                requirements=requirements,
                user_requirements=user_requirements,
                documents=[format_batch_document([row])],
            )
            for item in retry_res[0].get("items", []):
                nid = str(item.get("notice_id", "")).strip() or row["notice_id"]
                extracted_by_id[nid] = item

    enriched_rows: list[dict[str, object]] = []
    review_rows: list[dict[str, object]] = []

    for row in raw_rows:
        nid = row["notice_id"]
        ext = extracted_by_id.get(nid)
        if ext is None:
            raise RuntimeError(f"Missing LLM extraction result for notice_id={nid}")

        cpv_2digit = str(row.get("cpv_code", ""))[:2].zfill(2)
        cpv_category = cpv_map.get(cpv_2digit, "Unknown")
        unified_category = str(ext.get("unified_category", ""))
        confidence = float(ext.get("confidence", 0.0))

        needs_human_review = (confidence < CONFIDENCE_REVIEW_THRESHOLD) or (
            cpv_category != "Unknown" and unified_category != cpv_category
        )

        merged: dict[str, object] = {
            **row,
            "english_title": ext.get("english_title", ""),
            "unified_category": unified_category,
            "cpv_category": cpv_category,
            "buyer_type": ext.get("buyer_type", "Other"),
            "green_or_digital_signal": ext.get("green_or_digital_signal", "None"),
            "confidence": round(confidence, 4),
            "evidence_quote": ext.get("evidence_quote", ""),
            "needs_human_review": needs_human_review,
        }
        enriched_rows.append(merged)
        if needs_human_review:
            review_rows.append(merged)

    return enriched_rows, review_rows


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    """Write rows to CSV with explicit column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(enriched_rows: list[dict[str, object]], review_rows: list[dict[str, object]]) -> None:
    """Print verification summary of enriched notices."""
    cat_counts = Counter(str(r["unified_category"]) for r in enriched_rows)
    signal_counts = Counter(str(r["green_or_digital_signal"]) for r in enriched_rows)
    print(f"\nEnriched rows: {len(enriched_rows)}")
    print(f"Human review queue rows: {len(review_rows)}")
    print("Category distribution:")
    for cat, count in sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  - {cat}: {count}")
    print("Green/Digital signals:")
    for sig, count in sorted(signal_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  - {sig}: {count}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Enrich EU TED procurement notices with GAIK DataExtractor.")
    parser.add_argument(
        "--provider",
        choices=["openai", "aitta"],
        default="openai",
        help="LLM provider to use via gaik.software_components.llm.get_llm_config (default: openai).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=15,
        help="Number of notices per LLM extraction call (default: 15).",
    )
    parser.add_argument(
        "--use-cache",
        action="store_true",
        help="Skip LLM calls if sample-outputs/ted_notices_enriched.csv already exists.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-running LLM enrichment even if --use-cache is set.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv(PROJECT_DIR / ".env")
    args = parse_args()

    if args.batch_size <= 0:
        raise ValueError("--batch-size must be positive")

    if args.use_cache and not args.refresh and ENRICHED_CSV_PATH.exists():
        print(f"Using cached output: {ENRICHED_CSV_PATH}")
        with ENRICHED_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
            cached_rows = list(csv.DictReader(f))
        review_rows = [
            r for r in cached_rows if str(r.get("needs_human_review", "")).lower() == "true"
        ]
        print_summary(cached_rows, review_rows)
        return

    cpv_map, taxonomy_summary = load_taxonomy(TAXONOMY_PATH)
    raw_rows = load_raw_notices(RAW_CSV_PATH)

    enriched_rows, review_rows = enrich_notices(
        raw_rows=raw_rows,
        cpv_map=cpv_map,
        taxonomy_summary=taxonomy_summary,
        provider=args.provider,
        batch_size=args.batch_size,
    )

    raw_cols = list(raw_rows[0].keys()) if raw_rows else []
    enriched_cols = raw_cols + [
        "english_title",
        "unified_category",
        "cpv_category",
        "buyer_type",
        "green_or_digital_signal",
        "confidence",
        "evidence_quote",
        "needs_human_review",
    ]

    write_csv(ENRICHED_CSV_PATH, enriched_rows, enriched_cols)
    write_csv(REVIEW_CSV_PATH, review_rows, enriched_cols)
    print(f"Saved enriched CSV: {ENRICHED_CSV_PATH}")
    print(f"Saved human review queue CSV: {REVIEW_CSV_PATH}")
    print_summary(enriched_rows, review_rows)


if __name__ == "__main__":
    main()
