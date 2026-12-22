from pathlib import Path
from shutil import copy2

from receipts_program.pdf_reader import (
    extract_text,
    extract_total,
    extract_departure_date,
)


def process_folder(folder: Path) -> None:
    if not folder.is_dir():
        raise NotADirectoryError(folder)

    name = folder.name
    output = folder / "output"
    output.mkdir(exist_ok=True)

    for pdf in sorted(folder.iterdir()):
        if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
            continue

        try:
            text = extract_text(str(pdf))
            total = extract_total(text)
            departure_date = extract_departure_date(text)

        except (OSError, RuntimeError, ValueError) as error:
            print(f"Skipped {pdf.name} — {error}")
            continue

        if total is None or departure_date is None:
            print(f"Skipped {pdf.name} — missing receipt data")
            continue

        stem = f"Train ticket - {name} ({departure_date}) - {total:.2f}"
        target = output / f"{stem}.pdf"

        number = 2

        while target.exists():
            if target.read_bytes() == pdf.read_bytes():
                print(f"Already copied {pdf.name}")
                break

            target = output / f"{stem} ({number}).pdf"
            number += 1

        else:
            copy2(pdf, target)
            print(f"Copied {pdf.name} → {target.name}")


def main() -> None:
    folder = Path(
        "/home/cal/code/personal/receipts-program/examples/Fname Lname"
    )

    process_folder(folder)

if __name__ == "__main__":
    main()
