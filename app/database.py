import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .config import get_settings


def get_db_connection() -> sqlite3.Connection:
    settings = get_settings()
    db_path = Path(settings.database_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_cursor() -> Iterator[sqlite3.Connection]:
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with db_cursor() as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
            '''
        )
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            )
            '''
        )


def fetch_all_users() -> list[sqlite3.Row]:
    with db_cursor() as conn:
        rows = conn.execute('SELECT id, username, password FROM users').fetchall()
    return rows


def get_user_by_username(username: str):
    with db_cursor() as conn:
        row = conn.execute(
            'SELECT id, username, password FROM users WHERE username = ?',
            (username,),
        ).fetchone()
    return row


def create_user(username: str, hashed_password: str) -> None:
    with db_cursor() as conn:
        conn.execute(
            'INSERT INTO users (username, password) VALUES (?, ?)',
            (username, hashed_password),
        )


def create_todo(title: str, description: str):
    with db_cursor() as conn:
        cursor = conn.execute(
            'INSERT INTO todos (title, description, completed) VALUES (?, ?, ?)',
            (title, description, 0),
        )
        todo_id = cursor.lastrowid
        row = conn.execute(
            'SELECT id, title, description, completed FROM todos WHERE id = ?',
            (todo_id,),
        ).fetchone()
    return row


def get_todo(todo_id: int):
    with db_cursor() as conn:
        row = conn.execute(
            'SELECT id, title, description, completed FROM todos WHERE id = ?',
            (todo_id,),
        ).fetchone()
    return row


def list_todos() -> list[sqlite3.Row]:
    with db_cursor() as conn:
        rows = conn.execute(
            'SELECT id, title, description, completed FROM todos ORDER BY id'
        ).fetchall()
    return rows


def update_todo(todo_id: int, title: str, description: str, completed: bool):
    with db_cursor() as conn:
        conn.execute(
            'UPDATE todos SET title = ?, description = ?, completed = ? WHERE id = ?',
            (title, description, int(completed), todo_id),
        )
        row = conn.execute(
            'SELECT id, title, description, completed FROM todos WHERE id = ?',
            (todo_id,),
        ).fetchone()
    return row


def delete_todo(todo_id: int) -> bool:
    with db_cursor() as conn:
        cursor = conn.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
    return cursor.rowcount > 0
