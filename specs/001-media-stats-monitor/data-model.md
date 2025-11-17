# Data Model: Media Stats Monitor

**Date**: 2025-11-17
**Feature**: 001-media-stats-monitor

## Overview

This document defines the data model for the Media Stats Monitor application. All data is stored in a single SQLite database file (`metrics.db`) with automatic 30-day retention policy.

---

## Database Schema

### 1. Download Metrics (`download_metrics`)

**Purpose**: Stores SABNZBD download speed and queue status snapshots.

**Collection Frequency**: Every 30 seconds

**Retention**: 30 days (automatic purge)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique metric ID |
| `timestamp` | DATETIME | NOT NULL, INDEX | Collection timestamp (UTC) |
| `speed_bytes_per_sec` | INTEGER | NOT NULL | Download speed in bytes/second |
| `queue_size` | INTEGER | NOT NULL | Number of items in queue |
| `queue_size_bytes` | INTEGER | NOT NULL | Total size of queued downloads in bytes |
| `time_left_seconds` | INTEGER | NULL | Estimated completion time in seconds (NULL if idle) |
| `status` | TEXT | NOT NULL | Queue status: 'Downloading', 'Idle', 'Paused', 'Error' |
| `connection_status` | TEXT | NOT NULL | SABNZBD connection: 'Connected', 'Unreachable', 'AuthError' |

**Indexes:**
```sql
CREATE INDEX idx_download_timestamp ON download_metrics(timestamp DESC);
```

**Sample Row:**
```json
{
  "id": 1234,
  "timestamp": "2025-11-17 14:30:00",
  "speed_bytes_per_sec": 13650000,
  "queue_size": 3,
  "queue_size_bytes": 10737418240,
  "time_left_seconds": 1004,
  "status": "Downloading",
  "connection_status": "Connected"
}
```

---

### 2. Disk Metrics (`disk_metrics`)

**Purpose**: Stores disk utilization snapshots for monitored volumes.

**Collection Frequency**: Every 5 minutes

**Retention**: 30 days (automatic purge)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique metric ID |
| `timestamp` | DATETIME | NOT NULL, INDEX | Collection timestamp (UTC) |
| `volume_path` | TEXT | NOT NULL | Mount point/path being monitored |
| `total_bytes` | INTEGER | NOT NULL | Total volume capacity in bytes |
| `used_bytes` | INTEGER | NOT NULL | Used space in bytes |
| `available_bytes` | INTEGER | NOT NULL | Available space in bytes |
| `percent_used` | REAL | NOT NULL | Usage percentage (0-100) |

**Indexes:**
```sql
CREATE INDEX idx_disk_timestamp_volume ON disk_metrics(timestamp DESC, volume_path);
```

**Sample Row:**
```json
{
  "id": 5678,
  "timestamp": "2025-11-17 14:30:00",
  "volume_path": "/mnt/media",
  "total_bytes": 2000398934016,
  "used_bytes": 1600319147213,
  "available_bytes": 400079786803,
  "percent_used": 80.0
}
```

---

### 3. Media Library Statistics (`library_stats`)

**Purpose**: Stores Jellyfin media library counts (movies, series, episodes).

**Collection Frequency**: Every 5 minutes

**Retention**: 30 days (automatic purge)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique stat ID |
| `timestamp` | DATETIME | NOT NULL, INDEX | Collection timestamp (UTC) |
| `movie_count` | INTEGER | NOT NULL | Total movies in library |
| `series_count` | INTEGER | NOT NULL | Total TV series in library |
| `episode_count` | INTEGER | NOT NULL | Total episodes in library |
| `connection_status` | TEXT | NOT NULL | Jellyfin connection: 'Connected', 'Unreachable', 'AuthError' |
| `last_scan_time` | DATETIME | NULL | Last library scan time from Jellyfin (if available) |

**Indexes:**
```sql
CREATE INDEX idx_library_timestamp ON library_stats(timestamp DESC);
```

**Sample Row:**
```json
{
  "id": 9012,
  "timestamp": "2025-11-17 14:30:00",
  "movie_count": 1247,
  "series_count": 48,
  "episode_count": 3456,
  "connection_status": "Connected",
  "last_scan_time": "2025-11-17 13:45:00"
}
```

---

### 4. Configuration (`config`)

**Purpose**: Stores application configuration (API endpoints, credentials, preferences).

**Collection Frequency**: N/A (set at startup, persisted)

**Retention**: Permanent

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `key` | TEXT | PRIMARY KEY | Configuration key |
| `value` | TEXT | NOT NULL | Configuration value (JSON for complex types) |
| `updated_at` | DATETIME | NOT NULL | Last update timestamp |

**Sample Rows:**
```json
[
  {
    "key": "sabnzbd_host",
    "value": "localhost",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "sabnzbd_port",
    "value": "8080",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "sabnzbd_api_key",
    "value": "abc123def456",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "jellyfin_base_url",
    "value": "http://jellyfin.local:8096",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "jellyfin_api_key",
    "value": "xyz789uvw012",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "monitored_volumes",
    "value": "[\"/mnt/media\", \"/mnt/downloads\"]",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "auth_username",
    "value": "admin",
    "updated_at": "2025-11-17 10:00:00"
  },
  {
    "key": "auth_password_hash",
    "value": "$2b$12$...",
    "updated_at": "2025-11-17 10:00:00"
  }
]
```

---

## Entity Relationships

```
┌──────────────────┐       ┌──────────────────┐
│ download_metrics │       │   disk_metrics   │
└──────────────────┘       └──────────────────┘
         │                         │
         │                         │
         └────────┬────────────────┘
                  │
                  │ Queried by dashboard API
                  │
         ┌────────▼────────┐
         │  library_stats  │
         └─────────────────┘
                  │
                  │
         ┌────────▼────────┐
         │     config      │
         └─────────────────┘
```

**No explicit foreign keys** - Entities are independent time-series data.

---

## Data Access Patterns

### 1. Current Metrics (Dashboard Real-time View)

**Query**: Latest value from each table
```sql
-- Latest download metric
SELECT * FROM download_metrics
ORDER BY timestamp DESC
LIMIT 1;

-- Latest disk metrics (all volumes)
SELECT * FROM disk_metrics
WHERE timestamp = (SELECT MAX(timestamp) FROM disk_metrics);

-- Latest library stats
SELECT * FROM library_stats
ORDER BY timestamp DESC
LIMIT 1;
```

**Expected Performance**: <10ms (indexed by timestamp)

---

### 2. Historical Data (Graph Time Range)

**Query**: All metrics within time range
```sql
-- Download speed over last 24 hours
SELECT timestamp, speed_bytes_per_sec
FROM download_metrics
WHERE timestamp >= datetime('now', '-24 hours')
ORDER BY timestamp ASC;

-- Disk usage trend over last 7 days
SELECT timestamp, volume_path, percent_used
FROM disk_metrics
WHERE timestamp >= datetime('now', '-7 days')
ORDER BY volume_path, timestamp ASC;
```

**Expected Performance**: <100ms for 24h, <500ms for 30d (indexed queries)

---

### 3. Data Retention/Purge

**Query**: Delete metrics older than 30 days
```sql
-- Run daily via scheduled job
DELETE FROM download_metrics
WHERE timestamp < datetime('now', '-30 days');

DELETE FROM disk_metrics
WHERE timestamp < datetime('now', '-30 days');

DELETE FROM library_stats
WHERE timestamp < datetime('now', '-30 days');
```

**Expected Performance**: <1s (few thousand rows)

---

## Validation Rules

### Download Metrics
- `speed_bytes_per_sec` ≥ 0
- `queue_size` ≥ 0
- `queue_size_bytes` ≥ 0
- `time_left_seconds` ≥ 0 or NULL
- `status` IN ('Downloading', 'Idle', 'Paused', 'Error')
- `connection_status` IN ('Connected', 'Unreachable', 'AuthError')

### Disk Metrics
- `total_bytes` > 0
- `used_bytes` ≥ 0
- `available_bytes` ≥ 0
- `used_bytes + available_bytes ≤ total_bytes` (allow for reserved space)
- `percent_used` BETWEEN 0 AND 100

### Library Stats
- `movie_count` ≥ 0
- `series_count` ≥ 0
- `episode_count` ≥ 0
- `connection_status` IN ('Connected', 'Unreachable', 'AuthError')

---

## Database Initialization

**Schema Creation (SQLite):**
```sql
-- Download metrics table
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

CREATE INDEX IF NOT EXISTS idx_download_timestamp
ON download_metrics(timestamp DESC);

-- Disk metrics table
CREATE TABLE IF NOT EXISTS disk_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME NOT NULL,
    volume_path TEXT NOT NULL,
    total_bytes INTEGER NOT NULL,
    used_bytes INTEGER NOT NULL,
    available_bytes INTEGER NOT NULL,
    percent_used REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_disk_timestamp_volume
ON disk_metrics(timestamp DESC, volume_path);

-- Library stats table
CREATE TABLE IF NOT EXISTS library_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME NOT NULL,
    movie_count INTEGER NOT NULL,
    series_count INTEGER NOT NULL,
    episode_count INTEGER NOT NULL,
    connection_status TEXT NOT NULL,
    last_scan_time DATETIME
);

CREATE INDEX IF NOT EXISTS idx_library_timestamp
ON library_stats(timestamp DESC);

-- Configuration table
CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at DATETIME NOT NULL
);
```

---

## Storage Estimates

### Data Volume Projections (30-day retention)

**Download Metrics** (every 30 seconds):
- Records per day: 2,880
- Records per 30 days: 86,400
- Bytes per record: ~100 bytes
- Total: ~8.6 MB

**Disk Metrics** (every 5 minutes, 2 volumes):
- Records per day: 288 × 2 = 576
- Records per 30 days: 17,280
- Bytes per record: ~120 bytes
- Total: ~2.1 MB

**Library Stats** (every 5 minutes):
- Records per day: 288
- Records per 30 days: 8,640
- Bytes per record: ~100 bytes
- Total: ~0.9 MB

**Total Database Size**: ~12 MB (30 days of data) + indexes (~3 MB) = **~15 MB**

**With SQLite overhead**: ~20 MB maximum

---

## Backup Strategy

**Frequency**: Daily at 3 AM (low traffic time)

**Method**: SQLite `.backup` command
```bash
sqlite3 /opt/media-stats/data/metrics.db ".backup /opt/media-stats/backups/metrics-$(date +%Y%m%d).db"
```

**Retention**: Keep last 7 daily backups (rotating)

**Restore**: Replace metrics.db with backup file + restart service

---

## Migration Strategy

**Version**: Schema version stored in config table
```sql
INSERT INTO config (key, value, updated_at)
VALUES ('schema_version', '1', datetime('now'));
```

**Future Schema Changes**: Use SQL migrations with version checks
```python
def migrate_to_v2(conn):
    current_version = get_schema_version(conn)
    if current_version < 2:
        conn.execute("ALTER TABLE download_metrics ADD COLUMN new_field TEXT")
        set_schema_version(conn, 2)
```

---

**Next Steps**:
- Define API contracts (contracts/api-spec.yaml)
- Create deployment quickstart (quickstart.md)
