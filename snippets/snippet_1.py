import instructor
from pydantic import BaseModel

class Factura(BaseModel):
    proveedor: str
    total: float
    moneda: str

client = instructor.from_provider("openai")
factura = client.chat.completions.create(
    model="gpt-4o-mini",
    response_model=Factura,
    messages=[{"role": "user", "content": email_text}],
    max_retries=3,
)