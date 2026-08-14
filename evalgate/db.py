import sqlite3
import os
from evalgate.models import SuiteResult

class DBLogger:
    """Simple SQLite database logger for recording EvalGate test runs."""
    def __init__(self, db_path: str = "artifacts/evalgate.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Execute standard SQL CREATE TABLE query."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    total_tests INTEGER,
                    passed_tests INTEGER,
                    failed_tests INTEGER,
                    elapsed_ms REAL,
                    status TEXT
                );
            """)
            conn.commit()

    def log_suite_run(self, result: SuiteResult):
        """Execute standard SQL INSERT query."""
        status_str = "PASS" if result.passed else "FAIL"
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO test_runs (total_tests, passed_tests, failed_tests, elapsed_ms, status)
                VALUES (?, ?, ?, ?, ?);
            """, (result.total_tests, result.passed_tests, result.failed_tests, result.elapsed_ms, status_str))
            conn.commit()

    def fetch_recent_runs(self, limit: int = 5) -> list:
        """Execute standard SQL SELECT query."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, total_tests, passed_tests, status, elapsed_ms 
                FROM test_runs 
                ORDER BY id DESC 
                LIMIT ?;
            """, (limit,))
            return cursor.fetchall()
