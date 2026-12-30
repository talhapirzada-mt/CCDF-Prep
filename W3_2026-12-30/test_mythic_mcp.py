"""End-to-end stdio MCP client tests for mythic_mcp_server.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from typing import Any

SERVER_PATH = os.path.join(os.path.dirname(__file__), "mythic_mcp_server.py")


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
