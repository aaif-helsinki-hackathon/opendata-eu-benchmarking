#!/usr/bin/env python3
"""
Ingest real EU open data for 6 countries (FI, SE, EE, DE, NL, FR) across 7 sectors:
  1. Demography: Eurostat demo_pjan
  2. Financial: Eurostat gov_10a_exp (COFOG99)
  3. Procurement: TED Search API v3
  4. Political / Governance: World Bank WGI (GOV_WGI_GE.EST, RL, CC, PV)
  5. Economy & Labour: Eurostat nama_10_pc (GDP/capita) & une_rt_a (unemployment)
  6. Wellbeing & Social Inclusion: Eurostat ilc_peps01n (poverty/exclusion risk)
  7. Climate, Energy & R&D: Eurostat nrg_ind_ren (renewables) & rd_e_gerdtot (R&D % GDP)

Outputs:
  - Raw API caches in context-data/sample-inputs/
  - Normalized macro table in context-data/country_macro_indicators.csv
  - Normalized procurement notices in context-data/ted_notices_raw.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any

import requests

PROJECT_DIR = Path(__file__).resolve().parent.parent
CONTEXT_DIR = PROJECT_DIR / "context-data"
SAMPLE_INPUTS_DIR = CONTEXT_DIR / "sample-inputs"
REF_DATA_DIR = CONTEXT_DIR / "reference-data"

YEARS = list(range(2015, 2025))

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
TED_SEARCH_URL = "https://api.ted.europa.eu/v3/notices/search"
WORLDBANK_BASE = "https://api.worldbank.org/v2"

WGI_INDICATORS = {
    "wgi_gov_effectiveness": "GOV_WGI_GE.EST",
    "wgi_rule_of_law": "GOV_WGI_RL.EST",
    "wgi_control_corruption": "GOV_WGI_CC.EST",
    "wgi_political_stability": "GOV_WGI_PV.EST",
}

CACHE_FILES = {
    "eurostat_pop": SAMPLE_INPUTS_DIR / "eurostat_pop.json",
    "eurostat_gov_exp": SAMPLE_INPUTS_DIR / "eurostat_gov_exp.json",
    "eurostat_extra": SAMPLE_INPUTS_DIR / "eurostat_extra.json",
    "ted_notices": SAMPLE_INPUTS_DIR / "ted_notices.json",
    "worldbank_wgi": SAMPLE_INPUTS_DIR / "worldbank_wgi.json",
}

EUROSTAT_EXTRA_SPECS: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "pop_65_plus_pct": ("demo_pjanind", [("indic_de", "PC_Y65_MAX")]),
    "gdp_per_capita_eur": ("nama_10_pc", [("unit", "CP_EUR_HAB"), ("na_item", "B1GQ")]),
    "unemployment_rate_pct": ("une_rt_a", [("age", "Y15-74"), ("sex", "T"), ("unit", "PC_ACT")]),
    "poverty_risk_pct": ("ilc_peps01n", [("age", "TOTAL"), ("sex", "T"), ("unit", "PC")]),
    "renewable_energy_pct": ("nrg_ind_ren", [("nrg_bal", "REN"), ("unit", "PC")]),
    "rd_exp_pct_gdp": ("rd_e_gerdtot", [("sectperf", "TOTAL"), ("unit", "PC_GDP")]),
}

SOURCE_DATASETS = (
    "eurostat:demo_pjan;eurostat:demo_pjanind;eurostat:gov_10a_exp;eurostat:nama_10_pc;"
    "eurostat:une_rt_a;eurostat:ilc_peps01n;eurostat:nrg_ind_ren;"
    "eurostat:rd_e_gerdtot;worldbank:WGI;ted:v3"
)


def load_country_mapping() -> list[dict[str, str]]:
    """Load country mapping reference table."""
    path = REF_DATA_DIR / "country_mapping.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)["countries"]


def parse_eurostat_jsonstat(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Decode Eurostat JSON-stat2 response into flat record dictionaries."""
    dims: list[str] = data["id"]
    sizes: list[int] = data["size"]
    values: dict[str, float | int] = data.get("value", {})

    # Map each dimension's integer index back to its category code
    inv_maps: list[dict[int, str]] = []
    for dim in dims:
        cat_idx = data["dimension"][dim]["category"]["index"]
        inv_maps.append({idx: code for code, idx in cat_idx.items()})

    # Compute row-major strides
    strides: list[int] = []
    stride = 1
    for sz in reversed(sizes):
        strides.append(stride)
        stride *= sz
    strides.reverse()

    records: list[dict[str, Any]] = []
    for flat_key, val in values.items():
        flat_idx = int(flat_key)
        rec: dict[str, Any] = {"value": val}
        rem = flat_idx
        for i, dim in enumerate(dims):
            pos = rem // strides[i]
            rem = rem % strides[i]
            rec[dim] = inv_maps[i][pos]
        records.append(rec)
    return records


def fetch_eurostat_pop(countries: list[dict[str, str]]) -> dict[str, Any]:
    """Fetch Eurostat demo_pjan population data."""
    params = (
        [("geo", c["eurostat_code"]) for c in countries]
        + [("age", "TOTAL"), ("sex", "T")]
        + [("time", str(y)) for y in YEARS]
    )
    resp = requests.get(f"{EUROSTAT_BASE}/demo_pjan", params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()


def fetch_eurostat_gov_exp(countries: list[dict[str, str]]) -> dict[str, Any]:
    """Fetch Eurostat gov_10a_exp general government expenditure by COFOG99."""
    params = (
        [("geo", c["eurostat_code"]) for c in countries]
        + [("cofog99", c) for c in ["TOTAL", "GF01", "GF07", "GF09", "GF10"]]
        + [("sector", "S13"), ("na_item", "TE")]
        + [("unit", u) for u in ["PC_GDP", "MIO_EUR"]]
        + [("time", str(y)) for y in YEARS]
    )
    resp = requests.get(f"{EUROSTAT_BASE}/gov_10a_exp", params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()


def fetch_eurostat_extra(countries: list[dict[str, str]]) -> dict[str, Any]:
    """Fetch Economy, Labour, Wellbeing, Climate/Energy, and R&D datasets from Eurostat."""
    base_geo_time = [("geo", c["eurostat_code"]) for c in countries] + [
        ("time", str(y)) for y in YEARS
    ]
    out: dict[str, Any] = {}
    for col_name, (dataset_id, extra_params) in EUROSTAT_EXTRA_SPECS.items():
        resp = requests.get(
            f"{EUROSTAT_BASE}/{dataset_id}",
            params=base_geo_time + extra_params,
            timeout=60,
        )
        resp.raise_for_status()
        out[col_name] = resp.json()
    return out


def _post_with_retry(url: str, payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    """POST JSON with retry/backoff for TED API rate limits (HTTP 429/5xx)."""
    for attempt in range(5):
        resp = requests.post(url, json=payload, timeout=timeout)
        if resp.status_code in (429, 500, 502, 503, 504):
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after and retry_after.isdigit() else (1.5 * (2**attempt))
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp.json()
    resp.raise_for_status()
    return resp.json()


def fetch_ted_notices(countries: list[dict[str, str]], limit_per_country: int = 15) -> dict[str, Any]:
    """Fetch recent TED notices and annual total + healthcare notice counts per country."""
    notices_by_country: dict[str, Any] = {}
    annual_counts: dict[str, dict[str, int]] = {}
    healthcare_counts: dict[str, dict[str, int]] = {}

    fields = ["ND", "TI", "CY", "PD", "BT-262-Lot", "BT-262-Procedure", "classification-cpv"]
    for c in countries:
        iso3 = c["ted_code"]
        payload = {
            "query": f"CY={iso3} AND PD>=20240101",
            "fields": fields,
            "limit": limit_per_country,
        }
        notices_by_country[iso3] = _post_with_retry(TED_SEARCH_URL, payload, timeout=30)
        time.sleep(0.3)

        annual_counts[iso3] = {}
        healthcare_counts[iso3] = {}
        for yr in YEARS:
            cnt_payload = {
                "query": f"CY={iso3} AND PD>={yr}0101 AND PD<={yr}1231",
                "fields": ["ND"],
                "limit": 1,
            }
            cnt_json = _post_with_retry(TED_SEARCH_URL, cnt_payload, timeout=30)
            annual_counts[iso3][str(yr)] = int(cnt_json.get("totalNoticeCount", 0))
            time.sleep(0.3)

            hc_payload = {
                "query": (
                    f"CY={iso3} AND PD>={yr}0101 AND PD<={yr}1231 "
                    "AND (classification-cpv=33* OR classification-cpv=851*)"
                ),
                "fields": ["ND"],
                "limit": 1,
            }
            hc_json = _post_with_retry(TED_SEARCH_URL, hc_payload, timeout=30)
            healthcare_counts[iso3][str(yr)] = int(hc_json.get("totalNoticeCount", 0))
            time.sleep(0.3)

    return {
        "notices_by_country": notices_by_country,
        "annual_counts": annual_counts,
        "healthcare_counts": healthcare_counts,
    }


def fetch_worldbank_wgi(countries: list[dict[str, str]]) -> dict[str, Any]:
    """Fetch World Bank Worldwide Governance Indicators (WGI) with fallback to existing cache."""
    country_str = ";".join(c["worldbank_code"] for c in countries)
    date_range = f"{min(YEARS)}:{max(YEARS)}"
    result: dict[str, Any] = {}
    cache_path = CACHE_FILES["worldbank_wgi"]
    try:
        for col_name, indicator_id in WGI_INDICATORS.items():
            url = f"{WORLDBANK_BASE}/country/{country_str}/indicator/{indicator_id}"
            for attempt in range(2):
                try:
                    resp = requests.get(
                        url,
                        params={"format": "json", "date": date_range, "per_page": 100},
                        timeout=25,
                    )
                    resp.raise_for_status()
                    result[col_name] = resp.json()
                    break
                except requests.RequestException:
                    if attempt == 1:
                        raise
                    time.sleep(1.5)
        return result
    except requests.RequestException as exc:
        if cache_path.exists():
            print(f"  World Bank API slow/unavailable ({exc}); using cached worldbank_wgi.json.")
            return json.loads(cache_path.read_text(encoding="utf-8"))
        raise


def load_or_fetch_all(countries: list[dict[str, str]], refresh: bool) -> dict[str, Any]:
    """Load raw API payloads from cache or fetch fresh copies if --refresh or missing."""
    SAMPLE_INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    fetchers = {
        "eurostat_pop": lambda: fetch_eurostat_pop(countries),
        "eurostat_gov_exp": lambda: fetch_eurostat_gov_exp(countries),
        "eurostat_extra": lambda: fetch_eurostat_extra(countries),
        "ted_notices": lambda: fetch_ted_notices(countries, limit_per_country=15),
        "worldbank_wgi": lambda: fetch_worldbank_wgi(countries),
    }

    data: dict[str, Any] = {}
    for key, path in CACHE_FILES.items():
        if not refresh and path.exists():
            data[key] = json.loads(path.read_text(encoding="utf-8"))
        else:
            print(f"Fetching {key}...")
            data[key] = fetchers[key]()
            path.write_text(json.dumps(data[key], indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"  Saved raw cache: {path.relative_to(PROJECT_DIR)}")
    return data


def build_macro_indicators(
    countries: list[dict[str, str]], raw: dict[str, Any]
) -> list[dict[str, Any]]:
    """Normalize Eurostat, World Bank WGI, and TED counts into country-year macro rows."""
    pop_lookup: dict[tuple[str, int], int] = {}
    for rec in parse_eurostat_jsonstat(raw["eurostat_pop"]):
        pop_lookup[(rec["geo"], int(rec["time"]))] = int(rec["value"])

    gov_lookup: dict[tuple[str, int, str, str], float] = {}
    for rec in parse_eurostat_jsonstat(raw["eurostat_gov_exp"]):
        gov_lookup[(rec["geo"], int(rec["time"]), rec["cofog99"], rec["unit"])] = float(
            rec["value"]
        )

    wgi_lookup: dict[tuple[str, int, str], float] = {}
    for col_name, payload in raw["worldbank_wgi"].items():
        rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        for item in rows:
            if item.get("value") is not None:
                wgi_lookup[(item["countryiso3code"], int(item["date"]), col_name)] = float(
                    item["value"]
                )

    extra_lookup: dict[tuple[str, int, str], float] = {}
    for col_name, payload in raw["eurostat_extra"].items():
        for rec in parse_eurostat_jsonstat(payload):
            extra_lookup[(rec["geo"], int(rec["time"]), col_name)] = float(rec["value"])

    annual_counts = raw["ted_notices"]["annual_counts"]
    healthcare_counts = raw["ted_notices"].get("healthcare_counts", {})

    def _opt_round(val: float | None, digits: int) -> float | str:
        return round(val, digits) if val is not None else ""

    output_rows: list[dict[str, Any]] = []
    for c in countries:
        iso2 = c["iso2"]
        iso3 = c["iso3"]
        name = c["country_name"]
        for yr in YEARS:
            pop = pop_lookup[(iso2, yr)]
            pop_65 = extra_lookup.get((iso2, yr, "pop_65_plus_pct"))
            gov_total_pct = gov_lookup[(iso2, yr, "TOTAL", "PC_GDP")]
            gov_health_pct = gov_lookup[(iso2, yr, "GF07", "PC_GDP")]
            gov_social_pct = gov_lookup[(iso2, yr, "GF10", "PC_GDP")]
            gov_edu_pct = gov_lookup[(iso2, yr, "GF09", "PC_GDP")]
            gov_total_mio = gov_lookup[(iso2, yr, "TOTAL", "MIO_EUR")]
            gov_health_mio = gov_lookup[(iso2, yr, "GF07", "MIO_EUR")]
            gov_per_capita = round((gov_total_mio * 1_000_000.0) / pop, 2)
            gov_health_per_capita = round((gov_health_mio * 1_000_000.0) / pop, 2)

            ted_cnt = annual_counts[iso3][str(yr)]
            ted_per_mil = round((ted_cnt / pop) * 1_000_000.0, 2)
            ted_hc_cnt = healthcare_counts.get(iso3, {}).get(str(yr), 0)
            ted_hc_per_mil = round((ted_hc_cnt / pop) * 1_000_000.0, 2)
            ted_hc_per_100k_65 = (
                round((ted_hc_cnt / (pop * (pop_65 / 100.0))) * 100_000.0, 2)
                if pop_65
                else ""
            )

            output_rows.append(
                {
                    "country_code": iso3,
                    "country_name": name,
                    "year": yr,
                    "population": pop,
                    "pop_65_plus_pct": _opt_round(pop_65, 2),
                    "gov_exp_total_pct_gdp": round(gov_total_pct, 2),
                    "gov_exp_health_pct_gdp": round(gov_health_pct, 2),
                    "gov_exp_social_pct_gdp": round(gov_social_pct, 2),
                    "gov_exp_edu_pct_gdp": round(gov_edu_pct, 2),
                    "gov_exp_total_mio_eur": round(gov_total_mio, 2),
                    "gov_exp_per_capita_eur": gov_per_capita,
                    "gov_health_exp_per_capita_eur": gov_health_per_capita,
                    "wgi_gov_effectiveness": _opt_round(
                        wgi_lookup.get((iso3, yr, "wgi_gov_effectiveness")), 4
                    ),
                    "wgi_rule_of_law": _opt_round(
                        wgi_lookup.get((iso3, yr, "wgi_rule_of_law")), 4
                    ),
                    "wgi_control_corruption": _opt_round(
                        wgi_lookup.get((iso3, yr, "wgi_control_corruption")), 4
                    ),
                    "wgi_political_stability": _opt_round(
                        wgi_lookup.get((iso3, yr, "wgi_political_stability")), 4
                    ),
                    "gdp_per_capita_eur": _opt_round(
                        extra_lookup.get((iso2, yr, "gdp_per_capita_eur")), 2
                    ),
                    "unemployment_rate_pct": _opt_round(
                        extra_lookup.get((iso2, yr, "unemployment_rate_pct")), 2
                    ),
                    "poverty_risk_pct": _opt_round(
                        extra_lookup.get((iso2, yr, "poverty_risk_pct")), 2
                    ),
                    "renewable_energy_pct": _opt_round(
                        extra_lookup.get((iso2, yr, "renewable_energy_pct")), 2
                    ),
                    "rd_exp_pct_gdp": _opt_round(
                        extra_lookup.get((iso2, yr, "rd_exp_pct_gdp")), 2
                    ),
                    "ted_notice_count": ted_cnt,
                    "ted_notices_per_million": ted_per_mil,
                    "ted_healthcare_notice_count": ted_hc_cnt,
                    "ted_healthcare_notices_per_million": ted_hc_per_mil,
                    "ted_healthcare_notices_per_100k_65plus": ted_hc_per_100k_65,
                    "source_datasets": SOURCE_DATASETS,
                }
            )
    return output_rows


def _pick_cpv_code(notice: dict[str, Any]) -> str:
    """Extract primary CPV code from TED v3 notice fields."""
    for field in ("BT-262-Lot", "BT-262-Procedure", "classification-cpv"):
        val = notice.get(field)
        if isinstance(val, list) and val:
            return str(val[0])
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _pick_title(notice: dict[str, Any], preferred_lang: str) -> tuple[str, str]:
    """Extract title text and language code, preferring the country's native language."""
    ti = notice.get("TI") or {}
    if isinstance(ti, str):
        return ti.strip(), preferred_lang
    if preferred_lang in ti and ti[preferred_lang]:
        return str(ti[preferred_lang]).strip(), preferred_lang
    if "eng" in ti and ti["eng"]:
        return str(ti["eng"]).strip(), "eng"
    for lang, text in ti.items():
        if text:
            return str(text).strip(), lang
    return "", ""


def build_ted_notices_raw(
    countries: list[dict[str, str]], raw: dict[str, Any]
) -> list[dict[str, Any]]:
    """Normalize TED v3 notices into flat CSV rows."""
    lang_map = {c["ted_code"]: c["ted_native_lang"] for c in countries}
    notices_by_country = raw["ted_notices"]["notices_by_country"]

    rows: list[dict[str, Any]] = []
    for c in countries:
        iso3 = c["ted_code"]
        preferred_lang = lang_map[iso3]
        payload = notices_by_country.get(iso3, {})
        for notice in payload.get("notices", []):
            notice_id = str(notice.get("ND") or notice.get("publication-number") or "").strip()
            pub_date = str(notice.get("PD") or "").rstrip("Z").strip()
            title_raw, title_lang = _pick_title(notice, preferred_lang)
            cpv_code = _pick_cpv_code(notice)
            links_html = (notice.get("links") or {}).get("html") or {}
            source_url = (
                links_html.get("ENG")
                or next(iter(links_html.values()), "")
                or f"https://ted.europa.eu/en/notice/-/detail/{notice_id}"
            )
            rows.append(
                {
                    "notice_id": notice_id,
                    "country_code": iso3,
                    "publication_date": pub_date,
                    "title_raw": title_raw,
                    "title_lang": title_lang,
                    "cpv_code": cpv_code,
                    "source_url": source_url,
                }
            )
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write normalized rows to CSV with UTF-8 encoding."""
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest EU open data for GAIK Hackathon.")
    parser.add_argument(
        "--use-cache",
        action="store_true",
        default=True,
        help="Use cached raw API responses if available (default: True).",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        default=False,
        help="Force re-fetching from live APIs and overwrite cache.",
    )
    args = parser.parse_args()

    countries = load_country_mapping()
    raw = load_or_fetch_all(countries, refresh=args.refresh)

    macro_rows = build_macro_indicators(countries, raw)
    macro_cols = [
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
    macro_path = CONTEXT_DIR / "country_macro_indicators.csv"
    write_csv(macro_path, macro_cols, macro_rows)
    print(f"Wrote {len(macro_rows)} rows to {macro_path.relative_to(PROJECT_DIR)}")

    ted_rows = build_ted_notices_raw(countries, raw)
    ted_cols = [
        "notice_id",
        "country_code",
        "publication_date",
        "title_raw",
        "title_lang",
        "cpv_code",
        "source_url",
    ]
    ted_path = CONTEXT_DIR / "ted_notices_raw.csv"
    write_csv(ted_path, ted_cols, ted_rows)
    print(f"Wrote {len(ted_rows)} rows to {ted_path.relative_to(PROJECT_DIR)}")


if __name__ == "__main__":
    main()
