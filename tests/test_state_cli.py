import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT_DIR = Path(r"E:\my_workspace\codex-edict\skills\sansheng-liubu\scripts")
sys.path.insert(0, str(SCRIPT_DIR))

from edict_state import main


class StateCliTests(unittest.TestCase):
    def run_cli(self, root, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["--root", str(root), *args])
        self.assertEqual(exit_code, 0)
        return json.loads(output.getvalue())

    def test_init_create_report_and_reset_commands(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.assertEqual(self.run_cli(root, "init")["status"], "initialized")
            created = self.run_cli(root, "create", "--request-id", "r-1", "--title", "测试任务")
            self.assertEqual(created["task"]["state"], "Pending")
            report = self.run_cli(root, "report")
            self.assertEqual(len(report["tasks"]), 1)
            reset = self.run_cli(root, "reset", "--reason", "新朝伊始")
            self.assertEqual(reset["status"], "archived")


if __name__ == "__main__":
    unittest.main()

