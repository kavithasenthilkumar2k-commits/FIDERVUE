import json
import sqlite3
from pathlib import Path
from typing import Any

from app.core.config import settings


def get_db_path() -> Path:
    return Path(settings.sqlite_path)


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                usual_city TEXT NOT NULL,
                trusted_device_id TEXT NOT NULL,
                daily_transfer_limit REAL NOT NULL,
                average_transfer_amount REAL NOT NULL,
                account_status TEXT NOT NULL DEFAULT 'ACTIVE'
            );

            CREATE TABLE IF NOT EXISTS beneficiaries (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                bank TEXT NOT NULL,
                account_hint TEXT NOT NULL,
                risk_tag TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                beneficiary_id TEXT NOT NULL,
                amount REAL NOT NULL,
                channel TEXT NOT NULL,
                device_id TEXT NOT NULL,
                ip_city TEXT NOT NULL,
                hour_of_day INTEGER NOT NULL,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL,
                risk_result_json TEXT,
                status TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(beneficiary_id) REFERENCES beneficiaries(id)
            );

            CREATE TABLE IF NOT EXISTS otp_challenges (
                transaction_id TEXT PRIMARY KEY,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                verified INTEGER NOT NULL DEFAULT 0
            );
            """
        )

        # Add account_status to an existing database
        # that was created before this field existed.
        try:
            conn.execute(
                """
                ALTER TABLE users
                ADD COLUMN account_status TEXT NOT NULL DEFAULT 'ACTIVE'
                """
            )
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc).lower():
                raise


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None

    return {key: row[key] for key in row.keys()}


def json_dumps(value: Any) -> str:
    return json.dumps(
        value,
        separators=(",", ":"),
        default=str,
    )


def json_loads(value: str | None) -> Any:
    if not value:
        return None

    return json.loads(value)