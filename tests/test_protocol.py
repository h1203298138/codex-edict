import sys
import unittest
from pathlib import Path


SCRIPT_DIR = Path(r"E:\my_workspace\codex-edict\skills\sansheng-liubu\scripts")
sys.path.insert(0, str(SCRIPT_DIR))

from edict_protocol import parse_command


class ProtocolParserTests(unittest.TestCase):
    def test_exact_lifecycle_commands(self):
        expected = {
            "上朝": "court_start",
            "启奏": "report",
            "有何进展": "report",
            "门下省复审": "review",
            "急递：停": "pause",
            "新朝伊始": "reset",
        }
        for text, kind in expected.items():
            with self.subTest(text=text):
                self.assertEqual(parse_command(text).kind, kind)

    def test_imperial_order_trims_content(self):
        command = parse_command("  朕有旨：  实现登录页面  ")
        self.assertEqual(command.kind, "create_task")
        self.assertEqual(command.content, "实现登录页面")
        self.assertIsNone(command.department)

    def test_direct_department_order_uses_allowed_departments(self):
        for department in ("礼部", "户部", "兵部", "刑部", "工部", "吏部"):
            command = parse_command(f"着{department}办理：修复登录校验")
            with self.subTest(department=department):
                self.assertEqual(command.kind, "create_task")
                self.assertEqual(command.department, department)
                self.assertEqual(command.content, "修复登录校验")

    def test_empty_or_unknown_commands_do_not_trigger(self):
        for text in ("朕有旨：", "着兵部办理：", "着刑部审查：漏洞", "上朝后继续闲聊", "普通消息"):
            with self.subTest(text=text):
                self.assertEqual(parse_command(text).kind, "ordinary")


if __name__ == "__main__":
    unittest.main()


