
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "data/raw/PLFS_Table_57.1.xlsx"
OUTPUT = ROOT / "data/processed/Fact_NEET.csv"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

records = []
sections = []

ages = ["15-24", "15-29", "30-59", "15-59"]

# Detect demographic sections
for row in ws.iter_rows():

    label = " ".join(
        str(row[0].value or "").lower().split()
    )

    if label.startswith("table (57.1)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)\s+"
            r"(male|female|persons?)\s*$",
            label
        )

        if not match:
            raise ValueError(f"Unknown section: {label}")

        area = re.sub(r"\s+", "", match.group(1))
        sex = match.group(2)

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
        }[sex]

        sections.append(
            (row[0].row, residence, gender)
        )

assert len(sections) == 9
assert len({(a, g) for _, a, g in sections}) == 9

# Extract published observations
for i, (start, residence, gender) in enumerate(sections):

    end = (
        sections[i + 1][0]
        if i + 1 < len(sections)
        else ws.max_row + 1
    )

    headers = [
        " ".join(
            str(ws.cell(start + 3, c).value).lower().split()
        )
        for c in range(2, 6)
    ]

    assert headers == [
        f"{age} years" for age in ages
    ], f"Unexpected headers: {headers}"

    geography_names = set()

    for r in range(start + 5, end):

        geography = " ".join(
            str(ws.cell(r, 1).value or "").split()
        )

        if not geography:
            continue

        if geography.lower().startswith("note"):
            break

        if geography.lower() in ["all india", "all-india"]:
            geography = "All India"

        assert geography not in geography_names
        geography_names.add(geography)

        for c, age in enumerate(ages, start=2):

            raw = ws.cell(r, c).value

            if isinstance(raw, Real):
                value = float(raw)
                assert 0 <= value <= 100
                status = "Available"

            elif str(raw).strip().lower() in [
                "x", "-", "--", "", "none", "na", "n.a."
            ]:
                value = None
                status = "Not Available"

            else:
                raise ValueError(
                    f"Unexpected value at {r}, {c}: {raw}"
                )

            records.append({
                "Year": 2025,
                "Geography": geography,
                "Geography_Level": (
                    "National" if geography == "All India"
                    else "State/UT"
                ),
                "Age_Group": age,
                "Residence": residence,
                "Gender": gender,
                "Indicator": "NEET Rate",
                "Activity_Status_Basis": "Usual Status (ps+ss)",
                "Percentage": value,
                "Data_Status": status,
                "Source": "PLFS 2025 - Table 57.1",
                "Source_Row": r
            })

        if geography == "All India":
            break

    assert "All India" in geography_names

    expected = 36 if residence == "Rural" else 37

    assert len(geography_names) == expected

    print(
        f"{residence} | {gender} | "
        f"{len(geography_names)} geographies"
    )

wb.close()

df = pd.DataFrame(records)

# Data quality validation
keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender"
]

assert len(df) == 1320
assert not df.duplicated(keys).any()
assert df["Geography"].nunique() == 37

# Reconcile geographical coverage
education = pd.read_csv(
    ROOT / "data/processed/Fact_Education_Training.csv"
)

geo_keys = ["Geography", "Residence", "Gender"]

neet_groups = set(
    df[geo_keys].drop_duplicates().itertuples(
        index=False, name=None
    )
)

education_groups = set(
    education[geo_keys].drop_duplicates().itertuples(
        index=False, name=None
    )
)

assert neet_groups == education_groups

# Validate combined age-group percentages
wide = df.pivot(
    index=geo_keys,
    columns="Age_Group",
    values="Percentage"
)

valid = wide.dropna(
    subset=["15-29", "30-59", "15-59"]
)

lower = valid[["15-29", "30-59"]].min(axis=1)
upper = valid[["15-29", "30-59"]].max(axis=1)

assert (
    (valid["15-59"] >= lower - 0.1) &
    (valid["15-59"] <= upper + 0.1)
).all(), "Age-group consistency validation failed"

df.to_csv(OUTPUT, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | NEET DATA CLEANING")
print("=" * 65)

print("Records:", len(df))
print("Columns:", len(df.columns))
print("Unique geographies:", df["Geography"].nunique())
print("Duplicate records:", df.duplicated(keys).sum())
print("Unavailable observations:", df["Percentage"].isna().sum())

print("\nNATIONAL NEET RATES")

national = df[
    (df["Geography"] == "All India") &
    (df["Residence"] == "All")
]

print(national.pivot(
    index="Gender",
    columns="Age_Group",
    values="Percentage"
).to_string())

print("\nGeography reconciliation: PASSED")
print("Age-group consistency: PASSED")
print("ALL VALIDATION CHECKS PASSED")
print("Saved:", OUTPUT)
print("=" * 65)
