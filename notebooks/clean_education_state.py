
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
OUTPUT = ROOT / "data/processed"

tables = {
    22: "LFPR",
    23: "WPR",
    24: "UR"
}

education_codes = [
    "NL", "PRI", "MID", "SEC", "HSEC",
    "DIP", "GRAD", "PG", "SECPLUS", "ALL"
]

expected_headers = [
    "not literate",
    "literate & upto primary",
    "middle",
    "secondary",
    "higher secondary",
    "diploma/ certificate course",
    "graduate",
    "post graduate & above",
    "secondary & above",
    "all"
]

def normalize(value):
    return " ".join(str(value or "").lower().split())

def geography_name(value):

    name = " ".join(str(value or "").split())

    if name.lower() in ["all india", "all-india"]:
        return "All India"

    return name

dimension = pd.read_csv(
    OUTPUT / "Dim_Education_Level.csv"
)

assert set(education_codes) == set(
    dimension["Education_Code"]
)

reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

geographies = set(reference["Geography"])

assert len(geographies) == 37

records = []

for table, indicator in tables.items():

    wb = load_workbook(
        RAW / f"PLFS_Table_{table}.xlsx",
        data_only=True
    )

    ws = wb.active

    sections = []

    for r in range(1, ws.max_row + 1):

        label = normalize(ws.cell(r, 1).value)

        if not label.startswith(f"table ({table})"):
            continue

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)"
            r"\s+(male|female|persons?)$",
            label
        )

        assert match, f"Unknown section: {r}"

        assert "15 years and above" in label
        assert "ps+ss" in label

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

        sections.append((r, residence, gender))

    assert len(sections) == 9

    assert len({
        (area, gender)
        for _, area, gender in sections
    }) == 9

    table_records = []

    for start, residence, gender in sections:

        headers = [
            normalize(ws.cell(start + 4, c).value)
            for c in range(2, 12)
        ]

        assert headers == expected_headers, (
            f"Header mismatch: Table {table}, row {start}"
        )

        seen = set()

        for r in range(start + 7, start + 44):

            geography = geography_name(
                ws.cell(r, 1).value
            )

            assert geography in geographies, (
                f"Unknown geography: {geography}"
            )

            assert geography not in seen
            seen.add(geography)

            for col, code in enumerate(
                education_codes, start=2
            ):

                raw_value = ws.cell(r, col).value

                rural_chandigarh = (
                    geography == "Chandigarh"
                    and residence == "Rural"
                )

                if rural_chandigarh:

                    assert raw_value is None, (
                        f"Unexpected Chandigarh value: {r}"
                    )

                    value = None
                    status = "Not Available"

                elif isinstance(raw_value, Real):

                    assert 0 <= raw_value <= 100

                    value = float(raw_value)
                    status = "Available"

                elif normalize(raw_value) in [
                    "", "x", "-", "--", "na", "n.a."
                ]:

                    value = None
                    status = "Not Available"

                else:

                    raise ValueError(
                        f"Unknown value: Table {table}, "
                        f"row {r}, column {col}: {raw_value}"
                    )

                table_records.append({
                    "Year": 2025,
                    "Geography": geography,
                    "Geography_Level": (
                        "National"
                        if geography == "All India"
                        else "State/UT"
                    ),
                    "Age_Group": "15+",
                    "Residence": residence,
                    "Gender": gender,
                    "Education_Code": code,
                    "Indicator": indicator,
                    "Percentage": value,
                    "Activity_Status_Basis":
                        "Usual Status (ps+ss)",
                    "Data_Status": status,
                    "Measure_Type": "Published Indicator",
                    "Source": f"PLFS 2025 - Table {table}",
                    "Source_Row": r
                })

        assert seen == geographies

    assert len(table_records) == 3330

    records.extend(table_records)

    wb.close()

    print(
        f"Table {table} | {indicator} | "
        f"{len(table_records)} records"
    )

df = pd.DataFrame(records)

keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender", "Education_Code"
]

# Validate coverage and duplicates

assert len(df) == 9990

assert not df.duplicated(
    keys + ["Indicator"]
).any()

assert df.groupby(keys).size().eq(3).all()

assert df.loc[
    df["Data_Status"] == "Available",
    "Percentage"
].notna().all()

assert df.loc[
    df["Data_Status"] == "Not Available",
    "Percentage"
].isna().all()

# Mathematical reconciliation

wide = df.pivot(
    index=keys,
    columns="Indicator",
    values="Percentage"
).reset_index()

complete = wide.dropna(
    subset=["LFPR", "WPR", "UR"]
).copy()

complete["Expected_WPR"] = (
    complete["LFPR"]
    * (1 - complete["UR"] / 100)
)

complete["Rounding_Difference"] = (
    complete["WPR"] - complete["Expected_WPR"]
).abs()

exceptions = complete[
    complete["Rounding_Difference"] > 0.201
]

if not exceptions.empty:

    print("\nRECONCILIATION EXCEPTIONS")

    print(exceptions.to_string(index=False))

    raise ValueError(
        "Labour market identity validation failed."
    )

# Reconcile national estimates against Table 21

national_reference = pd.read_csv(
    OUTPUT / "Fact_Education_Labour_Market.csv"
)

national_reference = national_reference[
    national_reference["Age_Group"] == "15+"
]

national = df[df["Geography"] == "All India"]

match_keys = keys + ["Indicator"]

national_check = national.merge(
    national_reference[match_keys + ["Percentage"]],
    on=match_keys,
    suffixes=("_State", "_National"),
    validate="one_to_one"
)

assert len(national_check) == 270

national_difference = (
    national_check["Percentage_State"]
    - national_check["Percentage_National"]
).abs()

assert national_difference.le(0.101).all()

# Reconcile all-education estimates
# against Tables 16, 17 and 18.

aggregate = df[df["Education_Code"] == "ALL"]

reference = reference[
    reference["Age_Group"] == "15+"
]

aggregate_keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender", "Indicator"
]

aggregate_check = aggregate.merge(
    reference[aggregate_keys + ["Percentage"]],
    on=aggregate_keys,
    suffixes=("_Education", "_Reference"),
    validate="one_to_one"
)

assert len(aggregate_check) == 999

left = aggregate_check["Percentage_Education"]
right = aggregate_check["Percentage_Reference"]

assert left.isna().eq(right.isna()).all()

aggregate_difference = (left - right).abs()


aggregate_check["Difference_pp"] = aggregate_difference

mismatches = aggregate_check[
    aggregate_check["Difference_pp"] > 0.101
].copy()

# Verified discrepancies in original PLFS workbooks.
# Preserve published values without modification.

verified_exceptions = {
    "LFPR": {
        "education_value": 53.9,
        "reference_value": 53.6,
        "education_cell": "Table 22 - K270",
        "reference_cell": "Table 16.0 - G124"
    },
    "WPR": {
        "education_value": 48.3,
        "reference_value": 48.0,
        "education_cell": "Table 23 - K270",
        "reference_cell": "Table 17.0 - G124"
    }
}

audit_records = []
unexpected = []

for _, row in mismatches.iterrows():

    expected = verified_exceptions.get(
        row["Indicator"]
    )

    verified = (
        expected is not None
        and row["Year"] == 2025
        and row["Geography"] == "Jammu & Kashmir"
        and row["Age_Group"] == "15+"
        and row["Residence"] == "Urban"
        and row["Gender"] == "All"
        and row["Education_Code"] == "ALL"
        and row["Source_Row"] == 270
        and abs(
            row["Percentage_Education"]
            - expected["education_value"]
        ) < 0.000001
        and abs(
            row["Percentage_Reference"]
            - expected["reference_value"]
        ) < 0.000001
    )

    if verified:

        record = row.to_dict()

        record.update({
            "Difference_pp": round(
                row["Difference_pp"], 4
            ),
            "Education_Source_Cell":
                expected["education_cell"],
            "Reference_Source_Cell":
                expected["reference_cell"],
            "Audit_Status":
                "Verified Published Source Discrepancy",
            "Resolution":
                "Preserve Both Published Values",
            "Primary_General_Indicator_Source":
                "PLFS Tables 16-18",
            "Education_Indicator_Source":
                "PLFS Tables 22-24",
            "Cause":
                "Not Established"
        })

        audit_records.append(record)

    else:

        unexpected.append(row.to_dict())

if unexpected:

    print("\nUNEXPECTED DISCREPANCIES")

    print(
        pd.DataFrame(unexpected).to_string(index=False)
    )

    raise ValueError(
        "Unverified source discrepancies detected."
    )

assert len(audit_records) == 2

assert {
    record["Indicator"]
    for record in audit_records
} == set(verified_exceptions)

audit = pd.DataFrame(audit_records)

audit_path = (
    ROOT
    / "documentation"
    / "PLFS_Education_Reconciliation_Audit.csv"
)

audit.to_csv(audit_path, index=False)

# Flag affected records in the processed fact table.

df["Source_Quality_Flag"] = "Standard"

for record in audit_records:

    mask = (
        (df["Year"] == record["Year"])
        & (df["Geography"] == record["Geography"])
        & (df["Age_Group"] == record["Age_Group"])
        & (df["Residence"] == record["Residence"])
        & (df["Gender"] == record["Gender"])
        & (df["Education_Code"] == record["Education_Code"])
        & (df["Indicator"] == record["Indicator"])
    )

    assert mask.sum() == 1

    df.loc[
        mask, "Source_Quality_Flag"
    ] = "Verified Source Discrepancy"

print("\nAGGREGATE RECONCILIATION AUDIT")
print("Total comparisons:", len(aggregate_check))
print("Within tolerance:", len(aggregate_check) - len(mismatches))
print("Verified source exceptions:", len(audit_records))
print("Unexpected discrepancies:", len(unexpected))
print("Published values modified: 0")
print("Audit saved:", audit_path)



# Verify Chandigarh urban and combined estimates

chandigarh = df[
    df["Geography"] == "Chandigarh"
]

chandigarh_check = chandigarh.pivot(
    index=["Gender", "Education_Code", "Indicator"],
    columns="Residence",
    values="Percentage"
)

assert chandigarh_check["Rural"].isna().all()

assert chandigarh_check["Urban"].equals(
    chandigarh_check["All"]
)

# Save validated fact table

destination = OUTPUT / "Fact_State_Education_Labour.csv"

df.to_csv(destination, index=False)

# Save unavailable-value audit

missing = df[
    df["Data_Status"] == "Not Available"
]

missing.to_csv(
    ROOT / "documentation/PLFS_State_Education_Missing_Audit.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | STATE EDUCATION INTELLIGENCE")
print("=" * 65)

print("Total records:", len(df))
print("Geographies:", df["Geography"].nunique())
print("Education categories:", df["Education_Code"].nunique())
print("Indicators:", df["Indicator"].nunique())
print("Available records:", df["Percentage"].notna().sum())
print("Unavailable records:", len(missing))
print("Duplicate records:", df.duplicated(match_keys).sum())
print("Complete indicator combinations:", len(complete))

print(
    "Maximum WPR rounding difference:",
    round(complete["Rounding_Difference"].max(), 4)
)

print("National reconciliation checks:", len(national_check))
print("Aggregate reconciliation checks:", len(aggregate_check))

print("\nNATIONAL EDUCATION INDICATORS | AGE 15+")

summary = national[
    (national["Residence"] == "All")
    & (national["Gender"] == "All")
].merge(
    dimension[["Education_Code", "Education_Level"]],
    on="Education_Code",
    validate="many_to_one"
)

print(
    summary.pivot(
        index="Education_Level",
        columns="Indicator",
        values="Percentage"
    ).to_string()
)

print("\nNATIONAL QUALIFICATION GENDER GAP | UR")

gender_summary = national[
    (national["Residence"] == "All")
    & national["Gender"].isin(["Male", "Female"])
    & (national["Indicator"] == "UR")
].merge(
    dimension[["Education_Code", "Education_Level"]],
    on="Education_Code",
    validate="many_to_one"
)

gender_gap = gender_summary.pivot(
    index="Education_Level",
    columns="Gender",
    values="Percentage"
)

gender_gap["Gap_pp"] = (
    gender_gap["Female"] - gender_gap["Male"]
).round(2)

print(gender_gap.to_string())

print("\nStructural validation: PASSED")
print("Duplicate validation: PASSED")
print("Mathematical reconciliation: PASSED")
print("Table 21 reconciliation: PASSED")
print("Tables 16-18 reconciliation: PASSED WITH 2 DOCUMENTED EXCEPTIONS")
print("Chandigarh validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:", destination)
print("=" * 65)
