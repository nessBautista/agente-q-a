"""Convert the case's spreadsheet into the JSON file the evaluation reads.

Usage: python -m evaluation.import_xlsx
"""

import json
from pathlib import Path

from openpyxl import load_workbook

DATA = Path(__file__).parent / "data"


def main() -> None:
    sheet = load_workbook(DATA / "preguntas_prueba.xlsx").active
    header, *rows = sheet.iter_rows(values_only=True)
    records = [dict(zip(header, row)) for row in rows if row[0] is not None]
    (DATA / "preguntas_prueba.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(records)} questions.")


if __name__ == "__main__":
    main()
