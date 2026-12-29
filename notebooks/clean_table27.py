
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_27.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

# Official NIC-2008 industry classifications
# Short display name, official description, broad sector

industries = {
    "A": (
        "Agriculture, Forestry & Fishing",
        "Agriculture, forestry and fishing",
        "Primary"
    ),
    "B": (
        "Mining & Quarrying",
        "Mining and quarrying",
        "Primary"
    ),
    "C": (
        "Manufacturing",
        "Manufacturing",
        "Secondary"
    ),
    "D": (
        "Electricity & Utilities",
        "Electricity, gas, steam and air conditioning supply",
        "Secondary"
    ),
    "E": (
        "Water & Waste Management",
        "Water supply; sewerage, waste management and remediation activities",
        "Secondary"
    ),
    "F": (
        "Construction",
        "Construction",
        "Secondary"
    ),
    "G": (
        "Trade & Vehicle Repair",
        "Wholesale and retail trade; repair of motor vehicles and motorcycles",
        "Tertiary"
    ),
    "H": (
        "Transportation & Storage",
        "Transportation and storage",
        "Tertiary"
    ),
    "I": (
        "Accommodation & Food Services",
        "Accommodation and Food service activities",
        "Tertiary"
    ),
    "J": (
        "Information & Communication",
        "Information and communication",
        "Tertiary"
    ),
    "K": (
        "Finance & Insurance",
        "Financial and insurance activities",
        "Tertiary"
    ),
    "L": (
        "Real Estate",
        "Real estate activities",
        "Tertiary"
    ),
    "M": (
        "Professional & Technical Services",
        "Professional, scientific and technical activities",
        "Tertiary"
    ),
    "N": (
        "Administrative & Support Services",
        "Administrative and support service activities",
        "Tertiary"
    ),
    "O": (
        "Public Administration & Defence",
        "Public administration and defence; compulsory social security",
        "Tertiary"
    ),
    "P": (
        "Education",
        "Education",
        "Tertiary"
    ),
    "Q": (
        "Health & Social Work",
        "Human health and social work activities",
        "Tertiary"
    ),
    "R": (
        "Arts, Entertainment & Recreation",
        "Arts, entertainment and recreation",
        "Tertiary"
    ),
    "S": (
        "Other Services",
        "Other service activities",
        "Tertiary"
    ),
    "T": (
        "Household Activities",
        "Activities of households as employers; undifferentiated goods and services producing activities of households for own use",
        "Household Activities"
    )
}

codes = list(industries)

# Verify official codebook
codebook = " ".join(
    normalize(ws.cell(r, 1).value)
    for r in range(1, ws.max_row + 1)
    if "descriptions of industry sections"
    in normalize(ws.cell(r, 1).value)
)

assert codebook

for code, (_, description, _) in industries.items():

    expected = (
        f"section {code.lower()}: "
        + normalize(description)
    )

    assert expected in codebook, (
        f"Codebook mismatch: {code}"
    )

# Verify exclusion of industry U
notes = " ".join(
    normalize(ws.cell(r, 1).value)
    for r in range(1, ws.max_row + 1)
    if normalize(
        ws.cell(r, 1).value
    ).startswith("note:")
)

assert (
    "no sample was observed for industry section u"
    in notes
)

sections = []
records = []
rounding_differences = []

# Identify demographic sections
for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if label.startswith("table (27)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)"
            r"\s+(male|female|persons?)\s*$",
            label
        )

        assert match, (
            f"Unknown section at row {r}"
        )

        area = re.sub(
            r"\s+", "", match.group(1)
        )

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

        sections.append(
            (r, residence, gender)
        )

assert len(sections) == 9

assert len({
    (residence, gender)
    for _, residence, gender in sections
}) == 9

# Extract industry employment percentages
for start, residence, gender in sections:

    headers = [
        normalize(
            ws.cell(start + 4, c).value
        ).upper()
        for c in range(2, 23)
    ]

    assert headers == codes + ["ALL"]

    geography_names = set()
    national_found = False

    r = start + 7

    while r <= ws.max_row:

        raw_geo = ws.cell(r, 1).value

        assert raw_geo is not None

        geography = " ".join(
            str(raw_geo).split()
        )

        if normalize(geography) in [
            "all india", "all-india"
        ]:
            geography = "All India"

        assert geography not in geography_names

        geography_names.add(geography)

        values = []

        for c, code in enumerate(codes, start=2):

            raw = ws.cell(r, c).value

            assert isinstance(raw, Real), (
                f"Unexpected value: row {r}, "
                f"column {c}, value {raw}"
            )

            assert 0 <= raw <= 100

            percentage = float(raw)

            values.append(percentage)

            records.append({
                "Year": 2025,
                "Geography": geography,
                "Geography_Level": (
                    "National"
                    if geography == "All India"
                    else "State/UT"
                ),
                "Residence": residence,
                "Gender": gender,
                "Industry_Code": code,
                "Percentage": percentage,
                "Population_Base":
                    "Usually Working Persons",
                "Activity_Status_Basis":
                    "Usual Status (ps+ss)",
                "Industry_Classification":
                    "NIC-2008",
                "Data_Status": "Available",
                "Source": "PLFS 2025 - Table 27",
                "Source_Row": r
            })

        published_total = ws.cell(r, 22).value

        assert isinstance(published_total, Real)

        assert abs(published_total - 100) <= 0.01

        difference = abs(
            sum(values) - published_total
        )

        # 20 values rounded to two decimal places
        assert difference <= 0.101, (
            f"Distribution error: {geography}, "
            f"{residence}, {gender}, {difference}"
        )

        rounding_differences.append(difference)

        if geography == "All India":

            national_found = True
            break

        r += 1

    assert national_found

    expected_geographies = (
        36 if residence == "Rural" else 37
    )

    assert len(geography_names) == expected_geographies

    if residence == "Rural":
        assert "Chandigarh" not in geography_names

    print(
        f"{residence} | {gender} | "
        f"{len(geography_names)} geographies | "
        f"20 industries"
    )

wb.close()

df = pd.DataFrame(records)

dimension = pd.DataFrame([
    {
        "Industry_Code": code,
        "Industry_Name": name,
        "Official_Industry_Description": description,
        "Broad_Sector": sector,
        "Classification": "NIC-2008",
        "Sort_Order": i
    }
    for i, (
        code, (name, description, sector)
    ) in enumerate(industries.items(), start=1)
])

group_keys = [
    "Year",
    "Geography",
    "Residence",
    "Gender"
]

keys = group_keys + ["Industry_Code"]

# Validate fact and dimension tables
assert len(df) == 6600
assert len(dimension) == 20

assert not df.duplicated(keys).any()
assert not df.isna().any().any()

assert df["Geography"].nunique() == 37

assert set(df["Industry_Code"]) == set(
    dimension["Industry_Code"]
)

assert df.groupby(group_keys).size().eq(20).all()

# Reconcile geographic coverage
reference = pd.read_csv(
    OUTPUT / "Fact_Education_Training.csv"
)

geo_keys = [
    "Geography", "Residence", "Gender"
]

industry_coverage = set(
    df[geo_keys].itertuples(
        index=False, name=None
    )
)

reference_coverage = set(
    reference[geo_keys].itertuples(
        index=False, name=None
    )
)

assert industry_coverage == reference_coverage

# ---------------------------------------
# DERIVED EMPLOYMENT CONCENTRATION METRICS
# ---------------------------------------

concentration_records = []

for group, data in df.groupby(group_keys):

    year, geography, residence, gender = group

    ranked = data.sort_values(
        ["Percentage", "Industry_Code"],
        ascending=[False, True]
    )

    total = ranked["Percentage"].sum()

    assert total > 0

    # Normalize shares only for derived metrics
    # to account for published rounding.
    shares = ranked["Percentage"] / total

    hhi = float((shares ** 2).sum())

    effective_industries = 1 / hhi

    n = len(industries)

    diversification = (
        (1 - hhi) / (1 - 1 / n)
    ) * 100

    assert (1 / n) - 1e-9 <= hhi <= 1 + 1e-9

    assert 1 - 1e-9 <= effective_industries <= n + 1e-9

    assert -1e-9 <= diversification <= 100 + 1e-9

    dominant = ranked.iloc[0]

    tied_codes = ranked.loc[
        ranked["Percentage"].eq(
            dominant["Percentage"]
        ),
        "Industry_Code"
    ].tolist()

    concentration_records.append({
        "Year": year,
        "Geography": geography,
        "Geography_Level": (
            "National"
            if geography == "All India"
            else "State/UT"
        ),
        "Residence": residence,
        "Gender": gender,
        "Dominant_Industry_Code":
            dominant["Industry_Code"],
        "Dominant_Industry_Share":
            dominant["Percentage"],
        "Dominant_Industry_Tie_Count":
            len(tied_codes),
        "Dominant_Industry_Tied_Codes":
            "|".join(tied_codes),
        "Top_3_Industry_Share":
            round(
                ranked["Percentage"].head(3).sum(),
                2
            ),
        "Employment_HHI":
            round(hhi * 10000, 4),
        "Effective_Number_of_Industries":
            round(effective_industries, 4),
        "Diversification_Index":
            round(diversification, 4),
        "Industry_Count": n,
        "Measure_Type": "Derived Indicator",
        "Source":
            "Calculated from PLFS 2025 - Table 27"
    })

concentration = pd.DataFrame(
    concentration_records
)

assert len(concentration) == 330

assert not concentration.duplicated(
    group_keys
).any()

assert not concentration.isna().any().any()

assert concentration["Employment_HHI"].between(
    500, 10000
).all()

assert concentration[
    "Diversification_Index"
].between(0, 100).all()

assert concentration[
    "Top_3_Industry_Share"
].ge(
    concentration["Dominant_Industry_Share"]
).all()

# Export validated datasets
df.to_csv(
    OUTPUT / "Fact_Industry_Employment.csv",
    index=False
)

dimension.to_csv(
    OUTPUT / "Dim_Industry.csv",
    index=False
)

concentration.to_csv(
    OUTPUT / "Fact_Industry_Concentration.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | INDUSTRY INTELLIGENCE")
print("=" * 65)

print("Employment records:", len(df))
print("Concentration records:", len(concentration))
print("Industry classifications:", len(dimension))
print("Unique geographies:", df["Geography"].nunique())
print("Duplicate records:", df.duplicated(keys).sum())

print(
    "Maximum rounding difference:",
    round(max(rounding_differences), 4)
)

national = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
    & (df["Gender"] == "All")
].merge(
    dimension[
        ["Industry_Code", "Industry_Name"]
    ],
    on="Industry_Code",
    validate="many_to_one"
)

print("\nNATIONAL INDUSTRY EMPLOYMENT DISTRIBUTION")

print(
    national[
        ["Industry_Name", "Percentage"]
    ].sort_values(
        "Percentage", ascending=False
    ).to_string(index=False)
)

print("\nNATIONAL EMPLOYMENT CONCENTRATION")

print(
    concentration[
        (concentration["Geography"] == "All India")
        & (concentration["Gender"] == "All")
    ][[
        "Residence",
        "Dominant_Industry_Code",
        "Dominant_Industry_Share",
        "Top_3_Industry_Share",
        "Employment_HHI",
        "Effective_Number_of_Industries",
        "Diversification_Index"
    ]].to_string(index=False)
)

print("\nOfficial codebook verification: PASSED")
print("Industry U exclusion verification: PASSED")
print("Distribution validation: PASSED")
print("Geography reconciliation: PASSED")
print("Concentration metric validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Industry_Employment.csv")
print(OUTPUT / "Fact_Industry_Concentration.csv")
print(OUTPUT / "Dim_Industry.csv")
print("=" * 65)
