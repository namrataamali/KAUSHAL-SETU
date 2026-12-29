
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

plfs = pd.read_csv(
    ROOT / "data/processed/Fact_Labour_Market.csv"
)

pmkvy = pd.read_csv(
    ROOT / "data/raw/MSDE_PMKVY_State_Extract.csv"
)

pmkk = pd.read_csv(
    ROOT / "data/raw/MSDE_PMKK_State_Extract.csv"
)

def normalize(value):
    return " ".join(
        str(value).strip().casefold().split()
    )

plfs_names = sorted(
    plfs["Geography"].dropna().unique()
)

lookup = {
    normalize(name): name
    for name in plfs_names
}

print("=" * 65)
print("KAUSHAL-SETU | GEOGRAPHY AUDIT")
print("=" * 65)

print("\nEXISTING PLFS GEOGRAPHIES")

for name in plfs_names:
    print(name)

audit = []

for dataset, frame in [
    ("PMKVY", pmkvy),
    ("PMKK", pmkk)
]:

    print(f"\n{dataset} GEOGRAPHY MATCHING")

    for name in frame["Original_Geography"]:

        if normalize(name) in [
            "total", "grand total"
        ]:
            continue

        matched = lookup.get(normalize(name))

        audit.append({
            "Dataset": dataset,
            "Original_Geography": name,
            "Matched_PLFS_Geography": matched,
            "Match_Status": (
                "Matched"
                if matched is not None
                else "Review Required"
            )
        })

audit = pd.DataFrame(audit)

print(audit.to_string(index=False))

unmatched = audit[
    audit["Match_Status"] == "Review Required"
]

print("\nUNMATCHED GEOGRAPHIES")
print(unmatched.to_string(index=False))

print("\nSUMMARY")

print(
    audit.groupby(
        ["Dataset", "Match_Status"]
    ).size().to_string()
)

destination = (
    ROOT /
    "documentation/MSDE_Geography_Audit.csv"
)

audit.to_csv(destination, index=False)

print("\nPLFS geography count:", len(plfs_names))
print("Unmatched records:", len(unmatched))
print("Audit saved:", destination)
print("No source data modified.")
print("=" * 65)
