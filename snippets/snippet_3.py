try:
    invoice = Invoice.model_validate_json(raw)
except ValidationError as e:
    # 1) log estructurado con el error tipado
    logger.warning("schema_fail", extra={"errors": e.errors(), "raw": raw[:500]})
    # 2) raise tipado, no dict vacío
    raise SchemaError(payload=raw, cause=e) from e