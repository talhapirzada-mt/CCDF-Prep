# CCDV-F Prep Labs

Hands-on labs and exercises for the **Claude Certified Developer – Foundations (CCDV-F)** certification.

## Labs
- [`W1_2026-12-16/`](./W1_2026-12-16/) — **Day 7:** Recorded SSE stream handler, all 7 `stop_reason` handlers, and exponential backoff retry with a mocked client (`7/7` tests passing).
- [`W1_2026-12-17/`](./W1_2026-12-17/) — **Day 8:** Config & secrets handling (`ClientConfig`, redaction), per-attempt & total timeout budgets, and idempotent retries (`9/9` tests passing).
- [`W2_2026-12-22/`](./W2_2026-12-22/) — **Day 11:** Grounded Q&A prompt over 5 policy/API docs with section/quote citations and `"not found in the documents"` fallbacks (`10/10` test questions recorded from `Claude.ai`).
- [`W2_2026-12-23/`](./W2_2026-12-23/) — **Day 12:** Support-ticket JSON Schema (`ticket_schema.json`) + defensive parser (`ticket_parser.py`) tested on 5 real `Claude.ai` responses and 5 broken inputs (`test_log.txt`).
- [`W3_2026-12-30/`](./W3_2026-12-30/) — **Day 16:** Stdio MCP server with 2 tools that plan a mythological game prop and build it in headless Blender 5.2 LTS, with `.mcp.json` for Claude Code and MCP Inspector screenshots (`5/5` tests passing). Plus [`blender_studio/`](./W3_2026-12-30/blender_studio/): a 5-tool server with the full Blender API in a live window (`7/7` tests passing).
- [`W3_2027-01-01/`](./W3_2027-01-01/) — **Day 18:** Claude Code customisation: a project `CLAUDE.md`, a `/check-lab` slash command that checks a lab folder before it goes to GitHub (`8/8` tests passing), and two skills, `mythology-prop-research` and `client-interview-preparation`.
