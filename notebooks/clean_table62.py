
from pathlib import Path
from numbers import Real
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data/processed"

wb = load_workbook(
    ROOT / "data/raw/PLFS_Table_62.xlsx",
    data_only=True
)

ws = wb.active

def normalize(value):
    return " ".join(
        str(value or "").lower().split()
    )

# Validate workbook structure

assert ws.max_row == 42
assert ws.max_column == 4

title = normalize(ws["A1"].value)

assert "table (62)" in title
assert "ratio of female workers to male workers" in title
assert "professionals and technical workers" in title
assert "cws" in title
assert "nco-2015" in title
assert "15 years and above" in title

headers = [
    normalize(ws.cell(3, c).value)
    for c in range(1, 5)
]

assert headers == [
    "state/ut",
    "rural",
    "urban",
    "rural + urban"
]

reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

expected_geographies = set(
    reference["Geography"]
)

records = []
audit_records = []
seen = set()
rounding_checks = []

residences = {
    2: "Rural",
    3: "Urban",
    4: "All"
}

for r in range(6, 43):

    geography = " ".join(
        str(ws.cell(r, 1).value or "").split()
    )

    if geography.lower() in [
        "all india", "all-india"
    ]:
        geography = "All India"

    assert geography in expected_geographies
    assert geography not in seen

    seen.add(geography)

    raw = [
        ws.cell(r, c).value
        for c in range(2, 5)
    ]

    # Combined ratio should fall between
    # rural and urban ratios where available.

    if all(isinstance(v, Real) for v in raw):

        rural, urban, combined = raw

        assert (
            min(rural, urban) - 0.101
            <= combined
            <= max(rural, urban) + 0.101
        ), f"Combined ratio mismatch: {geography}"

        rounding_checks.append(geography)

    for col, residence in residences.items():

        cell = ws.cell(r, col)
        value = cell.value

        base = {
            "Year": 2025,
            "Geography": geography,
            "Geography_Level": (
                "National"
                if geography == "All India"
                else "State/UT"
            ),
            "Residence": residence,
            "Age_Group": "15+",
            "Population_Base":
                "Professional and Technical Workers",
            "Activity_Status_Basis":
                "Current Weekly Status (CWS)",
            "Occupation_Classification": "NCO-2015",
            "Indicator":
                "Female to Male Worker Ratio",
            "Unit": "Female Workers per 100 Male Workers",
            "Parity_Benchmark": 100,
            "Source": "PLFS 2025 - Table 62",
            "Source_Row": r,
            "Source_Cell": cell.coordinate
        }

        if value is None:

            assert (
                geography == "Chandigarh"
                and residence == "Rural"
                and cell.coordinate == "B36"
            ), f"Unexpected missing value: {cell.coordinate}"

            ratio = None
            female_share = None
            signed_gap = None
            absolute_gap = None
            parity_status = "Not Available"
            status = "Not Available"

            audit_records.append({
                **base,
                "Audit_Status":
                    "Verified Blank Source Value",
                "Resolution":
                    "Preserve missing value"
            })

        else:

            assert isinstance(value, Real)
            assert value >= 0

            # Ratios above 100 are valid.

            ratio = float(value)

            female_share = round(
                ratio / (100 + ratio) * 100,
                4
            )

            signed_gap = round(
                ratio - 100, 4
            )

            absolute_gap = round(
                abs(ratio - 100), 4
            )

            if ratio > 100:
                parity_status = "Above Parity"

            elif ratio == 100:
                parity_status = "At Parity"

            else:
                parity_status = "Below Parity"

            status = "Available"

        records.append({
            **base,
            "Published_Ratio": ratio,
            "Female_Representation_Share_Pct":
                female_share,
            "Signed_Parity_Gap": signed_gap,
            "Absolute_Parity_Distance": absolute_gap,
            "Parity_Status": parity_status,
            "Data_Status": status
        })

wb.close()

df = pd.DataFrame(records)

keys = [
    "Year",
    "Geography",
    "Residence",
    "Age_Group"
]

# Structural validation

assert len(df) == 111
assert not df.duplicated(keys).any()
assert seen == expected_geographies
assert df["Geography"].nunique() == 37

assert df.groupby(
    "Geography"
).size().eq(3).all()

assert df["Published_Ratio"].isna().sum() == 1

assert len(rounding_checks) == 36

# Validate derived indicators

available = df[
    df["Data_Status"] == "Available"
].copy()

assert len(available) == 110

assert available[
    "Female_Representation_Share_Pct"
].between(0, 100).all()

assert available[
    "Absolute_Parity_Distance"
].ge(0).all()

# Verify inverse conversion

share = available[
    "Female_Representation_Share_Pct"
]

reconstructed_ratio = (
    share / (100 - share) * 100
)

inverse_difference = (
    reconstructed_ratio
    - available["Published_Ratio"]
).abs()

assert inverse_difference.le(0.001).all()

# Verify Chandigarh urban and combined values

chandigarh = df[
    df["Geography"] == "Chandigarh"
].set_index("Residence")

assert pd.isna(
    chandigarh.loc["Rural", "Published_Ratio"]
)

assert (
    chandigarh.loc["Urban", "Published_Ratio"]
    == chandigarh.loc["All", "Published_Ratio"]
)

# Export

destination = (
    OUTPUT / "Fact_Professional_Representation.csv"
)

df.to_csv(destination, index=False)

audit_path = (
    ROOT / "documentation"
    / "PLFS_Professional_Representation_Audit.csv"
)

pd.DataFrame(audit_records).to_csv(
    audit_path, index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | PROFESSIONAL REPRESENTATION")
print("=" * 65)

print("Total records:", len(df))
print("Geographies:", df["Geography"].nunique())
print("Available records:", len(available))
print("Unavailable records:", df["Published_Ratio"].isna().sum())
print("Duplicate records:", df.duplicated(keys).sum())
print("Combined ratio validation checks:", len(rounding_checks))
print("Inverse calculation checks:", len(available))

print(
    "Maximum inverse calculation difference:",
    round(inverse_difference.max(), 6)
)

print("\nNATIONAL REPRESENTATION PROFILE")

national = df[
    df["Geography"] == "All India"
]

print(
    national[[
        "Residence",
        "Published_Ratio",
        "Female_Representation_Share_Pct",
        "Signed_Parity_Gap",
        "Absolute_Parity_Distance"
    ]].to_string(index=False)
)

states = df[
    (df["Geography_Level"] == "State/UT")
    & (df["Residence"] == "All")
].copy()

print("\nTOP 5 REPRESENTATION RATIOS")

print(
    states.nlargest(
        5, "Published_Ratio"
    )[[
        "Geography",
        "Published_Ratio",
        "Parity_Status"
    ]].to_string(index=False)
)

print("\nBOTTOM 5 REPRESENTATION RATIOS")

print(
    states.nsmallest(
        5, "Published_Ratio"
    )[[
        "Geography",
        "Published_Ratio",
        "Parity_Status"
    ]].to_string(index=False)
)

print("\nSTATES AT OR ABOVE PARITY")

print(
    states[
        states["Published_Ratio"] >= 100
    ][[
        "Geography",
        "Published_Ratio"
    ]].to_string(index=False)
)

print("\nStructural validation: PASSED")
print("Duplicate validation: PASSED")
print("Geography validation: PASSED")
print("Combined ratio validation: PASSED")
print("Derived indicator validation: PASSED")
print("Chandigarh validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:", destination)
print("Audit saved:", audit_path)
print("=" * 65)
