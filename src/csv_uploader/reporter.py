import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class ErrorRecord:
    row_number: int
    error_type: str  # validation_error | duplicate_in_file | duplicate_in_db
    field: str
    message: str
    raw_row: dict[str, Any]


class ErrorReporter:
    def __init__(self, reports_dir: Path, batch_id: str) -> None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.output_path = reports_dir / f"errors_{batch_id}_{timestamp}.csv"
        self.records: list[ErrorRecord] = []

    def add(self, row_number: int, error_type: str, field: str, message: str, raw_row: dict[str, Any]) -> None:
        self.records.append(ErrorRecord(row_number, error_type, field, message, raw_row))

    def write(self) -> Path | None:
        if not self.records:
            return None

        fieldnames = ["row_number", "error_type", "field", "message", "raw_row"]
        with self.output_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rec in self.records:
                writer.writerow({
                    "row_number": rec.row_number,
                    "error_type": rec.error_type,
                    "field": rec.field,
                    "message": rec.message,
                    "raw_row": str(rec.raw_row),
                })
        return self.output_path
