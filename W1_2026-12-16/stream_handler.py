"""
Messages API recorded stream handler, stop-reason router, and retry wrapper.
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Protocol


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
        """Concatenated text across all text content blocks in index order."""
        return "".join(
            self.blocks[i]["text"]
            for i in sorted(self.blocks)
            if self.blocks[i].get("type") == "text"
        )

    @property
    def thinking(self) -> str:
        """Concatenated thinking text across all thinking blocks."""
        return "".join(
            self.blocks[i]["thinking"]
            for i in sorted(self.blocks)
            if self.blocks[i].get("type") == "thinking"
        )

    @property
    def tool_calls(self) -> list[dict[str, Any]]:
        """Parsed tool_use blocks in index order."""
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
            # Closes only this single block; the message continues until message_stop.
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
                # Cumulative output token count for the message
                result.output_tokens = usage["output_tokens"]

        elif event_type == "message_stop":
            result.completed = True
            break

        else:
            # Forward-compatibility: ignore unknown future event types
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


def call_with_retry(
    client: StreamClient,
    request: dict[str, Any],
    *,
    max_retries: int = 3,
    base_delay: float = 1.0,
    jitter: float = 0.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Call `client.stream_messages`, process the stream, and retry transient errors."""
    for attempt in range(max_retries + 1):
        try:
            events = client.stream_messages(**request)
            result = process_stream(events)
            outcome = handle_stop_reason(result)
            outcome["attempts"] = attempt + 1
            outcome["usage"] = {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
            }
            return outcome

        except APIError as exc:
            if exc.status_code not in RETRYABLE_STATUS_CODES or attempt == max_retries:
                raise
            delay = base_delay * (2 ** attempt)
            if exc.retry_after is not None:
                delay = max(delay, exc.retry_after)
            if jitter > 0:
                delay += random.uniform(0, jitter)
            sleep_fn(delay)

        except StreamMidError as exc:
            if exc.error_type not in RETRYABLE_STREAM_ERRORS or attempt == max_retries:
                raise
            delay = base_delay * (2 ** attempt)
            if jitter > 0:
                delay += random.uniform(0, jitter)
            sleep_fn(delay)

        except (TimeoutError, ConnectionError):
            if attempt == max_retries:
                raise
            delay = base_delay * (2 ** attempt)
            if jitter > 0:
                delay += random.uniform(0, jitter)
            sleep_fn(delay)

    raise RuntimeError("Unreachable retry loop exit")
