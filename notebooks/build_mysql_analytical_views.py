
from pathlib import Path
import pandas as pd

ROOT = Path.cwd()

inventory = pd.read_csv(
    ROOT / "documentation"
    / "Master_Schema_Inventory.csv"
)

assert inventory["Table"].nunique() == 39

output = ROOT / "sql" / "mysql"
output.mkdir(parents=True, exist_ok=True)

def quote(name):
    return "`" + str(name).replace("`", "``") + "`"

sql = ["USE kaushal_setu;\n"]

audit = []

denominator_tables = {
    "fact_education_labour_market",
    "fact_state_education_labour",
    "fact_labour_market",
    "fact_social_inclusion"
}

for table, group in inventory.groupby(
    "Table", sort=True
):

    table = str(table).lower()
    view = "a_" + table

    expressions = []

    for _, row in group.iterrows():

        column = str(row["Column"]).lower()
        dtype = str(row["Data_Type"]).lower()

        col = quote(column)

        preserve_text = (
            column.endswith("_code")
            or column in {
                "source_table",
                "source_cell",
                "original_source_row",
                "published_value"
            }
        )

        if preserve_text:

            expression = col
            target = "TEXT"

        elif dtype.startswith("int"):

            expression = f"CAST({col} AS SIGNED)"
            target = "SIGNED"

        elif dtype.startswith("float"):

            expression = (
                f"CAST({col} AS DECIMAL(30,10))"
            )
            target = "DECIMAL"

        elif dtype == "bool":

            expression = (
                f"CASE "
                f"WHEN LOWER(TRIM({col})) "
                f"IN ('true','1','t') THEN 1 "
                f"WHEN LOWER(TRIM({col})) "
                f"IN ('false','0','f') THEN 0 "
                f"ELSE NULL END"
            )
            target = "BOOLEAN"

        else:

            expression = col
            target = "TEXT"

        expressions.append(
            f"    {expression} AS {col}"
        )

        audit.append({
            "Table": table,
            "View": view,
            "Column": column,
            "Original_Type": dtype,
            "MySQL_Type": target
        })

    if table in denominator_tables:

        expressions.append("""
    CASE
        WHEN indicator = 'UR'
            THEN 'Labour Force'
        WHEN indicator IN ('LFPR', 'WPR')
            THEN 'Relevant Population'
        ELSE NULL
    END AS indicator_denominator
""".strip("\n"))

    sql.append(
        f"CREATE OR REPLACE VIEW {quote(view)} AS\n"
        "SELECT\n"
        + ",\n".join(expressions)
        + f"\nFROM {quote(table)};\n"
    )

    print("Generated:", view)

sql.append("""
SELECT COUNT(*) AS analytical_views
FROM information_schema.views
WHERE table_schema = 'kaushal_setu'
AND LEFT(table_name, 2) = 'a_';
""")

path = output / "01_analytical_views.sql"

path.write_text(
    "\n".join(sql),
    encoding="utf-8"
)

pd.DataFrame(audit).to_csv(
    ROOT / "documentation"
    / "MySQL_Data_Type_Audit.csv",
    index=False
)

print("\n" + "=" * 55)
print("ANALYTICAL SQL GENERATED")
print("Views:", inventory["Table"].nunique())
print("Columns:", len(audit))
print("SQL file:", path)
print("=" * 55)
