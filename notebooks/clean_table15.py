
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data/processed"

wb = load_workbook(
    ROOT / "data/raw/PLFS_Table_15.xlsx",
    data_only=True
)

ws = wb.active

def normalize(value):
    return " ".join(
        str(value or "").lower().split()
    )

def clean_code(value):
    return re.sub(
        r"\s+", "", str(value or "")
    )

assert ws.max_row == 405

age_groups = [
    "0-4", "5-9", "10-14",
    "15-19", "20-24", "25-29",
    "30-34", "35-39", "40-44",
    "45-49", "50-54", "55-59",
    "60-64", "65+", "15+", "All Ages"
]

expected_age_headers = [
    "0-4", "5-9", "10-14",
    "15-19", "20-24", "25-29",
    "30-34", "35-39", "40-44",
    "45-49", "50-54", "55-59",
    "60-64", "65&above",
    "15&above", "all"
]

expected_codes = [
    ("11,12", "01-03"),
    ("11,12", "05-43"),
    ("11,12", "45-96"),
    ("11,12", "01-96"),
    ("21", "01-03"),
    ("21", "05-43"),
    ("21", "45-96"),
    ("21", "01-96"),
    ("11-21", "01-03"),
    ("11-21", "05-43"),
    ("11-21", "45-96"),
    ("11-21", "01-96"),
    ("31", "01-03"),
    ("31", "05-43"),
    ("31", "45-99"),
    ("31", "01-99"),
    ("41", "x"),
    ("51", "01-03"),
    ("51", "05-43"),
    ("51", "45-99"),
    ("51", "01-99"),
    ("41&51", "01-99"),
    ("11-51", "01-03"),
    ("11-51", "05-43"),
    ("11-51", "45-99"),
    ("11-51", "01-99"),
    ("81", "x"),
    ("11-81", "x"),
    ("UR", "x"),
    ("91", "x"),
    ("92", "x"),
    ("93", "x"),
    ("94", "x"),
    ("95", "x"),
    ("97", "x"),
    ("99", "x"),
    ("91-99", "x"),
    ("11-99", "x")
]

sections = []

for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if not label.startswith("table (15)"):
        continue

    match = re.search(
        r"(rural\s*\+\s*urban|rural|urban)"
        r"\s+(male|female|persons?)$",
        label
    )

    assert match, f"Unknown section: {r}"

    area = clean_code(match.group(1))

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

    sections.append((r, residence, gender))

assert len(sections) == 9

assert len({
    (residence, gender)
    for _, residence, gender in sections
}) == 9

outcomes = []
labour = []
details = []
samples = []
audit_records = []

distribution_checks = []
labour_identity_checks = []
ur_identity_checks = []

for start, residence, gender in sections:

    headers = [
        clean_code(
            ws.cell(start + 2, c).value
        ).lower()
        for c in range(3, 19)
    ]

    assert headers == expected_age_headers, (
        f"Age header mismatch: {start}"
    )

    actual_codes = [
        (
            clean_code(ws.cell(r, 1).value),
            clean_code(ws.cell(r, 2).value)
        )
        for r in range(start + 5, start + 43)
    ]

    assert actual_codes == expected_codes, (
        f"Activity code mismatch: {start}"
    )

    sample_row = start + 43

    assert normalize(
        ws.cell(sample_row, 1).value
    ) == "sample persons"

    sample_counts = [
        ws.cell(sample_row, c).value
        for c in range(3, 19)
    ]

    assert all(
        isinstance(v, Real)
        and v > 0
        and int(v) == v
        for v in sample_counts
    )

    # Reconcile independent age sample counts.

    assert sum(
        sample_counts[:14]
    ) == sample_counts[15]

    assert sum(
        sample_counts[3:14]
    ) == sample_counts[14]

    assert (
        ws.cell(start + 42, 19).value
        == sample_counts[15]
    )

    for i, age in enumerate(age_groups):

        col = i + 3

        base = {
            "Year": 2025,
            "Geography": "All India",
            "Geography_Level": "National",
            "Residence": residence,
            "Gender": gender,
            "Age_Group": age,
            "Is_Age_Aggregate":
                age in ["15+", "All Ages"],
            "Activity_Status_Basis":
                "Usual Status (ps+ss)",
            "Source": "PLFS 2025 - Table 15"
        }

        values = {}

        for offset, codes in enumerate(
            expected_codes, start=5
        ):

            r = start + offset

            cell = ws.cell(r, col)

            raw = cell.value

            if raw == "-":

                assert age == "0-4", (
                    f"Unexpected dash: {cell.coordinate}"
                )

                percentage = None
                status = "Not Available"

            else:

                assert (
                    isinstance(raw, Real)
                    and 0 <= raw <= 100
                ), f"Invalid value: {cell.coordinate}"

                percentage = float(raw)
                status = "Available"

            values[codes] = percentage

            details.append({
                **base,
                "Activity_Status_Code": codes[0],
                "Industry_Code_Range": codes[1],
                "Measure_Type": (
                    "Unemployment Rate"
                    if codes[0] == "UR"
                    else "Population Share"
                ),
                "Denominator": (
                    "Labour Force"
                    if codes[0] == "UR"
                    else "Population"
                ),
                "Percentage": percentage,
                "Published_Value": raw,
                "Data_Status": status,
                "Source_Row": r,
                "Source_Cell": cell.coordinate
            })

        employed = values[("11-51", "01-99")]
        unemployed = values[("81", "x")]
        outside = values[("91-99", "x")]
        lfpr = values[("11-81", "x")]
        ur = values[("UR", "x")]
        total = values[("11-99", "x")]

        assert total == 100

        outcome_values = [
            ("Employed", employed, start + 30),
            ("Unemployed", unemployed, start + 31),
            ("Outside Labour Force", outside, start + 41)
        ]

        if all(
            v is not None
            for v in [employed, unemployed, outside]
        ):

            difference = abs(
                employed + unemployed + outside - total
            )

            assert difference <= 0.201

            distribution_checks.append(difference)

        if all(
            v is not None
            for v in [employed, unemployed, lfpr]
        ):

            difference = abs(
                employed + unemployed - lfpr
            )

            assert difference <= 0.201

            labour_identity_checks.append(difference)

        if (
            lfpr is not None
            and ur is not None
            and employed is not None
            and lfpr > 0
        ):

            estimated_wpr = lfpr * (1 - ur / 100)

            difference = abs(
                estimated_wpr - employed
            )

            assert difference <= 0.201

            ur_identity_checks.append(difference)

        for name, value, r in outcome_values:

            outcomes.append({
                **base,
                "Activity_Status": name,
                "Population_Base": "Persons",
                "Percentage": value,
                "Data_Status": (
                    "Not Available"
                    if value is None
                    else "Available"
                ),
                "Source_Row": r,
                "Source_Cell":
                    ws.cell(r, col).coordinate
            })

        indicators = [
            ("LFPR", lfpr, start + 32),
            ("WPR", employed, start + 30),
            ("UR", ur, start + 33)
        ]

        for name, value, r in indicators:

            labour.append({
                **base,
                "Indicator": name,
                "Denominator": (
                    "Labour Force"
                    if name == "UR"
                    else "Population"
                ),
                "Percentage": value,
                "Data_Status": (
                    "Not Available"
                    if value is None
                    else "Available"
                ),
                "Source_Row": r,
                "Source_Cell":
                    ws.cell(r, col).coordinate
            })

        samples.append({
            **base,
            "Sample_Persons": int(sample_counts[i]),
            "Source_Row": sample_row,
            "Source_Cell":
                ws.cell(sample_row, col).coordinate
        })

wb.close()

df_outcomes = pd.DataFrame(outcomes)
df_labour = pd.DataFrame(labour)
df_details = pd.DataFrame(details)
df_samples = pd.DataFrame(samples)

keys = [
    "Year", "Geography",
    "Residence", "Gender", "Age_Group"
]

assert len(df_outcomes) == 432
assert len(df_labour) == 432
assert len(df_details) == 5472
assert len(df_samples) == 144

assert not df_outcomes.duplicated(
    keys + ["Activity_Status"]
).any()

assert not df_labour.duplicated(
    keys + ["Indicator"]
).any()

assert not df_details.duplicated(
    keys + [
        "Activity_Status_Code",
        "Industry_Code_Range"
    ]
).any()

assert not df_samples.duplicated(keys).any()

# Reconcile published national aggregates
# against Tables 16, 17 and 18.

reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

comparison_keys = keys + ["Indicator"]

reference = reference[
    (reference["Geography"] == "All India")
    & reference["Age_Group"].isin(
        ["15+", "All Ages"]
    )
]

aggregate = df_labour[
    df_labour["Is_Age_Aggregate"]
]

comparison = aggregate.merge(
    reference[
        comparison_keys + ["Percentage"]
    ],
    on=comparison_keys,
    how="outer",
    suffixes=("_Table15", "_Reference"),
    indicator=True,
    validate="one_to_one"
)

assert len(comparison) == 54

assert comparison["_merge"].eq("both").all()

comparison["Difference"] = (
    comparison["Percentage_Table15"]
    - comparison["Percentage_Reference"]
).abs()

assert comparison["Difference"].notna().all()

exceptions = comparison[
    comparison["Difference"] > 0.101
]

if not exceptions.empty:

    print("\nRECONCILIATION EXCEPTIONS")

    print(exceptions.to_string(index=False))

    raise AssertionError(
        "Unexpected national source discrepancies"
    )

# Export validated fact tables.

outputs = {
    "Fact_Age_Activity_Outcomes.csv": df_outcomes,
    "Fact_Age_Labour_Market.csv": df_labour,
    "Fact_Age_Activity_Detail.csv": df_details,
    "Fact_Age_Samples.csv": df_samples
}

for filename, frame in outputs.items():

    frame.to_csv(
        OUTPUT / filename,
        index=False
    )

audit_path = (
    ROOT / "documentation"
    / "PLFS_Table15_Reconciliation_Audit.csv"
)

comparison.to_csv(audit_path, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | EMPLOYMENT ACTIVITY INTELLIGENCE")
print("=" * 65)

print("Demographic sections:", len(sections))
print("Age categories:", len(age_groups))

print("\nPROCESSED FACT TABLES")

for filename, frame in outputs.items():

    print(filename, ":", len(frame))

print(
    "Total records:",
    sum(len(frame) for frame in outputs.values())
)

print(
    "Unavailable detailed records:",
    df_details["Percentage"].isna().sum()
)

print(
    "Distribution checks:",
    len(distribution_checks)
)

print(
    "Labour force identity checks:",
    len(labour_identity_checks)
)

print(
    "Unemployment identity checks:",
    len(ur_identity_checks)
)

print(
    "Maximum distribution difference:",
    round(max(distribution_checks), 4)
)

print(
    "Maximum labour identity difference:",
    round(max(labour_identity_checks), 4)
)

print(
    "Maximum unemployment identity difference:",
    round(max(ur_identity_checks), 4)
)

print(
    "National aggregate reconciliation checks:",
    len(comparison)
)

print(
    "Maximum national reconciliation difference:",
    round(comparison["Difference"].max(), 4)
)

national = df_labour[
    (df_labour["Residence"] == "All")
    & (df_labour["Gender"] == "All")
]

print("\nNATIONAL LABOUR MARKET BY AGE")

print(
    national.pivot(
        index="Age_Group",
        columns="Indicator",
        values="Percentage"
    ).reindex(age_groups).to_string()
)

print("\nStructural validation: PASSED")
print("Duplicate validation: PASSED")
print("Activity distribution validation: PASSED")
print("Sample count validation: PASSED")
print("Labour market identity validation: PASSED")
print("National reconciliation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved fact tables:")

for filename in outputs:
    print(OUTPUT / filename)

print("Audit saved:", audit_path)
print("=" * 65)
