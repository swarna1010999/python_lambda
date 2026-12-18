import csv
import json
import logging
from pathlib import Path
from decimal import Decimal, InvalidOperation

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = [
    "employee_id",
    "name",
    "department",
    "salary"
]


def validate_employee(row):
    """
    Validate mandatory fields and salary.
    Returns True if valid, otherwise False.
    """

    for column in REQUIRED_COLUMNS:
        value = row.get(column)

        if value is None or not str(value).strip():
            return False

    try:
        salary = Decimal(row["Salary"].strip())

        if not salary.is_finite() or salary < 0:
            return False

    except (InvalidOperation, ValueError):
        return False

    return True


def process_csv(input_file, output_file, summary_file):
    """
    Read CSV file, remove invalid and duplicate records,
    and generate cleaned CSV
    """

    total_records = 0
    invalid_records = 0
    duplicate_records = 0

    seen_employee_ids = set()
    cleaned_records = []

    logger.info("Starting CSV processing")

    with open(input_file, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header")

        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("CSV contains duplicate column names")

        missing_columns = [
            column for column in REQUIRED_COLUMNS
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}"
            )

        for row in reader:
            total_records += 1

            # Reject rows with extra or missing CSV fields.
            if None in row or any(
                value is None for value in row.values()
            ):
                invalid_records += 1
                continue

            if not validate_employee(row):
                invalid_records += 1
                continue

            employee_id = row["Employee ID"].strip()

            if employee_id in seen_employee_ids:
                duplicate_records += 1
                continue

            seen_employee_ids.add(employee_id)

            cleaned_row = {
                column: row[column].strip()
                for column in REQUIRED_COLUMNS
            }

            cleaned_records.append(cleaned_row)

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=REQUIRED_COLUMNS
        )

        writer.writeheader()
        writer.writerows(cleaned_records)

    summary = {
        "status": "COMPLETED",
        "totalRecords": total_records,
        "validRecords": len(cleaned_records),
        "invalidRecords": invalid_records,
        "duplicateRecords": duplicate_records,
        "outputLocation": str(output_file)
    }

    summary_path = Path(summary_file)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    logger.info("CSV processing completed: %s", summary)

    return summary


if __name__ == "__main__":
    result = process_csv(
        input_file="sample-data/employees.csv",
        output_file="sample-data/cleaned_employees.csv",
        summary_file="sample-data/summary.json"
    )

    print(json.dumps(result, indent=4))