# Day 8 Lab – Config & Secrets Handling, Timeouts, and Idempotent Retries

**Date:** 2026-12-17 (W1 Day 4)  
**Domain:** Applications and Integration (20%)  
**API Key Required:** None (tested with mocked client)

## Enhancements Over Day 7
- **`ClientConfig` & Secret Protection (`stream_handler.py`):**
  - Loads and validates `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `ANTHROPIC_VERSION`, `ANTHROPIC_TIMEOUT_SECONDS`, `ANTHROPIC_TOTAL_TIMEOUT_SECONDS`, `ANTHROPIC_MAX_RETRIES`, and `ANTHROPIC_BASE_DELAY` via `ClientConfig.from_env()`.
  - Fails fast (`ConfigError`) on missing/blank API keys or invalid numeric settings.
  - Redacts secrets in `__repr__`, `__str__`, and `ClientConfig.redact_headers()` via `mask_secret()`.
- **Timeouts:**
  - Propagates per-attempt `timeout` from `ClientConfig.timeout_seconds`.
  - Enforces an overall `total_timeout_seconds` budget across retries (`TotalTimeoutError`).
- **Idempotent Retries:**
  - Generates one `idempotency_key` (`req_<uuid>`) per logical call and reuses the **same** `x-idempotency-key` header across all retry attempts.

## Run Tests
```bash
python3 -m unittest -v test_stream_handler.py
```
