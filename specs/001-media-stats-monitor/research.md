# Research Findings: Media Stats Monitor

**Date**: 2025-11-17
**Feature**: 001-media-stats-monitor

## Overview

This document consolidates research findings for implementing the Media Stats Monitor application, covering API integrations (SABNZBD, Jellyfin), backend scheduling patterns, and deployment considerations.

---

## 1. SABNZBD API Integration

### Decision
Use the SABNZBD REST API with API key authentication via query parameters, polling the **queue** endpoint (mode=queue) for real-time download metrics.

### Rationale
- Official, stable API with comprehensive JSON responses
- Simple API key authentication (no complex OAuth flows)
- Queue endpoint provides all required metrics: download speed, queue status, ETA
- Well-documented across SABNZBD versions 2.x - 4.x

### Implementation Details

**Authentication:**
- Method: API Key via query parameter `apikey=YOUR_KEY`
- Key obtained from: SABNZBD Config > General > Security
- Two key types available: Full API key (recommended) or NZB key (limited scope)

**Primary Endpoints:**

| Endpoint | Purpose | Returns |
|----------|---------|---------|
| `?mode=queue` | Current download queue and speed | Speed (KB/s), time left, queue size, percentage complete |
| `?mode=status` | Overall system status | Status (Downloading/Idle/Paused) |
| `?mode=auth` | Validate API key | Key validation response |

**Response Format (mode=queue):**
```json
{
  "queue": {
    "status": "Downloading",
    "speed": "1.3 M",
    "kbpersec": 1365,
    "timeleft": "0:16:44",
    "size": "10.5 GB",
    "sizeleft": "2.3 GB",
    "percentage": 78,
    "slots": [...]
  }
}
```

**Recommended Polling Interval:**
- **30 seconds** for background monitoring (balances freshness vs. server load)
- 10-15 seconds acceptable for dashboard display
- Maximum 2-5 seconds for critical real-time use cases

**Error Handling:**

| Scenario | Detection | Handling Strategy |
|----------|-----------|-------------------|
| Invalid API key | `{"error": "API key incorrect"}` | Log error, display "Authentication failed" |
| Connection refused | `requests.ConnectionError` | Exponential backoff (5s, 10s, 20s), display "Offline" |
| Timeout | `requests.Timeout` after 5s | Retry once, then use cached value |
| HTTP 500/503 | Server error status | Backoff + retry, don't spam requests |

**Code Pattern:**
```python
import requests

def get_sabnzbd_queue(host, port, api_key):
    params = {
        "mode": "queue",
        "apikey": api_key,
        "output": "json"
    }
    response = requests.get(
        f"http://{host}:{port}/api",
        params=params,
        timeout=5
    )
    response.raise_for_status()
    return response.json().get("queue")
```

**Alternatives Considered:**
- Web scraping: Rejected (fragile, breaks with UI changes)
- Direct database access: Rejected (undocumented schema, upgrade risk)

---

## 2. Jellyfin API Integration

### Decision
Use Jellyfin `/Items` endpoint with `includeItemTypes` filtering and `limit=1` to retrieve media counts via `TotalRecordCount` field. Make three separate queries for movies, series, and episodes.

### Rationale
- Efficient: Returns only metadata with total count, minimal data transfer
- Accurate: `TotalRecordCount` reflects actual library state including nested items
- Simple: Query parameter filtering is straightforward and version-stable
- Fast: <500ms response time, suitable for 5-minute polling interval

### Implementation Details

**Authentication:**
- Method: API Key (X-Mediabrowser-Token header or api_key query param)
- Obtain from: Jellyfin Admin Dashboard > Users > [User] > API Keys > Generate
- Header format: `X-Mediabrowser-Token: abc123def456xyz`

**Endpoints:**

| Query | Purpose | Parameters |
|-------|---------|------------|
| `/Items?includeItemTypes=Movie` | Get movie count | `limit=1&recursive=true` |
| `/Items?includeItemTypes=Series` | Get TV series count | `limit=1&recursive=true` |
| `/Items?includeItemTypes=Episode` | Get episode count | `limit=1&recursive=true` |

**Response Format:**
```json
{
  "Items": [
    {
      "Id": "item_id",
      "Name": "First Item Name",
      "Type": "Movie"
    }
  ],
  "TotalRecordCount": 1247,
  "StartIndex": 0
}
```

**Extract count:** `response['TotalRecordCount']`

**Recommended Query Frequency:**
- **Every 5 minutes** (per spec requirement FR-013)
- Implement in-memory cache with 5-minute TTL
- All 3 queries can execute in parallel (no dependencies)

**Error Handling:**

| Scenario | Status | Response | Strategy |
|----------|--------|----------|----------|
| Invalid API key | 401 | `{"ErrorCode":"Unauthorized"}` | Log, display auth error, pause 5 min |
| Server unreachable | Timeout | `requests.Timeout` | Use cached value + "Stale data" warning |
| Library scanning | 200 | Stale TotalRecordCount | Check `/System/Info`, show "Updating..." |
| Rate limited | 429 | `Too Many Requests` | Exponential backoff (double interval, max 5min) |

**Code Pattern:**
```python
def get_jellyfin_counts(base_url, api_key):
    headers = {'X-Mediabrowser-Token': api_key}

    counts = {}
    for item_type in ['Movie', 'Series', 'Episode']:
        params = {
            'includeItemTypes': item_type,
            'limit': 1,
            'recursive': 'true'
        }
        response = requests.get(
            f"{base_url}/Items",
            headers=headers,
            params=params,
            timeout=10
        )
        response.raise_for_status()
        counts[item_type.lower()] = response.json()['TotalRecordCount']

    return counts
```

**Alternatives Considered:**
- `/Stats` endpoint: Not available in Jellyfin (Emby-specific)
- Database queries: Rejected (undocumented schema, breaks upgrades)
- File system scanning: Rejected (inaccurate, missing metadata)

---

## 3. Backend Scheduling Architecture

### Decision
**APScheduler with ThreadPoolExecutor** for metric collection + **FastAPI/Uvicorn** for HTTP server.

### Rationale

**Why APScheduler:**
- Built-in ThreadPoolExecutor backend (perfect for I/O-bound tasks)
- Supports multiple concurrent schedules (30s AND 5min intervals)
- Execution history and job tracking
- Configurable retry/coalescing logic
- No external dependencies (in-process)

**Why Threading (vs. alternatives):**
- Metric collection is I/O-bound (network calls, disk reads)
- Threading provides isolation without multiprocessing overhead
- Simpler than pure asyncio for blocking operations
- No GIL contention for I/O-bound workloads

**Why NOT alternatives:**

| Alternative | Rejection Reason |
|-------------|-----------------|
| `schedule` library | No concurrent job support, no retry logic, no timeout handling |
| Pure asyncio | Adds complexity for blocking I/O; metric tasks better isolated in threads |
| Multiprocessing | Overkill for I/O-bound tasks; pickling overhead; slower startup |
| Celery/Redis | Unnecessary external dependencies; single-server use case |

### Architecture Pattern

```
┌─────────────────────────────────────────┐
│   FastAPI + Uvicorn (AsyncIO Loop)      │
│   Handles HTTP requests asynchronously  │
└──────────────┬──────────────────────────┘
               │
               ├─→ APScheduler (Background Thread)
               │   └─→ ThreadPoolExecutor (3 workers)
               │       ├─→ SABNZBD collector (every 30s)
               │       ├─→ Disk collector (every 5min)
               │       └─→ Jellyfin collector (every 5min)
               │
               └─→ Graceful shutdown on SIGINT/SIGTERM
```

### Implementation Details

**APScheduler Configuration:**
```python
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor

scheduler = BackgroundScheduler(
    executors={
        'default': ThreadPoolExecutor(max_workers=3)
    }
)

scheduler.add_job(
    collect_sabnzbd_metrics,
    'interval',
    seconds=30,
    id='sabnzbd',
    coalesce=False,    # Queue missed runs
    max_instances=1     # No overlapping executions
)
```

**Error Handling Strategy:**

1. **Task-level retry** (APScheduler config):
   - `coalesce=False`: Queue missed runs instead of skipping
   - `max_instances=1`: Prevent overlapping same job

2. **Custom retry decorator:**
   ```python
   @retry_with_backoff(max_attempts=3, backoff_factor=2)
   def collect_metric():
       # Retries with 1s, 2s, 4s backoff
   ```

3. **Structured logging:**
   - Timestamp, duration, success/failure per task
   - Thread-safe logging for concurrent tasks

4. **Graceful degradation:**
   - Failed metric doesn't stop other collectors
   - Last known value cached for HTTP endpoints
   - Error state marked with timestamp

**Graceful Shutdown:**
```python
def app_shutdown():
    scheduler.shutdown(wait=True)  # Wait for running jobs
```

**Alternatives Considered:**
- Cron + separate process: Rejected (more complex deployment, no in-process state sharing)
- Manual `threading.Timer`: Rejected (reinventing the wheel, no job persistence)

---

## 4. Disk Usage Monitoring

### Decision
Use `psutil` library for cross-platform disk usage statistics.

### Rationale
- Cross-platform (Linux, macOS, Windows)
- Pure Python (no compilation required)
- Lightweight (<1MB)
- Returns usage in bytes (precise calculations)

### Implementation
```python
import psutil

def get_disk_usage(path='/'):
    usage = psutil.disk_usage(path)
    return {
        'total': usage.total,
        'used': usage.used,
        'free': usage.free,
        'percent': usage.percent
    }
```

**Alternative:** `shutil.disk_usage()` (stdlib, less flexible but sufficient)

---

## 5. Charting Library

### Decision
**Chart.js** via CDN for historical graphs.

### Rationale
- Lightweight (~200KB minified)
- No build step required (vanilla JS compatible)
- Excellent documentation and examples
- Responsive and mobile-friendly
- Active maintenance

**Alternative Considered:**
- uPlot: Lighter (40KB) but less feature-complete, steeper learning curve
- Plotly: Too heavy (3MB+), overkill for simple line charts

---

## 6. Deployment - LXC Container

### Decision
Debian 12 (Bookworm) base container with systemd service.

### Implementation Steps

1. **Create LXC container:**
   ```bash
   pct create 100 local:vztmpl/debian-12-standard_12.0-1_amd64.tar.zst \
     --hostname media-stats \
     --memory 512 \
     --cores 1 \
     --net0 name=eth0,bridge=vmbr0,ip=dhcp
   ```

2. **Install dependencies:**
   ```bash
   apt update
   apt install -y python3 python3-pip python3-venv
   ```

3. **Deploy application:**
   ```bash
   python3 -m venv /opt/media-stats/venv
   source /opt/media-stats/venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Create systemd service:**
   ```ini
   [Unit]
   Description=Media Stats Monitor
   After=network.target

   [Service]
   Type=simple
   User=media-stats
   WorkingDirectory=/opt/media-stats
   ExecStart=/opt/media-stats/venv/bin/python -m src.server
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

5. **Enable and start:**
   ```bash
   systemctl enable media-stats
   systemctl start media-stats
   ```

**Container Requirements:**
- Disk: 2GB (OS + Python + dependencies)
- RAM: 512MB (adequate for single-user monitoring)
- Network: Access to SABNZBD and Jellyfin APIs

---

## 7. Technology Stack Summary

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Backend Language | Python 3.11+ | User requirement, excellent library support |
| HTTP Server | FastAPI + Uvicorn | Modern, async, auto-generated OpenAPI docs |
| Scheduler | APScheduler | Robust, in-process, thread-based |
| Database | SQLite 3 | Serverless, single-file, zero config |
| Frontend | Vanilla HTML/CSS/JS | User requirement, no build step needed |
| Charting | Chart.js (CDN) | Lightweight, well-documented, responsive |
| Testing | pytest + pytest-httpx | Industry standard, excellent mocking support |
| Linting | ruff (Python), eslint (JS) | Fast, modern, comprehensive |
| Type Checking | mypy | Enforces type safety per constitution |
| Deployment | Debian 12 LXC | Lightweight, systemd integration, Proxmox native |

---

## 8. Open Questions / Decisions Deferred

**None** - All technical unknowns have been resolved through research.

---

## References

- SABNZBD API: https://sabnzbd.org/wiki/advanced/api
- Jellyfin API: https://api.jellyfin.org/
- APScheduler: https://apscheduler.readthedocs.io/
- Chart.js: https://www.chartjs.org/
- psutil: https://psutil.readthedocs.io/

---

**Next Steps:**
- Proceed to Phase 1: Data model design (data-model.md)
- Define API contracts (contracts/api-spec.yaml)
- Create deployment quickstart (quickstart.md)
