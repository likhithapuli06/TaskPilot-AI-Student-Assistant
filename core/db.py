"""SQLite persistence layer with salted scrypt password hashing and parameterized queries."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from core.models import TASK_CATEGORIES, TaskCategory, TaskCreate, TaskPriority, TaskStatus

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "taskpilot.db"


@contextmanager
def get_conn() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                major TEXT NOT NULL DEFAULT 'Computer Science',
                daily_goal_hours REAL NOT NULL DEFAULT 4.0,
                daily_tip_json TEXT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                subject TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Assignment',
                due_date TEXT NOT NULL,
                priority TEXT NOT NULL CHECK(priority IN ('High', 'Medium', 'Low')),
                status TEXT NOT NULL CHECK(status IN ('Pending', 'In Progress', 'Completed')),
                estimated_minutes INTEGER NOT NULL DEFAULT 60,
                completed_at TEXT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                log_date TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                input_json TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _date_offset(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    ).hex()
    return f"{salt}:{derived}"


def _verify_password(password: str, stored: str) -> bool:
    parts = stored.split(":", 1)
    if len(parts) != 2:
        return False
    salt, expected_hex = parts
    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    )
    return hmac.compare_digest(actual, bytes.fromhex(expected_hex))


def compute_initials(full_name: str) -> str:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "TP"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[-1][0]}".upper()


def _row_to_user(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "full_name": str(row["full_name"]),
        "email": str(row["email"]),
        "major": str(row["major"]),
        "daily_goal_hours": float(row["daily_goal_hours"]),
        "initials": compute_initials(str(row["full_name"])),
    }


def log_activity(user_id: int, action: str, detail: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO activities (user_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
            (user_id, action, detail, _now_iso()),
        )


def register_user(full_name: str, email: str, password: str, major: str) -> Dict[str, Any]:
    clean_email = email.strip().lower()
    if len(full_name.strip()) < 2:
        raise ValueError("Full name must be at least 2 characters.")
    if "@" not in clean_email:
        raise ValueError("Please enter a valid email address.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")

    default_tip = json.dumps(
        {
            "tip": "Break a 90-minute study block into two 40-minute active recall sprints with a 10-minute screen-free walk in between.",
            "category": "Memory & Focus",
            "updated_at": date.today().isoformat(),
            "is_ai_generated": False,
        }
    )

    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (clean_email,)
        ).fetchone()
        if existing:
            raise ValueError("An account with this email already exists. Please sign in.")

        cur = conn.execute(
            """
            INSERT INTO users (full_name, email, password_hash, major, daily_goal_hours, daily_tip_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                full_name.strip(),
                clean_email,
                _hash_password(password),
                major.strip() or "Computer Science",
                4.0,
                default_tip,
                _now_iso(),
            ),
        )
        user_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    log_activity(user_id, "Account created", f"Welcome to TaskPilot, {full_name.strip()}")
    return _row_to_user(row)


def authenticate_user(email: str, password: str) -> Dict[str, Any]:
    clean_email = email.strip().lower()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (clean_email,)).fetchone()
    if not row or not _verify_password(password, str(row["password_hash"])):
        raise ValueError("Invalid email or password.")
    return _row_to_user(row)


def update_profile(user_id: int, full_name: str, major: str, daily_goal_hours: float) -> Dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, major = ?, daily_goal_hours = ? WHERE id = ?",
            (full_name.strip(), major.strip() or "Computer Science", float(daily_goal_hours), user_id),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    log_activity(user_id, "Updated profile", f"{full_name.strip()} ({major.strip()})")
    return _row_to_user(row)


def save_daily_tip(user_id: int, tip: str, category: str, is_ai: bool = True) -> Dict[str, Any]:
    payload = {
        "tip": tip,
        "category": category,
        "updated_at": date.today().isoformat(),
        "is_ai_generated": is_ai,
    }
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET daily_tip_json = ? WHERE id = ?",
            (json.dumps(payload), user_id),
        )
    return payload


def list_tasks(
    user_id: int,
    search: str = "",
    priority: str = "All",
    subject: str = "All",
    category: str = "All",
    status: str = "All",
    sort_by: str = "Deadline soonest",
) -> List[Dict[str, Any]]:
    clauses = ["user_id = ?"]
    params: List[Any] = [user_id]

    if search.strip():
        pattern = f"%{search.strip()}%"
        clauses.append("(title LIKE ? OR description LIKE ? OR subject LIKE ? OR category LIKE ?)")
        params.extend([pattern, pattern, pattern, pattern])
    if priority in ("High", "Medium", "Low"):
        clauses.append("priority = ?")
        params.append(priority)
    if subject != "All":
        clauses.append("subject = ?")
        params.append(subject)
    if category in TASK_CATEGORIES:
        clauses.append("category = ?")
        params.append(category)
    if status in ("Pending", "In Progress", "Completed"):
        clauses.append("status = ?")
        params.append(status)

    order_map = {
        "Deadline soonest": "due_date ASC, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC",
        "Deadline latest": "due_date DESC, id DESC",
        "Highest priority": "CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END ASC, due_date ASC",
    }
    order_sql = order_map.get(sort_by, order_map["Deadline soonest"])

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM tasks WHERE {' AND '.join(clauses)} ORDER BY {order_sql}",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def create_task(user_id: int, task: TaskCreate) -> Dict[str, Any]:
    now = _now_iso()
    completed_at = now if task.status == "Completed" else None
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO tasks (
                user_id, title, description, subject, category, due_date, priority, status,
                estimated_minutes, completed_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                task.title.strip(),
                task.description.strip(),
                task.subject.strip(),
                task.category,
                task.due_date,
                task.priority,
                task.status,
                task.estimated_minutes,
                completed_at,
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (int(cur.lastrowid),)).fetchone()
    log_activity(user_id, "Added task", f"{task.title.strip()} ({task.subject.strip()})")
    return dict(row)


def update_task(
    user_id: int,
    task_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    subject: Optional[str] = None,
    category: Optional[TaskCategory] = None,
    due_date: Optional[str] = None,
    priority: Optional[TaskPriority] = None,
    status: Optional[TaskStatus] = None,
    estimated_minutes: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
        if not row:
            return None

        next_status = status if status is not None else str(row["status"])
        completed_at = row["completed_at"]
        now = _now_iso()
        if next_status == "Completed" and row["status"] != "Completed":
            completed_at = now
            log_activity(user_id, "Completed task", f"{title or row['title']} ({subject or row['subject']})")
        elif next_status != "Completed" and row["status"] == "Completed":
            completed_at = None
            log_activity(user_id, "Reopened task", f"{title or row['title']}")
        else:
            log_activity(user_id, "Updated task", f"{title or row['title']}")

        conn.execute(
            """
            UPDATE tasks
            SET title = ?, description = ?, subject = ?, category = ?, due_date = ?,
                priority = ?, status = ?, estimated_minutes = ?, completed_at = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                title.strip() if title is not None else row["title"],
                description.strip() if description is not None else row["description"],
                subject.strip() if subject is not None else row["subject"],
                category if category is not None else row["category"],
                due_date if due_date is not None else row["due_date"],
                priority if priority is not None else row["priority"],
                next_status,
                int(estimated_minutes) if estimated_minutes is not None else int(row["estimated_minutes"]),
                completed_at,
                now,
                task_id,
                user_id,
            ),
        )
        updated = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
    return dict(updated)


def delete_task(user_id: int, task_id: int) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT title, subject FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        ).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
    log_activity(user_id, "Deleted task", f"{row['title']} ({row['subject']})")
    return True


def clear_completed_tasks(user_id: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM tasks WHERE user_id = ? AND status = 'Completed'", (user_id,)
        )
        count = cur.rowcount or 0
    if count > 0:
        log_activity(user_id, "Cleared completed tasks", f"Removed {count} tasks")
    return count


def add_study_log(user_id: int, subject: str, minutes: int, log_date: str, note: str = "") -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO study_logs (user_id, subject, minutes, log_date, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, subject.strip(), int(minutes), log_date, note.strip(), _now_iso()),
        )
    log_activity(user_id, "Logged study session", f"{minutes}m on {subject.strip()}")


def seed_sample_data(user_id: int) -> int:
    samples = [
        ("Implement Backpropagation Lab Notebook", "Train a 2-layer NN in PyTorch and plot loss curves.", "Machine Learning", "Lab", 2, "High", "In Progress", 120),
        ("Revise CPU Scheduling & Deadlocks", "Practice Banker's algorithm and Round Robin problems.", "Operating Systems", "Exam", 1, "High", "Pending", 90),
        ("Normalize Hospital ER Schema to BCNF", "Draw FD diagram and write SQL joins for Assignment 4.", "DBMS", "Assignment", -1, "High", "Pending", 75),
        ("Summarize Transformer Self-Attention Paper", "Notes on scaled dot-product attention and positional encoding.", "Generative AI", "Reading", 4, "Medium", "Pending", 60),
        ("Solve Dynamic Programming Problem Set", "0/1 Knapsack, LCS, and Matrix Chain Multiplication.", "Algorithms", "Assignment", 0, "Medium", "Completed", 60),
        ("Read TCP Congestion Control Notes", "Review AIMD, slow start, and fast retransmit.", "Computer Networks", "Reading", 3, "Low", "Completed", 45),
        ("Prepare Mini-Project Architecture Slides", "Document API flow, SQLite schema, and prompt pipeline.", "Generative AI", "Project", 5, "Medium", "In Progress", 90),
        ("Complete B+ Tree Indexing Worksheet", "Trace order-4 tree splits for 12 sequential keys.", "DBMS", "Lab", -2, "Medium", "Completed", 50),
    ]
    now = _now_iso()
    with get_conn() as conn:
        for title, desc, subj, cat, offset, prio, status, est in samples:
            completed_at = _now_iso() if status == "Completed" else None
            conn.execute(
                """
                INSERT INTO tasks (
                    user_id, title, description, subject, category, due_date, priority, status,
                    estimated_minutes, completed_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, title, desc, subj, cat, _date_offset(offset), prio, status, est, completed_at, now, now),
            )
        logs = [
            ("Operating Systems", 95, -6, "Virtual memory paging"),
            ("DBMS", 120, -5, "Indexing and transactions"),
            ("Machine Learning", 140, -4, "Gradient descent derivations"),
            ("Computer Networks", 80, -3, "Subnetting practice"),
            ("Algorithms", 135, -2, "Greedy vs DP"),
            ("Generative AI", 155, -1, "Prompt engineering experiments"),
            ("Algorithms", 60, 0, "Completed DP problem set"),
        ]
        for subj, mins, offset, note in logs:
            conn.execute(
                "INSERT INTO study_logs (user_id, subject, minutes, log_date, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, subj, mins, _date_offset(offset), note, now),
            )
    log_activity(user_id, "Loaded sample data", "Added 8 B.Tech CS tasks and 7-day study logs")
    return len(samples)


def get_dashboard_summary(user_id: int) -> Dict[str, Any]:
    today = date.today().isoformat()
    with get_conn() as conn:
        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        log_rows = conn.execute(
            "SELECT subject, minutes, log_date FROM study_logs WHERE user_id = ?", (user_id,)
        ).fetchall()
        act_rows = conn.execute(
            "SELECT action, detail, created_at FROM activities WHERE user_id = ? ORDER BY id DESC LIMIT 8",
            (user_id,),
        ).fetchall()

    user = _row_to_user(user_row)
    tasks = list_tasks(user_id, sort_by="Deadline soonest")
    total_tasks = len(tasks)
    completed = sum(1 for t in tasks if t["status"] == "Completed")
    in_progress = sum(1 for t in tasks if t["status"] == "In Progress")
    pending = sum(1 for t in tasks if t["status"] == "Pending")
    overdue = sum(1 for t in tasks if t["status"] != "Completed" and t["due_date"] < today)
    completion_rate = round((completed / total_tasks) * 100) if total_tasks > 0 else 0

    today_minutes = sum(int(r["minutes"]) for r in log_rows if str(r["log_date"]) == today)
    goal_minutes = round(user["daily_goal_hours"] * 60)
    remaining_minutes = max(0, goal_minutes - today_minutes)
    goal_pct = min(100, round((today_minutes / goal_minutes) * 100)) if goal_minutes > 0 else 0

    weekly_series = []
    for i in range(-6, 1):
        d_obj = date.today() + timedelta(days=i)
        d_str = d_obj.isoformat()
        mins = sum(int(r["minutes"]) for r in log_rows if str(r["log_date"]) == d_str)
        weekly_series.append(
            {
                "date": d_str,
                "label": "Today" if i == 0 else d_obj.strftime("%a"),
                "minutes": mins,
                "hours": round(mins / 60, 1),
            }
        )

    weekly_hours = sum(d["hours"] for d in weekly_series)
    weekly_goal = max(user["daily_goal_hours"] * 7, 1)
    task_ratio = completed / total_tasks if total_tasks > 0 else 0
    hour_ratio = min(weekly_hours / weekly_goal, 1)
    weekly_prod = 0 if (total_tasks == 0 and weekly_hours == 0) else round((task_ratio * 0.55 + hour_ratio * 0.45) * 100)

    category_breakdown = []
    for cat in TASK_CATEGORIES:
        in_cat = [t for t in tasks if t["category"] == cat]
        done_cat = sum(1 for t in in_cat if t["status"] == "Completed")
        category_breakdown.append(
            {"category": cat, "completed": done_cat, "pending": len(in_cat) - done_cat, "total": len(in_cat)}
        )

    subject_map: Dict[str, Dict[str, Any]] = {}
    for t in tasks:
        entry = subject_map.setdefault(
            t["subject"], {"subject": t["subject"], "total": 0, "completed": 0, "pending": 0, "minutes": 0}
        )
        entry["total"] += 1
        if t["status"] == "Completed":
            entry["completed"] += 1
        else:
            entry["pending"] += 1
    for r in log_rows:
        s = str(r["subject"])
        entry = subject_map.setdefault(
            s, {"subject": s, "total": 0, "completed": 0, "pending": 0, "minutes": 0}
        )
        entry["minutes"] += int(r["minutes"])

    subject_breakdown = [
        {
            "subject": v["subject"],
            "total": v["total"],
            "completed": v["completed"],
            "pending": v["pending"],
            "study_hours": round(v["minutes"] / 60, 1),
        }
        for v in subject_map.values()
    ]
    subject_breakdown.sort(key=lambda x: x["total"] + x["study_hours"], reverse=True)

    tip = {
        "tip": "Review key formulas before sleep — short spaced reviews outperform late-night cramming.",
        "category": "Study Habit",
        "updated_at": today,
        "is_ai_generated": False,
    }
    if user_row["daily_tip_json"]:
        try:
            tip = json.loads(str(user_row["daily_tip_json"]))
        except json.JSONDecodeError:
            pass

    return {
        "user": user,
        "today_date": today,
        "daily_tip": tip,
        "stats": {
            "total_tasks": total_tasks,
            "completed_tasks": completed,
            "pending_tasks": pending + in_progress,
            "in_progress_tasks": in_progress,
            "overdue_tasks": overdue,
            "completion_rate": completion_rate,
            "today_study_minutes": today_minutes,
            "today_study_hours": round(today_minutes / 60, 1),
            "remaining_goal_minutes": remaining_minutes,
            "goal_progress_percent": goal_pct,
            "weekly_productivity_percent": weekly_prod,
        },
        "weekly_series": weekly_series,
        "category_breakdown": category_breakdown,
        "subject_breakdown": subject_breakdown,
        "status_breakdown": [
            {"name": "Completed", "value": completed},
            {"name": "In Progress", "value": in_progress},
            {"name": "Pending", "value": pending},
        ],
        "upcoming_deadlines": [t for t in tasks if t["status"] != "Completed"][:5],
        "recent_activities": [dict(a) for a in act_rows],
        "subjects": sorted({t["subject"] for t in tasks}),
    }


def list_study_plans(user_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM study_plans WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "title": str(r["title"]),
            "input": json.loads(str(r["input_json"])),
            "plan": json.loads(str(r["plan_json"])),
            "created_at": str(r["created_at"]),
        }
        for r in rows
    ]


def save_study_plan(user_id: int, title: str, input_data: Dict[str, Any], plan_data: Dict[str, Any]) -> Dict[str, Any]:
    now = _now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO study_plans (user_id, title, input_json, plan_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, title.strip(), json.dumps(input_data), json.dumps(plan_data), now),
        )
        plan_id = int(cur.lastrowid)
    log_activity(user_id, "Generated study plan", title.strip())
    return {"id": plan_id, "title": title.strip(), "input": input_data, "plan": plan_data, "created_at": now}


def delete_study_plan(user_id: int, plan_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM study_plans WHERE id = ? AND user_id = ?", (plan_id, user_id))


def list_chat_messages(user_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, role, content, created_at FROM chat_messages WHERE user_id = ? ORDER BY id ASC LIMIT 80",
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def add_chat_message(user_id: int, role: str, content: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_messages (user_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (user_id, role, content, _now_iso()),
        )


def clear_chat_messages(user_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM chat_messages WHERE user_id = ?", (user_id,))


init_db()
