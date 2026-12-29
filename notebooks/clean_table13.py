
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_13.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

# Official training field codebook
# Short labels are used only for dashboard readability.

fields = {
    "01": (
        "Aerospace & Aviation",
        "aerospace and aviation"
    ),
    "02": (
        "Agriculture & Food Processing",
        "agriculture, non-crop based agriculture, food processing"
    ),
    "03": (
        "Allied Manufacturing",
        "allied manufacturing- gems and jewellery, leather, rubber, furniture and fittings, printing"
    ),
    "04": (
        "Crafts & Creative Arts",
        "artisan/craftsman/handicraft/creative arts and cottage based production"
    ),
    "05": (
        "Automotive",
        "automotive"
    ),
    "06": (
        "Beauty & Wellness",
        "beauty and wellness"
    ),
    "07": (
        "Chemical Engineering & Petrochemicals",
        "chemical engineering, hydrocarbons, chemicals and petrochemicals"
    ),
    "08": (
        "Civil Engineering & Construction",
        "civil engineering- construction, plumbing, paints and coatings"
    ),
    "09": (
        "Electrical, Power & Electronics",
        "electrical, power and electronics"
    ),
    "10": (
        "Healthcare & Life Sciences",
        "healthcare and life sciences"
    ),
    "11": (
        "Hospitality & Tourism",
        "hospitality and tourism"
    ),
    "12": (
        "Iron, Steel, Mining & Infrastructure",
        "iron and steel, mining, earthmoving and infra building"
    ),
    "13": (
        "IT & ITeS",
        "IT-ITeS"
    ),
    "14": (
        "Logistics",
        "logistics"
    ),
    "15": (
        "Mechanical Engineering & Manufacturing",
        "mechanical engineering-capital goods, strategic manufacturing"
    ),
    "16": (
        "Media & Entertainment",
        "media-journalism, mass communication and entertainment"
    ),
    "17": (
        "Office & Business Operations",
        "office and business related work"
    ),
    "18": (
        "Security",
        "security"
    ),
    "19": (
        "Telecom",
        "telecom"
    ),
    "20": (
        "Textiles, Handlooms & Apparel",
        "textiles and handlooms, apparels"
    ),
    "21": (
        "Childcare, Nutrition & Preschool",
        "work related to childcare, nutrition, pre-school and crèche"
    ),
    "99": (
        "Other",
        "other"
    )
}

statuses = [
    "Employed",
    "Unemployed",
    "Outside Labour Force",
    "All"
]

sections = []
records = []
samples = []
rounding_differences = []

# Verify descriptions against original workbook note
notes = " ".join(
    normalize(row[0].value)
    for row in ws.iter_rows()
    if normalize(row[0].value).startswith("note:")
)

for code, (name, description) in fields.items():

    pattern = (
        re.escape(normalize(description))
        + r"\s*-\s*"
        + code
        + r"(?:[.,]|\s|$)"
    )

    assert re.search(pattern, notes), (
        f"Codebook mismatch: {code}"
    )

# Detect demographic sections
for row in ws.iter_rows():

    label = normalize(row[0].value)

    if label.startswith("table (13)"):

        match = re.search(
            r"(rural\s*\+\s*urban|rural|urban)\s+"
            r"(male|female|persons?)\s*$",
            label
        )

        if not match:
            raise ValueError(f"Unknown section: {label}")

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

        sections.append(
            (row[0].row, residence, gender)
        )

assert len(sections) == 9
assert len({(a, g) for _, a, g in sections}) == 9

# Extract training field distributions
for start, residence, gender in sections:

    headers = [
        normalize(ws.cell(start + 4, c).value)
        for c in range(2, 6)
    ]

    assert headers == [
        "employed",
        "unemployed",
        "outside labour force",
        "all"
    ]

    field_rows = list(range(start + 6, start + 28))
    total_row = start + 28
    sample_row = start + 29

    assert normalize(ws.cell(total_row, 1).value) == "total"

    assert normalize(
        ws.cell(sample_row, 1).value
    ).startswith("sample persons")

    seen_codes = set()
    group_sample_total = 0

    distribution_totals = {
        status: 0 for status in statuses
    }

    status_sample_counts = {}

    for c, status in enumerate(statuses, start=2):

        raw = ws.cell(sample_row, c).value

        assert isinstance(raw, Real)
        assert raw >= 0 and int(raw) == raw

        status_sample_counts[status] = int(raw)

    for r in field_rows:

        code = str(ws.cell(r, 1).value).strip().zfill(2)

        assert code in fields
        assert code not in seen_codes

        seen_codes.add(code)

        field_sample = ws.cell(r, 6).value

        assert isinstance(field_sample, Real)
        assert field_sample >= 0
        assert int(field_sample) == field_sample

        group_sample_total += int(field_sample)

        base = {
            "Year": 2025,
            "Geography": "All India",
            "Age_Group": "15-59",
            "Residence": residence,
            "Gender": gender,
            "Training_Type": "Formal Vocational/Technical",
            "Field_Code": code,
            "Source": "PLFS 2025 - Table 13",
            "Source_Row": r
        }

        samples.append({
            **base,
            "Field_Sample_Count": int(field_sample)
        })

        for c, status in enumerate(statuses, start=2):

            raw = ws.cell(r, c).value

            assert isinstance(raw, Real), (
                f"Unexpected value at row {r}, column {c}"
            )

            value = float(raw)

            assert 0 <= value <= 100

            distribution_totals[status] += value

            records.append({
                **base,
                "Activity_Status": status,
                "Percentage": value,
                "Status_Sample_Count":
                    status_sample_counts[status],
                "Activity_Status_Basis":
                    "Usual Status (ps+ss)",
                "Measure_Type":
                    "Field Distribution Within Activity Status"
            })

    assert seen_codes == set(fields)

    # Validate field sample counts
    published_sample_total = ws.cell(total_row, 6).value

    assert group_sample_total == published_sample_total

    assert (
        status_sample_counts["Employed"]
        + status_sample_counts["Unemployed"]
        + status_sample_counts["Outside Labour Force"]
        == status_sample_counts["All"]
    )

    assert (
        status_sample_counts["All"]
        == published_sample_total
    )

    # Validate percentage distributions
    for c, status in enumerate(statuses, start=2):

        published_total = ws.cell(total_row, c).value

        assert published_total == 100

        difference = abs(
            distribution_totals[status] - published_total
        )

        rounding_differences.append(difference)

        # 22 categories rounded to one decimal place
        assert difference <= 1.101, (
            f"Distribution mismatch: "
            f"{residence}, {gender}, {status}"
        )

    print(
        f"{residence} | {gender} | "
        f"{len(seen_codes)} fields | "
        f"{group_sample_total} sample persons"
    )

wb.close()

df = pd.DataFrame(records)
sample_df = pd.DataFrame(samples)

dimension = pd.DataFrame([
    {
        "Field_Code": code,
        "Field_Name": name,
        "Official_Description": description,
        "Source": "PLFS 2025 - Table 13 Codebook"
    }
    for code, (name, description) in fields.items()
])

# Final validation
keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender", "Field_Code"
]

assert len(df) == 792
assert len(sample_df) == 198
assert len(dimension) == 22

assert not df.duplicated(
    keys + ["Activity_Status"]
).any()

assert not sample_df.duplicated(keys).any()
assert not dimension["Field_Code"].duplicated().any()

assert set(df["Field_Code"]) == set(dimension["Field_Code"])

# Reconcile national sample count with Table 14
employment = pd.read_csv(
    OUTPUT / "Fact_Training_Employment.csv"
)

national_employment = employment[
    (employment["Residence"] == "All")
    & (employment["Gender"] == "All")
]

national_samples = sample_df[
    (sample_df["Residence"] == "All")
    & (sample_df["Gender"] == "All")
]

assert national_employment["Sample_Size"].nunique() == 1

assert (
    national_samples["Field_Sample_Count"].sum()
    == national_employment["Sample_Size"].iloc[0]
)

# Export
df.to_csv(
    OUTPUT / "Fact_Training_Fields.csv",
    index=False
)

sample_df.to_csv(
    OUTPUT / "Fact_Training_Field_Samples.csv",
    index=False
)

dimension.to_csv(
    OUTPUT / "Dim_Training_Field.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | SKILL SPECIALISATION INTELLIGENCE")
print("=" * 65)

print("Percentage records:", len(df))
print("Sample count records:", len(sample_df))
print("Training fields:", len(dimension))
print("Duplicate records:", df.duplicated(
    keys + ["Activity_Status"]
).sum())

print(
    "Maximum rounding difference:",
    round(max(rounding_differences), 4)
)

national = df[
    (df["Residence"] == "All")
    & (df["Gender"] == "All")
]

national = national.merge(
    dimension[["Field_Code", "Field_Name"]],
    on="Field_Code",
    validate="many_to_one"
)

print("\nNATIONAL TRAINING FIELD DISTRIBUTION")

print(national.pivot(
    index="Field_Name",
    columns="Activity_Status",
    values="Percentage"
).sort_values(
    "All", ascending=False
).to_string())

print("\nOfficial codebook verification: PASSED")
print("Sample count reconciliation: PASSED")
print("Table 14 national reconciliation: PASSED")
print("Distribution validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Training_Fields.csv")
print(OUTPUT / "Fact_Training_Field_Samples.csv")
print(OUTPUT / "Dim_Training_Field.csv")
print("=" * 65)
