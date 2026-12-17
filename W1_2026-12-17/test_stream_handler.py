"""Unit tests for config/secrets, timeouts, idempotent retries, and stream handling."""

from __future__ import annotations

import unittest
from typing import Any

from stream_handler import (
    APIError,
    ClientConfig,
    ConfigError,
    IncompleteStreamError,
    TotalTimeoutError,
    call_with_retry,
    handle_stop_reason,
    mask_secret,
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
                "model": "claude-opus-5-5",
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
    """Mocked client that replays scripted outcomes and records request payloads."""

    def __init__(self, scripted_outcomes: list[Any]) -> None:
        self._outcomes = list(scripted_outcomes)
        self.calls: list[dict[str, Any]] = []

    def stream_messages(self, **request: Any) -> list[dict[str, Any]]:
        self.calls.append(request)
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class TestConfigAndSecrets(unittest.TestCase):
    def test_from_env_loads_defaults_and_overrides(self) -> None:
        cfg = ClientConfig.from_env(
            {
                "ANTHROPIC_API_KEY": "sk-ant-secret-1234567890",
                "ANTHROPIC_MODEL": "claude-sonnet-5-5",
                "ANTHROPIC_TIMEOUT_SECONDS": "15.5",
                "ANTHROPIC_MAX_RETRIES": "4",
            }
        )
        self.assertEqual(cfg.model, "claude-sonnet-5-5")
        self.assertEqual(cfg.timeout_seconds, 15.5)
        self.assertEqual(cfg.max_retries, 4)

    def test_missing_or_invalid_config_raises_config_error(self) -> None:
        with self.assertRaises(ConfigError):
            ClientConfig.from_env({})
        with self.assertRaises(ConfigError):
            ClientConfig(api_key="   ")
        with self.assertRaises(ConfigError):
            ClientConfig(api_key="sk-ant-1234567890", timeout_seconds=0)

    def test_secret_is_never_exposed_in_repr_str_or_redacted_headers(self) -> None:
        raw_key = "sk-ant-api03-supersecretvalue9876"
        cfg = ClientConfig(api_key=raw_key)
        self.assertNotIn(raw_key, repr(cfg))
        self.assertNotIn(raw_key, str(cfg))
        self.assertEqual(mask_secret(raw_key), "sk-ant...9876")

        headers = cfg.build_headers(idempotency_key="req_abc")
        self.assertEqual(headers["x-api-key"], raw_key)
        self.assertEqual(headers["x-idempotency-key"], "req_abc")

        redacted = ClientConfig.redact_headers(headers)
        self.assertNotIn(raw_key, redacted["x-api-key"])
        self.assertEqual(redacted["x-idempotency-key"], "req_abc")


class TestTimeoutsAndIdempotentRetries(unittest.TestCase):
    def test_idempotency_key_reused_across_retries_and_timeout_passed(self) -> None:
        sleeps: list[float] = []
        cfg = ClientConfig(
            api_key="sk-ant-test-key-0001",
            timeout_seconds=12.0,
            total_timeout_seconds=60.0,
            max_retries=3,
            base_delay=1.0,
        )
        client = MockStreamClient(
            [
                TimeoutError("Read timed out"),
                APIError(429, "rate_limit_error", "Rate limited", retry_after=2.0),
                make_text_stream(["OK"]),
            ]
        )
        outcome = call_with_retry(
            client,
            {"max_tokens": 256, "messages": [{"role": "user", "content": "Hi"}]},
            config=cfg,
            idempotency_key="req_fixed_123",
            sleep_fn=sleeps.append,
        )
        self.assertEqual(outcome["status"], "complete")
        self.assertEqual(outcome["attempts"], 3)
        self.assertEqual(outcome["idempotency_key"], "req_fixed_123")
        self.assertEqual(sleeps, [1.0, 2.0])
        for call in client.calls:
            self.assertEqual(call["timeout"], 12.0)
            self.assertEqual(call["model"], "claude-opus-5-5")
            self.assertEqual(call["headers"]["x-idempotency-key"], "req_fixed_123")

    def test_distinct_calls_generate_distinct_idempotency_keys(self) -> None:
        client = MockStreamClient(
            [make_text_stream(["First"]), make_text_stream(["Second"])]
        )
        out1 = call_with_retry(client, {"messages": []})
        out2 = call_with_retry(client, {"messages": []})
        self.assertNotEqual(out1["idempotency_key"], out2["idempotency_key"])

    def test_total_timeout_budget_stops_retries(self) -> None:
        fake_now = [0.0]

        def clock() -> float:
            return fake_now[0]

        def advance_sleep(secs: float) -> None:
            fake_now[0] += secs

        cfg = ClientConfig(
            api_key="sk-ant-test-key-0001",
            timeout_seconds=5.0,
            total_timeout_seconds=2.5,
            max_retries=3,
            base_delay=1.0,
        )
        client = MockStreamClient(
            [
                APIError(529, "overloaded_error", "Busy 1"),
                APIError(529, "overloaded_error", "Busy 2"),
            ]
        )
        with self.assertRaises(TotalTimeoutError):
            call_with_retry(
                client,
                {"messages": []},
                config=cfg,
                sleep_fn=advance_sleep,
                clock_fn=clock,
            )
        # Attempt 0 sleeps 1.0s (elapsed 1.0). Attempt 1 needs 2.0s -> 1.0 + 2.0 >= 2.5 -> raises.
        self.assertEqual(len(client.calls), 2)

    def test_non_retryable_400_fails_immediately(self) -> None:
        sleeps: list[float] = []
        client = MockStreamClient([APIError(400, "invalid_request_error", "Bad input")])
        with self.assertRaises(APIError) as ctx:
            call_with_retry(client, {"messages": []}, max_retries=3, sleep_fn=sleeps.append)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(sleeps, [])


class TestStreamAndStopReasons(unittest.TestCase):
    def test_all_seven_stop_reasons(self) -> None:
        cases = [
            ("end_turn", None, None, "complete"),
            ("max_tokens", None, None, "truncated"),
            ("tool_use", None, None, "tool_call_required"),
            ("stop_sequence", "</end>", None, "stopped_at_sequence"),
            ("pause_turn", None, None, "paused"),
            ("refusal", None, {"category": "cyber"}, "refused"),
            ("model_context_window_exceeded", None, None, "context_exceeded"),
        ]
        for reason, seq, details, expected in cases:
            with self.subTest(stop_reason=reason):
                events = make_text_stream(
                    ["Text"], stop_reason=reason, stop_sequence=seq, stop_details=details
                )
                self.assertEqual(handle_stop_reason(process_stream(events))["status"], expected)

    def test_incomplete_stream_raises(self) -> None:
        with self.assertRaises(IncompleteStreamError):
            process_stream(make_text_stream(["Partial"])[:-1])


if __name__ == "__main__":
    unittest.main()
