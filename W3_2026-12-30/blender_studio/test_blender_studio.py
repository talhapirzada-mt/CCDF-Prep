"""End-to-end tests: real MCP messages, real (windowless) Blender 5.2."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from blender_studio_mcp import BLENDER_BIN  # noqa: E402


@unittest.skipUnless(os.path.isfile(BLENDER_BIN), "Blender is not installed")
class TestBlenderStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        env = {**os.environ, "BLENDER_STUDIO_HEADLESS": "1", "BLENDER_STUDIO_SOCKET": f"{cls.tmp.name}/b.sock"}
        cls.server = subprocess.Popen(
            [sys.executable, str(HERE / "blender_studio_mcp.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env,
        )
        cls.next_id = 0

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stdin.close()
        cls.server.wait(timeout=30)
        cls.server.stdout.close()

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        type(self).next_id += 1
        self.server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params or {}}) + "\n")
        self.server.stdin.flush()
        reply = json.loads(self.server.stdout.readline())
        self.assertEqual(reply["id"], self.next_id)
        return reply["result"]

    def call(self, name: str, **arguments: Any) -> dict[str, Any]:
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def data(self, name: str, **arguments: Any) -> Any:
        result = self.call(name, **arguments)
        self.assertNotIn("isError", result, result["content"][0].get("text"))
        return json.loads(result["content"][0]["text"])

    def error(self, name: str, **arguments: Any) -> str:
        result = self.call(name, **arguments)
        self.assertTrue(result.get("isError"))
        return result["content"][0]["text"]

    def test_handshake_and_tool_list(self) -> None:
        self.assertIn("inspect_api", self.request("initialize")["instructions"])
        names = [t["name"] for t in self.request("tools/list")["tools"]]
        self.assertEqual(names, ["run_blender_python", "look", "get_scene", "inspect_api", "render_final"])

    def test_python_changes_persist_and_return_data(self) -> None:
        code = "bpy.ops.mesh.primitive_monkey_add()\no = bpy.context.object\no.name = 'Persist'\nprint('hi')\nresult = {'at': o.location, 'mesh': o.data}"
        reply = self.data("run_blender_python", code=code)
        self.assertEqual(reply["result"]["at"], [0.0, 0.0, 0.0])
        self.assertEqual(reply["stdout"], "hi\n")
        self.assertEqual(self.data("get_scene", name_contains="persist")["object_count"], 1)

    def test_python_errors_name_the_line_and_do_not_end_the_session(self) -> None:
        message = self.error("run_blender_python", code="x = 1\nbpy.data.objects['Nope']")
        self.assertIn("line 2", message)
        self.assertIn("bpy.data.objects['Nope']", message)
        self.assertIn("SyntaxError", self.error("run_blender_python", code="def ("))
        self.assertIn("SystemExit", self.error("run_blender_python", code="import sys; sys.exit(3)"))
        self.assertEqual(self.data("run_blender_python", code="result = 1 + 1")["result"], 2)

    def test_look_returns_an_image_and_restores_the_scene(self) -> None:
        state = (
            "s = bpy.context.scene; r = s.render; i = r.image_settings\n"
            "result = [s.camera, r.engine, r.filepath, r.resolution_x, r.resolution_y, i.media_type, i.file_format,"
            " s.frame_current, len(bpy.data.cameras), sorted(o.name for o in s.objects)]"
        )
        self.data("run_blender_python", code="i = bpy.context.scene.render.image_settings; i.media_type = 'VIDEO'; result = i.file_format")
        before = self.data("run_blender_python", code=state)
        for arguments in ({}, {"view": "top", "shading": "solid", "frame": 20}, {"view": "camera", "size": 256}):
            image = self.call("look", **arguments)["content"][0]
            self.assertEqual(image["type"], "image")
            self.assertTrue(base64.b64decode(image["data"]).startswith(b"\x89PNG"))
        self.assertEqual(self.data("run_blender_python", code=state), before)
        self.assertIn("No object named", self.error("look", focus=["Ghost"]))

    def test_inspect_api_operator_node_and_search(self) -> None:
        self.assertIn("size", self.data("inspect_api", query="bpy.ops.mesh.primitive_cube_add")["parameters"])
        sockets = self.data("inspect_api", query="ShaderNodeBsdfPrincipled")["sockets"]
        self.assertIn("Base Color", [s["name"] for s in sockets["inputs"]])
        self.assertIn("Mesh", [s["name"] for s in self.data("inspect_api", query="GeometryNodeMeshToPoints")["sockets"]["inputs"]])
        self.assertIn("bpy.types.BevelModifier", self.data("inspect_api", query="bevel modifier")["matches"])

    def test_render_still_and_video(self) -> None:
        self.data("run_blender_python", code="s = bpy.context.scene; s.frame_start, s.frame_end = 1, 3; result = 1")
        still = self.data("render_final", filepath=f"{self.tmp.name}/still", width=128, height=72, samples=2, engine="cycles")
        self.assertTrue(Path(still["file"]).read_bytes().startswith(b"\x89PNG"))
        video = self.data("render_final", filepath=f"{self.tmp.name}/clip.mp4", animation=True, width=128, height=72, samples=2, engine="eevee")
        self.assertIn(b"ftyp", Path(video["file"]).read_bytes()[:16])
        self.assertIn("already exists", self.error("render_final", filepath=still["file"]))

    def test_bad_arguments_are_explained(self) -> None:
        self.assertIn("Missing required argument: code", self.error("run_blender_python"))
        self.assertIn("must be of type string", self.error("run_blender_python", code=5))
        self.assertIn("must be one of", self.error("look", view="sideways"))
        self.assertIn("Unknown argument", self.error("get_scene", colour="red"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
