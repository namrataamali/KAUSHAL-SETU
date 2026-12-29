
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_36.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

indicators = [
    (
        "No Written Contract",
        "with no written job contract"
    ),
    (
        "No Paid Leave Eligibility",
        "not eligible for paid leave"
    ),
    (
        "No Specified Social Security",
        "without any specified ssb*"
    ),
    (
        "Triple Protection Gap",
        "not eligible for paid leave, without written job contract and without any specified ssb*"
    )
]

genders = ["Male", "Female", "All"]

population = (
    "Regular Wage/Salaried Employees "
    "in Non-Agricultural Sector"
)

sections = []
records = []
samples = []
intersection_checks = 0

# Detect residence sections
for row in ws.iter_rows():

    label = normalize(row[0].value)

    if label.startswith("table (36)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)\s*$",
            label
        )

        assert match, f"Unknown section: {label}"

        area = re.sub(r"\s+", "", match.group(1))

        residence = {
            "rural": "Rural",
            "urban": "Urban",
            "rural+urban": "All"
        }[area]

        sections.append(
            (row[0].row, residence)
        )

assert len(sections) == 3
assert {a for _, a in sections} == {
    "Rural", "Urban", "All"
}

# Extract each residence section
for start, residence in sections:

    gender_headers = [
        normalize(ws.cell(start + 3, c).value)
        for c in [2, 6, 10]
    ]

    assert gender_headers == [
        "male", "female", "person"
    ]

    headers = [
        normalize(ws.cell(start + 4, c).value)
        for c in range(2, 14)
    ]

    expected_headers = [
        description
        for _, description in indicators
    ] * 3

    assert headers == expected_headers

    geography_names = set()
    national_row = None

    r = start + 8

    while r <= ws.max_row:

        raw_geo = ws.cell(r, 1).value

        assert raw_geo is not None, (
            f"Missing geography at row {r}"
        )

        geography = " ".join(
            str(raw_geo).split()
        )

        if normalize(geography) in [
            "all india", "all-india"
        ]:
            geography = "All India"

        assert geography not in geography_names
        geography_names.add(geography)

        for gender_index, gender in enumerate(genders):

            values = []

            for i, (indicator, description) in enumerate(
                indicators
            ):

                c = 2 + gender_index * 4 + i

                raw = ws.cell(r, c).value

                if isinstance(raw, Real):

                    assert 0 <= raw <= 100

                    percentage = float(raw)
                    data_status = "Available"

                elif normalize(raw) in [
                    "", "x", "-", "--", "na", "n.a."
                ]:

                    percentage = None
                    data_status = "Not Available"

                else:

                    raise ValueError(
                        f"Unknown value at row {r}, "
                        f"column {c}: {raw}"
                    )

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
                    "Indicator": indicator,
                    "Original_Indicator": str(
                        ws.cell(start + 4, c).value
                    ),
                    "Population_Base": population,
                    "Industry_Classification":
                        "NIC-2008 Divisions 05-99",
                    "Activity_Status_Basis":
                        "Usual Status (ps+ss)",
                    "Percentage": percentage,
                    "Data_Status": data_status,
                    "Source": "PLFS 2025 - Table 36",
                    "Source_Row": r
                })

            # Joint intersection must not exceed
            # any individual indicator.
            if all(v is not None for v in values):

                a, b, c, joint = values

                assert joint <= min(a, b, c) + 0.101, (
                    f"Intersection error: "
                    f"{geography}, {residence}, {gender}"
                )

                # Mathematical lower bound
                # for intersection of three events.
                lower_bound = max(
                    0, a + b + c - 200
                )

                assert joint >= lower_bound - 0.201

                intersection_checks += 1

        if geography == "All India":
            national_row = r
            break

        r += 1

    assert national_row is not None

    expected_geographies = (
        36 if residence == "Rural" else 37
    )

    assert len(geography_names) == expected_geographies

    if residence == "Rural":
        assert "Chandigarh" not in geography_names

    # Extract national indicator-specific sample counts
    sample_row = national_row + 1

    assert normalize(
        ws.cell(sample_row, 1).value
    ).startswith("sample rws")

    for gender_index, gender in enumerate(genders):

        for i, (indicator, _) in enumerate(indicators):

            c = 2 + gender_index * 4 + i

            raw = ws.cell(sample_row, c).value

            assert isinstance(raw, Real)
            assert raw >= 0
            assert int(raw) == raw

            samples.append({
                "Year": 2025,
                "Geography": "All India",
                "Residence": residence,
                "Gender": gender,
                "Indicator": indicator,
                "Population_Base": population,
                "Published_Indicator_Sample_Count":
                    int(raw),
                "Source": "PLFS 2025 - Table 36",
                "Source_Row": sample_row
            })

    print(
        f"{residence} | "
        f"{len(geography_names)} geographies | "
        f"4 indicators"
    )

wb.close()

df = pd.DataFrame(records)
sample_df = pd.DataFrame(samples)

keys = [
    "Year", "Geography",
    "Residence", "Gender", "Indicator"
]

# Final validation
assert len(df) == 1320
assert len(sample_df) == 36

assert not df.duplicated(keys).any()
assert not sample_df.duplicated(keys).any()

assert df["Geography"].nunique() == 37
assert df["Indicator"].nunique() == 4

assert df["Percentage"].dropna().between(
    0, 100
).all()

assert (
    df["Percentage"].isna()
    == df["Data_Status"].eq("Not Available")
).all()

# Reconcile geography coverage with Table 60
education = pd.read_csv(
    OUTPUT / "Fact_Education_Training.csv"
)

geo_keys = [
    "Geography", "Residence", "Gender"
]

quality_coverage = set(
    df[geo_keys].itertuples(
        index=False, name=None
    )
)

education_coverage = set(
    education[geo_keys].itertuples(
        index=False, name=None
    )
)

assert quality_coverage == education_coverage

# Export
df.to_csv(
    OUTPUT / "Fact_Employment_Quality.csv",
    index=False
)

sample_df.to_csv(
    OUTPUT / "Fact_Employment_Quality_Samples.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | EMPLOYMENT QUALITY INTELLIGENCE")
print("=" * 65)

print("Percentage records:", len(df))
print("Sample count records:", len(sample_df))
print("Unique geographies:", df["Geography"].nunique())
print("Indicators:", df["Indicator"].nunique())
print("Duplicate records:", df.duplicated(keys).sum())

print(
    "Unavailable observations:",
    df["Percentage"].isna().sum()
)

print(
    "Intersection validation checks:",
    intersection_checks
)

national = df[
    (df["Geography"] == "All India")
    & (df["Gender"] == "All")
]

print("\nNATIONAL EMPLOYMENT QUALITY INDICATORS")

print(national.pivot(
    index="Indicator",
    columns="Residence",
    values="Percentage"
).to_string())

print("\nNATIONAL GENDER COMPARISON")

national_gender = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
]

print(national_gender.pivot(
    index="Indicator",
    columns="Gender",
    values="Percentage"
).to_string())

print("\nGeography reconciliation: PASSED")
print("Percentage range validation: PASSED")
print("Intersection validation: PASSED")
print("Missing observation validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Employment_Quality.csv")
print(OUTPUT / "Fact_Employment_Quality_Samples.csv")
print("=" * 65)
