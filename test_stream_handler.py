"""Unit tests for recorded stream processing, stop reasons, and retry backoff."""

from __future__ import annotations

import unittest
from typing import Any

from stream_handler import (
    APIError,
    IncompleteStreamError,
    StreamMidError,
    call_with_retry,
    handle_stop_reason,
    process_stream,
)


def make_text_stream(
    chunks: list[str],
    stop_reason: str = "end_turn",
    stop_sequence: str | None = None,
    stop_details: dict[str, Any] | None = None,
    input_tokens: int = 20,
    output_tokens: int = 15,
) -> list[dict[str, Any]]:
    """Build a recorded SSE stream for a single text block."""
    events: list[dict[str, Any]] = [
        {
            "type": "message_start",
            "message": {
                "id": "msg_test_01",
                "type": "message",
                "role": "assistant",
                "model": "claude-sonnet-4-5",
                "content": [],
                "usage": {"input_tokens": input_tokens},
            },
        },
        {"type": "ping"},
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "text", "text": ""},
        },
    ]
    for chunk in chunks:
        events.append(
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": chunk},
            }
        )
    events.extend(
        [
            {"type": "content_block_stop", "index": 0},
            {
                "type": "message_delta",
                "delta": {
                    "stop_reason": stop_reason,
                    "stop_sequence": stop_sequence,
                    **({"stop_details": stop_details} if stop_details else {}),
                },
                "usage": {"output_tokens": output_tokens},
            },
            {"type": "message_stop"},
        ]
    )
    return events


class MockStreamClient:
    """Mocked client that replays a scripted sequence of responses/exceptions."""

    def __init__(self, scripted_outcomes: list[Any]) -> None:
        self._outcomes = list(scripted_outcomes)
        self.calls: list[dict[str, Any]] = []

    def stream_messages(self, **request: Any) -> list[dict[str, Any]]:
        self.calls.append(request)
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class TestStreamProcessing(unittest.TestCase):
    def test_multi_block_stream_ignores_ping_and_unknown_events(self) -> None:
        events = [
            {
                "type": "message_start",
                "message": {
                    "id": "msg_multi",
                    "model": "claude-opus-5-5",
                    "role": "assistant",
                    "content": [],
                    "usage": {"input_tokens": 50},
                },
            },
            {"type": "ping"},
            {"type": "future_custom_event", "payload": 123},
            # Block 0: thinking
            {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": ""}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": "Checking..."}},
            {"type": "content_block_stop", "index": 0},  # must NOT end the stream
            # Block 1: text
            {"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}},
            {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": "Let me look "}},
            {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": "that up."}},
            {"type": "content_block_stop", "index": 1},
            # Block 2: tool_use
            {
                "type": "content_block_start",
                "index": 2,
                "content_block": {"type": "tool_use", "id": "toolu_1", "name": "get_order", "input": {}},
            },
            {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": '{"order_id":'}},
            {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": ' "ORD-42"}'}},
            {"type": "content_block_stop", "index": 2},
            {
                "type": "message_delta",
                "delta": {"stop_reason": "tool_use", "stop_sequence": None},
                "usage": {"output_tokens": 42},
            },
            {"type": "message_stop"},
        ]
        result = process_stream(events)
        self.assertTrue(result.completed)
        self.assertEqual(result.thinking, "Checking...")
        self.assertEqual(result.text, "Let me look that up.")
        self.assertEqual(
            result.tool_calls,
            [{"id": "toolu_1", "name": "get_order", "input": {"order_id": "ORD-42"}}],
        )
        self.assertEqual(result.input_tokens, 50)
        self.assertEqual(result.output_tokens, 42)
        self.assertEqual(result.stop_reason, "tool_use")

    def test_incomplete_stream_raises_without_message_stop(self) -> None:
        events = make_text_stream(["Partial"])[:-1]  # drop message_stop
        with self.assertRaises(IncompleteStreamError):
            process_stream(events)


class TestStopReasonHandling(unittest.TestCase):
    def test_all_seven_stop_reasons(self) -> None:
        cases = [
            ("end_turn", None, None, "complete"),
            ("max_tokens", None, None, "truncated"),
            ("tool_use", None, None, "tool_call_required"),
            ("stop_sequence", "</answer>", None, "stopped_at_sequence"),
            ("pause_turn", None, None, "paused"),
            ("refusal", None, {"category": "cyber"}, "refused"),
            ("model_context_window_exceeded", None, None, "context_exceeded"),
        ]
        for reason, stop_seq, stop_details, expected_status in cases:
            with self.subTest(stop_reason=reason):
                events = make_text_stream(
                    ["Sample output."],
                    stop_reason=reason,
                    stop_sequence=stop_seq,
                    stop_details=stop_details,
                )
                outcome = handle_stop_reason(process_stream(events))
                self.assertEqual(outcome["status"], expected_status)
                if reason == "stop_sequence":
                    self.assertEqual(outcome["stop_sequence"], "</answer>")
                if reason == "refusal":
                    self.assertEqual(outcome["stop_details"], {"category": "cyber"})


class TestRetryWithBackoff(unittest.TestCase):
    def test_retries_429_and_529_with_exponential_backoff_and_retry_after(self) -> None:
        sleeps: list[float] = []
        client = MockStreamClient(
            [
                APIError(429, "rate_limit_error", "Rate limited", retry_after=2.5),
                APIError(529, "overloaded_error", "Overloaded"),
                make_text_stream(["Recovered!"], stop_reason="end_turn"),
            ]
        )
        outcome = call_with_retry(
            client,
            {"model": "claude-sonnet-4-5", "max_tokens": 100, "messages": []},
            max_retries=3,
            base_delay=1.0,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(outcome["status"], "complete")
        self.assertEqual(outcome["text"], "Recovered!")
        self.assertEqual(outcome["attempts"], 3)
        # Attempt 0: max(1.0, retry_after=2.5) -> 2.5; Attempt 1: 1.0 * 2^1 -> 2.0
        self.assertEqual(sleeps, [2.5, 2.0])

    def test_retries_mid_stream_error_and_timeout(self) -> None:
        sleeps: list[float] = []
        mid_error_stream = [
            {"type": "message_start", "message": {"id": "msg_err", "model": "claude-sonnet-4-5", "usage": {"input_tokens": 10}}},
            {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded mid-stream"}},
        ]
        client = MockStreamClient(
            [
                mid_error_stream,
                TimeoutError("Socket timed out"),
                make_text_stream(["Done"], stop_reason="end_turn"),
            ]
        )
        outcome = call_with_retry(
            client,
            {"model": "claude-sonnet-4-5", "max_tokens": 100, "messages": []},
            max_retries=3,
            base_delay=1.0,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(outcome["status"], "complete")
        self.assertEqual(sleeps, [1.0, 2.0])

    def test_non_retryable_400_fails_immediately(self) -> None:
        sleeps: list[float] = []
        client = MockStreamClient([APIError(400, "invalid_request_error", "Bad max_tokens")])
        with self.assertRaises(APIError) as ctx:
            call_with_retry(
                client,
                {"model": "claude-sonnet-4-5", "max_tokens": -1, "messages": []},
                max_retries=3,
                sleep_fn=sleeps.append,
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(sleeps, [])
        self.assertEqual(len(client.calls), 1)

    def test_exhausted_retries_raises_last_error(self) -> None:
        sleeps: list[float] = []
        client = MockStreamClient(
            [
                APIError(500, "api_error", "Internal 1"),
                APIError(500, "api_error", "Internal 2"),
                APIError(500, "api_error", "Internal 3"),
            ]
        )
        with self.assertRaises(APIError):
            call_with_retry(
                client,
                {"model": "claude-sonnet-4-5", "max_tokens": 100, "messages": []},
                max_retries=2,
                base_delay=0.5,
                sleep_fn=sleeps.append,
            )
        self.assertEqual(sleeps, [0.5, 1.0])
        self.assertEqual(len(client.calls), 3)


if __name__ == "__main__":
    unittest.main()
