from pydantic import BaseModel
from typing import Literal

class ParsedOK(BaseModel):
    status: Literal["ok"] = "ok"
    data: Invoice

class ParseFailed(BaseModel):
    status: Literal["parse_failed"] = "parse_failed"
    raw: str
    error_type: str
    error_detail: str

ParseResult = ParsedOK | ParseFailed