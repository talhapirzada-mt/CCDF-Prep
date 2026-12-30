# Blender Studio MCP – full control of a live Blender 5.2

The Day 16 lab server has 2 fixed tools. This one has no fixed list of shapes: Claude writes its own Blender
Python, looks at the result, and keeps improving it. No packages or add-ons to install.

![Sky temple built only through this server](showcase.jpg)

*Built only with this server's tools: modelled temple and islands, procedural materials, geometry nodes grass and
particles, volumetric clouds, bloom, and a seamless 192-frame animation.*

## Tools

| Tool | What it does |
|---|---|
| `run_blender_python` | Runs any Python in the live session with the full `bpy` API. One undo step per call |
| `look` | Returns a quick picture from any side or the camera, and leaves the scene unchanged |
| `get_scene` | Lists objects, modifiers, materials, camera and unsaved changes |
| `inspect_api` | Looks up the real operators, types and node sockets of the running Blender version |
| `render_final` | Renders a PNG still or an MP4 animation with EEVEE or Cycles |

The `look` tool called in MCP Inspector, returning the live scene:

![look tool called in MCP Inspector](../screenshots/4_blender_studio_look.png)

## How it works

```
Claude Code  <-- MCP over stdio -->  blender_studio_mcp.py  <-- private Unix socket -->  blender_bridge.py (inside Blender)
```

The first tool call opens a Blender window with the bridge loaded. You can work in that window at the same time,
and **Edit > Undo** reverts what Claude did.

**To use a Blender window you opened yourself:** in Blender, go to Preferences > Add-ons > Install from Disk, pick
`blender_bridge.py`, and enable it.

## Safety

`run_blender_python` can do anything your macOS user can do, including reading and deleting files. That is what full
freedom means here, so:

- Read the code before you approve a call, and avoid "always allow" for this tool.
- Save your own work first. Undo does not cover opening another file or a crash.
- The bridge has no network port. Its socket is readable only by your user.

## Settings

| Variable | Use |
|---|---|
| `BLENDER_PATH` | Blender executable, if it is not in `/Applications` |
| `BLENDER_STUDIO_HEADLESS=1` | Run without a window |

## Test

```bash
python3 test_blender_studio.py
```

7 tests against real, windowless Blender. Results are in `test_output.txt`.
