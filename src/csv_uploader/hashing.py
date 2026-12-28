import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_row_hash(external_code: str, email: str, full_name: str, credit_limit: str) -> str:
    canonical = "|".join([
        external_code.strip().upper(),
        email.strip().lower(),
        full_name.strip(),
        credit_limit.strip(),
    ])
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
