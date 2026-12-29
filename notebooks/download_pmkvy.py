
from pathlib import Path
import requests
import pymupdf

ROOT = Path(__file__).resolve().parent.parent

url = (
    "https://www.msde.gov.in/static/uploads/"
    "2024/02/8600d640ec9ca6f66daf4a8a46635f87.pdf"
)

destination = (
    ROOT / "data/raw/MSDE_Annual_Report_2024_25.pdf"
)

if destination.exists():
    print("Existing file found. Reusing it.")

else:
    response = requests.get(url, timeout=120)
    response.raise_for_status()

    assert response.content.startswith(b"%PDF")

    with pymupdf.open(
        stream=response.content,
        filetype="pdf"
    ) as test:
        assert len(test) > 0

    destination.write_bytes(response.content)
    print("Download successful.")

with pymupdf.open(destination) as doc:

    print("=" * 65)
    print("KAUSHAL-SETU | MSDE SOURCE VALIDATION")
    print("=" * 65)

    print("PDF pages:", len(doc))
    print("File size (MB):",
          round(destination.stat().st_size / 1024**2, 2))

    print("\nFIRST PAGE")
    print(doc[0].get_text()[:1500])

    print("\nRELEVANT PMKVY PAGES")

    for i, page in enumerate(doc):

        text = " ".join(
            page.get_text().lower().split()
        )

        if (
            "summary: achievements of the pmkvy" in text
            or (
                "state-wise" in text
                and "pmkvy" in text
                and "certified" in text
            )
            or "placement tracking has been delinked" in text
        ):
            print("PDF page:", i + 1)

    print("\nPDF validation: PASSED")

print("Saved:", destination)
print("=" * 65)
