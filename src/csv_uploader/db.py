from uuid import UUID, uuid4
import psycopg


class UploaderRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self.conn = conn

    def create_batch(self, file_name: str, file_sha256: str) -> UUID:
        batch_id = uuid4()
        self.conn.execute(
            """
            INSERT INTO import_batches (id, file_name, file_sha256, status)
            VALUES (%s, %s, %s, 'Pending')
            """,
            (batch_id, file_name, file_sha256),
        )
        return batch_id

    def finalize_batch(
        self,
        batch_id: UUID,
        status: str,
        total_rows: int,
        imported_rows: int,
        duplicate_rows: int,
        error_rows: int,
    ) -> None:
        self.conn.execute(
            """
            UPDATE import_batches
            SET status = %s,
                total_rows = %s,
                imported_rows = %s,
                duplicate_rows = %s,
                error_rows = %s
            WHERE id = %s
            """,
            (status, total_rows, imported_rows, duplicate_rows, error_rows, batch_id),
        )

    def fetch_existing_codes(self, codes: list[str]) -> set[str]:
        if not codes:
            return set()
        rows = self.conn.execute(
            """
            SELECT external_code
            FROM customers
            WHERE external_code = ANY(%s)
            """,
            (codes,),
        ).fetchall()
        return {row[0] for row in rows}

    def insert_customer_if_new(
        self,
        external_code: str,
        email: str,
        full_name: str,
        credit_limit: str,
        row_hash: str,
        batch_id: UUID,
    ) -> bool:
        row = self.conn.execute(
            """
            INSERT INTO customers (
                id, external_code, email, full_name, credit_limit, row_hash, last_import_batch_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (external_code) DO NOTHING
            RETURNING id
            """,
            (uuid4(), external_code, email, full_name, credit_limit, row_hash, batch_id),
        ).fetchone()
        return row is not None
