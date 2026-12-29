<div align="center">

# KAUSHAL-SETU | कौशल सेतु

### THE DATA BEHIND THE STORY

*Behind every statistic is a person. Behind every disparity is a question worth investigating.*

---

| **69.3%** | **31.2%** | **42.2%** |
|:---:|:---:|:---:|
| Youth without vocational or technical training | Formal vocational training recipients not employed | Young women outside employment, education and training |

*Source: PLFS 2025. Indicators represent different population groups and denominators.*

</div>

### Training exists. Talent exists. But where is the disconnect?

India's skill development story is not simply about how many people receive training. It is about whether skills translate into employment, whether opportunities are accessible across regions, and whether progress reaches every section of society.

National averages can reveal progress while concealing significant disparities.

**KAUSHAL-SETU was built to investigate what lies beneath those averages.**

By transforming official government statistics into structured analytical intelligence, the project explores four fundamental questions:

- Are skills translating into employment?
- Where are the most significant gaps?
- Who is being left behind?
- Where should further attention be directed?

This document introduces the evidence behind those questions — its origins, reliability, transformation and limitations.

<div align="center">

**Official Government Statistics · Research-Driven Analytics · Responsible Interpretation**

</div>

---

## 01 / Building the Evidence

India's skill development landscape cannot be understood through training numbers alone. Employment outcomes, regional differences, educational attainment and programme accessibility must also be considered.

KAUSHAL-SETU brings these perspectives together through two official government data sources and a geographic boundary dataset.

| Research foundation | What it helps us understand |
|---|---|
| **PLFS 2025** | India's workforce, training participation and employment realities |
| **MSDE Annual Report 2024–25** | Government skill development programmes and infrastructure |
| **India Map Hub** | Where geographical disparities exist |

---

## 02 / The Research at a Glance

<div align="center">

| Source tables | Processed tables | Processed records | Dashboard pages |
|:---:|:---:|:---:|:---:|
| **22** | **39** | **58,251** | **4** |
| PLFS tabulations | Facts & dimensions | Analytical records | Visual narratives |

</div>

The processed records represent structured analytical observations and dimension entries, not individual survey respondents.

---

## 03 / Understanding India's Workforce

### Periodic Labour Force Survey — 2025

**Published by:** Ministry of Statistics and Programme Implementation, Government of India

**Reference period:** January–December 2025

[Explore the official publisher](https://www.mospi.gov.in/)

The Periodic Labour Force Survey forms the primary statistical foundation of KAUSHAL-SETU. It allows us to look beyond national averages and investigate how training, education, geography and demographic characteristics relate to employment outcomes.

### From source tables to analytical questions

| Research area | PLFS tables | Questions explored |
|---|---|---|
| Training participation | 12, 60 | Who participates in training and education? |
| Training outcomes | 13, 13.1, 14 | How are training recipients represented across employment-status groups? |
| Labour-market conditions | 15, 16.0, 17.0, 18.0 | Where are employment challenges concentrated? |
| Education and employment | 21, 22, 23, 24 | Does higher education always correspond to better employment outcomes? |
| Employment structure | 19, 27, 36 | What types of employment and working conditions exist? |
| Employment barriers | 44, 45 | How do people search for work, and why do others remain outside the labour force? |
| Social inclusion | 48, 62 | How does workforce participation and representation differ across groups? |
| Untapped talent | 57.1, 59.1 | Who remains outside employment, education and training? |

### Understanding the numbers correctly

The analysis primarily uses usual status (principal plus subsidiary status). Current Weekly Status indicators are treated separately.

The redesigned PLFS 2025 sampling methodology and January–December reference cycle limit direct comparisons with earlier survey releases.

[Read the PLFS 2025 methodology](https://www.mospi.gov.in/sites/default/files/publication_reports/PLFS_Changes-in-2025_rev.pdf)

---

## 04 / Understanding Government Programme Reach

### MSDE Annual Report — 2024–25

**Published by:** Ministry of Skill Development and Entrepreneurship, Government of India

[Explore the official publisher](https://www.msde.gov.in/)

While PLFS helps us understand the workforce, MSDE administrative statistics help us examine the reach and progress of India's skill development initiatives.

### Programmes explored

**Pradhan Mantri Kaushal Vikas Yojana (PMKVY)**

Examines enrolment, training, assessment, certification, historical reported placements and financial progress.

**Pradhan Mantri Kaushal Kendra (PMKK)**

Examines district allocation and training centre establishment.

### What the published figures reveal

| Indicator | Published figures | Calculated result |
|---|---:|---:|
| District allocation coverage | 707 of 785 districts | **90.1%** |
| Centre establishment | 714 of 818 allocated centres | **87.3%** |
| PMKVY 4.0 certified-to-trained ratio | 1,319,810 of 2,328,662 | **56.7%** |

These figures describe programme snapshots, not individual training-to-employment journeys.

### Source references

| Report section | PDF page | Information used |
|---|---:|---|
| Table 5.1 | 81 | Historical physical progress |
| Table 5.2 | 82 | Financial releases and utilisation |
| Annexure 8 | 253 | PMKVY 4.0 state-level progress |
| Annexure 9 | 254 | PMKK infrastructure |

**PMKVY snapshot:** 9 January 2025  
**PMKK snapshot:** 31 December 2024  
**Financial snapshot:** 31 December 2024

### Beyond a single programme snapshot

The historical analysis also covers four PMKVY phases:

| Phase | Programme period |
|---|---|
| PMKVY 1.0 | 2015–2016 |
| PMKVY 2.0 | 2016–2020 |
| PMKVY 3.0 | 2020–2022 |
| PMKVY 4.0 | 2022–2026 |

Different programme durations and reporting definitions are considered when interpreting historical results.

**An important distinction:** Certification is not evidence of employment. Placement tracking has been delinked from PMKVY 4.0, while earlier reported placement figures relate to applicable training components.

---

## 05 / Putting the Evidence on the Map

### Geographic Boundary Data

Regional challenges become easier to understand when they are visualised geographically.

KAUSHAL-SETU uses a TopoJSON boundary dataset to support state and Union Territory analysis within Power BI.

| Property | Details |
|---|---|
| Provider | [India Map Hub](https://indiamaphub.pages.dev) |
| Dataset | [Geographic boundary data](https://indiamaphub.pages.dev/data/) |
| Format | TopoJSON |
| Declared licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Original contributors | DataMeet India community and Natural Earth |
| Integrity verification | SHA-256 comparison passed |

**Attribution**

India Map Hub, based on data by the DataMeet India community (CC BY 4.0) and Natural Earth (public domain).

The embedded Power BI map is identical to the local source map. No boundary modifications were made between these copies.

According to the provider's metadata, India's boundaries are drawn to match the Survey of India political map. The boundaries are simplified and are not certified survey data.

---

## 06 / From Government Reports to Business Intelligence

The project follows a structured analytical pipeline rather than directly importing unprocessed statistics into a dashboard.

```text
          OFFICIAL GOVERNMENT SOURCES
                  PLFS + MSDE
                       |
                       v
              DATA ACQUISITION
               Excel and PDF
                       |
                       v
              PYTHON PROCESSING
        Extraction, cleaning, validation
                       |
                       v
              STRUCTURED DATASETS
           33 facts + 6 dimensions
                       |
                       v
                MYSQL DATABASE
          Analytical views and queries
                       |
                       v
             POWER BI SEMANTIC MODEL
          Relationships, DAX and measures
                       |
                       v
                KAUSHAL-SETU
          Four analytical dashboard pages
```

### The processed data foundation

| Dataset component | Tables | Records |
|---|---:|---:|
| Fact tables | 33 | 58,184 |
| Dimension tables | 6 | 67 |
| **Total** | **39** | **58,251** |

---

## 07 / Why the Data Can Be Trusted

Reliable analysis requires more than attractive visualisations.

The project incorporates systematic quality checks throughout the data preparation workflow.

| Validation layer | Purpose |
|---|---|
| Source verification | Confirm table definitions and reporting periods |
| Structural validation | Verify expected rows, columns and formats |
| Duplicate detection | Identify repeated analytical records |
| National reconciliation | Compare calculated totals with published figures |
| Geography harmonisation | Standardise state and Union Territory names |
| Missing-value assessment | Identify unavailable or incomplete observations |
| Database verification | Reconcile imported table record counts |
| Map integrity verification | Confirm consistency of geographic resources |

Selected validation evidence is retained alongside the project documentation.

---

## 08 / Responsible Interpretation

**What the data tells us — and what it does not.**

KAUSHAL-SETU is designed to identify patterns, disparities and potential areas for further investigation.

| Analytical insight | Interpretation boundary |
|---|---|
| Training and employment patterns | Do not establish causation |
| Training-field representation | Does not establish field-specific unemployment rates |
| Certification statistics | Do not establish job placement |
| Education and training participation | Is not always exclusively vocational training |
| NEET educational composition | Is not an education-specific NEET rate |
| Occupational gender representation | Does not measure wage equality |
| Programme infrastructure | Does not guarantee operational accessibility |
| State benchmark differences | Do not establish statistical significance |

Additional considerations include survey sampling variability, different population definitions, reporting periods and administrative programme coverage.

State-to-national benchmark differences are expressed in percentage points where applicable.

The project does not claim to predict future employment, estimate causal programme impacts or link individual trainees to employment records.

---

## 09 / Data Ethics and Transparency

KAUSHAL-SETU is built around responsible use of government statistics.

- The final dashboard uses published aggregate tabulations.
- Restricted person-level microdata is excluded from the public repository.
- Original government publications remain the authority for statistical definitions and revisions.
- Raw reports and unapproved source copies are excluded.
- Public redistribution of processed datasets and embedded data is subject to applicable permissions.
- Third-party geographic assets retain their original attribution.

Public availability is not automatically equivalent to unrestricted redistribution permission.

---

## 10 / Research Resources

| Resource | Official reference |
|---|---|
| PLFS and labour-market statistics | [MoSPI](https://www.mospi.gov.in/) |
| PLFS survey methodology | [Changes in PLFS 2025](https://www.mospi.gov.in/sites/default/files/publication_reports/PLFS_Changes-in-2025_rev.pdf) |
| Government skill development programmes | [MSDE](https://www.msde.gov.in/) |
| Geographic boundary dataset | [India Map Hub](https://indiamaphub.pages.dev/data/) |
| Open geographic data | [DataMeet](https://datameet.org/) |
| Public-domain geographic resources | [Natural Earth](https://www.naturalearthdata.com/) |
| Geographic dataset licensing | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

### Continue exploring

- [Research Methodology](METHODOLOGY.md)
- [Key Analytical Findings](KEY_FINDINGS.md)
- [Project Overview](../README.md)

---

<div align="center">

### KAUSHAL-SETU | कौशल सेतु

**From reliable data to meaningful decisions.**

*Understanding the gaps. Identifying opportunities. Bridging skills and employment.*

</div>