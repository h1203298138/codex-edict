import json
import unittest
from pathlib import Path


ROOT = Path(r"E:\my_workspace\codex-edict")


class ConfigContractTests(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8-sig")

    def test_required_configuration_files_exist(self):
        for relative in (
            "AGENTS.md",
            "config/roles.yaml",
            "config/routing.yaml",
            "config/policy.yaml",
            "config/storage.yaml",
            "state/court-state.json",
            "state/task-ledger.json",
        ):
            with self.subTest(relative=relative):
                self.assertTrue((ROOT / relative).exists())

    def test_trigger_and_role_contracts_are_present(self):
        agents = self.read("AGENTS.md")
        for trigger in ("上朝", "朕有旨：", "着<部>办理：", "启奏", "有何进展", "门下省复审", "急递：停", "新朝伊始"):
            self.assertIn(trigger, agents)

        roles = self.read("config/roles.yaml")
        for department in ("礼部", "户部", "兵部", "刑部", "工部", "吏部"):
            self.assertIn(department, roles)

    def test_state_and_storage_contracts_are_present(self):
        routing = self.read("config/routing.yaml")
        policy = self.read("config/policy.yaml")
        storage = self.read("config/storage.yaml")
        for state in ("Pending", "Taizi", "Zhongshu", "Menxia", "Assigned", "Doing", "Review", "Done", "Cancelled"):
            self.assertIn(state, routing)
        self.assertIn("Menxia", policy)
        self.assertIn("provider: sqlite", storage)
        json.loads(self.read("state/court-state.json"))
        json.loads(self.read("state/task-ledger.json"))


if __name__ == "__main__":
    unittest.main()

