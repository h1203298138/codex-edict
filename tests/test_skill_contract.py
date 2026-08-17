import unittest
from pathlib import Path


ROOT = Path(r"E:\my_workspace\codex-edict")
SKILL = ROOT / "skills" / "sansheng-liubu"


class SkillContractTests(unittest.TestCase):
    def test_skill_frontmatter_and_trigger_gate(self):
        content = (SKILL / "SKILL.md").read_text(encoding="utf-8-sig")
        self.assertTrue(content.startswith("---\nname: sansheng-liubu\n"))
        self.assertIn("description: Use when", content)
        for trigger in ("上朝", "朕有旨：", "着<部>办理：", "启奏", "有何进展", "门下省复审", "急递：停", "新朝伊始"):
            self.assertIn(trigger, content)
        self.assertIn("门下省是硬性关卡", content)
        self.assertIn("不要启动 OpenClaw、Redis、MySQL", content)
        self.assertNotIn("TODO", content)

    def test_references_and_metadata_are_complete(self):
        for relative in (
            "agents/openai.yaml",
            "references/protocol.md",
            "references/roles.md",
            "references/templates.md",
            "scripts/edict_protocol.py",
            "scripts/edict_state.py",
        ):
            self.assertTrue((SKILL / relative).exists())
        metadata = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8-sig")
        self.assertIn('display_name: "三省六部"', metadata)
        self.assertIn('short_description:', metadata)
        self.assertIn('default_prompt:', metadata)


if __name__ == "__main__":
    unittest.main()


