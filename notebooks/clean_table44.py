
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data/processed"

wb = load_workbook(
    ROOT / "data/raw/PLFS_Table_44.xlsx",
    data_only=True
)

ws = wb.active

def normalize(value):

    text = " ".join(
        str(value or "").lower().split()
    )

    return re.sub(r"\s*/\s*", "/", text)

methods = [
    ("DIRECT", "Direct Applications and Advertisements"),
    ("EXCHANGE", "Employment Exchange"),
    ("PRIVATE", "Private Employment Centre"),
    ("FINANCE", "Financial Help to Start Business"),
    ("NETWORK", "Relatives and Friends"),
    ("LICENSE", "Business Permit or Licence"),
    ("OTHER", "Other Efforts")
]

expected_headers = [
    "apply to prospective employers/place or answer job advertisements/check at factories, work sites",
    "register with employment exchange",
    "register with private employment center",
    "seek financial help to start a business",
    "seek help from relatives, friends",
    "apply for permit or license to start a business",
    "others",
    "total"
]

reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Force_Barriers.csv"
)

sections = []

for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if not label.startswith("table (44)"):
        continue

    match = re.search(
        r"(rural\s*\+\s*urban|rural|urban)"
        r"\s+(male|female|persons?)$",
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

    sections.append((r, residence, gender))

assert len(sections) == 9

assert len({
    (residence, gender)
    for _, residence, gender in sections
}) == 9

records = []
audit_records = []
rounding_differences = []

for start, residence, gender in sections:

    original_headers = [
        " ".join(
            str(ws.cell(start + 2, c).value or "").split()
        )
        for c in range(2, 10)
    ]

    actual_headers = [
        normalize(h) for h in original_headers
    ]

    assert actual_headers == [
        normalize(h) for h in expected_headers
    ], f"Header mismatch at section {start}"

    expected_geographies = set(
        reference.loc[
            (reference["Residence"] == residence)
            & (reference["Gender"] == gender),
            "Geography"
        ]
    )

    seen = set()

    for r in range(start + 5, start + 42):

        geography = " ".join(
            str(ws.cell(r, 1).value or "").split()
        )

        if geography.lower() in [
            "all india", "all-india"
        ]:
            geography = "All India"

        assert geography in expected_geographies, (
            f"Unknown geography: row {r}"
        )

        assert geography not in seen
        seen.add(geography)

        raw = [
            ws.cell(r, c).value
            for c in range(2, 10)
        ]

        base = {
            "Year": 2025,
            "Geography": geography,
            "Geography_Level": (
                "National"
                if geography == "All India"
                else "State/UT"
            ),
            "Residence": residence,
            "Gender": gender,
            "Population_Base": "Unemployed Persons",
            "Activity_Status_Basis":
                "Usual Status (ps+ss)",
            "Measure_Type":
                "Main Job Search Effort Distribution",
            "Source": "PLFS 2025 - Table 44",
            "Source_Row": r
        }

        if all(v is None for v in raw):

            values = [None] * 8
            status = "Not Available"
            quality = "Blank Source Distribution"

        else:

            assert all(
                isinstance(v, Real)
                and 0 <= v <= 100
                for v in raw
            ), f"Invalid values at row {r}: {raw}"

            values = [float(v) for v in raw]

            if all(v == 0 for v in values):

                status = "Not Available"
                quality = "Zero Total Distribution"

            else:

                assert values[7] == 100, (
                    f"Invalid total at row {r}"
                )

                difference = abs(
                    sum(values[:7]) - values[7]
                )

                assert difference <= 0.351, (
                    f"Distribution mismatch at row {r}"
                )

                rounding_differences.append(
                    difference
                )

                status = "Available"
                quality = "Standard"

        if status == "Not Available":

            audit_records.append({
                **base,
                "Published_Total": values[7],
                "Audit_Status": quality,
                "Resolution":
                    "Preserve unavailable distribution"
            })

        for i, (code, method) in enumerate(methods):

            value = values[i]

            records.append({
                **base,
                "Search_Method_Code": code,
                "Search_Method": method,
                "Original_Search_Method":
                    original_headers[i],
                "Percentage": (
                    value
                    if status == "Available"
                    else None
                ),
                "Published_Percentage": value,
                "Published_Total": values[7],
                "Data_Status": status,
                "Source_Quality_Flag": quality,
                "Source_Cell":
                    ws.cell(r, i + 2).coordinate
            })

    assert seen == expected_geographies

wb.close()

df = pd.DataFrame(records)

group_keys = [
    "Year", "Geography",
    "Residence", "Gender"
]

keys = group_keys + ["Search_Method_Code"]

assert len(df) == 2331

assert not df.duplicated(keys).any()

assert df["Geography"].nunique() == 37

assert df.groupby(
    group_keys
).size().eq(7).all()

assert df.loc[
    df["Data_Status"] == "Not Available",
    "Percentage"
].isna().all()

assert df.loc[
    df["Data_Status"] == "Available",
    "Percentage"
].notna().all()

# Reconcile demographic coverage with Table 45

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

assert len(coverage_check) == 333

# Chandigarh rural must remain unavailable

chandigarh = df[
    (df["Geography"] == "Chandigarh")
    & (df["Residence"] == "Rural")
]

assert len(chandigarh) == 21

assert chandigarh["Percentage"].isna().all()

# Export only after successful validation

destination = OUTPUT / "Fact_Job_Search.csv"

df.to_csv(destination, index=False)

audit = pd.DataFrame(audit_records)

audit_path = (
    ROOT / "documentation"
    / "PLFS_Job_Search_Audit.csv"
)

audit.to_csv(audit_path, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | JOB SEARCH INTELLIGENCE")
print("=" * 65)

print("Total records:", len(df))
print("Geographies:", df["Geography"].nunique())
print("Search methods:", len(methods))
print("Demographic sections:", len(sections))
print("Duplicate records:", df.duplicated(keys).sum())

print(
    "Unavailable records:",
    df["Percentage"].isna().sum()
)

print(
    "Unavailable distributions:",
    len(audit_records)
)

print(
    "Maximum rounding difference:",
    round(max(rounding_differences), 4)
)

print(
    "Table 45 coverage checks:",
    len(coverage_check)
)

print("\nUNAVAILABLE DISTRIBUTIONS")

if not audit.empty:

    print(
        audit[[
            "Geography",
            "Residence",
            "Gender",
            "Source_Row",
            "Audit_Status"
        ]].to_string(index=False)
    )

national = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
]

print("\nNATIONAL JOB SEARCH PROFILE | GENDER")

print(
    national.pivot(
        index="Search_Method",
        columns="Gender",
        values="Percentage"
    ).to_string()
)

residence_profile = df[
    (df["Geography"] == "All India")
    & (df["Gender"] == "All")
]

print("\nNATIONAL JOB SEARCH PROFILE | RESIDENCE")

print(
    residence_profile.pivot(
        index="Search_Method",
        columns="Residence",
        values="Percentage"
    ).to_string()
)

print("\nStructural validation: PASSED")
print("Duplicate validation: PASSED")
print("Distribution validation: PASSED")
print("Missing value validation: PASSED")
print("Table 45 coverage validation: PASSED")
print("Chandigarh validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:", destination)
print("Audit saved:", audit_path)
print("=" * 65)
