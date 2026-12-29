
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data/processed"

wb = load_workbook(
    ROOT / "data/raw/PLFS_Table_59.1.xlsx",
    data_only=True
)

ws = wb.active

codes = [
    "NL", "PRI", "MID", "SEC", "HSEC",
    "DIP", "GRAD", "PG", "SECPLUS", "ALL"
]

official_codes = [
    "01", "02-06", "07", "08", "10",
    "11", "12", "13"
]

def normalize(value):
    return " ".join(str(value or "").lower().split())

dimension = pd.read_csv(
    OUTPUT / "Dim_Education_Level.csv"
)

assert set(codes) == set(
    dimension["Education_Code"]
)

reference = pd.read_csv(
    OUTPUT / "Fact_NEET.csv"
)

sections = []

for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if not label.startswith("table (59.1)"):
        continue

    match = re.search(
        r"(rural\s*\+\s*urban|rural|urban)"
        r"\s+(male|female|persons?)"
        r"\s+age group:\s*(\d+-\d+)",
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

    age = match.group(3)

    sections.append(
        (r, residence, gender, age)
    )

assert len(sections) == 36

assert len({
    (residence, gender, age)
    for _, residence, gender, age in sections
}) == 36

records = []
audit_records = []
rounding_differences = []
residuals = []

for start, residence, gender, age in sections:

    headers = [
        normalize(ws.cell(start + 3, c).value)
        for c in range(2, 12)
    ]

    for header, code in zip(
        headers[:8], official_codes
    ):
        assert f"({code})" in header, (
            f"Education header mismatch: {start}"
        )

    assert "secondary & above" in headers[8]
    assert "incl. n.r." in headers[9]

    expected_geographies = set(
        reference.loc[
            (reference["Residence"] == residence)
            & (reference["Gender"] == gender)
            & (reference["Age_Group"] == age),
            "Geography"
        ]
    )

    seen = set()
    r = start + 5

    while r <= ws.max_row:

        geography = " ".join(
            str(ws.cell(r, 1).value or "").split()
        )

        if geography.lower() in [
            "all india", "all-india"
        ]:
            geography = "All India"

        assert geography in expected_geographies, (
            f"Unexpected geography: row {r}, {geography}"
        )

        assert geography not in seen
        seen.add(geography)

        raw = [
            ws.cell(r, c).value
            for c in range(2, 12)
        ]


        verified_blank_rows = {
            167: ("Ladakh", "Rural", "Male", "30-59"),
            168: ("Lakshadweep", "Rural", "Male", "30-59"),
            555: ("Ladakh", "Urban", "Male", "15-24")
        }

        is_blank = all(v is None for v in raw)

        if is_blank:

            assert verified_blank_rows.get(r) == (
                geography, residence, gender, age
            ), f"Unexpected blank distribution: row {r}"

            values = [None] * 10
            total = None

        else:

            assert all(
                isinstance(v, Real)
                and 0 <= v <= 100
                for v in raw
            ), f"Invalid value at row {r}: {raw}"

            values = [float(v) for v in raw]

            total = values[9]

            assert total in [0, 100], (
                f"Unexpected total: row {r}"
            )


        base = {
            "Year": 2025,
            "Geography": geography,
            "Geography_Level": (
                "National"
                if geography == "All India"
                else "State/UT"
            ),
            "Age_Group": age,
            "Residence": residence,
            "Gender": gender,
            "Population_Base": "NEET Population",
            "Activity_Status_Basis":
                "Usual Status (ps+ss)",
            "Measure_Type":
                "Education Composition Share",
            "Source": "PLFS 2025 - Table 59.1",
            "Source_Row": r
        }


        if total is None:

            audit_records.append({
                **base,
                "Published_Total": None,
                "Audit_Status":
                    "Verified Blank Source Distribution",
                "Resolution":
                    "Preserve missing values without imputation"
            })

        elif total == 0:

            assert all(v == 0 for v in values)

            audit_records.append({
                **base,
                "Published_Total": total,
                "Audit_Status":
                    "No Sample Observation",
                "Resolution":
                    "Distribution unavailable"
            })

        else:

            secondary_difference = abs(
                sum(values[3:8]) - values[8]
            )

            assert secondary_difference <= 0.301, (
                f"Subtotal mismatch at row {r}"
            )

            rounding_differences.append(
                secondary_difference
            )

            detailed_sum = sum(values[:8])

            assert detailed_sum <= 100.401, (
                f"Distribution exceeds total: row {r}"
            )

            residual = round(
                total - detailed_sum, 4
            )

            residuals.append(residual)

            if residual > 0.401:

                audit_records.append({
                    **base,
                    "Published_Total": total,
                    "Detailed_Category_Sum":
                        round(detailed_sum, 4),
                    "Unallocated_Residual_pp":
                        residual,
                    "Audit_Status":
                        "Unallocated Composition Share",
                    "Resolution":
                        "Preserve published categories"
                })

        for col, code, value in zip(
            range(2, 12), codes, values
        ):



            if total is None:

                percentage = None
                status = "Not Available"
                quality = "Blank Source Distribution"

            elif total == 0:

                percentage = None
                status = "Not Available"
                quality = "No Sample Observation"

            elif value == 0:

                percentage = 0.0
                status = "Available"
                quality = "No Sample Observation"

            else:

                percentage = value
                status = "Available"
                quality = "Standard"

            records.append({
                **base,
                "Education_Code": code,
                "Percentage": percentage,
                "Published_Percentage": value,
                "Published_Total": total,
                "Is_Aggregate":
                    code in ["SECPLUS", "ALL"],
                "Data_Status": status,
                "Source_Quality_Flag": quality,
                "Source_Cell":
                    ws.cell(r, col).coordinate
            })

        if geography == "All India":
            break

        r += 1

    assert seen == expected_geographies

    note = normalize(ws.cell(r + 1, 1).value)

    assert "no sample observation" in note

wb.close()

df = pd.DataFrame(records)

keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender", "Education_Code"
]

assert len(df) == 13200
assert not df.duplicated(keys).any()

group_keys = keys[:-1]

assert df.groupby(
    group_keys
).size().eq(10).all()

assert df["Geography"].nunique() == 37

assert df.loc[
    df["Data_Status"] == "Not Available",
    "Percentage"
].isna().all()

assert df.loc[
    df["Data_Status"] == "Available",
    "Percentage"
].notna().all()

# Reconcile demographic coverage with Table 57.1

coverage = df[group_keys].drop_duplicates()

reference_coverage = reference[
    group_keys
].drop_duplicates()

coverage_check = coverage.merge(
    reference_coverage,
    on=group_keys,
    how="outer",
    indicator=True,
    validate="one_to_one"
)

assert coverage_check["_merge"].eq("both").all()

assert len(coverage_check) == 1320

destination = (
    OUTPUT / "Fact_NEET_Education.csv"
)

df.to_csv(destination, index=False)

audit = pd.DataFrame(audit_records)

audit_path = (
    ROOT / "documentation"
    / "PLFS_NEET_Education_Audit.csv"
)

audit.to_csv(audit_path, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | NEET EDUCATION INTELLIGENCE")
print("=" * 65)

print("Total records:", len(df))
print("Geographies:", df["Geography"].nunique())
print("Demographic sections:", len(sections))
print("Education categories:", len(codes))
print("Duplicate records:", df.duplicated(keys).sum())

print(
    "Unavailable records:",
    df["Percentage"].isna().sum()
)

print(
    "Unavailable distributions:",
    df.loc[
        df["Published_Total"].isna()
| (df["Published_Total"] == 0),
        group_keys
    ].drop_duplicates().shape[0]
)

print(
    "Published zero category records:",
    (
        (df["Published_Percentage"] == 0)
        & (df["Published_Total"] == 100)
    ).sum()
)

print(
    "Maximum secondary subtotal difference:",
    round(max(rounding_differences), 4)
)

print(
    "Maximum unallocated residual:",
    round(max(residuals), 4)
)

print(
    "Table 57.1 coverage checks:",
    len(coverage_check)
)

print("Audit records:", len(audit))

national = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
    & (df["Gender"] == "All")
].merge(
    dimension[["Education_Code", "Education_Level"]],
    on="Education_Code",
    validate="many_to_one"
)

print("\nNATIONAL NEET EDUCATION COMPOSITION")

print(
    national.pivot(
        index="Education_Level",
        columns="Age_Group",
        values="Percentage"
    ).to_string()
)

print("\nYOUTH NEET EDUCATION PROFILE | AGE 15-29")

youth = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
    & (df["Age_Group"] == "15-29")
].merge(
    dimension[["Education_Code", "Education_Level"]],
    on="Education_Code",
    validate="many_to_one"
)

print(
    youth.pivot(
        index="Education_Level",
        columns="Gender",
        values="Percentage"
    ).to_string()
)

print("\nStructural validation: PASSED")
print("Duplicate validation: PASSED")
print("Education subtotal validation: PASSED")
print("Missing distribution validation: PASSED")
print("Table 57.1 coverage validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:", destination)
print("Audit saved:", audit_path)
print("=" * 65)
