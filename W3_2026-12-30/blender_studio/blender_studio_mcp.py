"""Stdio MCP server that gives Claude full control of a live Blender 5.2 session.

Plain Python, no packages to install. Blender opens by itself on the first tool call.

Environment variables (all optional):
  BLENDER_PATH            Blender executable
  BLENDER_STUDIO_HEADLESS set to 1 to run without a window
  BLENDER_STUDIO_SOCKET   socket path, if the default does not suit you
"""

from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

SERVER_INFO = {"name": "blender-studio", "version": "1.0.0"}
PROTOCOL_VERSION = "2024-11-05"
BLENDER_BIN = os.environ.get("BLENDER_PATH", "/Applications/Blender.app/Contents/MacOS/Blender")
HEADLESS = os.environ.get("BLENDER_STUDIO_HEADLESS") == "1"
SOCKET_PATH = Path(os.environ.get("BLENDER_STUDIO_SOCKET", Path.home() / ".blender_studio" / "bridge.sock"))
BRIDGE = Path(__file__).resolve().parent / "blender_bridge.py"
START_TIMEOUT = 90
CALL_TIMEOUT = 15 * 60
RENDER_TIMEOUT = 6 * 60 * 60

INSTRUCTIONS = """\
You control the user's live Blender 5.2 session. run_blender_python has the full bpy API, so
anything Blender can do, you can do: modelling, sculpt data, modifiers, geometry nodes, shaders,
rigs, physics, animation, compositing, import and export.

Work like an artist: build in steps, call look after each one, and fix what looks wrong.
- Start with get_scene. The file may hold the user's own work: do not delete, overwrite or
  replace what you did not make unless they asked, and save before opening another file.
- Blender 5.2 differs from older versions. When unsure of a name, call inspect_api, not memory.
- Find shader nodes by type, not by name: names change with the interface language.
- Put what you make in named collections, and name every object.
- Save with bpy.ops.wm.save_as_mainfile(filepath=...) when the user wants to keep the result."""

TOOLS: list[dict[str, Any]] = [
    {
        "name": "run_blender_python",
        "description": (
            "Run any Python code inside the live Blender session, with the full bpy API plus bmesh, "
            "mathutils and numpy. This is the main tool: use it to create or change anything. "
            "Assign to a variable called `result` to return data; print() output is returned too. "
            "Variables do not carry over between calls, but the scene does. Each call is one undo "
            "step for the user. On an error you get the traceback, and earlier lines stay applied. "
            "The code runs with the user's own permissions on this computer, so stay within Blender "
            "work and the files the user asked for."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["code"],
            "properties": {
                "code": {"type": "string", "description": "Python source. bpy is already imported."},
                "label": {"type": "string", "description": "Short name for the undo step, e.g. 'Add temple roof'."},
            },
        },
        "annotations": {"title": "Run Python in Blender", "readOnlyHint": False, "destructiveHint": True, "openWorldHint": True},
    },
    {
        "name": "look",
        "description": (
            "See the scene: returns a quick picture and leaves the scene unchanged. Use it after every "
            "visible change. 'rendered' shows real materials and lights; 'solid' is faster and shows "
            "form even without lights."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "view": {
                    "type": "string",
                    "enum": ["perspective", "front", "back", "left", "right", "top", "camera"],
                    "description": "'camera' uses the scene's active camera; the others frame the objects. Default perspective.",
                },
                "focus": {"type": "array", "items": {"type": "string"}, "description": "Object names to frame. Default: everything visible. Ignored for 'camera'."},
                "shading": {"type": "string", "enum": ["rendered", "solid"], "description": "Default rendered."},
                "frame": {"type": "integer", "description": "Animation frame to show. Default: the current one."},
                "size": {"type": "integer", "minimum": 128, "maximum": 1600, "description": "Longest side in pixels. Default 768."},
            },
        },
        "annotations": {"title": "Look at the scene", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "get_scene",
        "description": (
            "List what is in the open Blender file: objects with position, size, modifiers and materials, "
            "plus the camera, engine, frame range and whether there are unsaved changes."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {"name_contains": {"type": "string", "description": "Only list objects whose name contains this text."}},
        },
        "annotations": {"title": "Get scene contents", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "inspect_api",
        "description": (
            "Look up the exact API of the running Blender version. Give an operator "
            "('mesh.primitive_cube_add'), a type ('BevelModifier') or a node ('ShaderNodeBsdfPrincipled', "
            "which also lists its sockets), or plain words to search ('scatter points faces'). Use it "
            "whenever you are unsure of a name, option or socket."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["query"],
            "properties": {"query": {"type": "string", "description": "Exact name or search words."}},
        },
        "annotations": {"title": "Look up the Blender API", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "render_final",
        "description": (
            "Render the active camera to a file at full quality: a PNG still, or an MP4 of the scene's "
            "frame range. Can take minutes to hours, and Blender's window is frozen meanwhile. Check "
            "with look first."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["filepath"],
            "properties": {
                "filepath": {"type": "string", "description": "Absolute path. The .png or .mp4 ending is set for you."},
                "animation": {"type": "boolean", "description": "Render the frame range as an MP4. Default false."},
                "engine": {"type": "string", "enum": ["eevee", "cycles"], "description": "Default: the scene's engine."},
                "samples": {"type": "integer", "minimum": 1, "maximum": 4096, "description": "Default: the scene's setting."},
                "width": {"type": "integer", "minimum": 16, "maximum": 7680},
                "height": {"type": "integer", "minimum": 16, "maximum": 7680},
                "overwrite": {"type": "boolean", "description": "Replace the file if it exists. Default false."},
            },
        },
        "annotations": {"title": "Final render", "readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
]

JSON_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


class BlenderError(Exception):
    """A problem Claude can read and act on."""


def check_arguments(schema: dict[str, Any], args: Any) -> None:
    """Validate against the subset of JSON Schema used in TOOLS."""
    if not isinstance(args, dict):
        raise BlenderError("Arguments must be an object.")
    properties = schema["properties"]
    for name in schema.get("required", []):
        if name not in args:
            raise BlenderError(f"Missing required argument: {name}.")
    for name, value in args.items():
        if name not in properties:
            raise BlenderError(f"Unknown argument: {name}. Allowed: {', '.join(properties)}.")
        rule = properties[name]
        wrong_bool = isinstance(value, bool) and rule["type"] != "boolean"
        if wrong_bool or not isinstance(value, JSON_TYPES[rule["type"]]):
            raise BlenderError(f"{name} must be of type {rule['type']}.")
        if "enum" in rule and value not in rule["enum"]:
            raise BlenderError(f"{name} must be one of: {', '.join(rule['enum'])}.")
        if ("minimum" in rule and value < rule["minimum"]) or ("maximum" in rule and value > rule["maximum"]):
            raise BlenderError(f"{name} must be between {rule['minimum']} and {rule['maximum']}.")
        if rule["type"] == "array" and not all(isinstance(v, str) for v in value):
            raise BlenderError(f"{name} must be a list of strings.")


# ---------------------------------------------------------------- Blender connection


def _open_socket() -> socket.socket | None:
    conn = socket.socket(socket.AF_UNIX)
    try:
        conn.connect(str(SOCKET_PATH))
        return conn
    except OSError:
        conn.close()
        return None


def _start_blender() -> socket.socket:
    if not Path(BLENDER_BIN).is_file():
        raise BlenderError(f"Blender not found at {BLENDER_BIN}. Set the BLENDER_PATH environment variable.")
    SOCKET_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    log_path = SOCKET_PATH.with_suffix(".log")
    command = [BLENDER_BIN, *(["-b"] if HEADLESS else []), "--python", str(BRIDGE)]
    with open(log_path, "w", encoding="utf-8") as log:
        # Its own session, so the window and unsaved work survive when Claude Code closes.
        proc = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
            env={**os.environ, "BLENDER_STUDIO_SOCKET": str(SOCKET_PATH)},
        )
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        conn = _open_socket()
        if conn:
            return conn
        if proc.poll() is not None:
            raise BlenderError(f"Blender closed while starting (exit {proc.returncode}). Log: {log_path}")
        time.sleep(0.2)
    raise BlenderError(f"Blender did not become ready within {START_TIMEOUT} seconds. Log: {log_path}")


def ask_blender(op: str, params: dict[str, Any], timeout: float = CALL_TIMEOUT) -> dict[str, Any]:
    conn = _open_socket() or _start_blender()
    with conn, conn.makefile("rwb") as stream:
        conn.settimeout(timeout)
        try:
            stream.write(json.dumps({"op": op, "params": params}).encode() + b"\n")
            stream.flush()
            line = stream.readline()
        except TimeoutError:
            raise BlenderError(f"No answer after {timeout:.0f} seconds. Blender may still be working on it.") from None
        except OSError:
            line = b""
    if not line:
        raise BlenderError("Blender closed or crashed during this call. The next call opens it again; unsaved work may be lost.")
    reply = json.loads(line)
    if not reply["ok"]:
        raise BlenderError(reply["error"])
    return reply["data"]


# ---------------------------------------------------------------- tools


def _text(value: Any) -> dict[str, Any]:
    return {"type": "text", "text": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}


def call_tool(name: str, args: dict[str, Any]) -> list[dict[str, Any]]:
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if tool is None:
        raise BlenderError(f"Unknown tool: {name}.")
    check_arguments(tool["inputSchema"], args)

    if name == "run_blender_python":
        data = ask_blender("python", args)
        reply = {k: v for k, v in data.items() if v not in (None, "")}
        return [_text(reply or "Done. (Nothing printed and no `result` set.)")]
    if name == "look":
        data = ask_blender("look", args)
        image = Path(data["image_path"])
        try:
            encoded = base64.b64encode(image.read_bytes()).decode("ascii")
        finally:
            image.unlink(missing_ok=True)
        note = [_text(data["note"])] if data["note"] else []
        return [{"type": "image", "data": encoded, "mimeType": "image/png"}, *note]
    if name == "get_scene":
        return [_text(ask_blender("scene", args))]
    if name == "inspect_api":
        return [_text(ask_blender("api", args))]
    return [_text(ask_blender("render", args, RENDER_TIMEOUT))]


# ---------------------------------------------------------------- MCP over stdio

_write_lock = threading.Lock()


def _send(req_id: Any, **body: Any) -> None:
    with _write_lock:
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, **body}) + "\n")
        sys.stdout.flush()


def _tool_job(req_id: Any, params: dict[str, Any]) -> None:
    try:
        result = {"content": call_tool(params.get("name", ""), params.get("arguments") or {})}
    except BlenderError as exc:
        result = {"isError": True, "content": [_text(str(exc))]}
    except Exception as exc:  # one failed call must not take the server down
        traceback.print_exc(file=sys.stderr)
        result = {"isError": True, "content": [_text(f"Server error: {exc}")]}
    _send(req_id, result=result)


def handle(message: Any, worker: ThreadPoolExecutor) -> None:
    if not isinstance(message, dict):
        _send(None, error={"code": -32600, "message": "Invalid request"})
        return
    if "id" not in message:  # notifications are never answered
        return
    req_id, method, params = message["id"], message.get("method"), message.get("params") or {}
    if method == "initialize":
        _send(req_id, result={
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
            "instructions": INSTRUCTIONS,
        })
    elif method == "ping":
        _send(req_id, result={})
    elif method == "tools/list":
        _send(req_id, result={"tools": TOOLS})
    elif method == "tools/call":
        worker.submit(_tool_job, req_id, params)
    else:
        _send(req_id, error={"code": -32601, "message": f"Method not found: {method}"})


def main() -> None:
    # One worker keeps Blender calls in order while the main thread still answers pings.
    with ThreadPoolExecutor(max_workers=1) as worker:
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                _send(None, error={"code": -32700, "message": f"Parse error: {exc}"})
                continue
            handle(message, worker)
    if HEADLESS and (conn := _open_socket()):  # nobody can see or close a windowless Blender
        with conn:
            conn.sendall(b'{"op": "shutdown"}\n')


if __name__ == "__main__":
    main()
