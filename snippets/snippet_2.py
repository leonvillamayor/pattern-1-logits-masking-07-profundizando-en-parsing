from pydantic import BaseModel, Field, field_validator, ValidationError

class Invoice(BaseModel):
    id: str = Field(min_length=1)
    amount: float = Field(gt=0)           # ← regla semántica
    currency: str                          # ← validamos dominio abajo

    @field_validator("currency")
    @classmethod
    def must_be_iso4217(cls, v: str) -> str:
        v = v.upper()
        if v not in ISO_CURRENCIES:
            raise ValueError(f"currency {v!r} no es ISO 4217")
        return v