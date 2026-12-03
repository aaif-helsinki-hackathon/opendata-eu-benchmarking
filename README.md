# EU Open Data Intelligence (GAIK Cross-Sector Benchmarking)

Cross-sector EU benchmarking pipeline combining 7 EU policy sectors — **Demography** (Eurostat `demo_pjan`), **Financial & Public Procurement** (Eurostat `gov_10a_exp` COFOG + TED EU Procurement Notices), **Political/Governance** (World Bank WGI), **Economy & Labour** (`nama_10_pc`, `une_rt_a`), **Wellbeing & Social Inclusion** (`ilc_peps01n`), **Climate & Energy** (`nrg_ind_ren`), and **Digital & R&D** (`rd_e_gerdtot`) — across six countries: Finland (`FI`), Sweden (`SE`), Estonia (`EE`), Germany (`DE`), Netherlands (`NL`), and France (`FR`) over 2015-2024. Built for policy analysts and procurement strategists to replace manual spreadsheet joins with SQL-grounded benchmarking and auditable AI enrichment.

- **Team:** OpenData
- **GAIK use:**
  - `get_llm_config` for unified LLM client configuration (OpenAI-compatible or EU-hosted CSC Aitta / LUMI).
  - `DataExtractor` with `source_tracing` for structured extraction and verbatim evidence quotes from TED procurement notices, paired with a human-in-the-loop review gate for low-confidence mappings.
  - `TabularAgent` backed by DuckDB and `sqlglot`-validated read-only SQL for cross-sector benchmarking queries.
  - `FieldsToDocx` (plus Markdown export) for generating structured executive briefs.
- **Setup (Linux / Windows):**
  1. **Linux (shared GAIK venv):**
     ```bash
     source /mnt/even-more-data/gaik-toolkit/.venv/bin/activate
     ```
  2. **Windows (standalone):**
     ```powershell
     git clone https://github.com/aaif-helsinki-hackathon/opendata-eu-benchmarking.git
     cd opendata-eu-benchmarking
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     pip install -r requirements.txt
     copy .env.example .env   # then add OPENAI_API_KEY / AITTA_API_KEY
     python solution\dashboard.py
     ```
  3. Configure LLM credentials in `.env` (`OPENAI_API_KEY` or `AITTA_API_KEY`). Do not commit secrets.
- **Run:**
  ```bash
  /mnt/even-more-data/gaik-toolkit/.venv/bin/python solution/run_pipeline.py
  # Or launch interactive live Q&A in your terminal:
  /mnt/even-more-data/gaik-toolkit/.venv/bin/python solution/benchmark.py -i
  # Or launch the interactive web dashboard (http://127.0.0.1:8000):
  /mnt/even-more-data/gaik-toolkit/.venv/bin/python solution/dashboard.py
  ```

## Visual Showcase

![EU Cross-Sector Benchmarking Showcase](sample-outputs/demo_showcase.gif)
  Outputs (normalized DuckDB/tabular datasets, enriched TED records with review flags, benchmarking query results, and `.docx` / `.md` briefs) are written to the configured output directory and `sample-outputs/`.
- **Status and limitations:**
  - Covers Option 1 (multi-source data integration), Option 2 (AI enrichment with `source_tracing` and low-confidence human review queue), and Option 3 (`TabularAgent` DuckDB benchmarking + `FieldsToDocx` / Markdown brief export).
  - Requires valid LLM API credentials for Option 2 and Option 3 agent steps; offline runs cannot execute live LLM extraction or natural-language SQL generation.
  - Low-confidence TED procurement classifications are flagged for human review rather than auto-accepted.
  - Country scope is fixed to `FI`, `SE`, `EE`, `DE`, `NL`, and `FR`; expanding to additional EU member states requires updating the country filter and ISO-2/ISO-3 mapping table.

## Repository structure

- **Use case:** [docs/USE_CASE_CANVAS.md](docs/USE_CASE_CANVAS.md)
- **Code and pipeline:** [`solution/`](solution/) (`solution/run_pipeline.py`)
- **Context and sample inputs:** [`context-data/`](context-data/) (`reference-data/`, `sample-inputs/`, `templates/`)
- **Sample outputs:** [`sample-outputs/`](sample-outputs/)
- **Optional demo notes:** [docs/DEMONSTRATION_OPTIONAL.md](docs/DEMONSTRATION_OPTIONAL.md)

## Provenance & Open Knowledge Foundation (OKFN) Reference

This project draws directly on **Open Knowledge Foundation (OKFN)**'s 2026 report, *Available data != Accessible data: 6 steps to a data provenance framework for AI agents* ([TTWW-AI.pdf](https://mcp.okfn.org/TTWW-AI.pdf)):

- **Available != Accessible:** Raw EU portals (Eurostat, TED, World Bank) publish open data, but fragmented schemas, CPV codes, and 24 languages block non-technical users. Our pipeline bridges that gap into one harmonised DuckDB model with natural-language Q&A.
- **Direct Source Provenance:** Rather than letting an LLM answer from memory, every metric is computed via `sqlglot`-validated read-only SQL (`TabularAgent`) and returned alongside the exact SQL query, data origin, and numbered API references.
- **Record-Level Traceability & Human Oversight:** Every AI-enriched TED procurement classification carries a verbatim `evidence_quote` (`DataExtractor`), a Data-Trust Score (`0.00–1.00`), and a Researcher Review Gate for low-confidence or CPV-mismatched rows.
