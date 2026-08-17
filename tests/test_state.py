import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(r"E:\my_workspace\codex-edict\skills\sansheng-liubu\scripts")
sys.path.insert(0, str(SCRIPT_DIR))

from edict_state import (
    archive_and_reset,
    create_task,
    get_task,
    init_store,
    list_active_tasks,
    pause_task,
    resume_task,
    review_task,
    transition_task,
)


class StateStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "court.db"
        init_store(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_pending_task(self, request_id="request-1"):
        return create_task(
            self.db_path,
            title="实现登录页面",
            request_id=request_id,
            department=None,
        )

    def move_to_menxia(self, task_id):
        transition_task(self.db_path, task_id, "Taizi", "太子", "分拣完成")
        transition_task(self.db_path, task_id, "Zhongshu", "中书省", "开始规划")
        return transition_task(self.db_path, task_id, "Menxia", "中书省", "提交审议")

    def test_create_task_is_pending_and_idempotent_by_request(self):
        first = self.create_pending_task()
        second = self.create_pending_task()
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["state"], "Pending")
        self.assertEqual(len(list_active_tasks(self.db_path)), 1)

    def test_illegal_state_jump_is_rejected(self):
        task = self.create_pending_task()
        with self.assertRaises(ValueError):
            transition_task(self.db_path, task["id"], "Zhongshu", "中书省", "越级")

    def test_menxia_approval_moves_task_to_assigned(self):
        task = self.create_pending_task()
        self.move_to_menxia(task["id"])
        reviewed = review_task(self.db_path, task["id"], True, "门下省", "准奏")
        self.assertEqual(reviewed["state"], "Assigned")
        self.assertEqual(reviewed["review_round"], 1)

    def test_menxia_rejection_returns_task_to_zhongshu(self):
        task = self.create_pending_task()
        self.move_to_menxia(task["id"])
        reviewed = review_task(self.db_path, task["id"], False, "门下省", "补充验收标准")
        self.assertEqual(reviewed["state"], "Zhongshu")
        self.assertEqual(reviewed["review_round"], 1)

    def test_pause_and_resume_preserve_previous_state(self):
        task = self.create_pending_task()
        self.move_to_menxia(task["id"])
        paused = pause_task(self.db_path, task["id"], "皇上", "等待反馈")
        self.assertTrue(paused["paused"])
        self.assertEqual(paused["resume_state"], "Menxia")
        resumed = resume_task(self.db_path, task["id"], "皇上", "继续审议")
        self.assertFalse(resumed["paused"])
        self.assertEqual(resumed["state"], "Menxia")

    def test_archive_and_reset_removes_active_tasks_and_writes_archive(self):
        task = self.create_pending_task()
        archive_dir = Path(self.temp_dir.name) / "archive"
        archive_path = archive_and_reset(self.db_path, archive_dir, "新朝伊始")
        self.assertTrue(archive_path.exists())
        self.assertEqual(list_active_tasks(self.db_path), [])
        self.assertIsNone(get_task(self.db_path, task["id"]))


if __name__ == "__main__":
    unittest.main()


