"""MySQL helpers. Every route uses query() and execute() from here."""
import os
import mysql.connector
from config import Config


def _connect(with_db=True):
    params = dict(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset="utf8mb4",
    )
    if with_db:
        params["database"] = Config.DB_NAME
    return mysql.connector.connect(**params)


def query(sql, params=(), one=False):
    """Run a SELECT. Returns a list of dicts, or one dict (or None) if one=True."""
    conn = _connect()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        if one:
            return rows[0] if rows else None
        return rows
    finally:
        conn.close()


def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE. Returns the new row id (for INSERT)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _ensure_column(cur, table, column, definition):
    """Adds a column to an older database that was created before this feature existed."""
    cur.execute(
        "SELECT COUNT(*) FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s",
        (Config.DB_NAME, table, column),
    )
    if cur.fetchall()[0][0] == 0:
        cur.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}")


def init_db():
    """Create the database and tables if they do not exist yet."""
    conn = _connect(with_db=False)
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cur.execute(f"USE `{Config.DB_NAME}`")
        path = os.path.join(os.path.dirname(__file__), "schema.sql")
        with open(path, encoding="utf-8") as f:
            schema = f.read()
        for statement in schema.split(";"):
            if statement.strip():
                cur.execute(statement)
        _ensure_column(cur, "notes", "user_id", "INT NULL")
        _ensure_column(cur, "notes", "slides", "LONGTEXT NULL")
        conn.commit()
    finally:
        conn.close()
