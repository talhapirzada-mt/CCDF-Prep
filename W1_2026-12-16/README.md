# CCDF-Prep


## Files
- `stream_handler.py`:
  - `process_stream(events)` — parses `message_start`, `content_block_start/delta/stop`, `message_delta`, `message_stop`, `ping`, and mid-stream `error` events across multi-block responses (`thinking`, `text`, `tool_use`), ignoring unknown event types.
  - `handle_stop_reason(result)` — routes all 7 `stop_reason` values (`end_turn`, `max_tokens`, `tool_use`, `stop_sequence`, `pause_turn`, `refusal`, `model_context_window_exceeded`).
  - `call_with_retry(...)` — exponential backoff (honoring `retry_after` on `429`) for transient errors (`429`, `500`, `529`, timeouts, mid-stream errors), failing immediately on non-retryable `4xx` errors (`400`, `401`, `413`).
- `test_stream_handler.py` — `unittest` suite covering multi-block streams, all 7 stop reasons, incomplete streams, backoff timing, and non-retryable failures.

## Run Tests
```bash
python3 -m unittest -v test_stream_handler.py
```
