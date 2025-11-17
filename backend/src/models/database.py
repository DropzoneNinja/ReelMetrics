"""Database schema and connection management for Media Stats Monitor.

This module handles SQLite database initialization, schema creation,
and connection management using context managers for thread safety.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Generator, List, Optional, Union


class Database:
    """Thread-safe SQLite database manager."""

    def __init__(self, db_path: Union[str, Path]) -> None:
        """Initialize database manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.lock = Lock()

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Get thread-safe database connection.

        Yields:
            sqlite3.Connection: Database connection with row factory enabled

        Raises:
            sqlite3.Error: If database operation fails
        """
        with self.lock:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row  # Enable dict-like access
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def init_schema(self) -> None:
        """Initialize database schema with all tables and indexes.

        Creates:
            - download_metrics table with timestamp index
            - disk_metrics table with composite index
            - library_stats table with timestamp index
            - config table for persistent configuration

        Raises:
            sqlite3.Error: If schema creation fails
        """
        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Enable foreign keys and WAL mode for better concurrency
            cursor.execute("PRAGMA foreign_keys = ON;")
            cursor.execute("PRAGMA journal_mode = WAL;")

            # Create download_metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS download_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    speed_bytes_per_sec INTEGER NOT NULL,
                    queue_size INTEGER NOT NULL,
                    queue_size_bytes INTEGER NOT NULL,
                    time_left_seconds INTEGER,
                    status TEXT NOT NULL,
                    connection_status TEXT NOT NULL
                );
            """)

            # Create index for download_metrics
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_download_timestamp
                ON download_metrics(timestamp DESC);
            """)

            # Create disk_metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS disk_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    volume_path TEXT NOT NULL,
                    total_bytes INTEGER NOT NULL,
                    used_bytes INTEGER NOT NULL,
                    available_bytes INTEGER NOT NULL,
                    percent_used REAL NOT NULL
                );
            """)

            # Create composite index for disk_metrics
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_disk_timestamp_volume
                ON disk_metrics(timestamp DESC, volume_path);
            """)

            # Create library_stats table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS library_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    movie_count INTEGER NOT NULL,
                    series_count INTEGER NOT NULL,
                    episode_count INTEGER NOT NULL,
                    connection_status TEXT NOT NULL,
                    last_scan_time DATETIME
                );
            """)

            # Create index for library_stats
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_library_timestamp
                ON library_stats(timestamp DESC);
            """)

            # Create config table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at DATETIME NOT NULL
                );
            """)

            conn.commit()

    def insert_download_metric(
        self,
        timestamp: str,
        speed_bytes_per_sec: int,
        queue_size: int,
        queue_size_bytes: int,
        time_left_seconds: Optional[int],
        status: str,
        connection_status: str
    ) -> None:
        """Insert a download metric record.

        Args:
            timestamp: ISO 8601 timestamp
            speed_bytes_per_sec: Download speed in bytes/second
            queue_size: Number of items in queue
            queue_size_bytes: Total queue size in bytes
            time_left_seconds: Estimated time remaining (seconds)
            status: Download status (Downloading/Idle/Paused/Error)
            connection_status: Connection status (Connected/Unreachable/AuthError)

        Raises:
            sqlite3.Error: If insert fails
        """
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO download_metrics (
                    timestamp, speed_bytes_per_sec, queue_size,
                    queue_size_bytes, time_left_seconds, status, connection_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                timestamp, speed_bytes_per_sec, queue_size,
                queue_size_bytes, time_left_seconds, status, connection_status
            ))

    def get_latest_download_metric(self) -> Optional[Dict[str, Any]]:
        """Get the most recent download metric.

        Returns:
            Optional[Dict[str, Any]]: Latest download metric as dict, or None if no data exists

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    timestamp, speed_bytes_per_sec, queue_size,
                    queue_size_bytes, time_left_seconds, status, connection_status
                FROM download_metrics
                ORDER BY timestamp DESC
                LIMIT 1
            """)
            row = cursor.fetchone()

            if row is None:
                return None

            return {
                "timestamp": row["timestamp"],
                "speed_bytes_per_sec": row["speed_bytes_per_sec"],
                "queue_size": row["queue_size"],
                "queue_size_bytes": row["queue_size_bytes"],
                "time_left_seconds": row["time_left_seconds"],
                "status": row["status"],
                "connection_status": row["connection_status"]
            }

    def insert_disk_metric(
        self,
        timestamp: str,
        volume_path: str,
        total_bytes: int,
        used_bytes: int,
        available_bytes: int,
        percent_used: float
    ) -> None:
        """Insert a disk metric record.

        Args:
            timestamp: ISO 8601 timestamp
            volume_path: Mount point path
            total_bytes: Total volume capacity in bytes
            used_bytes: Used space in bytes
            available_bytes: Available space in bytes
            percent_used: Usage percentage (0-100)

        Raises:
            sqlite3.Error: If insert fails
        """
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO disk_metrics (
                    timestamp, volume_path, total_bytes,
                    used_bytes, available_bytes, percent_used
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                timestamp, volume_path, total_bytes,
                used_bytes, available_bytes, percent_used
            ))

    def get_latest_disk_metrics(self) -> List[Dict[str, Any]]:
        """Get the most recent disk metrics for all monitored volumes.

        Returns a list of disk metrics, one per volume, using the latest
        timestamp for each volume.

        Returns:
            List[Dict[str, Any]]: Latest disk metrics for all volumes

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    d1.timestamp,
                    d1.volume_path,
                    d1.total_bytes,
                    d1.used_bytes,
                    d1.available_bytes,
                    d1.percent_used
                FROM disk_metrics d1
                INNER JOIN (
                    SELECT volume_path, MAX(timestamp) as max_timestamp
                    FROM disk_metrics
                    GROUP BY volume_path
                ) d2 ON d1.volume_path = d2.volume_path
                    AND d1.timestamp = d2.max_timestamp
                ORDER BY d1.volume_path
            """)
            rows = cursor.fetchall()

            return [
                {
                    "timestamp": row["timestamp"],
                    "volume_path": row["volume_path"],
                    "total_bytes": row["total_bytes"],
                    "used_bytes": row["used_bytes"],
                    "available_bytes": row["available_bytes"],
                    "percent_used": row["percent_used"]
                }
                for row in rows
            ]

    def insert_library_metric(
        self,
        timestamp: str,
        movie_count: int,
        series_count: int,
        episode_count: int,
        connection_status: str,
        last_scan_time: Optional[str] = None
    ) -> None:
        """Insert a library statistics record.

        Args:
            timestamp: ISO 8601 timestamp
            movie_count: Total movies in library
            series_count: Total TV series in library
            episode_count: Total episodes in library
            connection_status: Jellyfin connection status
            last_scan_time: Last library scan timestamp from Jellyfin

        Raises:
            sqlite3.Error: If insert fails
        """
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO library_stats (
                    timestamp, movie_count, series_count,
                    episode_count, connection_status, last_scan_time
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                timestamp, movie_count, series_count,
                episode_count, connection_status, last_scan_time
            ))

    def get_latest_library_metric(self) -> Optional[Dict[str, Any]]:
        """Get the most recent library statistics.

        Returns:
            Optional[Dict[str, Any]]: Latest library metrics as dict, or None if no data exists

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    timestamp, movie_count, series_count,
                    episode_count, connection_status, last_scan_time
                FROM library_stats
                ORDER BY timestamp DESC
                LIMIT 1
            """)
            row = cursor.fetchone()

            if row is None:
                return None

            return {
                "timestamp": row["timestamp"],
                "movie_count": row["movie_count"],
                "series_count": row["series_count"],
                "episode_count": row["episode_count"],
                "connection_status": row["connection_status"],
                "last_scan_time": row["last_scan_time"]
            }

    def get_download_metrics_history(
        self,
        start_time: str,
        end_time: str,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get download metrics within a time range.

        Args:
            start_time: ISO 8601 start timestamp
            end_time: ISO 8601 end timestamp
            limit: Maximum number of records to return (default: 1000)

        Returns:
            List[Dict[str, Any]]: Download metrics ordered by timestamp

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    timestamp, speed_bytes_per_sec, queue_size,
                    queue_size_bytes, time_left_seconds, status, connection_status
                FROM download_metrics
                WHERE timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
                LIMIT ?
            """, (start_time, end_time, limit))
            rows = cursor.fetchall()

            return [
                {
                    "timestamp": row["timestamp"],
                    "speed_bytes_per_sec": row["speed_bytes_per_sec"],
                    "queue_size": row["queue_size"],
                    "queue_size_bytes": row["queue_size_bytes"],
                    "time_left_seconds": row["time_left_seconds"],
                    "status": row["status"],
                    "connection_status": row["connection_status"]
                }
                for row in rows
            ]

    def get_disk_metrics_history(
        self,
        start_time: str,
        end_time: str,
        volume_path: Optional[str] = None,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get disk metrics within a time range.

        Args:
            start_time: ISO 8601 start timestamp
            end_time: ISO 8601 end timestamp
            volume_path: Optional filter for specific volume
            limit: Maximum number of records to return (default: 1000)

        Returns:
            List[Dict[str, Any]]: Disk metrics ordered by timestamp

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            if volume_path:
                cursor = conn.execute("""
                    SELECT
                        timestamp, volume_path, total_bytes,
                        used_bytes, available_bytes, percent_used
                    FROM disk_metrics
                    WHERE timestamp BETWEEN ? AND ? AND volume_path = ?
                    ORDER BY timestamp ASC
                    LIMIT ?
                """, (start_time, end_time, volume_path, limit))
            else:
                cursor = conn.execute("""
                    SELECT
                        timestamp, volume_path, total_bytes,
                        used_bytes, available_bytes, percent_used
                    FROM disk_metrics
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp ASC, volume_path ASC
                    LIMIT ?
                """, (start_time, end_time, limit))

            rows = cursor.fetchall()

            return [
                {
                    "timestamp": row["timestamp"],
                    "volume_path": row["volume_path"],
                    "total_bytes": row["total_bytes"],
                    "used_bytes": row["used_bytes"],
                    "available_bytes": row["available_bytes"],
                    "percent_used": row["percent_used"]
                }
                for row in rows
            ]

    def get_library_metrics_history(
        self,
        start_time: str,
        end_time: str,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get library metrics within a time range.

        Args:
            start_time: ISO 8601 start timestamp
            end_time: ISO 8601 end timestamp
            limit: Maximum number of records to return (default: 1000)

        Returns:
            List[Dict[str, Any]]: Library metrics ordered by timestamp

        Raises:
            sqlite3.Error: If query fails
        """
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    timestamp, movie_count, series_count,
                    episode_count, connection_status, last_scan_time
                FROM library_stats
                WHERE timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
                LIMIT ?
            """, (start_time, end_time, limit))
            rows = cursor.fetchall()

            return [
                {
                    "timestamp": row["timestamp"],
                    "movie_count": row["movie_count"],
                    "series_count": row["series_count"],
                    "episode_count": row["episode_count"],
                    "connection_status": row["connection_status"],
                    "last_scan_time": row["last_scan_time"]
                }
                for row in rows
            ]

    def delete_old_metrics(self, cutoff_time: str) -> Dict[str, int]:
        """Delete metrics older than the specified cutoff time.

        Args:
            cutoff_time: ISO 8601 timestamp - delete records older than this

        Returns:
            Dict with counts of deleted records per table

        Raises:
            sqlite3.Error: If deletion fails
        """
        with self.get_connection() as conn:
            # Delete old download metrics
            cursor = conn.execute("""
                DELETE FROM download_metrics
                WHERE timestamp < ?
            """, (cutoff_time,))
            download_deleted = cursor.rowcount

            # Delete old disk metrics
            cursor = conn.execute("""
                DELETE FROM disk_metrics
                WHERE timestamp < ?
            """, (cutoff_time,))
            disk_deleted = cursor.rowcount

            # Delete old library metrics
            cursor = conn.execute("""
                DELETE FROM library_stats
                WHERE timestamp < ?
            """, (cutoff_time,))
            library_deleted = cursor.rowcount

            conn.commit()

            return {
                "download_metrics": download_deleted,
                "disk_metrics": disk_deleted,
                "library_stats": library_deleted,
                "total": download_deleted + disk_deleted + library_deleted
            }


def init_database(db_path: Union[str, Path] = "data/metrics.db") -> None:
    """Initialize database schema (CLI entry point).

    Args:
        db_path: Path to database file (default: data/metrics.db)
    """
    db = Database(db_path)
    db.init_schema()
    print(f"✓ Database initialized successfully at {db_path}")


if __name__ == "__main__":
    # Allow running as: python -m backend.src.models.database init
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "init":
        db_path = sys.argv[2] if len(sys.argv) > 2 else "data/metrics.db"
        init_database(db_path)
    else:
        print("Usage: python -m backend.src.models.database init [db_path]")
        sys.exit(1)
