from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import os
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

DB_PATH = os.getenv("DATABASE_PATH", "automation.db")
SERVICE_NAME = os.getenv("SERVICE_NAME", "Internal Automation API")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("internal-automation-api")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True) if Path(DB_PATH).parent != Path(".") else None
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '', owner TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS team_updates (
            id INTEGER PRIMARY KEY AUTOINCREMENT, author TEXT NOT NULL,
            message TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL,
            name TEXT NOT NULL, details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        """)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    logger.info("Starting %s", SERVICE_NAME)
    yield
    logger.info("Stopping %s", SERVICE_NAME)


app = FastAPI(title=SERVICE_NAME, description="Reusable REST API for internal task tracking, team updates, and operational records.", version="1.0.0", lifespan=lifespan)


def now():
    return datetime.now(timezone.utc).isoformat()


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    owner: str = Field(default="", max_length=80)


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    owner: Optional[str] = Field(default=None, max_length=80)
    status: Optional[str] = Field(default=None, pattern="^(pending|in_progress|completed)$")


class TeamUpdateCreate(BaseModel):
    author: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=1000)


class RecordCreate(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    details: str = Field(default="", max_length=2000)


@app.get("/", tags=["General"])
def root():
    return {"service": SERVICE_NAME, "message": "Internal workflow API is running", "docs": "/docs"}


@app.get("/health", tags=["General"])
def health():
    return {"status": "healthy", "database": "sqlite"}


@app.post("/tasks", tags=["Task Tracking"], status_code=201)
def create_task(payload: TaskCreate):
    with connect() as conn:
        cur = conn.execute("INSERT INTO tasks(title, description, owner, status, created_at) VALUES (?, ?, ?, ?, ?)",
                           (payload.title, payload.description, payload.owner, "pending", now()))
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone()
    logger.info("Created task id=%s", row["id"])
    return dict(row)


@app.get("/tasks", tags=["Task Tracking"])
def list_tasks(status: Optional[str] = Query(default=None, pattern="^(pending|in_progress|completed)$")):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM tasks WHERE status=? ORDER BY id DESC", (status,)).fetchall() if status else conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


@app.get("/tasks/{task_id}", tags=["Task Tracking"])
def get_task(task_id: int):
    with connect() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    return dict(row)


@app.patch("/tasks/{task_id}", tags=["Task Tracking"])
def update_task(task_id: int, payload: TaskUpdate):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")
    with connect() as conn:
        existing = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Task not found")
        query = ", ".join(f"{key}=?" for key in changes)
        conn.execute(f"UPDATE tasks SET {query} WHERE id=?", (*changes.values(), task_id))
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    logger.info("Updated task id=%s", task_id)
    return dict(row)


@app.delete("/tasks/{task_id}", tags=["Task Tracking"], status_code=204)
def delete_task(task_id: int):
    with connect() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    logger.info("Deleted task id=%s", task_id)


@app.post("/updates", tags=["Team Updates"], status_code=201)
def create_update(payload: TeamUpdateCreate):
    with connect() as conn:
        cur = conn.execute("INSERT INTO team_updates(author, message, created_at) VALUES (?, ?, ?)", (payload.author, payload.message, now()))
        row = conn.execute("SELECT * FROM team_updates WHERE id=?", (cur.lastrowid,)).fetchone()
    logger.info("Added team update id=%s", row["id"])
    return dict(row)


@app.get("/updates", tags=["Team Updates"])
def list_updates():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM team_updates ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


@app.post("/records", tags=["Operational Records"], status_code=201)
def create_record(payload: RecordCreate):
    with connect() as conn:
        cur = conn.execute("INSERT INTO records(category, name, details, created_at) VALUES (?, ?, ?, ?)", (payload.category, payload.name, payload.details, now()))
        row = conn.execute("SELECT * FROM records WHERE id=?", (cur.lastrowid,)).fetchone()
    logger.info("Created operational record id=%s", row["id"])
    return dict(row)


@app.get("/records", tags=["Operational Records"])
def list_records(category: Optional[str] = None):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM records WHERE category=? ORDER BY id DESC", (category,)).fetchall() if category else conn.execute("SELECT * FROM records ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]
