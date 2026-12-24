"""The Prism CLI arms measure what `prism init` writes, nothing else.

Runs 1 and 2 of results/spannercg-2026-12-21 swapped the steering block for a
draft kept in the harness, so they measured a text no user gets.
"""
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runners"))

import run_e2e  # noqa: E402

BLOCK = "## Prism\n\nno MCP server is registered. A text only prism init knows.\n"


class PrismCliSetup(unittest.TestCase):
    def setup_with(self, arm: str, script: str) -> Path:
        d = Path(tempfile.mkdtemp())
        fake, wt = d / "prism", d / "wt"
        wt.mkdir()
        fake.write_text("#!/bin/sh\nfor wt; do :; done\n" + script)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        with mock.patch.object(run_e2e, "_prism_bin", lambda a: str(fake)), \
                mock.patch.object(run_e2e, "_agent_env", lambda *a: (None, None)):
            run_e2e._index_graph(wt, arm, {"instance_id": "t"})
        return wt

    def test_steering_is_left_as_prism_init_wrote_it(self):
        for arm in run_e2e.PRISM_CLI_ARMS:
            wt = self.setup_with(arm, f"[ \"$1\" = init ] && printf '%s' '{BLOCK}' > \"$wt/CLAUDE.md\"\nexit 0\n")
            self.assertEqual((wt / "CLAUDE.md").read_text(), BLOCK, arm)

    def test_mcp_setup_is_refused(self):
        with self.assertRaises(RuntimeError):
            self.setup_with("prism_cli", f"printf '%s' '{BLOCK}' > \"$wt/CLAUDE.md\"; echo '{{}}' > \"$wt/.mcp.json\"\n")


if __name__ == "__main__":
    unittest.main()
