from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .utils import ensure_dir, jsonable, utcnow_iso


class SQLiteStateStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        ensure_dir(self.db_path.parent)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    workflow_name TEXT NOT NULL,
                    workflow_path TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    finished_at TEXT,
                    current_step INTEGER NOT NULL,
                    error TEXT,
                    context_json TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS step_results (
                    run_id TEXT NOT NULL,
                    step_index INTEGER NOT NULL,
                    step_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    output_json TEXT,
                    error TEXT,
                    PRIMARY KEY (run_id, step_index)
                )
                """
            )
            connection.commit()

    def create_run(self, run_id: str, workflow_name: str, workflow_path: str, context: dict[str, Any]) -> None:
        now = utcnow_iso()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO runs (
                    run_id, workflow_name, workflow_path, status, started_at, updated_at, current_step, error, context_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    workflow_name,
                    workflow_path,
                    "running",
                    now,
                    now,
                    0,
                    None,
                    json.dumps(jsonable(context), ensure_ascii=False),
                ),
            )
            connection.commit()

    def update_run(
        self,
        run_id: str,
        *,
        status: str,
        current_step: int,
        context: dict[str, Any],
        error: str | None = None,
        finished: bool = False,
    ) -> None:
        now = utcnow_iso()
        finished_at = now if finished else None
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE runs
                SET status = ?, updated_at = ?, finished_at = COALESCE(?, finished_at), current_step = ?, error = ?, context_json = ?
                WHERE run_id = ?
                """,
                (
                    status,
                    now,
                    finished_at,
                    current_step,
                    error,
                    json.dumps(jsonable(context), ensure_ascii=False),
                    run_id,
                ),
            )
            connection.commit()

    def record_step(
        self,
        run_id: str,
        *,
        step_index: int,
        step_id: str,
        status: str,
        started_at: str,
        finished_at: str,
        output: Any = None,
        error: str | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO step_results (
                    run_id, step_index, step_id, status, started_at, finished_at, output_json, error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    step_index,
                    step_id,
                    status,
                    started_at,
                    finished_at,
                    json.dumps(jsonable(output), ensure_ascii=False) if output is not None else None,
                    error,
                ),
            )
            connection.commit()

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            run_row = connection.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if not run_row:
                return None
            step_rows = connection.execute(
                "SELECT * FROM step_results WHERE run_id = ? ORDER BY step_index ASC", (run_id,)
            ).fetchall()

        run = dict(run_row)
        run["context"] = json.loads(run.pop("context_json"))
        steps = []
        for row in step_rows:
            item = dict(row)
            output_json = item.pop("output_json")
            item["output"] = json.loads(output_json) if output_json else None
            steps.append(item)
        run["steps"] = steps
        return run

    def list_runs(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT run_id, workflow_name, workflow_path, status, started_at, updated_at, finished_at, current_step, error "
                "FROM runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
