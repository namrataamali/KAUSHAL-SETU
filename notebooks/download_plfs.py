
import requests
from pathlib import Path
import zipfile
import io
import time

BASE_URL = (
    "https://www.mospi.gov.in/uploads/documents/"
    "publicationsReports/APPENDIX-A/"
)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

TABLES = [
    "12", "13", "13.1", "14", "15",
    "16.0", "17.0", "18.0", "19",
    "21", "22", "23", "24", "27",
    "36", "44", "45", "48",
    "57.1", "59.1", "60", "62"
]

success = 0
failed = []

print("=" * 55)
print("KAUSHAL-SETU | PLFS 2025 DATA ACQUISITION")
print("=" * 55)

for table in TABLES:
    filename = f"PLFS_Table_{table}.xlsx"
    path = RAW_DIR / filename
    url = BASE_URL + f"Table__{table}.xlsx"

    try:
        if path.exists():
            with zipfile.ZipFile(path) as workbook:
                if "xl/workbook.xml" in workbook.namelist():
                    print(f"Table {table}: Already available")
                    success += 1
                    continue

        response = requests.get(url, timeout=60)
        response.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(response.content)) as workbook:
            if "xl/workbook.xml" not in workbook.namelist():
                raise ValueError("Invalid Excel workbook")

        path.write_bytes(response.content)
        success += 1

        print(
            f"Table {table}: SUCCESS | "
            f"{len(response.content):,} bytes"
        )

    except Exception as error:
        failed.append(table)
        print(f"Table {table}: FAILED | {error}")

    time.sleep(1)

print("=" * 55)
print(f"Available datasets: {success}/{len(TABLES)}")
print(f"Failed datasets: {failed}")
print("=" * 55)
