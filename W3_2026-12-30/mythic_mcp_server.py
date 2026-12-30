"""Minimal stdio MCP server with 2 tools for a mythological game (Blender 5.2 LTS).

Implements Model Context Protocol (JSON-RPC 2.0 over stdio) with zero external
dependencies so it works out of the box with Claude Code and MCP Inspector.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

SERVER_INFO = {"name": "mythic-game-blender-mcp", "version": "1.1.0"}
PROTOCOL_VERSION = "2024-11-05"

BLENDER_BIN = os.environ.get("BLENDER_PATH", "/Applications/Blender.app/Contents/MacOS/Blender")
BLENDER_TIMEOUT_SECONDS = 120
LAB_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = LAB_DIR / "output"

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
            "Generate a Blender 5.2 LTS (bpy) Python script that creates a mythological "
            "game prop with a metallic Principled BSDF material, placed in the "
            "'Mythic_Props' collection. By default it only returns the script. Set "
            "run_in_blender to true to also build it in headless Blender, which saves a "
            ".blend file and returns its path, measured size and a preview render "
            "(takes several seconds). It does not change a Blender window that is open."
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
                    "description": "Optional base color of the metal, 6-digit hex. Default '#D4AF37' (gold).",
                },
                "run_in_blender": {
                    "type": "boolean",
                    "description": "Build the prop in headless Blender and return a preview. Default false.",
                },
            },
        },
    },
]


def _hex_to_rgba(hex_color: Any) -> tuple[float, float, float, float]:
    """Convert sRGB hex to the linear RGBA that Blender shader inputs expect."""
    cleaned = hex_color.strip().lstrip("#") if isinstance(hex_color, str) else ""
    if len(cleaned) != 6 or any(c not in "0123456789abcdefABCDEF" for c in cleaned):
        raise ValueError("accent_color_hex must be a 6-digit hex color like '#D4AF37'.")
    srgb = [int(cleaned[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    r, g, b = (round(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4, 4) for c in srgb)
    return (r, g, b, 1.0)


def _text_block(payload: dict[str, Any]) -> dict[str, Any]:
    return {"type": "text", "text": json.dumps(payload, indent=2)}


def _build_in_blender(script: str, prop_type: str) -> tuple[dict[str, Any], bytes]:
    """Run the script in headless Blender; return the build facts and the preview PNG."""
    if not Path(BLENDER_BIN).is_file():
        raise RuntimeError(f"Blender not found at {BLENDER_BIN}. Set the BLENDER_PATH environment variable.")

    OUTPUT_DIR.mkdir(exist_ok=True)
    stem = f"{prop_type}_{time.strftime('%Y%m%d_%H%M%S')}"
    blend_path, png_path = OUTPUT_DIR / f"{stem}.blend", OUTPUT_DIR / f"{stem}.png"

    with tempfile.TemporaryDirectory() as tmp:
        script_path = Path(tmp) / "prop.py"
        script_path.write_text(script, encoding="utf-8")
        try:
            # stdin/stdout carry the MCP messages, so Blender must not inherit either one.
            proc = subprocess.run(
                [BLENDER_BIN, "-b", "--factory-startup", "--python-exit-code", "1",
                 "-P", str(LAB_DIR / "blender_runner.py"),
                 "--", str(script_path), str(blend_path), str(png_path)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=BLENDER_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Blender did not finish within {BLENDER_TIMEOUT_SECONDS} seconds.") from None

    marker = "BLENDER_RESULT "
    result = next((ln[len(marker):] for ln in proc.stdout.splitlines() if ln.startswith(marker)), None)
    if proc.returncode != 0 or result is None or not png_path.is_file():
        raise RuntimeError(f"Blender failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-500:]}")

    facts = json.loads(result)
    facts["blend_file"] = str(blend_path)
    facts["preview_png"] = str(png_path)
    return facts, png_path.read_bytes()


def _run_generate_mythic_asset_spec(args: dict[str, Any]) -> list[dict[str, Any]]:
    name = args.get("asset_name")
    name = name.strip() if isinstance(name, str) else ""
    pantheon = args.get("pantheon", "")
    tier = args.get("tier", "")
    if not name:
        raise ValueError("asset_name must be a non-empty string.")
    if not isinstance(pantheon, str) or pantheon not in PANTHEON_PALETTES:
        raise ValueError(f"pantheon must be one of {sorted(PANTHEON_PALETTES)}.")
    if not isinstance(tier, str) or tier not in TIER_POLY_BUDGET:
        raise ValueError(f"tier must be one of {sorted(TIER_POLY_BUDGET)}.")

    palette = PANTHEON_PALETTES[pantheon]
    payload = {
        "asset_name": name,
        "target_dcc": "Blender 5.2 LTS",
        "pantheon": pantheon,
        "tier": tier,
        "triangle_budget": TIER_POLY_BUDGET[tier],
        "collection_name": f"Mythic_{pantheon.title()}_{tier.title()}",
        "pbr_material": palette,
    }
    return [_text_block(payload)]


def _run_generate_blender52_script(args: dict[str, Any]) -> list[dict[str, Any]]:
    prop_type = args.get("prop_type", "")
    height = args.get("height_meters")
    accent_hex = args.get("accent_color_hex", "#D4AF37")
    run_in_blender = args.get("run_in_blender", False)

    if prop_type not in ("temple_pillar", "sacred_altar", "rune_obelisk"):
        raise ValueError("prop_type must be 'temple_pillar', 'sacred_altar', or 'rune_obelisk'.")
    if isinstance(height, bool) or not isinstance(height, (int, float)) or not (0.5 <= float(height) <= 20.0):
        raise ValueError("height_meters must be a number between 0.5 and 20.0.")
    if not isinstance(run_in_blender, bool):
        raise ValueError("run_in_blender must be true or false.")

    rgba = _hex_to_rgba(accent_hex)
    h = float(height)

    if prop_type == "temple_pillar":
        primitive_call = f"bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius={round(h * 0.14, 3)}, depth={h}, location=(0, 0, {round(h / 2, 3)}))"
    elif prop_type == "sacred_altar":
        primitive_call = f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, {round(h / 2, 3)})); bpy.context.active_object.scale = ({round(h * 1.4, 3)}, {round(h * 0.9, 3)}, {h}); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)"
    else:
        primitive_call = f"bpy.ops.mesh.primitive_cone_add(vertices=4, radius1={round(h * 0.2, 3)}, radius2={round(h * 0.06, 3)}, depth={h}, location=(0, 0, {round(h / 2, 3)}))"

    script = "\n".join(
        [
            "# Blender 5.2 LTS procedural mythological prop script",
            "import bpy",
            "",
            f"{primitive_call}",
            "obj = bpy.context.active_object",
            f"obj.name = 'Mythic_{prop_type}'",
            "",
            "col = bpy.data.collections.get('Mythic_Props') or bpy.data.collections.new('Mythic_Props')",
            "if col.name not in bpy.context.scene.collection.children:",
            "    bpy.context.scene.collection.children.link(col)",
            "for old in list(obj.users_collection):",
            "    old.objects.unlink(obj)",
            "col.objects.link(obj)",
            "",
            "mat = bpy.data.materials.new(name=f'{obj.name}_Mat')",
            "bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')",
            f"bsdf.inputs['Base Color'].default_value = {rgba}",
            "bsdf.inputs['Metallic'].default_value = 0.75",
            "bsdf.inputs['Roughness'].default_value = 0.28",
            "obj.data.materials.append(mat)",
        ]
    )
    payload: dict[str, Any] = {
        "blender_version": "5.2 LTS",
        "prop_type": prop_type,
        "height_meters": h,
        "accent_color_hex": accent_hex,
        "bpy_script": script,
    }
    if not run_in_blender:
        return [_text_block(payload)]

    payload["blender_run"], png = _build_in_blender(script, prop_type)
    image = {"type": "image", "data": base64.b64encode(png).decode("ascii"), "mimeType": "image/png"}
    return [_text_block(payload), image]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP request; return None for notifications."""
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    # JSON-RPC notifications have no id and must never be answered.
    if "id" not in req:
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
                content = _run_generate_mythic_asset_spec(arguments)
            elif tool_name == "generate_blender52_script":
                content = _run_generate_blender52_script(arguments)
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
                "result": {"content": content},
            }
        except Exception as exc:  # a failed tool call must not take the server down
            if not isinstance(exc, (ValueError, RuntimeError)):
                traceback.print_exc(file=sys.stderr)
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
