
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent

source = ROOT / "data/raw/PLFS_Table_14.xlsx"
output = ROOT / "data/processed/Fact_Training_Employment.csv"

wb = load_workbook(source, data_only=True)
ws = wb.active

records = []
residence = None
gender = None

for row in ws.iter_rows(values_only=True):

    label = " ".join(str(row[0] or "").lower().split())

    groups = {
        f"{area} {sex}": (area, sex)
        for area in ["rural", "urban", "rural+urban"]
        for sex in ["male", "female", "persons"]
    }

    if label in groups:
        residence, gender = groups[label]

    elif label == "percentage distribution":

        if residence is None or gender is None:
            raise ValueError("Demographic group not identified")

        for status, value in zip(
            ["Employed", "Unemployed", "Outside Labour Force"],
            row[1:4]
        ):
            if not isinstance(value, (int, float)):
                raise ValueError(f"Invalid percentage: {value}")

            records.append({
                "Year": 2025,
                "Geography": "All India",
                "Age_Group": "15-59",
                "Residence": {
                    "rural": "Rural",
                    "urban": "Urban",
                    "rural+urban": "All"
                }[residence],
                "Gender": {
                    "male": "Male",
                    "female": "Female",
                    "persons": "All"
                }[gender],
                "Training_Type": "Formal Vocational/Technical",
                "Activity_Status": status,
                "Percentage": value,
                "Sample_Size": row[5],
                "Source": "PLFS 2025 - Table 14"
            })

wb.close()

df = pd.DataFrame(records)

# Data quality validation

assert len(df) == 27, "Unexpected record count"
assert df["Percentage"].between(0, 100).all()
assert not df.isna().any().any()
assert not df.duplicated(
    ["Residence", "Gender", "Activity_Status"]
).any()

totals = df.groupby(
    ["Residence", "Gender"]
)["Percentage"].sum()

assert totals.between(99.8, 100.2).all(), \
    "Percentage distribution validation failed"

df.to_csv(output, index=False)

print("=" * 65)
print("KAUSHAL-SETU | TABLE 14 CLEANING")
print("=" * 65)
print(df.to_string(index=False))
print("\nRecords:", len(df))
print("Columns:", len(df.columns))
print("Missing values:", df.isna().sum().sum())
print("\nPercentage distribution validation:")
print(totals)
print("\nALL VALIDATION CHECKS PASSED")
print("Saved:", output)
print("=" * 65)
