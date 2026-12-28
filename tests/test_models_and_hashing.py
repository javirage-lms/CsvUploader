from decimal import Decimal
import pytest
from pydantic import ValidationError

from csv_uploader.hashing import compute_row_hash
from csv_uploader.models import CustomerCSVRow


def test_valid_row_normalizes_fields():
    row = CustomerCSVRow(
        external_code=" cust-01 ",
        email=" ANA@EXAMPLE.COM ",
        full_name="  Ana   García ",
        credit_limit="1200,50",
    )
    assert row.external_code == "cust-01"
    assert str(row.email) == "ana@example.com"
    assert row.full_name == "Ana García"
    assert row.credit_limit == Decimal("1200.50")


def test_negative_credit_limit_fails():
    with pytest.raises(ValidationError):
        CustomerCSVRow(
            external_code="CUST-02",
            email="test@example.com",
            full_name="Test User",
            credit_limit="-1",
        )


def test_row_hash_is_deterministic():
    h1 = compute_row_hash("CUST-01", "a@b.com", "Ana", "100.00")
    h2 = compute_row_hash("cust-01", "A@B.COM", "Ana", "100.00")
    assert h1 == h2
    assert len(h1) == 64
