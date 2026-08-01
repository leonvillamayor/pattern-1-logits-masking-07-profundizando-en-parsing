"""
Episodio 7 — Profundizando en parsing
Checklist de parsing para producción + puente a Ep.8 (constrained decoding).

Nomenclatura retomada del proyecto-hilo:
    TokenLogprob, verdict(mean_logprob, perplexity_proxy, top1_top2_margin,
                          uncertain_ratio, label)
    ParseResult (frontera modelo ↔ sistema)
    Guardrails P2/P3/P4 ya calibrados; aquí solo se aplica la CAPA ESTRUCTURAL
    del parsing (P4) — la que decide si lo extraído es siquiera utilizable.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# 1) Checklist portátil del wrapper de producción (5 puntos, post-it friendly)
# ---------------------------------------------------------------------------

PARSING_CHECKLIST: tuple[str, ...] = (
    "1. STRIP fences:剥 ```json … ``` y ``` … ``` antes de cualquier intento.",
    "2. DETECT truncation: si tool_call.arguments viene cortado por length, "
    "activar partial parser; nunca dejar un JSON a medias en producción.",
    "3. PICK strategy: schema rígido → instructor/outlines (grammar-constrained); "
    "schema laxo → json.loads; schema laxo + streaming → partial parser (e.g. "
    "jmespath, json_repair, partial_json).",
    "4. VALIDATE post-parse: verificar keys obligatorias y tipos; cualquier "
    "discrepancia → REVIEW (no OK), aunque json.loads haya sonreído.",
    "5. NEVER silent-fail: cada warning/error va a ParseResult.errors; el "
    "wrapper NUNCA devuelve data=None sin haber registrado el motivo "
    "(belt and suspenders: si el termómetro mintió, el parser lo delata).",
)


# ---------------------------------------------------------------------------
# 2) ParseResult — la frontera modelo ↔ sistema
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ParseResult:
    """Resultado inmutable del parsing de un turn del modelo.

    Sigue el contrato del curso: ``ok`` solo es True si el JSON es válido Y
    supera la validación estructural; en otro caso el wrapper debe enrutar a
    REVIEW o ABORT según la política P4 (guardrails 3 capas).
    """

    ok: bool
    data: dict[str, Any] | None
    strategy: str                       # "direct" | "fence-stripped" | "partial"
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_verdict(self) -> str:        # integrable con verdict() del Ep.6
        return "OK" if self.ok else ("REVIEW" if self.warnings else "ABORT")


# ---------------------------------------------------------------------------
# 3) Helpers de extracción (los 5 puntos condensados en funciones pequeñas)
# ---------------------------------------------------------------------------

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_PARTIAL_CLOSE = re.compile(r"([\{,]\s*)([A-Za-z_][A-Za-z0-9_]*)?\s*:?\s*$")


def _strip_fences(raw: str) -> str:
    """Punto 1:剥 fences ```json … ``` o ``` … ``` si están presentes."""
    m = _FENCE_RE.search(raw)
    return m.group(1) if m else raw


def _try_partial(raw: str) -> dict[str, Any] | None:
    """Punto 2: JSON truncado típico de tool_call.arguments por max_tokens.

    Estrategia mínima didáctica: cerrar llaves y comas abiertas. En producción
    se sustituye por ``partial_json``, ``json_repair`` o ``instructor``.
    """
    candidate = raw.rstrip().rstrip(",")
    opens, closes = candidate.count("{"), candidate.count("}")
    candidate += "}" * (opens - closes)
    opens, closes = candidate.count("["), candidate.count("]")
    candidate += "]" * (opens - closes)
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _validate(data: dict[str, Any] | None, required: tuple[str, ...]) -> list[str]:
    """Punto 4: validación post-parse estructural (schema mínimo)."""
    if data is None:
        return ["payload is None"]
    return [f"missing key: {k!r}" for k in required if k not in data]


# ---------------------------------------------------------------------------
# 4) parse_model_output — el detector portátil en sí
# ---------------------------------------------------------------------------

def parse_model_output(
    raw: str,
    *,
    required_keys: tuple[str, ...] = (),
) -> ParseResult:
    """Aplica la checklist de 5 puntos y devuelve un ParseResult.

    Estrategia (punto 3): fence-stripped → direct json.loads → partial parser.
    """
    warnings: list[str] = []
    errors: list[str] = []

    # Punto 1
    stripped = _strip_fences(raw)
    strategy = "fence-stripped" if stripped is not raw else "direct"

    # Punto 2/3: primer intento, estricto
    data: dict[str, Any] | None = None
    try:
        data = json.loads(stripped)
    except json.JSONDecodeError as exc:
        warnings.append(f"strict-parse failed: {exc.msg} @ pos {exc.pos}")
        # Punto 2: partial rescue
        data = _try_partial(stripped)
        if data is not None:
            strategy = "partial"
        else:
            errors.append("partial-parse also failed; payload unusable")

    # Punto 4: validación estructural
    missing = _validate(data, required_keys)
    if missing:
        errors.extend(missing)

    # Punto 5: nunca silent-fail — el dataclass lo registra
    ok = data is not None and not missing
    return ParseResult(
        ok=ok,
        data=data if ok else None,
        strategy=strategy,
        warnings=warnings,
        errors=errors,
    )


# ---------------------------------------------------------------------------
# 5) Demo — ejecución del checklist sobre tres payloads realistas
# ---------------------------------------------------------------------------

def _run_checklist() -> None:
    print("=== Parsing checklist (5 puntos del wrapper de producción) ===")
    for line in PARSING_CHECKLIST:
        print(f"  · {line}")
    print()


def demo() -> None:
    payloads = {
        "clean":      '{"sku": "ABC-001", "price": 9.99, "stock": 42}',
        "fenced":     '```json\n{"sku": "ABC-002", "price": 19.99, "stock": 7}\n```',
        "truncated":  '{"sku": "ABC-003", "price": 29.99, "stock": ',   # tool_call cortado
    }
    required = ("sku", "price")

    _run_checklist()
    for label, raw in payloads.items():
        result = parse_model_output(raw, required_keys=required)
        print(f"[{label:>9}] ok={result.ok!s:5} "
              f"strategy={result.strategy:<15} "
              f"verdict={result.to_verdict():<6} "
              f"data={result.data}")
        if result.warnings:
            print(f"           warnings: {result.warnings}")
        if result.errors:
            print(f"           errors  : {result.errors}")
        print()


if __name__ == "__main__":
    demo()