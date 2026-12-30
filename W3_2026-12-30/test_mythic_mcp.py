"""End-to-end stdio MCP client tests for mythic_mcp_server.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from typing import Any

from mythic_mcp_server import BLENDER_BIN

SERVER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mythic_mcp_server.py")


def _call(req_id: int, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }


class TestMythicMCPServer(unittest.TestCase):
    def _run_session(self, requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
        payload = "\n".join(json.dumps(r) for r in requests) + "\n"
        proc = subprocess.run(
            [sys.executable, SERVER_PATH],
            input=payload,
            text=True,
            capture_output=True,
            check=True,
        )
        return [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]

    def test_initialize_list_and_call_both_tools(self) -> None:
        responses = self._run_session(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "generate_mythic_asset_spec",
                        "arguments": {
                            "asset_name": "Vajra_Spear",
                            "pantheon": "indian",
                            "tier": "mythic",
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "generate_blender52_script",
                        "arguments": {
                            "prop_type": "rune_obelisk",
                            "height_meters": 4.5,
                            "accent_color_hex": "#ECC94B",
                        },
                    },
                },
            ]
        )
        self.assertEqual(len(responses), 4)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "mythic-game-blender-mcp")

        tools = responses[1]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["generate_mythic_asset_spec", "generate_blender52_script"])

        spec = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(spec["target_dcc"], "Blender 5.2 LTS")
        self.assertEqual(spec["triangle_budget"], 35000)

        script_out = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertEqual(script_out["blender_version"], "5.2 LTS")
        self.assertIn("import bpy", script_out["bpy_script"])

    def test_invalid_arguments_return_is_error(self) -> None:
        responses = self._run_session(
            [
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {
                        "name": "generate_blender52_script",
                        "arguments": {"prop_type": "unknown", "height_meters": 3.0},
                    },
                }
            ]
        )
        self.assertTrue(responses[0]["result"]["isError"])

    def test_wrong_types_do_not_crash_the_server(self) -> None:
        prop = {"prop_type": "rune_obelisk", "height_meters": 3.0}
        responses = self._run_session(
            [
                _call(1, "generate_mythic_asset_spec", {"asset_name": 123, "pantheon": "norse", "tier": "epic"}),
                _call(2, "generate_mythic_asset_spec", {"asset_name": "Axe", "pantheon": ["norse"], "tier": "epic"}),
                _call(3, "generate_blender52_script", {**prop, "accent_color_hex": 123456}),
                _call(4, "generate_blender52_script", {**prop, "run_in_blender": "yes"}),
                {"jsonrpc": "2.0", "id": 5, "method": "ping"},
            ]
        )
        self.assertEqual([r["id"] for r in responses], [1, 2, 3, 4, 5])
        self.assertTrue(all(r["result"]["isError"] for r in responses[:4]))
        self.assertEqual(responses[4]["result"], {})

    def test_notifications_are_never_answered(self) -> None:
        responses = self._run_session(
            [
                {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}},
                {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            ]
        )
        self.assertEqual([r["id"] for r in responses], [2])

    @unittest.skipUnless(os.path.isfile(BLENDER_BIN), "Blender is not installed")
    def test_run_in_blender_builds_the_prop(self) -> None:
        arguments = {"prop_type": "sacred_altar", "height_meters": 2.0, "run_in_blender": True}
        result = self._run_session([_call(1, "generate_blender52_script", arguments)])[0]["result"]
        self.assertNotIn("isError", result)
        self.assertEqual([block["type"] for block in result["content"]], ["text", "image"])

        run = json.loads(result["content"][0]["text"])["blender_run"]
        self.addCleanup(os.remove, run["blend_file"])
        self.addCleanup(os.remove, run["preview_png"])
        self.assertTrue(run["blender_version"].startswith("5.2"))
        self.assertEqual(run["collection"], "Mythic_Props")
        self.assertEqual(run["dimensions_m"], [2.8, 1.8, 2.0])
        self.assertTrue(os.path.isfile(run["blend_file"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
