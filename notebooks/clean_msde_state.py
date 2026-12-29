
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed"
DOC = ROOT / "documentation"

plfs = pd.read_csv(
    OUT / "Fact_Labour_Market.csv"
)

pmkvy = pd.read_csv(
    RAW / "MSDE_PMKVY_State_Extract.csv"
)

pmkk = pd.read_csv(
    RAW / "MSDE_PMKK_State_Extract.csv"
)

def normalize(value):
    return " ".join(
        str(value).strip().casefold().split()
    )

geographies = set(plfs["Geography"].unique())

lookup = {
    normalize(name): name
    for name in geographies
}

combined_ut = "Dadra & Nagar Haveli & Daman & Diu"

aliases = {
    "andaman and nicobar islands":
        "Andaman & N. Island",

    "jammu and kashmir":
        "Jammu & Kashmir",

    "jammu kashmir":
        "Jammu & Kashmir",

    "dadar and nagar haveli":
        combined_ut,

    "daman and diu":
        combined_ut,

    "dadra & nagar haveli and daman & diu":
        combined_ut,

    "grand total": "All India",
    "total": "All India"
}

def standardize(name):
    key = normalize(name)
    result = aliases.get(key, lookup.get(key))

    assert result in geographies, (
        f"Unknown geography: {name}"
    )

    return result

pmkvy["Geography"] = (
    pmkvy["Original_Geography"].map(standardize)
)

pmkk["Geography"] = (
    pmkk["Original_Geography"].map(standardize)
)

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

audit = []

for dataset, frame in [
    ("PMKVY", pmkvy),
    ("PMKK", pmkk)
]:

    for _, row in frame.iterrows():

        audit.append({
            "Dataset": dataset,
            "Original_Geography":
                row["Original_Geography"],
            "Standard_Geography":
                row["Geography"],
            "Action": (
                "Consolidate"
                if dataset == "PMKVY"
                and row["Geography"] == combined_ut
                else "Standardize"
            )
        })

assert set(pmkvy["Geography"]) == geographies
assert set(pmkk["Geography"]) == geographies

duplicates = pmkvy[
    pmkvy["Geography"].duplicated(keep=False)
]

assert len(duplicates) == 2
assert set(duplicates["Geography"]) == {combined_ut}

assert not pmkk["Geography"].duplicated().any()

# Consolidate PMKVY records without treating
# missing values as zero.

training_rows = []

for geography, group in pmkvy.groupby("Geography"):

    first = group.iloc[0]

    record = {
        "Geography": geography,
        "Geography_Level": (
            "National" if geography == "All India"
            else "State/UT"
        ),
        "Scheme": "PMKVY 4.0",
        "Snapshot_Date": "2025-01-09",
        "Source": first["Source"],
        "Source_Table": first["Source_Table"],
        "PDF_Page": first["PDF_Page"],
        "Original_Geography": " | ".join(
            group["Original_Geography"]
        ),
        "Source_Record_Count": len(group),
        "Original_Source_Row": " | ".join(
            group["Original_Source_Row"]
        )
    }

    for metric in training_metrics:

        values = group[metric]

        record[metric] = values.sum(
            min_count=len(group)
        )

    training_rows.append(record)

training = pd.DataFrame(training_rows)

infrastructure = pmkk.drop(
    columns=["Serial_Number"]
).copy()

infrastructure["Geography_Level"] = (
    infrastructure["Geography"].map(
        lambda x: "National"
        if x == "All India"
        else "State/UT"
    )
)

# Validate geography coverage.

for frame in [training, infrastructure]:

    assert len(frame) == 37
    assert not frame["Geography"].duplicated().any()
    assert set(frame["Geography"]) == geographies

# Validate counts.

for frame, metrics in [
    (training, training_metrics),
    (infrastructure, infra_metrics)
]:

    for metric in metrics:

        values = frame[metric].dropna()

        assert values.ge(0).all()
        assert values.mod(1).eq(0).all()

        frame[metric] = frame[metric].astype("Int64")

# Validate programme stage relationships.

stage_pairs = [
    ("Trained", "Enrolled"),
    ("Assessed", "Trained"),
    ("Certified", "Assessed")
]

for smaller, larger in stage_pairs:

    valid = training[
        [smaller, larger]
    ].dropna()

    assert valid[smaller].le(valid[larger]).all()

valid = training[
    ["Trained", "Ongoing", "Enrolled"]
].dropna()

assert (
    valid["Trained"] + valid["Ongoing"]
).le(valid["Enrolled"]).all()

# Validate infrastructure relationships.

assert infrastructure[
    "Districts_With_Allocation"
].le(
    infrastructure["Total_Districts"]
).all()

assert infrastructure[
    "Centres_Established"
].le(
    infrastructure["Centres_Allocated"]
).all()

# Derived indicators.

def ratio(numerator, denominator):
    return (
        numerator.div(
            denominator.where(denominator.gt(0))
        ) * 100
    ).round(4)

training["Trained_to_Enrolled_Pct"] = ratio(
    training["Trained"],
    training["Enrolled"]
)

training["Assessed_to_Trained_Pct"] = ratio(
    training["Assessed"],
    training["Trained"]
)

training["Certified_to_Assessed_Pct"] = ratio(
    training["Certified"],
    training["Assessed"]
)

training["Certified_to_Trained_Pct"] = ratio(
    training["Certified"],
    training["Trained"]
)

training["Placement_Data_Status"] = (
    "Not tracked under PMKVY 4.0"
)

infrastructure["District_Allocation_Coverage_Pct"] = ratio(
    infrastructure["Districts_With_Allocation"],
    infrastructure["Total_Districts"]
)

infrastructure["Centre_Establishment_Pct"] = ratio(
    infrastructure["Centres_Established"],
    infrastructure["Centres_Allocated"]
)

infrastructure["Districts_Without_Allocation"] = (
    infrastructure["Total_Districts"]
    - infrastructure["Districts_With_Allocation"]
)

infrastructure["Centres_Not_Established"] = (
    infrastructure["Centres_Allocated"]
    - infrastructure["Centres_Established"]
)

# Reconcile national totals after consolidation.

reconciliation = []

for dataset, frame, metrics in [
    ("PMKVY", training, training_metrics),
    ("PMKK", infrastructure, infra_metrics)
]:

    states = frame[
        frame["Geography"] != "All India"
    ]

    national = frame[
        frame["Geography"] == "All India"
    ].iloc[0]

    for metric in metrics:

        observed = int(states[metric].sum())
        published = int(national[metric])

        assert observed == published, (
            f"{dataset}: {metric} mismatch"
        )

        reconciliation.append({
            "Dataset": dataset,
            "Metric": metric,
            "Published_Total": published,
            "Available_State_Sum": observed,
            "Difference": observed - published,
            "Missing_State_Values":
                int(states[metric].isna().sum())
        })

# Verify that missing values remain missing.

assert training["Ongoing"].isna().sum() == 4
assert training["Assessed"].isna().sum() == 1
assert training["Certified"].isna().sum() == 1

ut = training[
    training["Geography"] == combined_ut
].iloc[0]

assert ut["Enrolled"] == 1767
assert ut["Trained"] == 1708
assert ut["Assessed"] == 1351
assert ut["Certified"] == 960
assert pd.isna(ut["Ongoing"])

training.to_csv(
    OUT / "Fact_PMKVY_Progress.csv",
    index=False
)

infrastructure.to_csv(
    OUT / "Fact_PMKK_Infrastructure.csv",
    index=False
)

pd.DataFrame(audit).to_csv(
    DOC / "MSDE_Geography_Mapping.csv",
    index=False
)

reconciliation = pd.DataFrame(reconciliation)

reconciliation.to_csv(
    DOC / "MSDE_Final_Reconciliation.csv",
    index=False
)

print("=" * 65)
print("KAUSHAL-SETU | GOVERNMENT DATA VALIDATION")
print("=" * 65)

print("PMKVY records:", len(training))
print("PMKK records:", len(infrastructure))
print("Unmatched geographies: 0")
print("Duplicate geography records: 0")
print("National reconciliation checks:",
      len(reconciliation))

print("\nRECONCILIATION")
print(reconciliation.to_string(index=False))

print("\nCOMBINED UNION TERRITORY")
print(ut[training_metrics].to_string())

print("\nNATIONAL PMKVY INDICATORS")
print(
    training.loc[
        training["Geography"] == "All India",
        [
            "Trained_to_Enrolled_Pct",
            "Assessed_to_Trained_Pct",
            "Certified_to_Assessed_Pct",
            "Certified_to_Trained_Pct"
        ]
    ].to_string(index=False)
)

print("\nNATIONAL INFRASTRUCTURE INDICATORS")
print(
    infrastructure.loc[
        infrastructure["Geography"] == "All India",
        [
            "District_Allocation_Coverage_Pct",
            "Centre_Establishment_Pct",
            "Districts_Without_Allocation",
            "Centres_Not_Established"
        ]
    ].to_string(index=False)
)

print("\nALL VALIDATION CHECKS PASSED")
print("Two processed fact tables saved.")
print("Two documentation audit files saved.")
print("Original source data unchanged.")
print("=" * 65)
