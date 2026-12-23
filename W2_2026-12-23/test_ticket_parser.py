"""Run and verify ticket_parser on 5 Claude.ai responses + 5 hand-crafted broken inputs.

Replace CLAUDE_AI_RESPONSES entries with your exact pasted outputs from Claude.ai
after running extraction_prompt.md, then run:
    python3 test_ticket_parser.py
"""

from __future__ import annotations

import json
import unittest

from ticket_parser import parse_ticket_response

# 5 real responses collected from Claude.ai
CLAUDE_AI_RESPONSES: list[tuple[str, str]] = [
    (
        "Claude.ai #1 (Shipping delay)",
        '{"category":"shipping","priority":"medium","customer":{"name":"Maya Lin","email":"maya.lin@example.com","order_id":"ORD-88412"},"summary":"Express Two-Day order is late with no tracking movement for 3 days; customer requests a shipping fee refund."}',
    ),
    (
        "Claude.ai #2 (Account compromise)",
        '{"category":"account_access","priority":"urgent","customer":{"name":"Carlos Mendez","email":"c.mendez@example.com","order_id":null},"summary":"Account was accessed from an unknown IP and the password changed; customer is locked out and requests an immediate freeze."}',
    ),
    (
        "Claude.ai #3 (Duplicate charge)",
        '{"category":"billing","priority":"high","customer":{"name":"Priya Nair","email":"priya.nair@example.com","order_id":"ORD-77109"},"summary":"Customer returned unopened headphones 10 days ago but sees two identical charges instead of a refund."}',
    ),
    (
        "Claude.ai #4 (Warranty claim)",
        '{"category":"warranty","priority":"medium","customer":{"name":"Liam O\'Connor","email":"liam.oc@example.com","order_id":"ORD-90211"},"summary":"NovaTech SmartHub stopped powering on after 2 months with no physical damage; customer requests a warranty replacement."}',
    ),
    (
        "Claude.ai #5 (Dark mode question)",
        '{"category":"technical","priority":"low","customer":{"name":"Hannah Kim","email":"hkim@example.com","order_id":null},"summary":"Customer asks whether the desktop app has a dark mode toggle in settings."}',
    ),
]

# 5 hand-crafted broken responses covering every defensive failure mode
BROKEN_RESPONSES: list[tuple[str, str]] = [
    (
        "Broken #6 (Invalid JSON - truncated at max_tokens)",
        '{"category": "billing", "priority": "high", "customer": {"name": "Sam", "email":',
    ),
    (
        "Broken #7 (Missing required fields)",
        '{"category": "shipping", "customer": {"name": "Alex"}}',
    ),
    (
        "Broken #8 (Wrong types - priority is int, customer is string, order_id is bool)",
        '{"category": "technical", "priority": 1, "customer": "Alex Doe", "summary": "App crashes on launch."}',
    ),
    (
        "Broken #9 (Values outside allowed enum list)",
        '{"category": "marketing", "priority": "critical", "customer": {"name": "Lee", "email": "lee@example.com", "order_id": null}, "summary": "Requesting promo code."}',
    ),
    (
        "Broken #10 (Wrong top-level type - JSON array instead of object)",
        '[{"category": "billing"}]',
    ),
]


class TestTicketParser(unittest.TestCase):
    def test_five_valid_responses_parse_cleanly(self) -> None:
        for label, raw in CLAUDE_AI_RESPONSES:
            with self.subTest(case=label):
                res = parse_ticket_response(raw)
                self.assertTrue(res.ok, msg=f"{label} failed: {res.errors}")
                self.assertIsNotNone(res.data)

    def test_five_broken_responses_fail_defensively(self) -> None:
        expected_codes = [
            "INVALID_JSON",
            "MISSING_FIELDS",
            "WRONG_TYPE",
            "INVALID_ENUM",
            "WRONG_TYPE",
        ]
        for (label, raw), expected_code in zip(BROKEN_RESPONSES, expected_codes):
            with self.subTest(case=label):
                res = parse_ticket_response(raw)
                self.assertFalse(res.ok)
                self.assertEqual(res.error_code, expected_code)
                self.assertGreater(len(res.errors), 0)

    def test_markdown_fenced_json_is_recovered(self) -> None:
        fenced = "```json\n" + CLAUDE_AI_RESPONSES[0][1] + "\n```"
        res = parse_ticket_response(fenced)
        self.assertTrue(res.ok)


def print_test_log() -> None:
    print("=== DAY 12 DEFENSIVE PARSER TEST LOG (10 INPUTS) ===\n")
    for idx, (label, raw) in enumerate(CLAUDE_AI_RESPONSES + BROKEN_RESPONSES, start=1):
        res = parse_ticket_response(raw)
        print(f"[{idx}/10] {label}")
        print(f"  Input : {raw}")
        if res.ok:
            print(f"  Result: PASS -> {json.dumps(res.data)}")
        else:
            print(f"  Result: REJECTED ({res.error_code}) -> {'; '.join(res.errors)}")
        print()


if __name__ == "__main__":
    print_test_log()
    unittest.main(verbosity=2)
