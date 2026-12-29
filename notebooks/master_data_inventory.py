
from pathlib import Path
import pandas as pd
import hashlib

root = Path(__file__).resolve().parent.parent

results = []

for p in sorted((root / "data/processed").glob("*.csv")):

    d = pd.read_csv(p, low_memory=False)

    results.append({
        "File": p.name,
        "Type": (
            "Fact" if p.name.startswith("Fact_")
            else "Dimension" if p.name.startswith("Dim_")
            else "Other"
        ),
        "Rows": len(d),
        "Columns": len(d.columns),
        "Exact_Duplicates": int(d.duplicated().sum()),
        "Missing_Cells": int(d.isna().sum().sum()),
        "Size_Bytes": p.stat().st_size,
        "SHA256": hashlib.sha256(p.read_bytes()).hexdigest()
    })

a = pd.DataFrame(results)

a.to_csv(
    root / "documentation/Master_Data_Inventory.csv",
    index=False
)

print("KAUSHAL-SETU | MASTER INVENTORY")

print(a.groupby("Type").agg(
    Files=("File", "count"),
    Rows=("Rows", "sum"),
    Duplicates=("Exact_Duplicates", "sum")
).to_string())

print("\nTotal files:", len(a))
print("Total rows:", a.Rows.sum())

print("\nFILES WITH EXACT DUPLICATES")
print(a.loc[
    a.Exact_Duplicates.gt(0),
    ["File", "Exact_Duplicates"]
].to_string(index=False))

print("\nMaster inventory saved.")
