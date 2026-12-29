
from pathlib import Path
from numbers import Real
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_48.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

# Official social group classifications
groups = {
    "scheduled tribe": ("ST", "Scheduled Tribe"),
    "scheduled caste": ("SC", "Scheduled Caste"),
    "other backward classes": (
        "OBC", "Other Backward Classes"
    ),
    "others": ("OTH", "Others"),
    "all": ("ALL", "All Social Groups")
}

indicators = {
    "labour force participation rate (lfpr)": "LFPR",
    "worker population ratio (wpr)": "WPR",
    "unemployment rate (ur)": "UR"
}

columns = [
    ("Rural", "Male"),
    ("Rural", "Female"),
    ("Rural", "All"),
    ("Urban", "Male"),
    ("Urban", "Female"),
    ("Urban", "All"),
    ("All", "Male"),
    ("All", "Female"),
    ("All", "All")
]

records = []
seen_groups = set()
current_group = None

# Verify table identity and population
title = normalize(ws.cell(1, 1).value)

assert title.startswith("table (48)")
assert "all-india" in title
assert "usual status (ps+ss)" in title

# Verify actual residence and gender headers
residence_headers = [
    normalize(ws.cell(4, c).value)
    for c in [2, 5, 8]
]

assert residence_headers == [
    "rural", "urban", "rural + urban"
]

gender_headers = [
    normalize(ws.cell(5, c).value)
    for c in range(2, 11)
]

assert gender_headers == [
    "male", "female", "person"
] * 3

# Extract observations
for r in range(7, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if not label:
        continue

    if label.startswith("social group:"):

        group = label.split(":", 1)[1].strip()

        assert group in groups
        assert group not in seen_groups

        seen_groups.add(group)
        current_group = group

        continue

    # Skip indicator section headings
    if label in indicators:
        continue

    assert current_group is not None

    indicator = None

    for source_label, short_name in indicators.items():

        if label.startswith(source_label + " for persons"):
            indicator = short_name
            break

    assert indicator is not None, (
        f"Unknown indicator at row {r}: {label}"
    )

    if label.endswith("15 years and above"):
        age_group = "15+"

    elif label.endswith("all age"):
        age_group = "All Ages"

    else:
        raise ValueError(
            f"Unknown age group at row {r}"
        )

    code, group_name = groups[current_group]

    for c, (residence, gender) in enumerate(
        columns, start=2
    ):

        raw = ws.cell(r, c).value

        assert isinstance(raw, Real), (
            f"Unexpected value at row {r}, column {c}"
        )

        assert 0 <= raw <= 100

        records.append({
            "Year": 2025,
            "Geography": "All India",
            "Geography_Level": "National",
            "Social_Group_Code": code,
            "Age_Group": age_group,
            "Residence": residence,
            "Gender": gender,
            "Indicator": indicator,
            "Percentage": float(raw),
            "Activity_Status_Basis":
                "Usual Status (ps+ss)",
            "Data_Status": "Available",
            "Source": "PLFS 2025 - Table 48",
            "Source_Row": r
        })

wb.close()

assert seen_groups == set(groups)

df = pd.DataFrame(records)

dimension = pd.DataFrame([
    {
        "Social_Group_Code": code,
        "Social_Group_Name": name,
        "Original_Source_Label": source_label,
        "Is_Aggregate": code == "ALL",
        "Source": "PLFS 2025 - Table 48"
    }
    for source_label, (code, name) in groups.items()
])

keys = [
    "Year",
    "Geography",
    "Social_Group_Code",
    "Age_Group",
    "Residence",
    "Gender",
    "Indicator"
]

# Basic validation
assert len(df) == 270
assert len(dimension) == 5
assert not df.duplicated(keys).any()
assert not df.isna().any().any()

assert df["Percentage"].between(
    0, 100
).all()

assert not dimension[
    "Social_Group_Code"
].duplicated().any()

assert set(df["Social_Group_Code"]) == set(
    dimension["Social_Group_Code"]
)

# Validate the relationship:
# WPR = LFPR * (1 - UR / 100)

pivot = df.pivot(
    index=[
        "Social_Group_Code",
        "Age_Group",
        "Residence",
        "Gender"
    ],
    columns="Indicator",
    values="Percentage"
)

assert len(pivot) == 90
assert not pivot.isna().any().any()

expected_wpr = (
    pivot["LFPR"] *
    (1 - pivot["UR"] / 100)
)

differences = abs(
    pivot["WPR"] - expected_wpr
)

assert differences.le(0.2).all(), (
    "Cross-indicator validation failed"
)

# Reconcile aggregate social group with
# previously cleaned Tables 16, 17 and 18

labour = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

reference = labour[
    (labour["Geography"] == "All India")
    & labour["Age_Group"].isin(
        ["15+", "All Ages"]
    )
].copy()

aggregate = df[
    df["Social_Group_Code"] == "ALL"
].copy()

reconcile_keys = [
    "Year",
    "Geography",
    "Age_Group",
    "Residence",
    "Gender",
    "Indicator"
]

comparison = aggregate.merge(
    reference,
    on=reconcile_keys,
    how="outer",
    suffixes=("_social", "_labour"),
    validate="one_to_one",
    indicator=True
)

assert len(comparison) == 54

assert comparison["_merge"].eq(
    "both"
).all()

assert (
    comparison["Percentage_social"]
    - comparison["Percentage_labour"]
).abs().le(0.000001).all()

# Export validated datasets
df.to_csv(
    OUTPUT / "Fact_Social_Inclusion.csv",
    index=False
)

dimension.to_csv(
    OUTPUT / "Dim_Social_Group.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | SOCIAL INCLUSION INTELLIGENCE")
print("=" * 65)

print("Percentage records:", len(df))
print("Social group classifications:", len(dimension))
print("Duplicate records:", df.duplicated(keys).sum())
print("Cross-indicator checks:", len(pivot))

print(
    "Maximum rounding difference:",
    round(differences.max(), 4)
)

print("Cross-table reconciliations:", len(comparison))

national = df[
    (df["Age_Group"] == "15+")
    & (df["Residence"] == "All")
    & (df["Gender"] == "All")
]

national = national.merge(
    dimension[
        ["Social_Group_Code", "Social_Group_Name"]
    ],
    on="Social_Group_Code",
    validate="many_to_one"
)

print("\nNATIONAL SOCIAL GROUP INDICATORS")

print(national.pivot(
    index="Social_Group_Name",
    columns="Indicator",
    values="Percentage"
).to_string())

gender = df[
    (df["Age_Group"] == "15+")
    & (df["Residence"] == "All")
    & (df["Indicator"] == "LFPR")
]

gender = gender.pivot(
    index="Social_Group_Code",
    columns="Gender",
    values="Percentage"
)

gender["Gender_Gap_pp"] = (
    gender["Male"] - gender["Female"]
).round(1)

print("\nSOCIAL GROUP PARTICIPATION GAPS")
print(gender.to_string())

print("\nSocial group classification: PASSED")
print("Percentage validation: PASSED")
print("Cross-indicator validation: PASSED")
print("Labour market reconciliation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Social_Inclusion.csv")
print(OUTPUT / "Dim_Social_Group.csv")
print("=" * 65)
