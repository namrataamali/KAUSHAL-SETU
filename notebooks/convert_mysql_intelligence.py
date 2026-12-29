
from pathlib import Path
import re

ROOT = Path.cwd()
SOURCE = ROOT / "sql" / "views"
TARGET = ROOT / "sql" / "mysql"

TARGET.mkdir(parents=True, exist_ok=True)

files = sorted(SOURCE.glob("page0*.sql"))

assert len(files) == 4, (
    f"Expected 4 page scripts, found {len(files)}"
)

def convert(sql):

    # Remove PostgreSQL command-line instructions.
    sql = re.sub(
        r"(?m)^\s*\\[^\n]*",
        "",
        sql
    )

    # MySQL DDL commits automatically.
    sql = re.sub(
        r"(?im)^\s*(BEGIN|COMMIT);\s*$",
        "",
        sql
    )

    # Redirect typed fact and dimension references.
    sql = re.sub(
        r"\banalytics\.(fact_\w+|dim_\w+)\b",
        r"a_\1",
        sql,
        flags=re.I
    )

    # Redirect page intelligence references.
    sql = re.sub(
        r"\banalytics\.(v_\w+)\b",
        r"\1",
        sql,
        flags=re.I
    )

    # PostgreSQL FILTER aggregates to MySQL CASE.
    pattern = (
        r"\b(MAX|MIN|SUM|AVG|COUNT)"
        r"\s*\(\s*([^()]+?)\s*\)"
        r"\s*FILTER\s*\("
        r"\s*WHERE\s+([^()]+?)\s*\)"
    )

    def replace_filter(match):

        function = match.group(1).upper()
        value = match.group(2).strip()
        condition = match.group(3).strip()

        if value == "*":
            value = "1"

        return (
            f"{function}(CASE WHEN {condition} "
            f"THEN {value} ELSE NULL END)"
        )

    sql = re.sub(
        pattern,
        replace_filter,
        sql,
        flags=re.I | re.S
    )

    # Boolean aggregation.
    sql = re.sub(
        r"\bBOOL_OR\s*\(",
        "MAX(",
        sql,
        flags=re.I
    )

    # MySQL descending order already places NULL last.
    sql = re.sub(
        r"\bDESC\s+NULLS\s+LAST\b",
        "DESC",
        sql,
        flags=re.I
    )

    # Remove PostgreSQL numeric casts if present.
    sql = re.sub(
        r"::(?:numeric|decimal)\b",
        "",
        sql,
        flags=re.I
    )

    return sql


combined = ["USE kaushal_setu;\n"]

for path in files:

    sql = convert(
        path.read_text(encoding="utf-8-sig")
    )

    # Replace PostgreSQL scenario VALUES syntax.
    if "page04" in path.name:

        scenario_sql = """
CREATE OR REPLACE VIEW v_policy_scenarios AS

SELECT 'BAL' AS scenario_code,
       'Balanced Priorities' AS scenario_name,
       40 AS access_weight,
       40 AS employment_weight,
       20 AS inclusion_weight

UNION ALL

SELECT 'ACC', 'Education and Training First',
       70, 15, 15

UNION ALL

SELECT 'EMP', 'Employment First',
       15, 70, 15

UNION ALL

SELECT 'INC', 'Social Inclusion First',
       15, 15, 70

UNION ALL

SELECT 'EQL', 'Equal Priorities',
       1, 1, 1;
"""

        sql, replaced = re.subn(
            r"CREATE OR REPLACE VIEW "
            r"v_policy_scenarios\s+AS\b.*?;",
            lambda m: scenario_sql,
            sql,
            count=1,
            flags=re.I | re.S
        )

        assert replaced == 1, (
            "Scenario definition not found"
        )

    # Check for remaining known unsupported syntax.
    checks = {
        "FILTER": r"\bFILTER\s*\(",
        "BOOL_OR": r"\bBOOL_OR\s*\(",
        "NULLS FIRST/LAST": r"\bNULLS\s+(FIRST|LAST)\b",
        "PostgreSQL casts": r"::\w+",
        "Old schema references": r"\banalytics\.",
        "PostgreSQL commands": r"(?m)^\s*\\"
    }

    issues = [
        name
        for name, pattern in checks.items()
        if re.search(pattern, sql, re.I)
    ]

    if issues:
        raise RuntimeError(
            f"{path.name}: review required: {issues}"
        )

    destination = TARGET / (
        "mysql_" + path.name
    )

    destination.write_text(
        "USE kaushal_setu;\n\n" + sql,
        encoding="utf-8"
    )

    combined.append(
        f"\n-- SOURCE: {path.name}\n\n" + sql
    )

    count = len(re.findall(
        r"CREATE OR REPLACE VIEW",
        sql,
        re.I
    ))

    print(f"PASS | {path.name} | {count} views")

combined.append("""
SELECT COUNT(*) AS page_intelligence_views
FROM information_schema.views
WHERE table_schema = 'kaushal_setu'
AND LEFT(table_name, 2) = 'v_';
""")

destination = TARGET / "02_all_page_intelligence.sql"

destination.write_text(
    "\n".join(combined),
    encoding="utf-8"
)

print("\nCONVERSION COMPLETE")
print("Combined SQL:", destination)
print("Original PostgreSQL scripts preserved.")
