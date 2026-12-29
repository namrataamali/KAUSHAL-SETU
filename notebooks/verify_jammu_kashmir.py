
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent

for table in ["16.0", "17.0", "18.0", "22", "23", "24"]:

    path = ROOT / f"data/raw/PLFS_Table_{table}.xlsx"

    wb = load_workbook(path, data_only=True)
    ws = wb.active

    print("\n" + "=" * 65)
    print("ORIGINAL PLFS TABLE:", table)
    print("=" * 65)

    section = ""

    for r in range(1, ws.max_row + 1):

        label = " ".join(
            str(ws.cell(r, 1).value or "").split()
        )

        if "table (" in label.lower():
            section = label

        if "jammu" in label.lower():

            print("\nSECTION:", section)
            print("SOURCE ROW:", r)

            print(" | ".join(
                f"{c.column_letter}={c.value}"
                for c in ws[r]
                if c.value is not None
            ))

    wb.close()
