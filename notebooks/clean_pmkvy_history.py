
from pathlib import Path
import re
from decimal import Decimal
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/processed"
DOC = ROOT / "documentation"

source = (
    ROOT / "data/raw/MSDE_Annual_Report_2024_25.pdf"
)

with pymupdf.open(source) as doc:
    physical_text = doc[80].get_text(sort=True)
    financial_text = doc[81].get_text(sort=True)

assert "Tab.  5.1" in physical_text
assert "Tab. 5.2" in financial_text
assert "Placement tracking has been delinked" in physical_text

periods = {
    "1.0": (2015, 2016),
    "2.0": (2016, 2020),
    "3.0": (2020, 2022),
    "4.0": (2022, 2026)
}

def integer(value):
    if value in ["N/A", "NA", "***", "-"]:
        return None

    return int(
        value.replace(",", "").replace("*", "")
    )

# ----------------------------------------
# TABLE 5.1: PHYSICAL PROGRESS
# ----------------------------------------

physical_rows = []
current_phase = None

token = r"(?:[\d,]+\**|N/A|NA|\*{3}|-)"

pattern = re.compile(
    r"^(?:PMKVY\s+([1-4]\.0)\s+)?"
    r"(CSCM|CSSM)\s+"
    + r"\s+".join([f"({token})"] * 6)
    + r"$"
)

for line in physical_text.splitlines():

    match = pattern.fullmatch(line.strip())

    if not match:
        continue

    phase, component, *values = match.groups()

    if phase is not None:
        current_phase = phase

    assert current_phase in periods

    start, end = periods[current_phase]

    stt, rpl, sp, trained, certified, placed = [
        integer(v) for v in values
    ]

    # RPL is explicitly not applicable in
    # the PMKVY 2.0 CSSM source record.
    rpl_for_sum = 0 if rpl is None else rpl

    assert stt + rpl_for_sum + sp == trained
    assert 0 <= certified <= trained

    if placed is not None:
        assert 0 <= placed <= stt + sp

    physical_rows.append({
        "Geography": "All India",
        "Geography_Level": "National",
        "Phase": "PMKVY " + current_phase,
        "Phase_Start_Year": start,
        "Phase_End_Year": end,
        "Component": component,
        "STT_Trained": stt,
        "RPL_Trained": rpl,
        "Special_Project_Trained": sp,
        "Total_Trained": trained,
        "Total_Certified": certified,
        "Reported_Placed": placed,
        "RPL_Data_Status": (
            "Not Applicable" if rpl is None
            else "Available"
        ),
        "Placement_Data_Status": (
            "Tracking Delinked"
            if current_phase == "4.0"
            else "Reported"
        ),
        "Placement_Coverage": (
            "Not Applicable"
            if current_phase == "4.0"
            else "STT and Special Projects"
        ),
        "Snapshot_Date": (
            "2025-01-09"
            if current_phase == "4.0"
            else None
        ),
        "Source": "MSDE Annual Report 2024-25",
        "Source_Table": "5.1",
        "PDF_Page": 81,
        "Original_Source_Row": line.strip()
    })

physical = pd.DataFrame(physical_rows)

assert len(physical) == 6
assert not physical.duplicated(
    ["Phase", "Component"]
).any()

count_columns = [
    "STT_Trained",
    "RPL_Trained",
    "Special_Project_Trained",
    "Total_Trained",
    "Total_Certified",
    "Reported_Placed"
]

for col in count_columns:
    physical[col] = physical[col].astype("Int64")

expected_physical = {
    "STT_Trained": 8646993,
    "RPL_Trained": 6985864,
    "Special_Project_Trained": 420031,
    "Total_Trained": 16052888,
    "Total_Certified": 12438546,
    "Reported_Placed": 2437887
}

audit = []

for metric, expected in expected_physical.items():

    observed = int(physical[metric].sum())

    assert observed == expected, (
        f"{metric}: {observed} != {expected}"
    )

    audit.append({
        "Dataset": "Physical Progress",
        "Metric": metric,
        "Published_Total": expected,
        "Calculated_Total": observed,
        "Difference": observed - expected
    })

assert physical["Reported_Placed"].isna().sum() == 1
assert physical["RPL_Trained"].isna().sum() == 1

# Cross-check PMKVY 4.0 against Annexure 8.

state_progress = pd.read_csv(
    OUT / "Fact_PMKVY_Progress.csv"
)

national = state_progress[
    state_progress["Geography"] == "All India"
].iloc[0]

phase4 = physical[
    physical["Phase"] == "PMKVY 4.0"
].iloc[0]

assert phase4["Total_Trained"] == national["Trained"]
assert phase4["Total_Certified"] == national["Certified"]

# ----------------------------------------
# TABLE 5.2: FINANCIAL PROGRESS
# ----------------------------------------

def money(value):
    if value == "-":
        return None

    return Decimal(value.replace(",", ""))

financial_rows = []

money_token = r"(?:[\d,]+(?:\.\d+)?|-)"

financial_pattern = re.compile(
    r"^PMKVY\s+([1-4]\.0)\s+"
    + r"\s+".join([f"({money_token})"] * 6)
    + r"$"
)

for line in financial_text.splitlines():

    match = financial_pattern.fullmatch(line.strip())

    if not match:
        continue

    phase, *values = match.groups()

    cr, cu, sr, su, tr, tu = [
        money(v) for v in values
    ]

    assert cr + (sr or Decimal("0")) == tr
    assert cu + (su or Decimal("0")) == tu

    for component, released, utilized in [
        ("CSCM", cr, cu),
        ("CSSM", sr, su)
    ]:

        if released is None:

            assert utilized is None
            assert phase in ["1.0", "4.0"]
            continue

        assert Decimal("0") <= utilized <= released

        start, end = periods[phase]

        financial_rows.append({
            "Geography": "All India",
            "Geography_Level": "National",
            "Phase": "PMKVY " + phase,
            "Phase_Start_Year": start,
            "Phase_End_Year": end,
            "Component": component,
            "Funds_Released_Crore": released,
            "Funds_Utilized_Crore": utilized,
            "Funds_Difference_Crore":
                released - utilized,
            "Currency": "INR",
            "Unit": "Crore",
            "Snapshot_Date": "2024-12-31",
            "Source": "MSDE Annual Report 2024-25",
            "Source_Table": "5.2",
            "PDF_Page": 82,
            "Original_Source_Row": line.strip()
        })

financial = pd.DataFrame(financial_rows)

assert len(financial) == 6

assert not financial.duplicated(
    ["Phase", "Component"]
).any()

assert set(
    zip(financial["Phase"], financial["Component"])
) == set(
    zip(physical["Phase"], physical["Component"])
)

expected_financial = {
    "Funds_Released_Crore": Decimal("11215.68"),
    "Funds_Utilized_Crore": Decimal("10513.13"),
    "Funds_Difference_Crore": Decimal("702.55")
}

for metric, expected in expected_financial.items():

    observed = financial[metric].sum()

    assert observed == expected

    audit.append({
        "Dataset": "Financial Progress",
        "Metric": metric,
        "Published_Total": expected,
        "Calculated_Total": observed,
        "Difference": observed - expected
    })

# Validate component totals separately.

expected_components = {
    "CSCM": (
        Decimal("9834.81"),
        Decimal("9401.87")
    ),
    "CSSM": (
        Decimal("1380.87"),
        Decimal("1111.26")
    )
}

for component, expected in expected_components.items():

    subset = financial[
        financial["Component"] == component
    ]

    assert subset["Funds_Released_Crore"].sum() == expected[0]
    assert subset["Funds_Utilized_Crore"].sum() == expected[1]

# ----------------------------------------
# SAVE VALIDATED OUTPUTS
# ----------------------------------------

physical.to_csv(
    OUT / "Fact_PMKVY_Phase_Performance.csv",
    index=False
)

financial.to_csv(
    OUT / "Fact_PMKVY_Financial_Progress.csv",
    index=False
)

audit = pd.DataFrame(audit)

audit.to_csv(
    DOC / "MSDE_Historical_Reconciliation.csv",
    index=False
)

print("=" * 65)
print("KAUSHAL-SETU | HISTORICAL PMKVY VALIDATION")
print("=" * 65)

print("\nPHYSICAL PROGRESS")
print(physical[
    ["Phase", "Component"] + count_columns
].to_string(index=False))

print("\nFINANCIAL PROGRESS")
print(financial[
    [
        "Phase",
        "Component",
        "Funds_Released_Crore",
        "Funds_Utilized_Crore",
        "Funds_Difference_Crore"
    ]
].to_string(index=False))

print("\nRECONCILIATION")
print(audit.to_string(index=False))

print("\nPhysical records:", len(physical))
print("Financial records:", len(financial))
print("National reconciliation checks:", len(audit))
print("Financial component checks: 4")
print("Annexure 8 cross-checks: 2")
print("Duplicate records: 0")

print("\nALL VALIDATION CHECKS PASSED")
print("Two processed fact tables saved.")
print("Historical reconciliation audit saved.")
print("Original PDF unchanged.")
print("=" * 65)
