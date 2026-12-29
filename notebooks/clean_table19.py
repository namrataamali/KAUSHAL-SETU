
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_19.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

employment_types = {
    "OAE": (
        2,
        "Own-Account Worker / Employer",
        "Self-Employment"
    ),
    "HHE": (
        3,
        "Household Enterprise Helper",
        "Self-Employment"
    ),
    "RWS": (
        5,
        "Regular Wage / Salaried",
        "Regular Wage / Salaried"
    ),
    "CL": (
        6,
        "Casual Labour",
        "Casual Labour"
    )
}

sections = []
records = []
composition_records = []
rounding_differences = []

# Identify demographic sections
for r in range(1, ws.max_row + 1):

    label = normalize(ws.cell(r, 1).value)

    if label.startswith("table (19)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)"
            r"\s+(male|female|persons?)\s*$",
            label
        )

        assert match, f"Unknown section: {r}"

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

# Extract and validate source data
for start, residence, gender in sections:

    expected_headers = {
        (3, 2): "self-employed",
        (3, 5): "regular wage/ salary",
        (3, 6): "casual labour",
        (3, 7): "all",
        (4, 2): "own account worker, employer",
        (4, 3): "helper in household enterprise",
        (4, 4): "all self employed"
    }

    for (offset, col), expected in expected_headers.items():

        actual = normalize(
            ws.cell(start + offset, col).value
        )

        assert actual == expected, (
            f"Header mismatch: {start}, "
            f"{col}, {actual}"
        )

    geography_names = set()
    national_found = False

    r = start + 6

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

        raw_values = [
            ws.cell(r, c).value
            for c in range(2, 8)
        ]

        unavailable = (
            geography == "Chandigarh"
            and residence == "Rural"
        )

        if unavailable:

            assert all(
                v is None or str(v).strip() == ""
                for v in raw_values
            )

            own_account = None
            household_helper = None
            self_employed = None
            salaried = None
            casual = None
            published_total = None

            data_status = "Not Available"

        else:

            assert all(
                isinstance(v, Real)
                and 0 <= v <= 100
                for v in raw_values
            ), f"Invalid source values: row {r}"

            (
                own_account,
                household_helper,
                self_employed,
                salaried,
                casual,
                published_total
            ) = map(float, raw_values)

            assert abs(
                published_total - 100
            ) <= 0.01

            # Validate self-employment subtotal
            subtotal_difference = abs(
                own_account
                + household_helper
                - self_employed
            )

            assert subtotal_difference <= 0.151, (
                f"Subtotal mismatch: row {r}"
            )

            # Validate three broad categories
            broad_difference = abs(
                self_employed
                + salaried
                + casual
                - published_total
            )

            assert broad_difference <= 0.151, (
                f"Broad distribution mismatch: row {r}"
            )

            # Validate four independent categories
            detailed_difference = abs(
                own_account
                + household_helper
                + salaried
                + casual
                - published_total
            )

            assert detailed_difference <= 0.201, (
                f"Detailed distribution mismatch: row {r}"
            )

            rounding_differences.extend([
                subtotal_difference,
                broad_difference,
                detailed_difference
            ])

            data_status = "Available"

        base = {
            "Year": 2025,
            "Geography": geography,
            "Geography_Level": (
                "National"
                if geography == "All India"
                else "State/UT"
            ),
            "Residence": residence,
            "Gender": gender,
            "Population_Base": "Usually Working Persons",
            "Activity_Status_Basis": "Usual Status (ps+ss)",
            "Data_Status": data_status,
            "Source": "PLFS 2025 - Table 19",
            "Source_Row": r
        }

        # Four independent employment categories
        values = {
            "OAE": own_account,
            "HHE": household_helper,
            "RWS": salaried,
            "CL": casual
        }

        for code, percentage in values.items():

            records.append({
                **base,
                "Employment_Type_Code": code,
                "Percentage": percentage
            })

        # Derived composition within self-employment
        helper_share = None

        if not unavailable:

            # Normalize using the two published
            # components to handle rounding.
            component_total = (
                own_account + household_helper
            )

            if component_total > 0:

                helper_share = round(
                    household_helper
                    / component_total * 100,
                    4
                )

        # Preserve official broad-category percentages
        composition_records.append({
            **base,
            "Self_Employed_Share": self_employed,
            "Regular_Salaried_Share": salaried,
            "Casual_Labour_Share": casual,
            "Household_Helper_Share": household_helper,
            "Helper_Within_Self_Employment_Pct":
                helper_share,
            "Published_Total": published_total
        })

        if geography == "All India":

            national_found = True
            break

        r += 1

    assert national_found
    assert len(geography_names) == 37
    assert "Chandigarh" in geography_names

    print(
        f"{residence} | {gender} | "
        f"{len(geography_names)} geographies"
    )

wb.close()

df = pd.DataFrame(records)

composition = pd.DataFrame(
    composition_records
)

dimension = pd.DataFrame([
    {
        "Employment_Type_Code": code,
        "Employment_Type_Name": name,
        "Broad_Employment_Category": broad,
        "Sort_Order": i,
        "Source": "PLFS 2025 - Table 19"
    }
    for i, (
        code, (_, name, broad)
    ) in enumerate(
        employment_types.items(), start=1
    )
])

# Validate final datasets
group_keys = [
    "Year",
    "Geography",
    "Residence",
    "Gender"
]

keys = group_keys + ["Employment_Type_Code"]

assert len(df) == 1332
assert len(composition) == 333
assert len(dimension) == 4

assert not df.duplicated(keys).any()

assert not composition.duplicated(
    group_keys
).any()

assert df["Geography"].nunique() == 37

assert df.groupby(group_keys).size().eq(4).all()

assert set(df["Employment_Type_Code"]) == set(
    dimension["Employment_Type_Code"]
)

# Validate missing observations
missing = df[df["Percentage"].isna()]

assert len(missing) == 12

assert missing["Geography"].eq(
    "Chandigarh"
).all()

assert missing["Residence"].eq(
    "Rural"
).all()

assert missing["Data_Status"].eq(
    "Not Available"
).all()

available = df[
    df["Data_Status"] == "Available"
]

assert len(available) == 1320

assert available["Percentage"].between(
    0, 100
).all()

assert available["Percentage"].notna().all()

assert df.drop(
    columns=["Percentage"]
).notna().all().all()

missing_composition = composition[
    composition["Data_Status"] == "Not Available"
]

assert len(missing_composition) == 3

assert missing_composition["Geography"].eq(
    "Chandigarh"
).all()

assert missing_composition["Residence"].eq(
    "Rural"
).all()

assert composition[
    "Helper_Within_Self_Employment_Pct"
].dropna().between(0, 100).all()

# Reconcile geography with labour market fact
reference = pd.read_csv(
    OUTPUT / "Fact_Labour_Market.csv"
)

geo_keys = [
    "Geography", "Residence", "Gender"
]

assert set(
    df[geo_keys].itertuples(
        index=False, name=None
    )
) == set(
    reference[geo_keys].itertuples(
        index=False, name=None
    )
)

# Reconcile available coverage with industry fact
industry = pd.read_csv(
    OUTPUT / "Fact_Industry_Employment.csv"
)

assert set(
    available[geo_keys].itertuples(
        index=False, name=None
    )
) == set(
    industry[geo_keys].itertuples(
        index=False, name=None
    )
)

# Verify Chandigarh urban and combined values
chandigarh = df[
    (df["Geography"] == "Chandigarh")
    & (df["Residence"].isin(["Urban", "All"]))
]

comparison = chandigarh.pivot(
    index=["Gender", "Employment_Type_Code"],
    columns="Residence",
    values="Percentage"
)

assert comparison["Urban"].eq(
    comparison["All"]
).all()

# Export validated datasets
df.to_csv(
    OUTPUT / "Fact_Employment_Structure.csv",
    index=False
)

composition.to_csv(
    OUTPUT / "Fact_Employment_Composition.csv",
    index=False
)

dimension.to_csv(
    OUTPUT / "Dim_Employment_Type.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | EMPLOYMENT STRUCTURE INTELLIGENCE")
print("=" * 65)

print("Employment records:", len(df))
print("Composition records:", len(composition))
print("Employment classifications:", len(dimension))
print("Unique geographies:", df["Geography"].nunique())
print("Duplicate records:", df.duplicated(keys).sum())
print("Unavailable observations:", len(missing))

print(
    "Maximum rounding difference:",
    round(max(rounding_differences), 4)
)

national = df[
    (df["Geography"] == "All India")
    & (df["Residence"] == "All")
].merge(
    dimension[
        ["Employment_Type_Code", "Employment_Type_Name"]
    ],
    on="Employment_Type_Code",
    validate="many_to_one"
)

print("\nNATIONAL EMPLOYMENT STRUCTURE")

print(
    national.pivot(
        index="Employment_Type_Name",
        columns="Gender",
        values="Percentage"
    ).to_string()
)

print("\nNATIONAL EMPLOYMENT COMPOSITION")

print(
    composition[
        (composition["Geography"] == "All India")
        & (composition["Gender"] == "All")
    ][[
        "Residence",
        "Self_Employed_Share",
        "Regular_Salaried_Share",
        "Casual_Labour_Share",
        "Helper_Within_Self_Employment_Pct"
    ]].to_string(index=False)
)

print("\nEmployment subtotal validation: PASSED")
print("Distribution validation: PASSED")
print("Missing observation validation: PASSED")
print("Geography reconciliation: PASSED")
print("Industry coverage reconciliation: PASSED")
print("Chandigarh reconciliation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Employment_Structure.csv")
print(OUTPUT / "Fact_Employment_Composition.csv")
print(OUTPUT / "Dim_Employment_Type.csv")
print("=" * 65)
