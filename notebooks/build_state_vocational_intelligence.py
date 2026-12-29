
from pathlib import Path
import os
import zipfile
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

PRIVATE = (
    Path(os.environ["LOCALAPPDATA"])
    / "KAUSHAL-SETU_Private"
    / "PLFS_2025"
)

SOURCE = PRIVATE / "Data_in_CSV.zip"

OUTPUT = PRIVATE / "derived"
OUTPUT.mkdir(exist_ok=True)

print("=" * 75)
print("KAUSHAL-SETU | STATE VOCATIONAL INTELLIGENCE")
print("=" * 75)

with zipfile.ZipFile(SOURCE) as z:
    with z.open("CPERV1.csv") as f:
        df = pd.read_csv(
            f,
            usecols=[
                "st", "sec", "sex", "age",
                "month", "voc", "trg_com",
                "pas", "sas", "mult"
            ]
        )

df = df[df["age"].between(15, 59)].copy()

states = pd.read_excel(
    ROOT / "data/raw/PLFS_Microdata_2025/reference"
    / "Indian_States_and_UTs_CodeName.xlsx",
    header=None,
    dtype=str
).iloc[:, :2]

states.columns = ["Code", "Geography"]

states["Code"] = pd.to_numeric(
    states["Code"], errors="coerce"
)

states = states.dropna(subset=["Code"])

df["Geography"] = df["st"].map(
    dict(zip(states["Code"], states["Geography"]))
)

df["Residence"] = df["sec"].map({
    1: "Rural",
    2: "Urban"
})

df["Gender"] = df["sex"].map({
    1: "Male",
    2: "Female",
    3: "Transgender"
})

assert df["Geography"].notna().all()
assert df["Residence"].notna().all()
assert df["Gender"].notna().all()

df["Weight"] = df["mult"] / 100

# Validated employment classification

codes = [11, 12, 21, 31, 41, 51]

df["Employed"] = (
    df["pas"].isin(codes)
    | df["sas"].isin(codes)
)

df["Unemployed"] = (
    df["pas"].eq(81) & ~df["Employed"]
)

df["Labour_Force"] = (
    df["Employed"] | df["Unemployed"]
)

df["Outside_LF"] = (
    df["pas"].isin([91, 92, 93, 94, 95, 97])
    & ~df["Employed"]
)

assert (
    df["Employed"].astype(int)
    + df["Unemployed"].astype(int)
    + df["Outside_LF"].astype(int)
).eq(1).all()

# Training classification

formal = (
    df["voc"].eq(1)
    & (
        df["month"].le(6)
        | df["trg_com"].isin([2, 3, 4, 9])
    )
)

ongoing = (
    df["voc"].eq(1)
    & df["month"].ge(7)
    & df["trg_com"].eq(1)
)

df["Training_Group"] = np.select(
    [
        formal,
        ongoing,
        df["voc"].isin([2, 3, 4, 5]),
        df["voc"].eq(6)
    ],
    [
        "Completed Formal Training",
        "Currently Receiving Formal Training",
        "Non-Formal Training Category",
        "No Vocational Training"
    ],
    default="Unclassified"
)

assert not df["Training_Group"].eq(
    "Unclassified"
).any()

assert formal.sum() == 34293
assert ongoing.sum() == 1094

# Weighted components

for indicator in [
    "Employed", "Unemployed",
    "Labour_Force", "Outside_LF"
]:
    df[indicator + "_Weight"] = (
        df["Weight"] * df[indicator]
    )

df["Weight_Squared"] = df["Weight"] ** 2

review_states = {
    "Bihar", "Haryana", "Jammu and Kashmir",
    "Manipur", "Mizoram", "Tamil Nadu",
    "West Bengal"
}

results = []

def calculate(data, geography, residence, gender):

    for training, group in data.groupby("Training_Group"):

        n = len(group)

        population = group["Weight"].sum()

        workers = group["Employed_Weight"].sum()
        unemployed = group["Unemployed_Weight"].sum()
        labour = group["Labour_Force_Weight"].sum()
        outside = group["Outside_LF_Weight"].sum()

        effective_n = (
            population ** 2
            / group["Weight_Squared"].sum()
        )

        labour_sample = int(
            group["Labour_Force"].sum()
        )

        # Preliminary sample screening.
        # Not a substitute for design-based RSE.

        sample_flag = (
            "Insufficient Sample"
            if n < 30 or effective_n < 30
            else "Precision Validation Pending"
        )

        state_flag = (
            "State Benchmark Review"
            if geography in review_states
            else "No Known Combined-State Exception"
        )

        metrics = {
            "Employment Share": workers / population * 100,
            "Unemployed Share": unemployed / population * 100,
            "Outside Labour Force Share": outside / population * 100,
            "LFPR": labour / population * 100,
            "UR": (
                unemployed / labour * 100
                if labour > 0 else np.nan
            )
        }

        for indicator, value in metrics.items():

            status = sample_flag

            if indicator == "UR" and labour_sample < 30:
                status = "Insufficient Sample"

            if pd.isna(value):
                status = "Undefined Denominator"

            results.append({
                "Year": 2025,
                "Geography": geography,
                "Age_Group": "15-59",
                "Residence": residence,
                "Gender": gender,
                "Training_Group": training,
                "Indicator": indicator,
                "Percentage": round(value, 4),
                "Sample_Size": n,
                "Labour_Force_Sample": labour_sample,
                "Effective_Sample_Proxy": round(effective_n, 2),
                "Sample_Status": status,
                "Benchmark_Status": state_flag,
                "Publication_Status": "Private - Pending Review",
                "Source": "PLFS 2025 Annual Microdata"
            })

# National aggregate

calculate(df, "All India", "All", "All")

# State and UT aggregates

for geography, group in df.groupby("Geography"):

    calculate(group, geography, "All", "All")

    for residence, sub in group.groupby("Residence"):
        calculate(sub, geography, residence, "All")

    for gender in ["Male", "Female"]:

        sub = group[group["Gender"].eq(gender)]

        if not sub.empty:
            calculate(sub, geography, "All", gender)

fact = pd.DataFrame(results)

keys = [
    "Year", "Geography", "Age_Group",
    "Residence", "Gender", "Training_Group",
    "Indicator"
]

assert not fact.duplicated(keys).any()

assert fact["Percentage"].dropna().between(
    0, 100
).all()

# Validate national formal training outcomes

national = fact[
    fact["Geography"].eq("All India")
    & fact["Training_Group"].eq(
        "Completed Formal Training"
    )
].set_index("Indicator")

expected = {
    "Employment Share": 68.8,
    "Unemployed Share": 7.0,
    "Outside Labour Force Share": 24.2
}

for indicator, value in expected.items():

    assert round(
        national.loc[indicator, "Percentage"], 1
    ) == value

# Validate outcome distributions

outcomes = fact[fact["Indicator"].isin([
    "Employment Share",
    "Unemployed Share",
    "Outside Labour Force Share"
])]

totals = outcomes.groupby(
    keys[:-1]
)["Percentage"].sum()

assert np.allclose(totals, 100, atol=0.001)

# Save only to private storage

path = OUTPUT / "Fact_State_Vocational_Intelligence.csv"

fact.to_csv(path, index=False)

print("\nFINAL BUILD SUMMARY")
print("States and UTs:", df["Geography"].nunique())
print("Analytical population sample:", len(df))
print("Training categories:", df["Training_Group"].nunique())
print("Generated aggregate records:", len(fact))
print("Duplicate analytical keys:", fact.duplicated(keys).sum())

print("\nSample screening summary:")
print(fact["Sample_Status"].value_counts().to_string())

print("\nNational benchmark checks: 3/3 PASSED")
print("Outcome distribution checks:", len(totals))
print("All outcome distributions sum to 100%")

print("\nPrivate dataset saved:", path)
print("No individual records exported.")
print("No restricted data copied to OneDrive.")
print("PUBLICATION STATUS: PENDING REVIEW")
print("=" * 75)
