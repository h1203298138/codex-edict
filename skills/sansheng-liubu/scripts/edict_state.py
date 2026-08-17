"""SQLite-backed task ledger for the Codex Edict protocol."""

import json
import argparse
import sqlite3
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


PRIMARY_STATES = (
    "Pending",
    "Taizi",
    "Zhongshu",
    "Menxia",
    "Assigned",
    "Doing",
    "Review",
    "Done",
    "Cancelled",
)

ALLOWED_TRANSITIONS = {
    "Pending": {"Taizi", "Cancelled"},
    "Taizi": {"Zhongshu", "Cancelled"},
    "Zhongshu": {"Menxia", "Cancelled"},
    "Menxia": set(),
    "Assigned": {"Doing", "Cancelled"},
    "Doing": {"Review", "Cancelled"},
    "Review": {"Done", "Cancelled"},
    "Done": set(),
    "Cancelled": set(),
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path):
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def _session(db_path):
    """Commit successful work and always release the Windows file handle."""
    connection = _connect(db_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_store(db_path):
    """Create the durable ledger schema when it does not yet exist."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _session(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                department TEXT,
                state TEXT NOT NULL,
                paused INTEGER NOT NULL DEFAULT 0,
                resume_state TEXT,
                review_round INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS task_events (
                id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                at TEXT NOT NULL,
                actor TEXT NOT NULL,
                event_type TEXT NOT NULL,
                from_state TEXT,
                to_state TEXT,
                note TEXT NOT NULL,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                round INTEGER NOT NULL,
                approved INTEGER NOT NULL,
                actor TEXT NOT NULL,
                note TEXT NOT NULL,
                at TEXT NOT NULL,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            );
            CREATE TABLE IF NOT EXISTS archives (
                id TEXT PRIMARY KEY,
                archive_path TEXT NOT NULL,
                reason TEXT NOT NULL,
                at TEXT NOT NULL
            );
            """
        )


def _task_dict(row):
    if row is None:
        return None
    task = dict(row)
    task["paused"] = bool(task["paused"])
    return task


def _get_task(connection, task_id):
    row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _task_dict(row)


def get_task(db_path, task_id):
    with _session(db_path) as connection:
        return _get_task(connection, task_id)


def _append_event(connection, task_id, actor, event_type, note, from_state=None, to_state=None):
    connection.execute(
        """
        INSERT INTO task_events (id, task_id, at, actor, event_type, from_state, to_state, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (str(uuid.uuid4()), task_id, _now(), actor, event_type, from_state, to_state, note),
    )


def create_task(db_path, title, request_id, department=None):
    """Create one Pending task, returning the original task on duplicate request IDs."""
    init_store(db_path)
    with _session(db_path) as connection:
        existing = connection.execute(
            "SELECT * FROM tasks WHERE request_id = ?", (request_id,)
        ).fetchone()
        if existing:
            return _task_dict(existing)

        task_id = f"JJC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8]}"
        now = _now()
        connection.execute(
            """
            INSERT INTO tasks (id, request_id, title, department, state, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'Pending', ?, ?)
            """,
            (task_id, request_id, title, department, now, now),
        )
        _append_event(connection, task_id, "皇上", "created", "旨意建立", None, "Pending")
        return _get_task(connection, task_id)


def transition_task(db_path, task_id, target_state, actor, note):
    """Advance a task only along the institutional state machine."""
    if target_state not in PRIMARY_STATES:
        raise ValueError(f"未知状态：{target_state}")

    with _session(db_path) as connection:
        task = _get_task(connection, task_id)
        if task is None:
            raise ValueError(f"任务不存在：{task_id}")
        if task["paused"]:
            raise ValueError("任务已暂停，恢复后才能流转")
        if target_state not in ALLOWED_TRANSITIONS[task["state"]]:
            raise ValueError(f"非法状态转换：{task['state']} -> {target_state}")

        connection.execute(
            "UPDATE tasks SET state = ?, updated_at = ? WHERE id = ?",
            (target_state, _now(), task_id),
        )
        _append_event(connection, task_id, actor, "transition", note, task["state"], target_state)
        return _get_task(connection, task_id)


def review_task(db_path, task_id, approved, actor, note):
    """Record 门下审议 and either approve or return the plan to Zhongshu."""
    with _session(db_path) as connection:
        task = _get_task(connection, task_id)
        if task is None:
            raise ValueError(f"任务不存在：{task_id}")
        if task["paused"]:
            raise ValueError("任务已暂停，恢复后才能审议")
        if task["state"] != "Menxia":
            raise ValueError("只有门下省阶段可以审议")

        review_round = task["review_round"] + 1
        target_state = "Assigned" if approved else "Zhongshu"
        connection.execute(
            """
            INSERT INTO reviews (id, task_id, round, approved, actor, note, at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), task_id, review_round, int(approved), actor, note, _now()),
        )
        connection.execute(
            """
            UPDATE tasks
            SET state = ?, review_round = ?, updated_at = ?
            WHERE id = ?
            """,
            (target_state, review_round, _now(), task_id),
        )
        event_type = "review_approved" if approved else "review_rejected"
        _append_event(connection, task_id, actor, event_type, note, "Menxia", target_state)
        return _get_task(connection, task_id)


def pause_task(db_path, task_id, actor, note):
    """Pause a live task without changing its primary state."""
    with _session(db_path) as connection:
        task = _get_task(connection, task_id)
        if task is None:
            raise ValueError(f"任务不存在：{task_id}")
        if task["state"] in {"Done", "Cancelled"}:
            raise ValueError("终态任务不能暂停")
        if task["paused"]:
            return task

        connection.execute(
            """
            UPDATE tasks
            SET paused = 1, resume_state = ?, updated_at = ?
            WHERE id = ?
            """,
            (task["state"], _now(), task_id),
        )
        _append_event(connection, task_id, actor, "paused", note, task["state"], task["state"])
        return _get_task(connection, task_id)


def resume_task(db_path, task_id, actor, note):
    """Resume a paused task at its preserved primary state."""
    with _session(db_path) as connection:
        task = _get_task(connection, task_id)
        if task is None:
            raise ValueError(f"任务不存在：{task_id}")
        if not task["paused"]:
            raise ValueError("任务未暂停")

        connection.execute(
            "UPDATE tasks SET paused = 0, resume_state = NULL, updated_at = ? WHERE id = ?",
            (_now(), task_id),
        )
        _append_event(connection, task_id, actor, "resumed", note, task["state"], task["state"])
        return _get_task(connection, task_id)


def list_active_tasks(db_path):
    with _session(db_path) as connection:
        rows = connection.execute(
            "SELECT * FROM tasks WHERE state NOT IN ('Done', 'Cancelled') ORDER BY created_at"
        ).fetchall()
        return [_task_dict(row) for row in rows]


def _rows(connection, query):
    return [dict(row) for row in connection.execute(query).fetchall()]


def archive_and_reset(db_path, archive_dir, reason):
    """Archive all ledger records, then reset the active court ledger."""
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f"court-{datetime.now().strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:8]}.json"

    with _session(db_path) as connection:
        payload = {
            "archived_at": _now(),
            "reason": reason,
            "tasks": _rows(connection, "SELECT * FROM tasks ORDER BY created_at"),
            "events": _rows(connection, "SELECT * FROM task_events ORDER BY at"),
            "reviews": _rows(connection, "SELECT * FROM reviews ORDER BY at"),
        }
        archive_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8-sig"
        )
        connection.execute("DELETE FROM task_events")
        connection.execute("DELETE FROM reviews")
        connection.execute("DELETE FROM tasks")
        connection.execute(
            "INSERT INTO archives (id, archive_path, reason, at) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), str(archive_path), reason, _now()),
        )
    return archive_path


def write_snapshots(db_path, court_state_path, task_ledger_path):
    """Export readable snapshots after a successful committed mutation."""
    with _session(db_path) as connection:
        tasks = _rows(connection, "SELECT * FROM tasks ORDER BY created_at")
        events = _rows(connection, "SELECT * FROM task_events ORDER BY at")
    court_state = {
        "active_task_count": len([task for task in tasks if task["state"] not in {"Done", "Cancelled"}]),
        "updated_at": _now(),
    }
    Path(court_state_path).write_text(
        json.dumps(court_state, ensure_ascii=False, indent=2), encoding="utf-8-sig"
    )
    Path(task_ledger_path).write_text(
        json.dumps({"tasks": tasks, "events": events}, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )


def _paths(root):
    root = Path(root)
    state_dir = root / "state"
    return {
        "db": state_dir / "court.db",
        "court": state_dir / "court-state.json",
        "ledger": state_dir / "task-ledger.json",
        "archive": state_dir / "archive",
    }


def _emit(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Codex Edict local task ledger")
    parser.add_argument("--root", default=Path(__file__).resolve().parents[3])
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init")
    create = commands.add_parser("create")
    create.add_argument("--request-id", required=True)
    create.add_argument("--title", required=True)
    create.add_argument("--department")

    transition = commands.add_parser("transition")
    transition.add_argument("task_id")
    transition.add_argument("target_state")
    transition.add_argument("--actor", required=True)
    transition.add_argument("--note", required=True)

    review = commands.add_parser("review")
    review.add_argument("task_id")
    review.add_argument("--approved", action="store_true")
    review.add_argument("--actor", default="门下省")
    review.add_argument("--note", required=True)

    for name in ("pause", "resume"):
        command = commands.add_parser(name)
        command.add_argument("task_id")
        command.add_argument("--actor", default="皇上")
        command.add_argument("--note", required=True)

    report = commands.add_parser("report")
    report.add_argument("--all", action="store_true")

    reset = commands.add_parser("reset")
    reset.add_argument("--reason", required=True)

    args = parser.parse_args(argv)
    paths = _paths(args.root)
    paths["db"].parent.mkdir(parents=True, exist_ok=True)

    if args.command == "init":
        init_store(paths["db"])
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "initialized", "database": str(paths["db"])})
        return 0

    init_store(paths["db"])
    if args.command == "create":
        task = create_task(paths["db"], args.title, args.request_id, args.department)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "created", "task": task})
        return 0
    if args.command == "transition":
        task = transition_task(paths["db"], args.task_id, args.target_state, args.actor, args.note)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "transitioned", "task": task})
        return 0
    if args.command == "review":
        task = review_task(paths["db"], args.task_id, args.approved, args.actor, args.note)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "reviewed", "task": task})
        return 0
    if args.command == "pause":
        task = pause_task(paths["db"], args.task_id, args.actor, args.note)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "paused", "task": task})
        return 0
    if args.command == "resume":
        task = resume_task(paths["db"], args.task_id, args.actor, args.note)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "resumed", "task": task})
        return 0
    if args.command == "report":
        tasks = list_active_tasks(paths["db"])
        _emit({"status": "reported", "tasks": tasks})
        return 0
    if args.command == "reset":
        archive_path = archive_and_reset(paths["db"], paths["archive"], args.reason)
        write_snapshots(paths["db"], paths["court"], paths["ledger"])
        _emit({"status": "archived", "archive": str(archive_path)})
        return 0

    print(f"unsupported command: {args.command}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())




