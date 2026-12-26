"""SQLite database layer for ZonqAI Blog Researcher.

Stores research sessions, normalized blog records, keywords, competitors,
sources, export logs, and incremental checkpoints for crash/pause recovery.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.core.logging_utils import get_logger
from src.core.models import (
    BlogResearchRecord,
    ContentCalendarEntry,
    ResearchConfig,
    ResearchSession,
    SourceHealthRecord,
    utc_now_iso,
)

logger = get_logger("database")


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL,
    current_stage TEXT NOT NULL,
    progress_percent INTEGER NOT NULL DEFAULT 0,
    config_json TEXT NOT NULL,
    source_health_json TEXT NOT NULL DEFAULT '[]',
    calendar_json TEXT NOT NULL DEFAULT '[]',
    export_paths_json TEXT NOT NULL DEFAULT '[]',
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS blog_records (
    session_id TEXT NOT NULL,
    blog_id TEXT NOT NULL,
    topic TEXT NOT NULL,
    recommended_title TEXT NOT NULL,
    primary_keyword TEXT NOT NULL,
    blog_category TEXT NOT NULL,
    trend_classification TEXT NOT NULL,
    opportunity_score REAL NOT NULL DEFAULT 0.0,
    priority TEXT NOT NULL,
    research_status TEXT NOT NULL,
    record_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (session_id, blog_id),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS keywords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    blog_id TEXT NOT NULL,
    keyword TEXT NOT NULL,
    keyword_type TEXT NOT NULL,
    search_intent TEXT NOT NULL,
    search_volume TEXT NOT NULL,
    search_volume_source TEXT NOT NULL,
    keyword_difficulty TEXT NOT NULL,
    cpc TEXT NOT NULL,
    country TEXT NOT NULL,
    trend_direction TEXT NOT NULL,
    data_retrieval_date TEXT NOT NULL,
    is_estimated INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS competitors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    blog_id TEXT NOT NULL,
    website_name TEXT NOT NULL,
    page_title TEXT NOT NULL,
    page_url TEXT NOT NULL,
    content_type TEXT NOT NULL,
    content_depth TEXT NOT NULL,
    access_status TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    blog_id TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    publication_date TEXT NOT NULL,
    access_date TEXT NOT NULL,
    reliability_assessment TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS export_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    file_path TEXT NOT NULL,
    export_type TEXT NOT NULL DEFAULT 'excel',
    blog_count INTEGER NOT NULL DEFAULT 0,
    exported_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_blog_records_session ON blog_records(session_id);
CREATE INDEX IF NOT EXISTS idx_keywords_session_blog ON keywords(session_id, blog_id);
CREATE INDEX IF NOT EXISTS idx_competitors_session_blog ON competitors(session_id, blog_id);
CREATE INDEX IF NOT EXISTS idx_sources_session_blog ON sources(session_id, blog_id);
"""


class ResearchDatabase:
    """Thread-safe SQLite manager with auto-checkpointing and backup support."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()
        logger.info("SQLite database initialized at %s", self.db_path)

    def save_session(self, session: ResearchSession) -> None:
        """Persist full session metadata and all attached blog records atomically."""
        session.updated_at = utc_now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (
                    session_id, name, created_at, updated_at, status,
                    current_stage, progress_percent, config_json,
                    source_health_json, calendar_json, export_paths_json, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    name=excluded.name,
                    updated_at=excluded.updated_at,
                    status=excluded.status,
                    current_stage=excluded.current_stage,
                    progress_percent=excluded.progress_percent,
                    config_json=excluded.config_json,
                    source_health_json=excluded.source_health_json,
                    calendar_json=excluded.calendar_json,
                    export_paths_json=excluded.export_paths_json,
                    metadata_json=excluded.metadata_json
                """,
                (
                    session.session_id,
                    session.name,
                    session.created_at,
                    session.updated_at,
                    session.status,
                    session.current_stage,
                    session.progress_percent,
                    session.config.model_dump_json(),
                    json.dumps([s.model_dump() for s in session.source_health]),
                    json.dumps([c.model_dump() for c in session.calendar]),
                    json.dumps(session.export_paths),
                    json.dumps(session.metadata),
                ),
            )
            for blog in session.blogs:
                self._upsert_blog_conn(conn, session.session_id, blog)
            conn.commit()

    def save_blog_record(self, session_id: str, blog: BlogResearchRecord) -> None:
        """Incrementally checkpoint a single blog record during live research."""
        with self._lock, self._connect() as conn:
            self._upsert_blog_conn(conn, session_id, blog)
            conn.execute(
                "UPDATE sessions SET updated_at = ? WHERE session_id = ?",
                (utc_now_iso(), session_id),
            )
            conn.commit()

    def _upsert_blog_conn(
        self, conn: sqlite3.Connection, session_id: str, blog: BlogResearchRecord
    ) -> None:
        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO blog_records (
                session_id, blog_id, topic, recommended_title, primary_keyword,
                blog_category, trend_classification, opportunity_score, priority,
                research_status, record_json, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id, blog_id) DO UPDATE SET
                topic=excluded.topic,
                recommended_title=excluded.recommended_title,
                primary_keyword=excluded.primary_keyword,
                blog_category=excluded.blog_category,
                trend_classification=excluded.trend_classification,
                opportunity_score=excluded.opportunity_score,
                priority=excluded.priority,
                research_status=excluded.research_status,
                record_json=excluded.record_json,
                updated_at=excluded.updated_at
            """,
            (
                session_id,
                blog.blog_id,
                blog.topic,
                blog.recommended_title,
                blog.primary_keyword,
                blog.blog_category,
                blog.trend_classification,
                blog.opportunity_score.total_score,
                blog.priority,
                blog.research_status,
                blog.model_dump_json(),
                now,
            ),
        )

        # Refresh relational index tables for querying/reporting
        conn.execute(
            "DELETE FROM keywords WHERE session_id = ? AND blog_id = ?",
            (session_id, blog.blog_id),
        )
        conn.executemany(
            """
            INSERT INTO keywords (
                session_id, blog_id, keyword, keyword_type, search_intent,
                search_volume, search_volume_source, keyword_difficulty, cpc,
                country, trend_direction, data_retrieval_date, is_estimated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    session_id,
                    blog.blog_id,
                    kw.keyword,
                    kw.keyword_type,
                    kw.search_intent,
                    kw.search_volume,
                    kw.search_volume_source,
                    kw.keyword_difficulty,
                    kw.cpc,
                    kw.country,
                    kw.trend_direction,
                    kw.data_retrieval_date,
                    1 if kw.is_estimated else 0,
                )
                for kw in blog.keywords
            ],
        )

        conn.execute(
            "DELETE FROM competitors WHERE session_id = ? AND blog_id = ?",
            (session_id, blog.blog_id),
        )
        conn.executemany(
            """
            INSERT INTO competitors (
                session_id, blog_id, website_name, page_title, page_url,
                content_type, content_depth, access_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    session_id,
                    blog.blog_id,
                    comp.website_name,
                    comp.page_title,
                    comp.page_url,
                    comp.content_type,
                    comp.content_depth,
                    comp.access_status,
                )
                for comp in blog.competitors
            ],
        )

        conn.execute(
            "DELETE FROM sources WHERE session_id = ? AND blog_id = ?",
            (session_id, blog.blog_id),
        )
        conn.executemany(
            """
            INSERT INTO sources (
                session_id, blog_id, source_name, source_url, source_type,
                publication_date, access_date, reliability_assessment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    session_id,
                    blog.blog_id,
                    src.source_name,
                    src.source_url,
                    src.source_type,
                    src.publication_date,
                    src.access_date,
                    src.reliability_assessment,
                )
                for src in blog.sources
            ],
        )

    def load_session(self, session_id: str) -> ResearchSession | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if not row:
                return None

            blog_rows = conn.execute(
                "SELECT record_json FROM blog_records WHERE session_id = ? ORDER BY blog_id ASC",
                (session_id,),
            ).fetchall()

            blogs = [BlogResearchRecord.model_validate_json(r["record_json"]) for r in blog_rows]
            source_health = [
                SourceHealthRecord.model_validate(item)
                for item in json.loads(row["source_health_json"])
            ]
            calendar = [
                ContentCalendarEntry.model_validate(item)
                for item in json.loads(row["calendar_json"])
            ]

            return ResearchSession(
                session_id=row["session_id"],
                name=row["name"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                status=row["status"],
                current_stage=row["current_stage"],
                progress_percent=row["progress_percent"],
                config=ResearchConfig.model_validate_json(row["config_json"]),
                source_health=source_health,
                blogs=blogs,
                calendar=calendar,
                export_paths=json.loads(row["export_paths_json"]),
                metadata=json.loads(row["metadata_json"]),
            )

    def list_sessions(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    s.session_id,
                    s.name,
                    s.created_at,
                    s.updated_at,
                    s.status,
                    s.current_stage,
                    s.progress_percent,
                    s.config_json,
                    s.export_paths_json,
                    COUNT(b.blog_id) AS blog_count,
                    SUM(CASE WHEN b.opportunity_score >= 80 THEN 1 ELSE 0 END) AS high_priority_count,
                    AVG(b.opportunity_score) AS avg_score
                FROM sessions s
                LEFT JOIN blog_records b ON s.session_id = b.session_id
                GROUP BY s.session_id
                ORDER BY s.updated_at DESC
                """
            ).fetchall()
            results: list[dict[str, Any]] = []
            for r in rows:
                cfg = json.loads(r["config_json"])
                results.append(
                    {
                        "session_id": r["session_id"],
                        "name": r["name"],
                        "created_at": r["created_at"],
                        "updated_at": r["updated_at"],
                        "status": r["status"],
                        "current_stage": r["current_stage"],
                        "progress_percent": r["progress_percent"],
                        "niche": cfg.get("custom_niche") or cfg.get("niche", ""),
                        "country": cfg.get("target_country", ""),
                        "mode": cfg.get("mode", "both"),
                        "blog_count": r["blog_count"] or 0,
                        "high_priority_count": r["high_priority_count"] or 0,
                        "avg_score": round(float(r["avg_score"] or 0.0), 1),
                        "export_paths": json.loads(r["export_paths_json"]),
                    }
                )
            return results

    def delete_session(self, session_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()

    def record_export(
        self, session_id: str, file_path: str, blog_count: int, export_type: str = "excel"
    ) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO export_history (session_id, file_path, export_type, blog_count, exported_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, file_path, export_type, blog_count, utc_now_iso()),
            )
            row = conn.execute(
                "SELECT export_paths_json FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if row:
                paths = json.loads(row["export_paths_json"])
                if file_path not in paths:
                    paths.append(file_path)
                    conn.execute(
                        "UPDATE sessions SET export_paths_json = ?, updated_at = ? WHERE session_id = ?",
                        (json.dumps(paths), utc_now_iso(), session_id),
                    )
            conn.commit()

    def list_recent_exports(self, limit: int = 10) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT e.id, e.session_id, s.name AS session_name, e.file_path,
                       e.export_type, e.blog_count, e.exported_at
                FROM export_history e
                LEFT JOIN sessions s ON e.session_id = s.session_id
                ORDER BY e.exported_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_dashboard_stats(self) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            total_sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            total_blogs = conn.execute("SELECT COUNT(*) FROM blog_records").fetchone()[0]
            high_priority = conn.execute(
                "SELECT COUNT(*) FROM blog_records WHERE opportunity_score >= 80"
            ).fetchone()[0]
            total_keywords = conn.execute("SELECT COUNT(*) FROM keywords").fetchone()[0]
            total_exports = conn.execute("SELECT COUNT(*) FROM export_history").fetchone()[0]
            latest = conn.execute(
                "SELECT session_id, name, status, updated_at, progress_percent FROM sessions ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
            return {
                "total_sessions": total_sessions,
                "total_blogs": total_blogs,
                "high_priority_opportunities": high_priority,
                "total_keywords": total_keywords,
                "total_exports": total_exports,
                "latest_session": dict(latest) if latest else None,
            }

    def backup_database(self, backup_dir: Path) -> Path:
        """Create a consistent timestamped SQLite backup."""
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"zonqai_research_backup_{stamp}.db"
        with self._lock:
            src_conn = self._connect()
            dst_conn = sqlite3.connect(str(backup_path))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
        logger.info("Database backed up to %s", backup_path)
        return backup_path

    def restore_database(self, backup_file: Path) -> None:
        """Restore database atomically from a verified backup file (WAL-safe)."""
        if not backup_file.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")
        with self._lock:
            src_conn = sqlite3.connect(str(backup_file))
            dst_conn = self._connect()
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
        logger.info("Database restored from %s", backup_file)
