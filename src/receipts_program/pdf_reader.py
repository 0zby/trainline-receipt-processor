import pymupdf
import re
from decimal import Decimal
from datetime import datetime


def extract_text(filepath: str) -> str:
    with pymupdf.open(filepath) as document:
        return "\n".join(
            page.get_text(sort=True)
            for page in document
        )

def extract_total(text: str) -> Decimal | None:
    pattern = r"^\s*Total\s*£([\d,]+\.\d{2})\s*$"

    match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)

    if match:
        return Decimal(match.group(1).replace(",", ""))

    return None


def extract_departure_date(text: str) -> str | None:
    departure = re.search(
        r"Departing\s+(\w{3})\s+(\d{1,2}\s+\w{3})",
        text
    )

    transaction = re.search(
        r"Transaction date:\s+(\d{1,2}\s+\w{3}\s+\d{4})",
        text
    )

    if not departure or not transaction:
        return None

    payment_date = datetime.strptime(transaction.group(1), "%d %b %Y")

    weekday = departure.group(1)
    day_month = departure.group(2)

    for year in (payment_date.year, payment_date.year + 1):
        try:
            travel_date = datetime.strptime(
                f"{day_month} {year}", "%d %b %Y"
            )
        except ValueError:
            continue

        if travel_date >= payment_date:
            if travel_date.strftime("%a") == weekday:
                return f"{travel_date.day}.{travel_date.month}.{travel_date:%y}"

    return None

if __name__ == "__main__":
    text = extract_text("/home/cal/code/personal/receipts-program/examples/expense_receipt.pdf")
    print(text.lower().__contains__('trainline'))
    print(extract_total(text))
