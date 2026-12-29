
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent

source = ROOT / "data/raw/PLFS_Table_12.xlsx"
output = ROOT / "data/processed/Fact_Training_Participation.csv"

wb = load_workbook(source, data_only=True)
ws = wb.active

records = []
age_group = None
residence = None
gender = None

categories = {
    1: "Formal",
    2: "Hereditary",
    3: "Self Learning",
    4: "On the Job",
    5: "Other Non-Formal",
    8: "No Training"
}

groups = {
    f"{area} {sex}": (area, sex)
    for area in ["rural", "urban", "rural+urban"]
    for sex in ["male", "female", "persons"]
}

for row_number, row in enumerate(
    ws.iter_rows(values_only=True), start=1
):
    label = " ".join(str(row[0] or "").lower().split())

    if label.startswith("table (12)"):

        if "15-29" in label:
            age_group = "15-29"
        elif "15-59" in label:
            age_group = "15-59"
        else:
            raise ValueError("Unknown age group")

        residence = None
        gender = None

    elif label in groups:
        residence, gender = groups[label]

    elif label == "percentage distribution":

        assert age_group and residence and gender

        for index, category in categories.items():

            value = row[index]

            if not isinstance(value, (int, float)):
                raise ValueError(
                    f"Invalid value at row {row_number}: {value}"
                )

            records.append({
                "Year": 2025,
                "Geography": "All India",
                "Age_Group": age_group,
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
                "Training_Type": category,
                "Percentage": value,
                "Sample_Size": row[10],
                "Source": "PLFS 2025 - Table 12",
                "Source_Row": row_number
            })

        # Validate published subtotals
        assert abs(sum(row[2:6]) - row[6]) <= 0.3
        assert abs(row[1] + row[6] - row[7]) <= 0.2
        assert abs(row[7] + row[8] - row[9]) <= 0.2
        assert abs(row[9] - 100) <= 0.1

wb.close()

df = pd.DataFrame(records)

# Data quality validation

keys = [
    "Age_Group",
    "Residence",
    "Gender",
    "Training_Type"
]

assert len(df) == 108, "Unexpected record count"
assert not df.isna().any().any()
assert not df.duplicated(keys).any()
assert df["Percentage"].between(0, 100).all()
assert df["Sample_Size"].gt(0).all()

totals = df.groupby(
    ["Age_Group", "Residence", "Gender"]
)["Percentage"].sum()

assert len(totals) == 18
assert totals.between(99.6, 100.4).all()

df.to_csv(output, index=False)

print("=" * 65)
print("KAUSHAL-SETU | TABLE 12 CLEANING")
print("=" * 65)

print("Records:", len(df))
print("Columns:", len(df.columns))
print("Missing values:", df.isna().sum().sum())
print("Duplicate records:", df.duplicated(keys).sum())

print("\nNATIONAL TRAINING PARTICIPATION:")

national = df[
    (df["Residence"] == "All") &
    (df["Gender"] == "All")
]

print(national.pivot(
    index="Training_Type",
    columns="Age_Group",
    values="Percentage"
).to_string())

print("\nALL VALIDATION CHECKS PASSED")
print("Saved:", output)
print("=" * 65)
