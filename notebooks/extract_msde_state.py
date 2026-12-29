
from pathlib import Path
import re
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent

source = ROOT / "data/raw/MSDE_Annual_Report_2024_25.pdf"

def number(value):
    if value == "-":
        return None
    return int(value.replace(",", ""))

token = r"(?:[\d,]+|-)"

training_rows = []
infrastructure_rows = []

with pymupdf.open(source) as doc:

    training_text = doc[252].get_text(sort=True)
    infrastructure_text = doc[253].get_text(sort=True)

    assert "Annexure-8" in training_text
    assert "09.01.2025" in training_text

    assert "Annexure-9" in infrastructure_text
    assert "31.12.2024" in infrastructure_text

    training_pattern = re.compile(
        r"^(.+?)\s+"
        + r"\s+".join([f"({token})"] * 5)
        + r"$"
    )

    for line in training_text.splitlines():

        match = training_pattern.fullmatch(line.strip())

        if not match:
            continue

        name, *values = match.groups()

        training_rows.append({
            "Original_Geography": name.strip(),
            "Scheme": "PMKVY 4.0",
            "Snapshot_Date": "2025-01-09",
            "Enrolled": number(values[0]),
            "Trained": number(values[1]),
            "Ongoing": number(values[2]),
            "Assessed": number(values[3]),
            "Certified": number(values[4]),
            "Source": "MSDE Annual Report 2024-25",
            "Source_Table": "Annexure 8",
            "PDF_Page": 253,
            "Original_Source_Row": line.strip()
        })

    infrastructure_pattern = re.compile(
        r"^(\d+)\s+(.+?)\s+"
        + r"\s+".join([f"({token})"] * 4)
        + r"$"
    )

    for line in infrastructure_text.splitlines():

        line = line.strip()

        match = infrastructure_pattern.fullmatch(line)

        if match:

            serial, name, *values = match.groups()

        elif re.fullmatch(
            r"Total\s+" + r"\s+".join([token] * 4),
            line
        ):

            name = "Total"
            values = line.split()[1:]
            serial = None

        else:
            continue

        infrastructure_rows.append({
            "Serial_Number": serial,
            "Original_Geography": name.strip(),
            "Scheme": "PMKK",
            "Snapshot_Date": "2024-12-31",
            "Total_Districts": number(values[0]),
            "Districts_With_Allocation": number(values[1]),
            "Centres_Allocated": number(values[2]),
            "Centres_Established": number(values[3]),
            "Source": "MSDE Annual Report 2024-25",
            "Source_Table": "Annexure 9",
            "PDF_Page": 254,
            "Original_Source_Row": line
        })

training = pd.DataFrame(training_rows)
infrastructure = pd.DataFrame(infrastructure_rows)

assert len(training) == 38, (
    f"Unexpected PMKVY rows: {len(training)}"
)

assert len(infrastructure) == 37, (
    f"Unexpected PMKK rows: {len(infrastructure)}"
)

assert not training["Original_Geography"].duplicated().any()
assert not infrastructure["Original_Geography"].duplicated().any()

training_total = training[
    training["Original_Geography"] == "Grand Total"
]

training_states = training[
    training["Original_Geography"] != "Grand Total"
]

infra_total = infrastructure[
    infrastructure["Original_Geography"] == "Total"
]

infra_states = infrastructure[
    infrastructure["Original_Geography"] != "Total"
]

assert len(training_total) == 1
assert len(infra_total) == 1

training_metrics = [
    "Enrolled", "Trained", "Ongoing",
    "Assessed", "Certified"
]

infra_metrics = [
    "Total_Districts",
    "Districts_With_Allocation",
    "Centres_Allocated",
    "Centres_Established"
]

expected_training = [
    2811469, 2328662, 252744,
    1449006, 1319810
]

expected_infra = [
    785, 707, 818, 714
]

audit = []

for name, states, total, metrics, expected in [
    (
        "PMKVY", training_states,
        training_total, training_metrics,
        expected_training
    ),
    (
        "PMKK", infra_states,
        infra_total, infra_metrics,
        expected_infra
    )
]:

    for metric, expected_total in zip(metrics, expected):

        published = int(total[metric].iloc[0])

        assert published == expected_total

        observed = int(states[metric].sum())
        missing = int(states[metric].isna().sum())

        audit.append({
            "Dataset": name,
            "Metric": metric,
            "Published_Total": published,
            "Sum_Of_Available_Values": observed,
            "Difference": observed - published,
            "Missing_State_Values": missing
        })

audit = pd.DataFrame(audit)

print("=" * 65)
print("KAUSHAL-SETU | GOVERNMENT DATA EXTRACTION")
print("=" * 65)

print("\nPMKVY STATE DATA")
print(training[
    ["Original_Geography"] + training_metrics
].to_string(index=False))

print("\nPMKK INFRASTRUCTURE DATA")
print(infrastructure[
    ["Original_Geography"] + infra_metrics
].to_string(index=False))

print("\nNATIONAL RECONCILIATION")
print(audit.to_string(index=False))

print("\nPMKVY geographic rows:", len(training_states))
print("PMKK geographic rows:", len(infra_states))

training.to_csv(
    ROOT / "data/raw/MSDE_PMKVY_State_Extract.csv",
    index=False
)

infrastructure.to_csv(
    ROOT / "data/raw/MSDE_PMKK_State_Extract.csv",
    index=False
)

audit.to_csv(
    ROOT / "documentation/MSDE_State_Extraction_Audit.csv",
    index=False
)

print("\nStructural validation: PASSED")
print("Published total validation: PASSED")

if audit["Difference"].eq(0).all():
    print("Available-value sums: MATCH PUBLISHED TOTALS")
else:
    print("WARNING: Source discrepancies require review")

print("Raw extraction saved.")
print("Final cleaning and harmonization pending.")
print("=" * 65)
