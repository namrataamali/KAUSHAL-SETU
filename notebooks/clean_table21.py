
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_21.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

education = {
    "NL": (3, "Not Literate", False),
    "PRI": (4, "Literate up to Primary", False),
    "MID": (5, "Middle", False),
    "SEC": (6, "Secondary", False),
    "HSEC": (7, "Higher Secondary", False),
    "DIP": (8, "Diploma / Certificate", False),
    "GRAD": (9, "Graduate", False),
    "PG": (10, "Postgraduate & Above", False),
    "SECPLUS": (11, "Secondary & Above", True),
    "ALL": (12, "All Education Levels", True)
}

sections = []
outcomes = []
labour = []
details = []
samples = []
rounding_differences = []
sample_discrepancies = []

# Identify all demographic sections
for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if not label.startswith("table (21)"):
        continue

    match = re.search(
        r"(rural\s*\+\s*urban|rural|urban)"
        r"\s+(male|female|persons?)"
        r"\s+age group:\s*(.+)$",
        label
    )

    assert match, f"Unknown section: {r}"

    area = re.sub(r"\s+", "", match.group(1))

    residence = {
        "rural": "Rural",
        "urban": "Urban",
        "rural+urban": "All"
    }[area]

    gender = {
        "male": "Male",
        "female": "Female",
        "person": "All",
        "persons": "All"
    }[match.group(2)]

    age = {
        "15-29 years": "15-29",
        "15 years and above": "15+",
        "all ages": "All Ages"
    }[match.group(3)]

    sections.append((r, residence, gender, age))

assert len(sections) == 27

assert len({
    (residence, gender, age)
    for _, residence, gender, age in sections
}) == 27

expected_headers = [
    "not literate",
    "literate & upto primary",
    "middle",
    "secondary",
    "higher secondary",
    "diploma/ certificate course",
    "graduate",
    "post graduate & above",
    "secondary & above",
    "all"
]

def read_percentage(row, col):

    value = ws.cell(row, col).value

    assert isinstance(value, Real), (
        f"Non-numeric percentage: row {row}, col {col}"
    )

    assert 0 <= value <= 100

    return float(value)

# Extract each section
for start, residence, gender, age in sections:

    headers = [
        normalize(ws.cell(start + 4, c).value)
        for c in range(3, 13)
    ]

    assert headers == expected_headers, (
        f"Education header mismatch: {start}: {headers}"
    )

    sample_row = start + (
        45 if age == "All Ages" else 44
    )

    assert normalize(
        ws.cell(sample_row, 1).value
    ) == "sample persons"

    row_lookup = {}

    for r in range(start + 7, sample_row):

        status = str(ws.cell(r, 1).value).strip()
        industry = str(ws.cell(r, 2).value).strip()

        key = (status, industry)

        assert key not in row_lookup

        row_lookup[key] = r

    outside_code = (
        "91-99" if age == "All Ages" else "91-97"
    )

    total_code = (
        "11-99" if age == "All Ages" else "11-97"
    )

    employed_row = row_lookup[("11-51", "01-99")]
    unemployed_row = row_lookup[("81", "x")]
    lfpr_row = row_lookup[("11-81", "x")]
    ur_row = row_lookup[("UR", "x")]
    outside_row = row_lookup[(outside_code, "x")]
    total_row = row_lookup[(total_code, "x")]

    sample_counts = {}

    for code, (col, name, aggregate) in education.items():

        sample_count = ws.cell(sample_row, col).value

        assert isinstance(sample_count, Real)
        assert sample_count >= 0
        assert float(sample_count).is_integer()

        sample_counts[code] = int(sample_count)

        base = {
            "Year": 2025,
            "Geography": "All India",
            "Geography_Level": "National",
            "Residence": residence,
            "Gender": gender,
            "Age_Group": age,
            "Education_Code": code,
            "Population_Base": "Persons by Education Level",
            "Activity_Status_Basis": "Usual Status (ps+ss)",
            "Source": "PLFS 2025 - Table 21"
        }

        employed = read_percentage(employed_row, col)
        unemployed = read_percentage(unemployed_row, col)
        outside = read_percentage(outside_row, col)
        lfpr = read_percentage(lfpr_row, col)
        ur = read_percentage(ur_row, col)
        total = read_percentage(total_row, col)

        assert abs(total - 100) <= 0.01

        # Validate published distributions
        distribution_difference = abs(
            employed + unemployed + outside - total
        )

        labour_difference = abs(
            employed + unemployed - lfpr
        )

        assert distribution_difference <= 0.201
        assert labour_difference <= 0.151

        rounding_differences.extend([
            distribution_difference,
            labour_difference
        ])

        # Validate UR using rounding intervals
        # Published UR is retained unchanged.
        if lfpr > 0.05:

            lower = (
                max(0, unemployed - 0.05)
                / (lfpr + 0.05) * 100
            )

            upper = (
                (unemployed + 0.05)
                / (lfpr - 0.05) * 100
            )

            assert lower - 0.051 <= ur <= upper + 0.051, (
                f"UR reconciliation failed: {start}, {code}"
            )

        # Three mutually exclusive activity outcomes
        for status, value, row in [
            ("Employed", employed, employed_row),
            ("Unemployed", unemployed, unemployed_row),
            ("Outside Labour Force", outside, outside_row)
        ]:

            outcomes.append({
                **base,
                "Activity_Status": status,
                "Percentage": value,
                "Source_Row": row
            })

        # Official labour market indicators
        for indicator, value, row in [
            ("LFPR", lfpr, lfpr_row),
            ("WPR", employed, employed_row),
            ("UR", ur, ur_row)
        ]:

            labour.append({
                **base,
                "Indicator": indicator,
                "Percentage": value,
                "Measure_Type": "Published Indicator",
                "Source_Row": row
            })

        samples.append({
            **base,
            "Sample_Persons": int(sample_count),
            "Source_Row": sample_row
        })

        # Preserve non-overlapping employment detail.
        # Retain source codes until official decoding.
        for status, industry in row_lookup:

            independent = (
                status in ["11,12", "21", "31", "51"]
                and industry in [
                    "01-03", "05-43", "45-96", "45-99"
                ]
            ) or (
                status == "41" and industry == "x"
            )

            if not independent:
                continue

            row = row_lookup[(status, industry)]

            details.append({
                **base,
                "Activity_Status_Code": status,
                "Industry_Code_Range": industry,
                "Percentage": read_percentage(row, col),
                "Measure_Type": "Population Share",
                "Source_Row": row
            })

    # Record sample subtotal differences without
    # changing the official published counts.
    individual_total = sum(
        sample_counts[c]
        for c in education
        if not education[c][2]
    )

    secondary_total = sum(
        sample_counts[c]
        for c in ["SEC", "HSEC", "DIP", "GRAD", "PG"]
    )

    for category, calculated, published in [
        ("All Education", individual_total, sample_counts["ALL"]),
        ("Secondary & Above", secondary_total, sample_counts["SECPLUS"])
    ]:

        difference = calculated - published

        if difference != 0:

            sample_discrepancies.append({
                "Residence": residence,
                "Gender": gender,
                "Age_Group": age,
                "Category": category,
                "Component_Sum": calculated,
                "Published_Total": published,
                "Difference": difference,
                "Source_Row": sample_row
            })

    print(
        f"{residence} | {gender} | {age} | "
        "10 education categories"
    )

wb.close()

outcomes_df = pd.DataFrame(outcomes)
labour_df = pd.DataFrame(labour)
details_df = pd.DataFrame(details)
samples_df = pd.DataFrame(samples)

dimension = pd.DataFrame([
    {
        "Education_Code": code,
        "Education_Level": name,
        "Is_Aggregate": aggregate,
        "Sort_Order": i,
        "Source": "PLFS 2025 - Table 21"
    }
    for i, (code, (_, name, aggregate))
    in enumerate(education.items(), start=1)
])

# Final validation
keys = [
    "Year", "Geography", "Residence",
    "Gender", "Age_Group", "Education_Code"
]

assert len(outcomes_df) == 810
assert len(labour_df) == 810
assert len(details_df) == 3510
assert len(samples_df) == 270
assert len(dimension) == 10

assert not outcomes_df.duplicated(
    keys + ["Activity_Status"]
).any()

assert not labour_df.duplicated(
    keys + ["Indicator"]
).any()

assert not details_df.duplicated(
    keys + [
        "Activity_Status_Code",
        "Industry_Code_Range"
    ]
).any()

assert not samples_df.duplicated(keys).any()

for df in [
    outcomes_df, labour_df,
    details_df, samples_df, dimension
]:
    assert df.notna().all().all()

assert details_df.groupby(keys).size().eq(13).all()

# Validate employment detail against WPR
detail_totals = (
    details_df.groupby(keys)["Percentage"]
    .sum()
    .reset_index(name="Detail_Total")
)

wpr = labour_df[
    labour_df["Indicator"] == "WPR"
][keys + ["Percentage"]]

detail_check = detail_totals.merge(
    wpr, on=keys, validate="one_to_one"
)

detail_difference = (
    detail_check["Detail_Total"]
    - detail_check["Percentage"]
).abs()

assert detail_difference.le(0.701).all()

# Reconcile national education aggregates
# with previously cleaned labour market data.
reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

reference = reference[
    (reference["Geography"] == "All India")
    & reference["Age_Group"].isin([
        "15-29", "15+", "All Ages"
    ])
]

aggregate = labour_df[
    labour_df["Education_Code"] == "ALL"
]

match_keys = [
    "Year", "Geography", "Residence",
    "Gender", "Age_Group", "Indicator"
]

check = aggregate.merge(
    reference[match_keys + ["Percentage"]],
    on=match_keys,
    suffixes=("_T21", "_Reference"),
    validate="one_to_one"
)

assert len(check) == 81

assert (
    check["Percentage_T21"]
    - check["Percentage_Reference"]
).abs().le(0.101).all()

# Save validated datasets
exports = {
    "Fact_Education_Outcomes.csv": outcomes_df,
    "Fact_Education_Labour_Market.csv": labour_df,
    "Fact_Education_Employment_Detail.csv": details_df,
    "Fact_Education_Samples.csv": samples_df,
    "Dim_Education_Level.csv": dimension
}

for filename, df in exports.items():
    df.to_csv(OUTPUT / filename, index=False)

audit_columns = [
    "Residence", "Gender", "Age_Group",
    "Category", "Component_Sum",
    "Published_Total", "Difference", "Source_Row"
]

audit = pd.DataFrame(
    sample_discrepancies,
    columns=audit_columns
)

audit.to_csv(
    ROOT / "documentation/PLFS_Table21_Sample_Audit.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | EDUCATION INTELLIGENCE")
print("=" * 65)

for filename, df in exports.items():
    print(filename, "| Records:", len(df))

print("Demographic sections:", len(sections))
print("Education classifications:", len(dimension))
print("Aggregate reconciliation checks:", len(check))

print(
    "Maximum distribution rounding difference:",
    round(max(rounding_differences), 4)
)

print(
    "Maximum employment detail rounding difference:",
    round(detail_difference.max(), 4)
)

print("Sample subtotal discrepancies:", len(audit))

national = labour_df[
    (labour_df["Residence"] == "All")
    & (labour_df["Gender"] == "All")
    & (labour_df["Age_Group"] == "15-29")
].merge(
    dimension[["Education_Code", "Education_Level"]],
    on="Education_Code",
    validate="many_to_one"
)

print("\nNATIONAL YOUTH EDUCATION OUTCOMES")

print(
    national.pivot(
        index="Education_Level",
        columns="Indicator",
        values="Percentage"
    ).to_string()
)

print("\nDistribution validation: PASSED")
print("Official UR reconciliation: PASSED")
print("Employment detail reconciliation: PASSED")
print("Labour market reconciliation: PASSED")
print("Duplicate validation: PASSED")
print("Sample audit: SAVED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
for filename in exports:
    print(OUTPUT / filename)

print(
    ROOT / "documentation/PLFS_Table21_Sample_Audit.csv"
)

print("=" * 65)
