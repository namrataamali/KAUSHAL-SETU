
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "data/raw/PLFS_Table_45.xlsx"
OUTPUT = ROOT / "data/processed/Fact_Labour_Force_Barriers.csv"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

reasons = [
    "Training / Qualification / Age Requirements",
    "Work Not Available at Convenient Location",
    "Health / Age Related Reasons",
    "Continuing Education",
    "Social Reasons",
    "Financially Well-Off",
    "Childcare / Homemaking Commitments",
    "Other Reasons"
]

records = []
sections = []
rounding_differences = []

def normalize(value):
    text = " ".join(str(value or "").lower().split())
    return re.sub(r"\s*/\s*", "/", text)

# Identify demographic sections
for row in ws.iter_rows():

    label = normalize(row[0].value)

    if label.startswith("table (45)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)\s+"
            r"(male|female|persons?)\s*$",
            label
        )

        if not match:
            raise ValueError(f"Unknown section: {label}")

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

        sections.append(
            (row[0].row, residence, gender)
        )

assert len(sections) == 9
assert len({(a, g) for _, a, g in sections}) == 9

# Preserve original reason labels
source_headers = [
    normalize(ws.cell(sections[0][0] + 2, c).value)
    for c in range(2, 10)
]

assert all(source_headers)
assert len(set(source_headers)) == 8

# Extract each demographic section
for i, (start, residence, gender) in enumerate(sections):

    end = (
        sections[i + 1][0]
        if i + 1 < len(sections)
        else ws.max_row + 1
    )

    headers = [
        normalize(ws.cell(start + 2, c).value)
        for c in range(2, 10)
    ]

    assert headers == source_headers
    assert normalize(ws.cell(start + 2, 10).value) == "total"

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

        group_values = []

        # Chandigarh has no rural survey coverage.
        # Treat published all-zero distributions as unavailable.
        no_rural_coverage = (
            geography == "Chandigarh"
            and residence == "Rural"
            and all(
                ws.cell(r, c).value == 0
                for c in range(2, 11)
            )
        )

        if no_rural_coverage:
            for c in range(2, 11):
                ws.cell(r, c).value = None

        for c, reason in enumerate(reasons, start=2):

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

            group_values.append(value)

            records.append({
                "Year": 2025,
                "Geography": geography,
                "Geography_Level": (
                    "National" if geography == "All India"
                    else "State/UT"
                ),
                "Residence": residence,
                "Gender": gender,
                "Reason": reason,
                "Original_Reason": str(
                    ws.cell(start + 2, c).value
                ).strip(),
                "Population_Base": "Persons Outside Labour Force",
                "Activity_Status_Basis": "Usual Status (ps+ss)",
                "Percentage": value,
                "Data_Status": status,
                "Source": "PLFS 2025 - Table 45",
                "Source_Row": r
            })

        published_total = ws.cell(r, 10).value

        # Validate distribution against published total
        if all(v is not None for v in group_values):

            assert isinstance(published_total, Real)
            assert abs(published_total - 100) <= 0.1

            difference = abs(
                sum(group_values) - published_total
            )

            rounding_differences.append(difference)

            assert difference <= 0.401, (
                f"Distribution mismatch: "
                f"{geography}, {residence}, {gender}, "
                f"difference={difference}"
            )

        elif all(v is None for v in group_values):

            assert not isinstance(published_total, Real), (
                f"Missing distribution with numeric total: {r}"
            )

        else:
            raise ValueError(
                f"Partially unavailable distribution: {r}"
            )

        if geography == "All India":
            break

    assert "All India" in geography_names
    assert len(geography_names) == 37

    print(
        f"{residence} | {gender} | "
        f"{len(geography_names)} geographies"
    )

wb.close()

df = pd.DataFrame(records)

# Validate final dataset
keys = [
    "Year", "Geography", "Residence",
    "Gender", "Reason"
]

assert len(df) == 2664
assert not df.duplicated(keys).any()
assert df["Geography"].nunique() == 37
assert df["Reason"].nunique() == 8

# Reconcile geographical coverage
labour = pd.read_csv(
    ROOT / "data/processed/Fact_Labour_Market.csv"
)

geo_keys = ["Geography", "Residence", "Gender"]

barrier_groups = set(
    df[geo_keys].drop_duplicates().itertuples(
        index=False, name=None
    )
)

labour_groups = set(
    labour[geo_keys].drop_duplicates().itertuples(
        index=False, name=None
    )
)

assert barrier_groups == labour_groups

# Validate unavailable observations
missing = df[df["Percentage"].isna()]

assert len(missing) == 24
assert missing["Geography"].eq("Chandigarh").all()
assert missing["Residence"].eq("Rural").all()

df.to_csv(OUTPUT, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | EMPLOYMENT BARRIER INTELLIGENCE")
print("=" * 65)

print("Records:", len(df))
print("Columns:", len(df.columns))
print("Unique geographies:", df["Geography"].nunique())
print("Reason categories:", df["Reason"].nunique())
print("Duplicate records:", df.duplicated(keys).sum())
print("Unavailable observations:", len(missing))

print(
    "Maximum rounding difference:",
    round(max(rounding_differences), 4)
)

print("\nNATIONAL REASONS FOR REMAINING OUTSIDE LABOUR FORCE")

national = df[
    (df["Geography"] == "All India") &
    (df["Residence"] == "All")
]

print(national.pivot(
    index="Reason",
    columns="Gender",
    values="Percentage"
).to_string())

print("\nGeography reconciliation: PASSED")
print("Distribution validation: PASSED")
print("Missing observation validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")
print("Saved:", OUTPUT)
print("=" * 65)
