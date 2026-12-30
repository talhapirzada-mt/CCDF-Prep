"""Minimal stdio MCP server with 2 tools for a mythological game (Blender 5.2 LTS).

Implements Model Context Protocol (JSON-RPC 2.0 over stdio) with zero external
dependencies so it works out of the box with Claude Code and MCP Inspector.
"""

from __future__ import annotations

import json
import sys
from typing import Any

SERVER_INFO = {"name": "mythic-game-blender-mcp", "version": "1.0.0"}
PROTOCOL_VERSION = "2024-11-05"

TIER_POLY_BUDGET = {"common": 2500, "epic": 12000, "mythic": 35000}
PANTHEON_PALETTES = {
    "norse": {"primary": "#4A5568", "accent": "#63B3ED", "metalness": 0.85, "roughness": 0.35},
    "greek": {"primary": "#F7FAFC", "accent": "#D69E2E", "metalness": 0.65, "roughness": 0.25},
    "indian": {"primary": "#9C4221", "accent": "#ECC94B", "metalness": 0.80, "roughness": 0.30},
    "egyptian": {"primary": "#D69E2E", "accent": "#3182CE", "metalness": 0.90, "roughness": 0.22},
}

TOOLS = [
    {
        "name": "generate_mythic_asset_spec",
        "description": (
            "Generate a structured 3D asset specification (poly budget, PBR material "
            "palette, and Blender 5.2 LTS collection name) for a mythological game prop "
            "or weapon. Use when planning a new asset before modeling."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["asset_name", "pantheon", "tier"],
            "properties": {
                "asset_name": {
                    "type": "string",
                    "description": "Short asset name, e.g. 'Sun_Temple_Obelisk' or 'Vajra_Spear'.",
                },
                "pantheon": {
                    "type": "string",
                    "enum": ["norse", "greek", "indian", "egyptian"],
                    "description": "Mythological theme driving the material palette.",
                },
                "tier": {
                    "type": "string",
                    "enum": ["common", "epic", "mythic"],
                    "description": "Asset rarity tier determining triangle budget.",
                },
            },
        },
    },
    {
        "name": "generate_blender52_script",
        "description": (
            "Generate a runnable Blender 5.2 LTS (bpy) Python script that creates a "
            "procedural mythological game prop with Principled BSDF materials and clean "
            "collection placement. Use when you want executable Blender 5.2 LTS code."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["prop_type", "height_meters"],
            "properties": {
                "prop_type": {
                    "type": "string",
                    "enum": ["temple_pillar", "sacred_altar", "rune_obelisk"],
                    "description": "Procedural prop geometry to generate.",
                },
                "height_meters": {
                    "type": "number",
                    "description": "Target height in meters (0.5 to 20.0).",
                },
                "accent_color_hex": {
                    "type": "string",
                    "description": "Optional hex color for emissive rune/trim, e.g. '#D4AF37'.",
                },
            },
        },
    },
]


def _hex_to_rgba(hex_color: str) -> tuple[float, float, float, float]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError("accent_color_hex must be a 6-digit hex color like '#D4AF37'.")
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0
    return (round(r, 3), round(g, 3), round(b, 3), 1.0)


def _run_generate_mythic_asset_spec(args: dict[str, Any]) -> dict[str, Any]:
    name = args.get("asset_name", "").strip()
    pantheon = args.get("pantheon", "")
    tier = args.get("tier", "")
    if not name:
        raise ValueError("asset_name must be a non-empty string.")
    if pantheon not in PANTHEON_PALETTES:
        raise ValueError(f"pantheon must be one of {sorted(PANTHEON_PALETTES)}.")
    if tier not in TIER_POLY_BUDGET:
        raise ValueError(f"tier must be one of {sorted(TIER_POLY_BUDGET)}.")

    palette = PANTHEON_PALETTES[pantheon]
    return {
        "asset_name": name,
        "target_dcc": "Blender 5.2 LTS",
        "pantheon": pantheon,
        "tier": tier,
        "triangle_budget": TIER_POLY_BUDGET[tier],
        "collection_name": f"Mythic_{pantheon.title()}_{tier.title()}",
        "pbr_material": palette,
    }


def _run_generate_blender52_script(args: dict[str, Any]) -> dict[str, Any]:
    prop_type = args.get("prop_type", "")
    height = args.get("height_meters")
    accent_hex = args.get("accent_color_hex", "#D4AF37")

    if prop_type not in {"temple_pillar", "sacred_altar", "rune_obelisk"}:
        raise ValueError("prop_type must be 'temple_pillar', 'sacred_altar', or 'rune_obelisk'.")
    if isinstance(height, bool) or not isinstance(height, (int, float)) or not (0.5 <= float(height) <= 20.0):
        raise ValueError("height_meters must be a number between 0.5 and 20.0.")

    rgba = _hex_to_rgba(accent_hex)
    h = float(height)

    if prop_type == "temple_pillar":
        primitive_call = f"bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius={round(h * 0.14, 3)}, depth={h}, location=(0, 0, {round(h / 2, 3)}))"
    elif prop_type == "sacred_altar":
        primitive_call = f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, {round(h / 2, 3)})); bpy.context.active_object.scale = ({round(h * 1.4, 3)}, {round(h * 0.9, 3)}, {h})"
    else:
        primitive_call = f"bpy.ops.mesh.primitive_cone_add(vertices=4, radius1={round(h * 0.2, 3)}, radius2={round(h * 0.06, 3)}, depth={h}, location=(0, 0, {round(h / 2, 3)}))"

    script = "\n".join(
        [
            "# Blender 5.2 LTS procedural mythological prop script",
            "import bpy",
            "",
            f"{primitive_call}",
            f"obj = bpy.context.active_object",
            f"obj.name = 'Mythic_{prop_type}'",
            "",
            "mat = bpy.data.materials.new(name=f'{obj.name}_Mat')",
            "mat.use_nodes = True",
            "bsdf = mat.node_tree.nodes.get('Principled BSDF')",
            f"bsdf.inputs['Base Color'].default_value = {rgba}",
            "bsdf.inputs['Metallic'].default_value = 0.75",
            "bsdf.inputs['Roughness'].default_value = 0.28",
            "obj.data.materials.append(mat)",
        ]
    )
    return {
        "blender_version": "5.2 LTS",
        "prop_type": prop_type,
        "height_meters": h,
        "accent_color_hex": accent_hex,
        "bpy_script": script,
    }


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP request; return None for notifications."""
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            if tool_name == "generate_mythic_asset_spec":
                payload = _run_generate_mythic_asset_spec(arguments)
            elif tool_name == "generate_blender52_script":
                payload = _run_generate_blender52_script(arguments)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": f"Unknown tool: {tool_name}"}],
                    },
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                },
            }
        except ValueError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": str(exc)}],
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    """Read newline-delimited JSON-RPC requests from stdin and write responses to stdout."""
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
