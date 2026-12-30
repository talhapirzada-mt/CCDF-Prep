# Day 16 Lab – Mythological Game MCP Server (Blender 5.2 LTS)

**Date:** 2026-12-30 (W3 Day 2)  
**Domain:** Domain 8 – Tools and MCP (10%)

## Tools Exposed (`mythic_mcp_server.py`)
1. **`generate_mythic_asset_spec`** — Returns triangle budget, PBR palette, and Blender 5.2 LTS collection naming for a mythological game asset (`norse`, `greek`, `indian`, `egyptian`; `common`, `epic`, `mythic`).
2. **`generate_blender52_script`** — Generates a runnable Blender 5.2 LTS (`bpy`) Python script for procedural mythological props (`temple_pillar`, `sacred_altar`, `rune_obelisk`) with Principled BSDF materials.

## Run Automated Tests
```bash
python3 test_mythic_mcp.py
```

## Launch MCP Inspector (for screenshot of both tools being called)
```bash
npx @modelcontextprotocol/inspector python3 mythic_mcp_server.py
```
1. Open the local Inspector URL printed in your terminal.
2. Click **Connect** → **Tools** → **List Tools**.
3. Call `generate_mythic_asset_spec` and `generate_blender52_script`, and take a screenshot for today's DSR!

## Connect to Claude Code
`.mcp.json` is included in this folder for automatic project-level MCP discovery in Claude Code.
