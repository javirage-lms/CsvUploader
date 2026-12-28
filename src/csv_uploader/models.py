from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, EmailStr, Field, field_validator


class CustomerCSVRow(BaseModel):
    external_code: str = Field(min_length=1, max_length=50)
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    credit_limit: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))

    @field_validator("external_code", "full_name", mode="before")
    @classmethod
    def clean_text(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.strip().split())
        return value

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("credit_limit", mode="before")
    @classmethod
    def parse_decimal(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return Decimal("0.00")
        if isinstance(value, str):
            normalized = value.strip().replace(",", ".")
            try:
                return Decimal(normalized)
            except InvalidOperation as exc:
                raise ValueError("credit_limit no es un importe numérico válido") from exc
        return value
