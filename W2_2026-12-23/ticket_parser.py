"""Defensive parser for SupportTicketExtraction JSON responses.

Validates raw model text against the SupportTicketExtraction schema without
external dependencies, handling invalid JSON, markdown code fences, missing
fields, wrong types, unexpected fields, and out-of-enum values.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

ALLOWED_CATEGORIES = frozenset(
    {"billing", "shipping", "warranty", "account_access", "technical"}
)
ALLOWED_PRIORITIES = frozenset({"low", "medium", "high", "urgent"})
REQUIRED_TOP_FIELDS = ("category", "priority", "customer", "summary")
REQUIRED_CUSTOMER_FIELDS = ("name", "email", "order_id")

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL | re.IGNORECASE)


@dataclass(frozen=True)
class ParseResult:
    """Structured outcome of parsing a single raw model response."""

    ok: bool
    data: dict[str, Any] | None = None
    error_code: str | None = None
    errors: tuple[str, ...] = field(default_factory=tuple)


def _strip_code_fences(raw_text: str) -> str:
    match = _FENCE_RE.match(raw_text)
    return match.group(1) if match else raw_text.strip()


def parse_ticket_response(raw_text: str) -> ParseResult:
    """Parse and validate a raw support-ticket JSON string defensively."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return ParseResult(
            ok=False,
            error_code="EMPTY_RESPONSE",
            errors=("Response is empty or not a string.",),
        )

    cleaned = _strip_code_fences(raw_text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        return ParseResult(
            ok=False,
            error_code="INVALID_JSON",
            errors=(f"JSON decode failed at line {exc.lineno}, col {exc.colno}: {exc.msg}",),
        )

    if not isinstance(payload, dict):
        return ParseResult(
            ok=False,
            error_code="WRONG_TYPE",
            errors=(f"Top-level value must be a JSON object, got {type(payload).__name__}.",),
        )

    errors: list[str] = []
    codes: list[str] = []

    missing_top = [k for k in REQUIRED_TOP_FIELDS if k not in payload]
    if missing_top:
        codes.append("MISSING_FIELDS")
        errors.append(f"Missing required top-level fields: {', '.join(missing_top)}")

    extra_top = [k for k in payload if k not in REQUIRED_TOP_FIELDS]
    if extra_top:
        codes.append("UNEXPECTED_FIELDS")
        errors.append(f"Unexpected top-level fields: {', '.join(extra_top)}")

    # Validate category
    if "category" in payload:
        cat = payload["category"]
        if not isinstance(cat, str):
            codes.append("WRONG_TYPE")
            errors.append(f"'category' must be string, got {type(cat).__name__}.")
        elif cat not in ALLOWED_CATEGORIES:
            codes.append("INVALID_ENUM")
            errors.append(f"'category'={cat!r} not in {sorted(ALLOWED_CATEGORIES)}.")

    # Validate priority
    if "priority" in payload:
        prio = payload["priority"]
        if not isinstance(prio, str):
            codes.append("WRONG_TYPE")
            errors.append(f"'priority' must be string, got {type(prio).__name__}.")
        elif prio not in ALLOWED_PRIORITIES:
            codes.append("INVALID_ENUM")
            errors.append(f"'priority'={prio!r} not in {sorted(ALLOWED_PRIORITIES)}.")

    # Validate customer object
    if "customer" in payload:
        cust = payload["customer"]
        if not isinstance(cust, dict):
            codes.append("WRONG_TYPE")
            errors.append(f"'customer' must be object, got {type(cust).__name__}.")
        else:
            missing_cust = [k for k in REQUIRED_CUSTOMER_FIELDS if k not in cust]
            if missing_cust:
                codes.append("MISSING_FIELDS")
                errors.append(f"Missing customer fields: {', '.join(missing_cust)}")

            extra_cust = [k for k in cust if k not in REQUIRED_CUSTOMER_FIELDS]
            if extra_cust:
                codes.append("UNEXPECTED_FIELDS")
                errors.append(f"Unexpected customer fields: {', '.join(extra_cust)}")

            if "name" in cust and (not isinstance(cust["name"], str) or not cust["name"].strip()):
                codes.append("WRONG_TYPE")
                errors.append("'customer.name' must be a non-empty string.")
            if "email" in cust and (not isinstance(cust["email"], str) or len(cust["email"].strip()) < 3):
                codes.append("WRONG_TYPE")
                errors.append("'customer.email' must be a string (min length 3).")
            if "order_id" in cust and cust["order_id"] is not None and not isinstance(cust["order_id"], str):
                codes.append("WRONG_TYPE")
                errors.append(f"'customer.order_id' must be string or null, got {type(cust['order_id']).__name__}.")

    # Validate summary
    if "summary" in payload:
        summary = payload["summary"]
        if not isinstance(summary, str):
            codes.append("WRONG_TYPE")
            errors.append(f"'summary' must be string, got {type(summary).__name__}.")
        elif not (5 <= len(summary.strip()) <= 200):
            codes.append("INVALID_LENGTH")
            errors.append(f"'summary' length ({len(summary.strip())}) must be between 5 and 200.")

    if errors:
        return ParseResult(ok=False, error_code=codes[0], errors=tuple(errors))

    return ParseResult(ok=True, data=payload)
