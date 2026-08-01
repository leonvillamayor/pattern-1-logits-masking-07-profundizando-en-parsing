try:
    payload = ToolArgs.model_validate_json(raw_args)
except ValidationError as e:
    log.warning("tool_call_truncated", extra={"errors": e.errors(), "raw_len": len(raw_args)})
    payload = ToolArgs.uncertain_fallback()  # enum "unknown", strings vacíos