# EU Cross-Sector Benchmarking Executive Brief

- **Generated:** 2026-12-03 11:28:39 UTC
- **LLM Provider:** `openai`
- **Scope:** Finland (`FIN`), Sweden (`SE`/`SWE`), Estonia (`EST`), Germany (`DEU`), Netherlands (`NLD`), France (`FRA`) (2022-2024)
- **Sources:** Eurostat (`demo_pjan`, `gov_10a_exp`, `nama_10_pc`, `une_rt_a`, `ilc_peps01n`, `nrg_ind_ren`, `rd_e_gerdtot`), World Bank WGI, TED Procurement Notices

## Key Findings

### 1. Compare 2024 total government expenditure per capita (EUR), health expenditure (% of GDP), and TED procurement notices per million residents across all 6 countries, ordered by expenditure per capita.

**Data-trust score: 0.98 (high)**

#### Summary (EN)
| Rank | Country | Government expenditure per capita (EUR) | Health expenditure (% of GDP) | TED notices per million residents |
|---:|---|---:|---:|---:|
| 1 | Finland | 28,439.91 | 7.7% | 2,545.39 |
| 2 | Netherlands | 27,783.40 | 7.3% | 1,200.75 |
| 3 | Sweden | 26,719.19 | 7.4% | 2,168.46 |
| 4 | Germany | 25,638.85 | 7.6% | 1,951.34 |
| 5 | France | 24,345.58 | 8.9% | 1,382.52 |
| 6 | Estonia | 12,742.25 | 6.3% | 5,221.55 |

Estonia had the most TED notices per million despite the lowest government expenditure per capita. France had the highest health expenditure share of GDP.

#### Tiivistelmä (FI)
Järjestyksessä Finland (28,439.91 EUR asukasta kohti; 7.7% BKT:stä terveydenhuoltoon; 2,545.39 TED-ilmoitusta miljoonaa asukasta kohti), Netherlands (27,783.40; 7.3%; 1,200.75), Sweden (26,719.19; 7.4%; 2,168.46) ja Germany (25,638.85; 7.6%; 1,951.34) sijoittuivat sijoille 1–4. France oli viides (24,345.58; 8.9%; 1,382.52) ja Estonia kuudes (12,742.25; 6.3%; 5,221.55). Estonia kirjasi eniten TED-ilmoituksia asukasta kohti, vaikka sen julkiset menot asukasta kohti olivat pienimmät; France käytti terveydenhuoltoon suurimman osuuden BKT:staan.

#### Comparison table
| country_code | country_name | total_government_expenditure_per_capita_eur | health_expenditure_pct_gdp | ted_procurement_notices_per_million |
| --- | --- | --- | --- | --- |
| FIN | Finland | 28439.91 | 7.7 | 2545.39 |
| NLD | Netherlands | 27783.4 | 7.3 | 1200.75 |
| SWE | Sweden | 26719.19 | 7.4 | 2168.46 |
| DEU | Germany | 25638.85 | 7.6 | 1951.34 |
| FRA | France | 24345.58 | 8.9 | 1382.52 |
| EST | Estonia | 12742.25 | 6.3 | 5221.55 |

#### Query used
```sql
SELECT
  country_code,
  country_name,
  gov_exp_per_capita_eur AS total_government_expenditure_per_capita_eur,
  gov_exp_health_pct_gdp AS health_expenditure_pct_gdp,
  ted_notices_per_million AS ted_procurement_notices_per_million
FROM macro
WHERE year = 2024
ORDER BY gov_exp_per_capita_eur DESC;
```

#### Data origin
Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).

#### Researcher review
Not needed: the trust score is above the review threshold (0.80).
- SQL executed cleanly (+35)
- Non-empty result (6 rows, +20)
- Read-only sqlglot-validated SQL (+20)
- AI-enriched TED notices (7.8% flagged for review, +23)

#### Limitations
- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).

#### References
1. Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan
2. Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp
3. Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/
4. World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST
5. TED Search API v3 - https://api.ted.europa.eu/v3/notices/search

### 2. How do World Bank political stability and government effectiveness scores in 2024 compare between Nordic/Baltic countries (FIN, SWE, EST) and Western European countries (DEU, NLD, FRA), alongside their social protection spending (% of GDP)?

**Data-trust score: 1.00 (high)**

#### Summary (EN)
In 2024, the Nordic/Baltic group (FIN, SWE, EST) averaged **0.784** for political stability and **1.636** for government effectiveness, compared with **0.198** and **1.493**, respectively, for the Western European group (DEU, NLD, FRA).

Average social protection spending was **19.77% of GDP** for the Nordic/Baltic group and **20.23%** for the Western European group. All three countries in each group had scores for both governance measures.

#### Tiivistelmä (FI)
Vuonna 2024 Pohjoismais-balttilaisen ryhmän (FIN, SWE, EST) poliittisen vakauden keskiarvo oli 0.784 ja hallinnon tehokkuuden 1.636, kun taas Länsi-Euroopan ryhmän (DEU, NLD, FRA) vastaavat keskiarvot olivat 0.198 ja 1.493. Sosiaaliturvamenot olivat keskimäärin 19.77% BKT:stä Pohjoismais-balttilaisessa ryhmässä ja 20.23% Länsi-Euroopan ryhmässä; molempien ryhmien kaikkien kolmen maan pisteet sisältyivät kumpaankin hallintomittariin.

#### Comparison table
| country_group | avg_political_stability_score | political_stability_countries_with_scores | avg_government_effectiveness_score | government_effectiveness_countries_with_scores | avg_social_protection_spending_pct_gdp |
| --- | --- | --- | --- | --- | --- |
| Nordic/Baltic | 0.7841999999999999 | 3 | 1.6358333333333333 | 3 | 19.766666666666666 |
| Western European | 0.19816666666666663 | 3 | 1.4934 | 3 | 20.233333333333334 |

#### Query used
```sql
SELECT
  CASE
    WHEN country_code IN ('FIN', 'SWE', 'EST') THEN 'Nordic/Baltic'
    WHEN country_code IN ('DEU', 'NLD', 'FRA') THEN 'Western European'
  END AS country_group,
  AVG(wgi_political_stability) AS avg_political_stability_score,
  COUNT(wgi_political_stability) AS political_stability_countries_with_scores,
  AVG(wgi_gov_effectiveness) AS avg_government_effectiveness_score,
  COUNT(wgi_gov_effectiveness) AS government_effectiveness_countries_with_scores,
  AVG(gov_exp_social_pct_gdp) AS avg_social_protection_spending_pct_gdp
FROM macro
WHERE year = 2024
  AND country_code IN ('FIN', 'SWE', 'EST', 'DEU', 'NLD', 'FRA')
GROUP BY country_group
ORDER BY country_group
```

#### Data origin
Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).

#### Researcher review
Not needed: the trust score is above the review threshold (0.80).
- SQL executed cleanly (+35)
- Non-empty result (2 rows, +20)
- Read-only sqlglot-validated SQL (+20)
- Official Eurostat/WGI indicators only (+25)

#### Limitations
- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).

#### References
1. Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan
2. Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp
3. Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/
4. World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST
5. TED Search API v3 - https://api.ted.europa.eu/v3/notices/search

### 3. Across the enriched TED procurement notices, which unified procurement categories appear most frequently per country, and how many notices are flagged for human review?

**Data-trust score: 0.98 (high)**

#### Summary (EN)
- **DEU:** Infrastructure & Construction — 10 notices; **2** flagged for human review.
- **EST:** Energy & Environment — 6 notices; **0** flagged.
- **FIN:** Infrastructure & Construction — 5 notices; **2** flagged.
- **FRA:** Consulting & Professional Services and General Administration & Supplies — 4 notices each; **2** flagged.
- **NLD:** Infrastructure & Construction — 6 notices; **0** flagged.
- **SWE:** Infrastructure & Construction — 4 notices; **1** flagged.

#### Tiivistelmä (FI)
DEU:ssa infrastruktuuri- ja rakennusalalla oli 10 ilmoitusta, joista 2 merkittiin ihmisen tarkistettaviksi; FIN:ssä vastaavat luvut olivat 5 ja 2, ja NLD:ssä 6 ja 0. EST:ssä energia- ja ympäristöalalla oli 6 ilmoitusta, eikä yhtäkään merkitty tarkistettavaksi. FRA:ssa konsultointi- ja asiantuntijapalveluissa sekä yleishallinnossa ja tarvikkeissa oli kummassakin 4 ilmoitusta, joista yhteensä 2 merkittiin tarkistettaviksi; SWE:ssä infrastruktuuri- ja rakennusalalla oli 4 ilmoitusta, joista 1 merkittiin tarkistettavaksi.

#### Comparison table
| country_code | most_frequent_category | notice_count | human_review_count |
| --- | --- | --- | --- |
| DEU | Infrastructure & Construction | 10 | 2 |
| EST | Energy & Environment | 6 | 0 |
| FIN | Infrastructure & Construction | 5 | 2 |
| FRA | Consulting & Professional Services | 4 | 2 |
| FRA | General Administration & Supplies | 4 | 2 |
| NLD | Infrastructure & Construction | 6 | 0 |
| SWE | Infrastructure & Construction | 4 | 1 |

#### Query used
```sql
WITH category_counts AS (
    SELECT
        country_code,
        unified_category,
        COUNT(*) AS notice_count
    FROM notices
    GROUP BY country_code, unified_category
), ranked_categories AS (
    SELECT
        country_code,
        unified_category,
        notice_count,
        RANK() OVER (PARTITION BY country_code ORDER BY notice_count DESC) AS category_rank
    FROM category_counts
), review_counts AS (
    SELECT
        country_code,
        COUNT(*) FILTER (WHERE needs_human_review) AS human_review_count
    FROM notices
    GROUP BY country_code
)
SELECT
    r.country_code,
    r.unified_category AS most_frequent_category,
    r.notice_count,
    v.human_review_count
FROM ranked_categories AS r
JOIN review_counts AS v USING (country_code)
WHERE r.category_rank = 1
ORDER BY r.country_code, r.unified_category
```

#### Data origin
Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).

#### Researcher review
Not needed: the trust score is above the review threshold (0.80).
- SQL executed cleanly (+35)
- Non-empty result (7 rows, +20)
- Read-only sqlglot-validated SQL (+20)
- AI-enriched TED notices (7.8% flagged for review, +23)

#### Limitations
- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).

#### References
1. Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan
2. Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp
3. Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/
4. World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST
5. TED Search API v3 - https://api.ted.europa.eu/v3/notices/search

### 4. Which countries show the highest share of Green or Digital procurement signals in the enriched TED notices, and what are their 2024 government effectiveness scores?

**Data-trust score: 0.98 (high)**

#### Summary (EN)
Finland has the highest Green or Digital procurement signal share, at 40%. The countries are ranked below:

| Country | Share | 2024 government effectiveness |
|---|---:|---:|
| Finland | 40.0% | 1.8128 |
| Netherlands | 20.0% | 1.77 |
| Sweden | 13.3% | 1.7701 |
| Germany | 6.7% | 1.5062 |
| France | 6.7% | 1.204 |
| Estonia | 0.0% | 1.3246 |

#### Tiivistelmä (FI)
Finlandilla on suurin vihreiden tai digitaalisten hankintojen osuus, 40.0%; seuraavina ovat Netherlands 20.0%, Sweden 13.3%, Germany 6.7%, France 6.7% ja Estonia 0.0%. Vuoden 2024 hallinnon tehokkuusluvut ovat vastaavasti Finland 1.8128, Netherlands 1.77, Sweden 1.7701, Germany 1.5062, France 1.204 ja Estonia 1.3246.

#### Comparison table
| country_code | country_name | total_notices | green_or_digital_notices | green_or_digital_share | gov_effectiveness_2024 |
| --- | --- | --- | --- | --- | --- |
| FIN | Finland | 15 | 6 | 0.4 | 1.8128 |
| NLD | Netherlands | 15 | 3 | 0.2 | 1.77 |
| SWE | Sweden | 15 | 2 | 0.13333333333333333 | 1.7701 |
| DEU | Germany | 15 | 1 | 0.06666666666666667 | 1.5062 |
| FRA | France | 15 | 1 | 0.06666666666666667 | 1.204 |
| EST | Estonia | 15 | 0 | 0.0 | 1.3246 |

#### Query used
```sql
WITH country_shares AS (
    SELECT
        country_code,
        COUNT(*) AS total_notices,
        COUNT(*) FILTER (WHERE green_or_digital_signal IN ('Green', 'Digital')) AS green_or_digital_notices
    FROM notices
    GROUP BY country_code
)
SELECT
    s.country_code,
    m.country_name,
    s.total_notices,
    s.green_or_digital_notices,
    s.green_or_digital_notices::DOUBLE / s.total_notices AS green_or_digital_share,
    m.wgi_gov_effectiveness AS gov_effectiveness_2024
FROM country_shares AS s
JOIN macro AS m
    ON m.country_code = s.country_code
   AND m.year = 2024
ORDER BY green_or_digital_share DESC, s.country_code
```

#### Data origin
Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).

#### Researcher review
Not needed: the trust score is above the review threshold (0.80).
- SQL executed cleanly (+35)
- Non-empty result (6 rows, +20)
- Read-only sqlglot-validated SQL (+20)
- AI-enriched TED notices (7.8% flagged for review, +23)

#### Limitations
- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).

#### References
1. Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan
2. Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp
3. Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/
4. World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST
5. TED Search API v3 - https://api.ted.europa.eu/v3/notices/search

### 5. Compare 2024 GDP per capita (EUR), unemployment rate (%), poverty/social exclusion risk (%), renewable energy share (%), and R&D expenditure (% of GDP) across all 6 countries, ordered by R&D expenditure.

**Data-trust score: 1.00 (high)**

#### Summary (EN)
| Country | GDP per capita (EUR) | Unemployment (%) | Poverty/social exclusion risk (%) | Renewable energy (%) | R&D expenditure (% of GDP) |
|---|---:|---:|---:|---:|---:|
| Sweden | 53,010 | 8.4 | 17.5 | 62.85 | 3.53 |
| Finland | 49,130 | 8.4 | 16.8 | 52.12 | 3.22 |
| Germany | 52,530 | 3.5 | 21.1 | 22.47 | 3.12 |
| Netherlands | 61,980 | 3.7 | 15.4 | 20.18 | 2.37 |
| France | 42,680 | 7.4 | 20.5 | 23.23 | 2.18 |
| Estonia | 29,010 | 7.6 | 22.2 | 42.23 | 1.98 |

Ordered from highest to lowest R&D expenditure.

#### Tiivistelmä (FI)
Maat ovat järjestyksessä suurimmasta pienimpään T&K-menojen BKT-osuuden mukaan: Sweden — BKT asukasta kohti 53,010 EUR, työttömyys 8.4 %, köyhyys- tai syrjäytymisriski 17.5 %, uusiutuva energia 62.85 % ja T&K-menot 3.53 % BKT:stä; Finland — 49,130 EUR, 8.4 %, 16.8 %, 52.12 % ja 3.22 %; Germany — 52,530 EUR, 3.5 %, 21.1 %, 22.47 % ja 3.12 %. Netherlands — 61,980 EUR, 3.7 %, 15.4 %, 20.18 % ja 2.37 %; France — 42,680 EUR, 7.4 %, 20.5 %, 23.23 % ja 2.18 %; Estonia — 29,010 EUR, 7.6 %, 22.2 %, 42.23 % ja 1.98 %.

#### Comparison table
| country_name | gdp_per_capita_eur | unemployment_rate_pct | poverty_risk_pct | renewable_energy_pct | rd_exp_pct_gdp |
| --- | --- | --- | --- | --- | --- |
| Sweden | 53010.0 | 8.4 | 17.5 | 62.85 | 3.53 |
| Finland | 49130.0 | 8.4 | 16.8 | 52.12 | 3.22 |
| Germany | 52530.0 | 3.5 | 21.1 | 22.47 | 3.12 |
| Netherlands | 61980.0 | 3.7 | 15.4 | 20.18 | 2.37 |
| France | 42680.0 | 7.4 | 20.5 | 23.23 | 2.18 |
| Estonia | 29010.0 | 7.6 | 22.2 | 42.23 | 1.98 |

#### Query used
```sql
SELECT country_name, gdp_per_capita_eur, unemployment_rate_pct, poverty_risk_pct, renewable_energy_pct, rd_exp_pct_gdp FROM macro WHERE year = 2024 ORDER BY rd_exp_pct_gdp DESC
```

#### Data origin
Normalized open data from Eurostat, World Bank WGI, and TED Search API v3 (cached locally in `context-data/`).

#### Researcher review
Not needed: the trust score is above the review threshold (0.80).
- SQL executed cleanly (+35)
- Non-empty result (6 rows, +20)
- Read-only sqlglot-validated SQL (+20)
- Official Eurostat/WGI indicators only (+25)

#### Limitations
- Country scope covers FIN, SWE, EST, DEU, NLD, FRA (2015-2024); TED enrichment covers 15 recent notices per country (90 total).

#### References
1. Eurostat demo_pjan - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan
2. Eurostat gov_10a_exp - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp
3. Eurostat nama_10_pc, une_rt_a, ilc_peps01n, nrg_ind_ren, rd_e_gerdtot - https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/
4. World Bank WGI - https://api.worldbank.org/v2/country/FIN;SWE;EST;DEU;NLD;FRA/indicator/GOV_WGI_GE.EST
5. TED Search API v3 - https://api.ted.europa.eu/v3/notices/search
