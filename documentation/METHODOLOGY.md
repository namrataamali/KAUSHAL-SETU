# Analytical methodology

## Research design

Kaushal-Setu is an exploratory, descriptive labour-market analytics project. It asks four questions:

1. What are the employment outcomes associated with formal vocational training?
2. Which states have below-benchmark education/training participation or above-benchmark youth unemployment, and how widely do government skill programmes reach?
3. Which demographic groups experience participation and employment gaps?
4. What priorities can be identified for review, programme delivery and skill alignment?

## Pipeline

### 1. Source acquisition and extraction

The project uses the PLFS 2025 published tables and MSDE Annual Report 2024–25. The Python workflow contains download, extraction and inspection scripts, including `download_plfs.py`, `extract_msde_state.py`, `inspect_plfs_estimation.py` and table-specific cleaning scripts.

Tabular inputs were organised into `data/raw/` and standardised outputs into `data/processed/`. PDF extraction and tabular processing used PyMuPDF, Python and Pandas.

### 2. Cleaning and data quality

The extraction and cleaning workflow separates geography, age group, sex/gender, residence, education and training-field dimensions from analytical values. State naming is reconciled across PLFS and programme sources, including historical or merged geography labels. Values are kept at their intended population grain.

Quality review includes:

- Schema and data-type inventories.
- Duplicate and missing-value checks.
- Reconciliation of source totals and distributions.
- Sample counts and interpretation of survey weights.
- State and national benchmark diagnostics.
- Geography reconciliation and programme source checks.

Review the corresponding audit files rather than assuming all tables are free from missingness or discrepancies. Missing or unavailable values must be distinguished from a genuine zero. Where source distributions are rounded independently, their components may not sum to exactly 100%.

Examples: `Master_Data_Inventory.csv`, `PLFS_State_Benchmark_Audit.csv`, `PLFS_Education_Reconciliation_Audit.csv`, `MSDE_Geography_Audit.csv`, `MySQL_Import_Audit.csv`, `SQL_Master_Quality_Audit.csv`.

### 3. MySQL analysis

Processed CSVs are organised into analytical fact and dimension tables. The SQL folders contain schema imports, views, page-level queries, validation queries and policy intelligence.

| Repository path | Role |
|---|---|
| `sql/schema/` | Import schema |
| `sql/mysql/` | MySQL analytical views, conversion, audits and scenario results |
| `sql/queries/` | Page-level insight queries |
| `sql/validation/` | Quality and missing-data audits |
| `sql/views/` | Reusable analytical views for the four dashboard chapters |

The analytical views enable consistent population filters, comparisons and benchmark calculations without replacing source survey estimates.

### 4. Power BI model and DAX

The editable PBIP report includes a report definition and semantic model definition in TMDL. The model contains tables such as Training Outcomes, Training Participation, Education Outcomes, Skill Specialisation, State Diagnosis, State Labour, Programme Reach, Hidden Gaps, Social Inclusion, Untapped Talent and Participation Barriers.

DAX measures, filter context and visual calculations present the appropriate indicators under the four dashboard chapters. National benchmark measures are compared only with state results at the same indicator definition, period and population scope.

The PBIX is the final interactive presentation copy; the PBIP and model folders are editable source files. The dashboard PDF and screenshots preserve a static view of the displayed results.

## Metric definitions and comparison rules

| Metric | Interpretation |
|---|---|
| LFPR | Labour force (employed + unemployed) as a share of the relevant population |
| WPR | Employed workers as a share of the relevant population |
| Unemployment rate | Unemployed people as a share of the labour force |
| Not employed | Employed status complement; includes unemployed and outside labour force |
| NEET | Not in education, employment or training, within the relevant age group |
| Representation gap | Difference between the share of a training field in one employment-status group and its share in another |
| Percentage point gap | Direct subtraction of two percentage values |

For example, 76.9% male LFPR less 31.0% female LFPR gives a **45.9 percentage point** gap. It is not a 45.9% relative change.

### State prioritisation

For youth aged 15–29, participation and unemployment differences are expressed relative to national benchmarks:

- Participation gap = state education/training participation minus national participation.
- Unemployment gap = state unemployment rate minus national unemployment rate.
- A negative participation gap indicates lower participation; a positive unemployment gap indicates higher unemployment.
- States experiencing both challenges receive dual-challenge priority; the other labels identify participation-only challenges, unemployment-only challenges, potential benchmarks or insufficient data.

Arunachal Pradesh, for example, is displayed at −1.7 percentage points for participation and +10.0 percentage points for youth unemployment. These are benchmark differences, not raw rates. The classification is a screening tool, not a ranking of programme effectiveness or a causal measure of training impact.

### Programme indicators

District allocation coverage, centre establishment and certified-to-trained ratio have different numerators and denominators. The official snapshot dates and formula details are documented in [DATA_SOURCES.md](DATA_SOURCES.md). Do not average state percentages to obtain national ratios unless appropriate weights are explicitly applied.

## Limitations

- PLFS is sample-based. Small subgroup estimates and rounded percentages may be imprecise.
- The 2025 survey redesign affects comparability with earlier rounds.
- Age groups, education, geography and survey status definitions vary across indicators; comparisons must use matching scopes.
- PLFS and MSDE describe different populations, purposes and reporting periods. They are not linked person-level observations.
- Association between training and employment does not show that training caused the employment outcome.
- Programme coverage and certification are not placement rates.
- No predictive model or causal intervention evaluation is claimed.
- The source files, SQL logic, dependency versions and full clean-room reconstruction still require an independent technical and publication-safety review before a reproducibility guarantee can be made.
