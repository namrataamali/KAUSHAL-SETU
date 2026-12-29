
from pathlib import Path
from numbers import Real
import re
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data/raw/PLFS_Table_13.1.xlsx"
OUTPUT = ROOT / "data/processed"

wb = load_workbook(SOURCE, data_only=True)
ws = wb.active

def normalize(value):
    return " ".join(str(value or "").lower().split())

bodies = {
    "1": "School / Technical Board",
    "2": "Industrial Training Institute (ITI)",
    "3": "Polytechnic",
    "4": "NCVET Awarding Body",
    "5": "Sector Skill Council",
    "9": "Higher Education Institute"
}

original_labels = {
    "1": "School Borad/Technical board(1)",
    "2": "ITI(2)",
    "3": "Polytechnic(3)",
    "4": "NCVET Awarding Body(4)",
    "5": "Sector Skill Council(5)",
    "9": "Higher Education Institute(9)"
}

statuses = [
    "Employed",
    "Unemployed",
    "Outside Labour Force",
    "All"
]

expected_headers = [
    "employed (11-51)",
    "unemployed(81)",
    "outside labour force (91-97)",
    "all (11-97)"
]

sections = []
records = []
samples = []
rounding_differences = []

# Identify all demographic sections
for row in ws.iter_rows():

    label = normalize(row[0].value)

    if label.startswith("table (13.1)"):

        start = row[0].row

        demographic = normalize(
            ws.cell(start + 1, 1).value
        )

        match = re.fullmatch(
            r"(rural\s*\+\s*urban|rural|urban)\s+"
            r"(male|female|persons?)",
            demographic
        )

        assert match, (
            f"Unknown demographic: {demographic}"
        )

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
            (start, residence, gender)
        )

assert len(sections) == 9
assert len({(a, g) for _, a, g in sections}) == 9

# Extract each demographic section
for start, residence, gender in sections:

    headers = [
        normalize(ws.cell(start + 3, c).value)
        for c in range(3, 7)
    ]

    assert headers == expected_headers

    body_rows = range(start + 4, start + 10)
    total_row = start + 10
    sample_row = start + 11

    assert normalize(
        ws.cell(total_row, 1).value
    ) == "all"

    assert normalize(
        ws.cell(sample_row, 1).value
    ).startswith("sample persons")

    status_samples = {}

    for c, status in enumerate(statuses, start=3):

        raw = ws.cell(sample_row, c).value

        assert isinstance(raw, Real)
        assert raw >= 0 and int(raw) == raw

        status_samples[status] = int(raw)

    distribution_totals = {
        status: 0 for status in statuses
    }

    seen_codes = set()
    group_sample_total = 0

    for r in body_rows:

        original = str(ws.cell(r, 1).value).strip()

        match = re.search(r"\((\d+)\)\s*$", original)

        assert match, f"Missing code at row {r}"

        code = match.group(1)

        assert code in bodies
        assert code not in seen_codes

        assert normalize(original) == normalize(
            original_labels[code]
        )

        seen_codes.add(code)

        sample_count = ws.cell(r, 7).value

        assert isinstance(sample_count, Real)
        assert sample_count >= 0
        assert int(sample_count) == sample_count

        group_sample_total += int(sample_count)

        base = {
            "Year": 2025,
            "Geography": "All India",
            "Age_Group": "15-59",
            "Residence": residence,
            "Gender": gender,
            "Training_Type": "Formal Vocational/Technical",
            "Certifying_Body_Code": code,
            "Source": "PLFS 2025 - Table 13.1",
            "Source_Row": r
        }

        samples.append({
            **base,
            "Body_Sample_Count": int(sample_count)
        })

        for c, status in enumerate(statuses, start=3):

            raw = ws.cell(r, c).value

            assert isinstance(raw, Real)
            assert 0 <= raw <= 100

            value = float(raw)

            distribution_totals[status] += value

            records.append({
                **base,
                "Activity_Status": status,
                "Percentage": value,
                "Status_Sample_Count":
                    status_samples[status],
                "Activity_Status_Basis":
                    "Usual Status (ps+ss)",
                "Measure_Type":
                    "Certifying Body Distribution Within Activity Status"
            })

    assert seen_codes == set(bodies)

    published_sample = ws.cell(total_row, 7).value

    assert group_sample_total == published_sample

    assert (
        status_samples["Employed"]
        + status_samples["Unemployed"]
        + status_samples["Outside Labour Force"]
        == status_samples["All"]
    )

    assert status_samples["All"] == published_sample

    # Six categories rounded to one decimal place
    for c, status in enumerate(statuses, start=3):

        published_total = ws.cell(total_row, c).value

        assert published_total == 100

        difference = abs(
            distribution_totals[status] - published_total
        )

        rounding_differences.append(difference)

        assert difference <= 0.301, (
            f"Distribution mismatch: "
            f"{residence}, {gender}, {status}"
        )

    print(
        f"{residence} | {gender} | "
        f"{len(seen_codes)} certifying bodies | "
        f"{group_sample_total} sample persons"
    )

wb.close()

df = pd.DataFrame(records)
sample_df = pd.DataFrame(samples)

dimension = pd.DataFrame([
    {
        "Certifying_Body_Code": code,
        "Certifying_Body_Name": name,
        "Original_Source_Label": original_labels[code],
        "Source": "PLFS 2025 - Table 13.1"
    }
    for code, name in bodies.items()
])

keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender",
    "Certifying_Body_Code"
]

assert len(df) == 216
assert len(sample_df) == 54
assert len(dimension) == 6

assert not df.duplicated(
    keys + ["Activity_Status"]
).any()

assert not sample_df.duplicated(keys).any()

assert not dimension[
    "Certifying_Body_Code"
].duplicated().any()

assert set(df["Certifying_Body_Code"]) == set(
    dimension["Certifying_Body_Code"]
)

assert not df.isna().any().any()
assert not sample_df.isna().any().any()

# Reconcile with previously cleaned Table 13
training = pd.read_csv(
    OUTPUT / "Fact_Training_Fields.csv"
)

group_keys = [
    "Residence",
    "Gender",
    "Activity_Status"
]

assert (
    df.groupby(group_keys)["Status_Sample_Count"]
    .nunique().eq(1).all()
)

assert (
    training.groupby(group_keys)["Status_Sample_Count"]
    .nunique().eq(1).all()
)

certification_counts = (
    df.groupby(group_keys)["Status_Sample_Count"]
    .first()
    .sort_index()
)

training_counts = (
    training.groupby(group_keys)["Status_Sample_Count"]
    .first()
    .sort_index()
)

pd.testing.assert_series_equal(
    certification_counts,
    training_counts
)

# Reconcile all demographic totals with Table 14
employment = pd.read_csv(
    OUTPUT / "Fact_Training_Employment.csv"
)

demographic_keys = ["Residence", "Gender"]

assert (
    employment.groupby(demographic_keys)["Sample_Size"]
    .nunique().eq(1).all()
)

certification_totals = (
    sample_df.groupby(demographic_keys)["Body_Sample_Count"]
    .sum()
    .sort_index()
)

employment_totals = (
    employment.groupby(demographic_keys)["Sample_Size"]
    .first()
    .sort_index()
)

pd.testing.assert_series_equal(
    certification_totals,
    employment_totals,
    check_names=False
)

# Export validated datasets
df.to_csv(
    OUTPUT / "Fact_Certification.csv",
    index=False
)

sample_df.to_csv(
    OUTPUT / "Fact_Certification_Samples.csv",
    index=False
)

dimension.to_csv(
    OUTPUT / "Dim_Certifying_Body.csv",
    index=False
)

print("\n" + "=" * 65)
print("KAUSHAL-SETU | CERTIFICATION INTELLIGENCE")
print("=" * 65)

print("Percentage records:", len(df))
print("Sample count records:", len(sample_df))
print("Certifying bodies:", len(dimension))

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
    dimension[
        ["Certifying_Body_Code", "Certifying_Body_Name"]
    ],
    on="Certifying_Body_Code",
    validate="many_to_one"
)

print("\nNATIONAL CERTIFICATION DISTRIBUTION")

print(national.pivot(
    index="Certifying_Body_Name",
    columns="Activity_Status",
    values="Percentage"
).sort_values(
    "All", ascending=False
).to_string())

print("\nOriginal label verification: PASSED")
print("Sample count reconciliation: PASSED")
print("Table 13 reconciliation: PASSED")
print("Table 14 reconciliation: PASSED")
print("Distribution validation: PASSED")
print("ALL VALIDATION CHECKS PASSED")

print("\nSaved:")
print(OUTPUT / "Fact_Certification.csv")
print(OUTPUT / "Fact_Certification_Samples.csv")
print(OUTPUT / "Dim_Certifying_Body.csv")
print("=" * 65)
