import argparse
import csv
from pathlib import Path
import psycopg
from pydantic import ValidationError

from csv_uploader.config import load_settings
from csv_uploader.db import UploaderRepository
from csv_uploader.hashing import compute_row_hash, sha256_file
from csv_uploader.models import CustomerCSVRow
from csv_uploader.reporter import ErrorReporter

EXPECTED_COLUMNS = {"external_code", "email", "full_name", "credit_limit"}


def run_import(csv_path: Path, delimiter: str = ",", dry_run: bool = False) -> None:
    settings = load_settings()
    file_sha256 = sha256_file(csv_path)

    with csv_path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames:
            raise ValueError("El CSV no contiene cabecera.")

        headers = {h.strip().lower() for h in reader.fieldnames if h}
        missing = EXPECTED_COLUMNS - headers
        if missing:
            raise ValueError(f"Faltan columnas obligatorias en el CSV: {sorted(missing)}")

        raw_rows = list(reader)

    with psycopg.connect(settings.database_url) as conn:
        repo = UploaderRepository(conn)
        batch_id = repo.create_batch(csv_path.name, file_sha256)
        reporter = ErrorReporter(settings.reports_dir, str(batch_id))

        seen_in_file: set[str] = set()
        candidates: list[tuple[int, dict, CustomerCSVRow, str]] = []
        error_rows = 0
        duplicate_rows = 0

        for idx, raw in enumerate(raw_rows, start=2):
            normalized = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
            try:
                model = CustomerCSVRow(**normalized)
            except ValidationError as exc:
                first_err = exc.errors()[0]
                field = ".".join(str(p) for p in first_err.get("loc", []))
                reporter.add(idx, "validation_error", field, first_err["msg"], raw)
                error_rows += 1
                continue

            code_key = model.external_code.upper()
            if code_key in seen_in_file:
                reporter.add(idx, "duplicate_in_file", "external_code", "Código duplicado dentro del CSV", raw)
                duplicate_rows += 1
                continue

            seen_in_file.add(code_key)
            row_hash = compute_row_hash(
                model.external_code,
                str(model.email),
                model.full_name,
                f"{model.credit_limit:.2f}",
            )
            candidates.append((idx, raw, model, row_hash))

        existing_codes = repo.fetch_existing_codes([c[2].external_code for c in candidates])
        imported_rows = 0

        for idx, raw, model, row_hash in candidates:
            if model.external_code in existing_codes:
                reporter.add(idx, "duplicate_in_db", "external_code", "Ya existe en customers", raw)
                duplicate_rows += 1
                continue

            if not dry_run:
                inserted = repo.insert_customer_if_new(
                    external_code=model.external_code,
                    email=str(model.email),
                    full_name=model.full_name,
                    credit_limit=f"{model.credit_limit:.2f}",
                    row_hash=row_hash,
                    batch_id=batch_id,
                )
                if not inserted:
                    reporter.add(idx, "duplicate_in_db", "external_code", "Conflicto concurrente en BD", raw)
                    duplicate_rows += 1
                    continue
            imported_rows += 1

        total_rows = len(raw_rows)
        if error_rows > 0:
            status = "CompletedWithErrors"
        else:
            status = "Completed"

        if dry_run:
            conn.rollback()
            print("DRY-RUN: cambios revertidos en PostgreSQL.")
        else:
            repo.finalize_batch(batch_id, status, total_rows, imported_rows, duplicate_rows, error_rows)
            conn.commit()

        report_file = reporter.write()
        print(
            f"Batch={batch_id} | status={status} | total={total_rows} | "
            f"imported={imported_rows} | duplicates={duplicate_rows} | errors={error_rows}"
        )
        if report_file:
            print(f"Informe de errores: {report_file}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Importador CSV a PostgreSQL")
    parser.add_argument("--file", required=True, type=Path, help="Ruta al archivo CSV")
    parser.add_argument("--delimiter", default=",", help="Delimitador CSV (por defecto ',')")
    parser.add_argument("--dry-run", action="store_true", help="Valida y simula sin guardar")
    args = parser.parse_args()
    run_import(args.file, delimiter=args.delimiter, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
