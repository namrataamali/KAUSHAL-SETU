
from pathlib import Path
from numbers import Real
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
OUTPUT = ROOT / "data/processed/Fact_Labour_Market.csv"

tables = {
    "16.0": "LFPR",
    "17.0": "WPR",
    "18.0": "UR"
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

for table, indicator in tables.items():

    wb = load_workbook(
        RAW / f"PLFS_Table_{table}.xlsx",
        data_only=True
    )

    ws = wb.active
    sections = []
    start_count = len(records)

    # Detect age-group sections
    for row in ws.iter_rows():

        label = " ".join(
            str(row[0].value or "").lower().split()
        ).lstrip("`' ")

        if label.startswith("table") and "age group" in label:

            if "15-29" in label:
                age = "15-29"
            elif "15-59" in label:
                age = "15-59"
            elif "15 years and above" in label:
                age = "15+"
            elif "all ages" in label:
                age = "All Ages"
            else:
                raise ValueError(f"Unknown age: {label}")

            sections.append((row[0].row, age))

    assert len(sections) == 4, f"Age sections: {table}"
    assert len({a for _, a in sections}) == 4

    for start, age in sections:

        # Verify demographic column order
        headers = [
            str(ws.cell(start + 3, c).value).strip().lower()
            for c in range(2, 11)
        ]

        assert headers == ["male", "female", "person"] * 3

        # 36 States/UTs plus All India
        geography_names = set()

        for r in range(start + 5, start + 42):

            geography = " ".join(
                str(ws.cell(r, 1).value or "").split()
            )

            assert geography, f"Missing geography: {table}, {r}"

            if geography.lower() == "all-india":
                geography = "All India"
            elif geography.lower() == "all india":
                geography = "All India"

            assert geography not in geography_names
            geography_names.add(geography)

            for c, (residence, gender) in enumerate(
                columns, start=2
            ):

                raw_value = ws.cell(r, c).value

                if isinstance(raw_value, Real):
                    value = float(raw_value)
                    assert 0 <= value <= 100
                    status = "Available"

                elif str(raw_value).strip().lower() in [
                    "x", "-", "--", "", "none", "na", "n.a."
                ]:
                    value = None
                    status = "Not Available"

                else:
                    raise ValueError(
                        f"Unexpected value: {table}, "
                        f"row {r}, column {c}: {raw_value}"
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
                    "Indicator": indicator,
                    "Percentage": value,
                    "Data_Status": status,
                    "Source": f"PLFS 2025 - Table {table}",
                    "Source_Row": r
                })

        assert len(geography_names) == 37
        assert "All India" in geography_names

    wb.close()

    print(
        f"Table {table}: {indicator} | "
        f"{len(records) - start_count} records"
    )

df = pd.DataFrame(records)

keys = [
    "Year",
    "Geography",
    "Age_Group",
    "Residence",
    "Gender"
]

assert len(df) == 3996
assert not df.duplicated(keys + ["Indicator"]).any()

assert df.groupby(keys)["Indicator"].nunique().eq(3).all()

# Cross-indicator validation
wide = df.pivot(
    index=keys,
    columns="Indicator",
    values="Percentage"
).reset_index()

valid = wide.dropna(
    subset=["LFPR", "WPR", "UR"]
).copy()

valid["Expected_WPR"] = (
    valid["LFPR"] * (1 - valid["UR"] / 100)
)

valid["Absolute_Error"] = (
    valid["WPR"] - valid["Expected_WPR"]
).abs()

exceptions = valid[valid["Absolute_Error"] > 0.2]

print("\nCROSS-INDICATOR VALIDATION")
print("Complete combinations:", len(valid))
print("Maximum rounding difference:",
      round(valid["Absolute_Error"].max(), 4))
print("Exceptions:", len(exceptions))

if not exceptions.empty:
    print(exceptions.to_string(index=False))
    raise ValueError("Cross-indicator validation failed")

df.to_csv(OUTPUT, index=False)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | LABOUR MARKET CLEANING")
print("=" * 65)

print("Total records:", len(df))
print("Columns:", len(df.columns))
print("Unique geographies:", df["Geography"].nunique())
print("Duplicate records:",
      df.duplicated(keys + ["Indicator"]).sum())

print("Unavailable observations:",
      df["Percentage"].isna().sum())

print("\nNATIONAL LABOUR MARKET INDICATORS")

national = wide[
    (wide["Geography"] == "All India") &
    (wide["Residence"] == "All") &
    (wide["Gender"] == "All")
]

print(national[
    ["Age_Group", "LFPR", "WPR", "UR"]
].to_string(index=False))

print("\nALL VALIDATION CHECKS PASSED")
print("Saved:", OUTPUT)
print("=" * 65)
