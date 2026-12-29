
from pathlib import Path
from getpass import getpass
import pandas as pd
import mysql.connector

ROOT = Path.cwd()
DATA = ROOT / "data" / "processed"
FILES = sorted(DATA.glob("*.csv"))

assert len(FILES) == 39, (
    f"Expected 39 CSV files, found {len(FILES)}"
)

password = getpass("Enter MySQL root password: ")

conn = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=password,
    charset="utf8mb4"
)

cursor = conn.cursor()

cursor.execute("""
CREATE DATABASE IF NOT EXISTS kaushal_setu
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci
""")

cursor.execute("USE kaushal_setu")

cursor.execute("SHOW TABLES")
existing = cursor.fetchall()

if existing:
    cursor.close()
    conn.close()
    raise RuntimeError(
        "Target database is not empty. "
        "Stopping to protect existing tables."
    )

def quote(name):
    return "`" + name.replace("`", "``") + "`"

audit = []

try:
    for path in FILES:

        table = path.stem.lower()

        df = pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False
        )

        df.columns = [
            str(c).strip().lower()
            for c in df.columns
        ]

        assert df.columns.is_unique, table

        columns = ", ".join(
            f"{quote(c)} TEXT"
            for c in df.columns
        )

        cursor.execute(
            f"CREATE TABLE {quote(table)} "
            f"({columns}) ENGINE=InnoDB"
        )

        names = ", ".join(
            quote(c) for c in df.columns
        )

        placeholders = ", ".join(
            ["%s"] * len(df.columns)
        )

        query = (
            f"INSERT INTO {quote(table)} "
            f"({names}) VALUES ({placeholders})"
        )

        for start in range(0, len(df), 1000):

            batch = df.iloc[start:start + 1000]

            rows = [
                tuple(
                    None if v == "" else v
                    for v in row
                )
                for row in batch.itertuples(
                    index=False, name=None
                )
            ]

            cursor.executemany(query, rows)

        cursor.execute(
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        actual = cursor.fetchone()[0]
        expected = len(df)

        if actual != expected:
            raise RuntimeError(
                f"Row count mismatch: {table}"
            )

        conn.commit()

        audit.append({
            "Table": table,
            "Expected_Rows": expected,
            "Imported_Rows": actual,
            "Status": "PASS"
        })

        print(
            f"PASS | {table} | {actual:,} rows"
        )

    report = pd.DataFrame(audit)

    report.to_csv(
        ROOT / "documentation"
        / "MySQL_Import_Audit.csv",
        index=False
    )

    print("\n" + "=" * 60)
    print("MYSQL IMPORT COMPLETE")
    print("Tables:", len(report))
    print("Rows:", report["Imported_Rows"].sum())
    print("Passed:", len(report))
    print("=" * 60)

finally:
    cursor.close()
    conn.close()
