# Day 16 Lab – Mythological Game MCP Server (Blender 5.2 LTS)

**Date:** 2026-12-30 (W3 Day 3)  
**Domain:** Domain 8 – Tools and MCP (10%)

A small stdio MCP server with 2 tools, written in plain Python (no packages to install).
It plans a game prop, then builds it in Blender.

**Extension:** [`blender_studio/`](blender_studio/) is a second server with the full Blender API and no fixed shapes.

## Tools (`mythic_mcp_server.py`)

| Tool | What it does | Inputs |
|---|---|---|
| `generate_mythic_asset_spec` | Returns the triangle budget, PBR palette and collection name for an asset | `asset_name`, `pantheon` (norse, greek, indian, egyptian), `tier` (common, epic, mythic) |
| `generate_blender52_script` | Returns a Blender Python script for a prop. With `run_in_blender: true` it also builds the prop in headless Blender and returns the `.blend` path, measured size and a preview image | `prop_type` (temple_pillar, sacred_altar, rune_obelisk), `height_meters` (0.5 to 20), `accent_color_hex`, `run_in_blender` |

## How it works

```
Claude Code / Inspector  <-- JSON-RPC over stdio -->  mythic_mcp_server.py  -->  Blender -b  (blender_runner.py)
```

- Invalid input returns `isError: true` with a message Claude can act on. It never stops the server.
- Notifications (messages with no `id`) are never answered, as JSON-RPC requires.
- Blender's own output is captured, because anything extra on stdout would corrupt the MCP messages.
- In this server, Claude can only pick from fixed prop types and checked values. It cannot send its own code to Blender. The `blender_studio` server can, so read its safety notes first.

## Connect to Claude Code

`.mcp.json` registers both servers for this folder. Start Claude Code **from this folder** and approve them when asked:

```bash
claude
```

Then type `/mcp` to check the connection, and try:

> Use the mythic-game-blender tools to make a spec for an epic norse asset called Norse_Rune_Obelisk, then build a 4.5 m rune_obelisk in Blender using the accent colour from the spec.

If Blender is not in `/Applications`, set `BLENDER_PATH` to its executable.

## Test

```bash
python3 test_mythic_mcp.py
```

5 tests, results in `test_output.txt`. The Blender test is skipped if Blender is not installed.

## Test with MCP Inspector

```bash
npx @modelcontextprotocol/inspector python3 mythic_mcp_server.py
```

### Screenshots

**Tool 1: `generate_mythic_asset_spec`**
![Asset spec tool called in MCP Inspector](screenshots/1_generate_mythic_asset_spec.png)

**Tool 2: `generate_blender52_script`** (the Messages panel shows both tool calls)
![Blender script tool called in MCP Inspector](screenshots/2_generate_blender52_script.png)

**Preview rendered by Blender 5.2 and returned by tool 2**
![Blender render returned by the tool](screenshots/3_blender_render_result.png)
