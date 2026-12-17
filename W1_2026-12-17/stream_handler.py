"""Messages API stream handler with config/secrets, timeouts, and idempotent retries.

Builds on Day 7's recorded stream handler for CCDV-F Domain 2 (Applications
and Integration) with no live API key required.
"""

from __future__ import annotations

import json
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Protocol


class ConfigError(ValueError):
    """Raised when required configuration or secrets are missing or invalid."""


class APIError(Exception):
    """Simulated Anthropic API status error with optional Retry-After header."""

    def __init__(
        self,
        status_code: int,
        error_type: str,
        message: str,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(f"HTTP {status_code} ({error_type}): {message}")
        self.status_code = status_code
        self.error_type = error_type
        self.message = message
        self.retry_after = retry_after


class StreamMidError(Exception):
    """Raised when an SSE `error` event arrives mid-stream."""

    def __init__(self, error_type: str, message: str) -> None:
        super().__init__(f"Stream error ({error_type}): {message}")
        self.error_type = error_type
        self.message = message


class IncompleteStreamError(Exception):
    """Raised when a stream ends without a terminal `message_stop` event."""


class TotalTimeoutError(TimeoutError):
    """Raised when the overall request timeout budget is exhausted across retries."""


def mask_secret(secret: str, visible_prefix: int = 6, visible_suffix: int = 4) -> str:
    """Return a redacted representation of a secret suitable for logs."""
    if len(secret) <= visible_prefix + visible_suffix:
        return "****"
    return f"{secret[:visible_prefix]}...{secret[-visible_suffix:]}"


@dataclass(frozen=True)
class ClientConfig:
    """Validated runtime configuration and redacted secret handling."""

    api_key: str = field(repr=False)
    model: str = "claude-opus-5-5"
    anthropic_version: str = "2026-10-21"
    timeout_seconds: float = 30.0
    total_timeout_seconds: float | None = 90.0
    max_retries: int = 3
    base_delay: float = 1.0

    def __post_init__(self) -> None:
        if not self.api_key or not self.api_key.strip():
            raise ConfigError("ANTHROPIC_API_KEY must be set and non-empty.")
        if not self.model or not self.model.strip():
            raise ConfigError("Model identifier must be non-empty.")
        if self.timeout_seconds <= 0:
            raise ConfigError("timeout_seconds must be > 0.")
        if self.total_timeout_seconds is not None and self.total_timeout_seconds <= 0:
            raise ConfigError("total_timeout_seconds must be > 0 when set.")
        if self.max_retries < 0:
            raise ConfigError("max_retries must be >= 0.")
        if self.base_delay < 0:
            raise ConfigError("base_delay must be >= 0.")

    def __str__(self) -> str:
        return (
            f"ClientConfig(model={self.model!r}, version={self.anthropic_version!r}, "
            f"timeout={self.timeout_seconds}s, api_key={mask_secret(self.api_key)!r})"
        )

    def build_headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        """Construct request headers, optionally attaching an idempotency key."""
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.anthropic_version,
            "content-type": "application/json",
        }
        if idempotency_key:
            headers["x-idempotency-key"] = idempotency_key
        return headers

    @staticmethod
    def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
        """Return a copy of headers with sensitive values masked for safe logging."""
        redacted = dict(headers)
        for key in ("x-api-key", "authorization"):
            for h_key in list(redacted):
                if h_key.lower() == key:
                    redacted[h_key] = mask_secret(redacted[h_key])
        return redacted

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> ClientConfig:
        """Load configuration from environment variables (without leaking secrets)."""
        source = os.environ if env is None else env
        api_key = source.get("ANTHROPIC_API_KEY", "")
        model = source.get("ANTHROPIC_MODEL", "claude-opus-5-5")
        version = source.get("ANTHROPIC_VERSION", "2026-10-21")
        try:
            timeout = float(source.get("ANTHROPIC_TIMEOUT_SECONDS", "30.0"))
            total_raw = source.get("ANTHROPIC_TOTAL_TIMEOUT_SECONDS", "90.0")
            total_timeout = float(total_raw) if total_raw else None
            max_retries = int(source.get("ANTHROPIC_MAX_RETRIES", "3"))
            base_delay = float(source.get("ANTHROPIC_BASE_DELAY", "1.0"))
        except ValueError as exc:
            raise ConfigError(f"Invalid numeric config in environment: {exc}") from exc

        return cls(
            api_key=api_key,
            model=model,
            anthropic_version=version,
            timeout_seconds=timeout,
            total_timeout_seconds=total_timeout,
            max_retries=max_retries,
            base_delay=base_delay,
        )


class StreamClient(Protocol):
    """Minimal protocol for a sync or mocked streaming client."""

    def stream_messages(self, **request: Any) -> Iterable[dict[str, Any]]:
        ...


@dataclass
class StreamResult:
    """Accumulated state from processing a Messages API SSE event stream."""

    message_id: str = ""
    model: str = ""
    role: str = "assistant"
    blocks: dict[int, dict[str, Any]] = field(default_factory=dict)
    stop_reason: str | None = None
    stop_sequence: str | None = None
    stop_details: dict[str, Any] | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    completed: bool = False

    @property
    def text(self) -> str:
        return "".join(
            self.blocks[i]["text"]
            for i in sorted(self.blocks)
            if self.blocks[i].get("type") == "text"
        )

    @property
    def thinking(self) -> str:
        return "".join(
            self.blocks[i]["thinking"]
            for i in sorted(self.blocks)
            if self.blocks[i].get("type") == "thinking"
        )

    @property
    def tool_calls(self) -> list[dict[str, Any]]:
        calls: list[dict[str, Any]] = []
        for i in sorted(self.blocks):
            block = self.blocks[i]
            if block.get("type") == "tool_use":
                raw_json = block.get("_input_json", "")
                parsed_input = json.loads(raw_json) if raw_json else block.get("input", {})
                calls.append(
                    {
                        "id": block.get("id"),
                        "name": block.get("name"),
                        "input": parsed_input,
                    }
                )
        return calls


RETRYABLE_STATUS_CODES = frozenset({429, 500, 529})
RETRYABLE_STREAM_ERRORS = frozenset({"overloaded_error", "rate_limit_error", "api_error"})


def process_stream(events: Iterable[dict[str, Any]]) -> StreamResult:
    """Process a recorded or live sequence of Messages API SSE event dicts."""
    result = StreamResult()

    for event in events:
        event_type = event.get("type")

        if event_type == "ping":
            continue

        if event_type == "error":
            err = event.get("error", {})
            raise StreamMidError(
                error_type=err.get("type", "api_error"),
                message=err.get("message", "Unknown stream error"),
            )

        if event_type == "message_start":
            msg = event.get("message", {})
            result.message_id = msg.get("id", "")
            result.model = msg.get("model", "")
            result.role = msg.get("role", "assistant")
            usage = msg.get("usage", {})
            result.input_tokens = usage.get("input_tokens", 0)

        elif event_type == "content_block_start":
            idx = event["index"]
            block = dict(event.get("content_block", {}))
            if block.get("type") == "tool_use":
                block.setdefault("_input_json", "")
            result.blocks[idx] = block

        elif event_type == "content_block_delta":
            idx = event["index"]
            delta = event.get("delta", {})
            delta_type = delta.get("type")
            block = result.blocks.setdefault(idx, {})

            if delta_type == "text_delta":
                block["text"] = block.get("text", "") + delta.get("text", "")
            elif delta_type == "thinking_delta":
                block["thinking"] = block.get("thinking", "") + delta.get("thinking", "")
            elif delta_type == "signature_delta":
                block["signature"] = block.get("signature", "") + delta.get("signature", "")
            elif delta_type == "input_json_delta":
                block["_input_json"] = block.get("_input_json", "") + delta.get("partial_json", "")

        elif event_type == "content_block_stop":
            idx = event["index"]
            if idx in result.blocks:
                result.blocks[idx]["_closed"] = True

        elif event_type == "message_delta":
            delta = event.get("delta", {})
            if "stop_reason" in delta:
                result.stop_reason = delta["stop_reason"]
            if "stop_sequence" in delta:
                result.stop_sequence = delta["stop_sequence"]
            if "stop_details" in delta:
                result.stop_details = delta["stop_details"]
            usage = event.get("usage", {})
            if "output_tokens" in usage:
                result.output_tokens = usage["output_tokens"]

        elif event_type == "message_stop":
            result.completed = True
            break

        else:
            continue

    if not result.completed:
        raise IncompleteStreamError("Stream ended before terminal 'message_stop' event.")

    return result


def handle_stop_reason(result: StreamResult) -> dict[str, Any]:
    """Route application control flow based on the final `stop_reason`."""
    reason = result.stop_reason

    if reason == "end_turn":
        return {"status": "complete", "text": result.text}

    if reason == "max_tokens":
        return {
            "status": "truncated",
            "text": result.text,
            "action": "Increase max_tokens or request continuation; do not treat as complete.",
        }

    if reason == "tool_use":
        return {
            "status": "tool_call_required",
            "tool_calls": result.tool_calls,
            "action": "Execute tools and send a user turn with matching tool_result blocks.",
        }

    if reason == "stop_sequence":
        return {
            "status": "stopped_at_sequence",
            "text": result.text,
            "stop_sequence": result.stop_sequence,
        }

    if reason == "pause_turn":
        return {
            "status": "paused",
            "text": result.text,
            "action": "Send assistant response back to resume server-side tool loop.",
        }

    if reason == "refusal":
        return {
            "status": "refused",
            "stop_details": result.stop_details,
            "action": "Route to safety-handling or fallback path; do not retry blindly.",
        }

    if reason == "model_context_window_exceeded":
        return {
            "status": "context_exceeded",
            "text": result.text,
            "action": "Compact, prune, or summarize earlier conversation turns.",
        }

    return {
        "status": "unknown",
        "stop_reason": reason,
        "text": result.text,
    }


def _compute_backoff(
    attempt: int,
    base_delay: float,
    jitter: float,
    retry_after: float | None = None,
) -> float:
    delay = base_delay * (2 ** attempt)
    if retry_after is not None:
        delay = max(delay, retry_after)
    if jitter > 0:
        delay += random.uniform(0, jitter)
    return delay


def call_with_retry(
    client: StreamClient,
    request: dict[str, Any],
    *,
    config: ClientConfig | None = None,
    max_retries: int | None = None,
    base_delay: float | None = None,
    jitter: float = 0.0,
    idempotency_key: str | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    clock_fn: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Call `client.stream_messages` with config/secrets, timeouts, and idempotent retries."""
    retries = max_retries if max_retries is not None else (config.max_retries if config else 3)
    delay_base = base_delay if base_delay is not None else (config.base_delay if config else 1.0)
    per_attempt_timeout = config.timeout_seconds if config else 30.0
    total_budget = config.total_timeout_seconds if config else None

    # Generate ONE idempotency key per logical call and reuse it across every retry.
    idem_key = idempotency_key or f"req_{uuid.uuid4().hex}"
    start_time = clock_fn()

    for attempt in range(retries + 1):
        payload = dict(request)
        if config is not None:
            payload.setdefault("model", config.model)
            payload["headers"] = config.build_headers(idempotency_key=idem_key)
        else:
            headers = dict(payload.get("headers", {}))
            headers["x-idempotency-key"] = idem_key
            payload["headers"] = headers
        payload.setdefault("timeout", per_attempt_timeout)

        try:
            events = client.stream_messages(**payload)
            result = process_stream(events)
            outcome = handle_stop_reason(result)
            outcome["attempts"] = attempt + 1
            outcome["idempotency_key"] = idem_key
            outcome["usage"] = {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
            }
            return outcome

        except APIError as exc:
            if exc.status_code not in RETRYABLE_STATUS_CODES or attempt == retries:
                raise
            delay = _compute_backoff(attempt, delay_base, jitter, exc.retry_after)

        except StreamMidError as exc:
            if exc.error_type not in RETRYABLE_STREAM_ERRORS or attempt == retries:
                raise
            delay = _compute_backoff(attempt, delay_base, jitter)

        except (TimeoutError, ConnectionError):
            if attempt == retries:
                raise
            delay = _compute_backoff(attempt, delay_base, jitter)

        if total_budget is not None:
            elapsed = clock_fn() - start_time
            if elapsed + delay >= total_budget:
                raise TotalTimeoutError(
                    f"Total timeout budget ({total_budget}s) exhausted before retry {attempt + 1}."
                )

        sleep_fn(delay)

    raise RuntimeError("Unreachable retry loop exit")
