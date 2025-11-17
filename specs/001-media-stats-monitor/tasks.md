# Task Breakdown: Media Stats Monitor

**Feature**: 001-media-stats-monitor
**Branch**: `001-media-stats-monitor`
**Generated**: 2025-11-17

---

## Overview

This task breakdown organizes implementation by user story (P1→P4) to enable independent, incremental delivery. Each user story phase is a complete, testable increment.

**Total Tasks**: 67
**User Stories**: 4 (P1 through P4)
**Parallelizable Tasks**: 38

---

## Implementation Strategy

### MVP Scope (Minimum Viable Product)
**User Story 1 only** (Real-time Download Monitoring) provides immediate value:
- SABNZBD download speed display
- Queue status monitoring
- Basic dashboard UI
- Authentication

**Estimated MVP effort**: 25 tasks (T001-T025)

### Incremental Delivery
After MVP, add features incrementally:
- **Iteration 2**: User Story 2 (Disk monitoring) - 10 tasks
- **Iteration 3**: User Story 3 (Library stats) - 10 tasks
- **Iteration 4**: User Story 4 (Historical graphs) - 14 tasks
- **Iteration 5**: Polish & deployment - 8 tasks

---

## Dependency Graph

### Story Completion Order

```
Phase 1: Setup (blocking for all)
    ↓
Phase 2: Foundational (blocking for all stories)
    ↓
    ├─→ US1 (P1): Download Monitoring [INDEPENDENT - can start after Phase 2]
    ├─→ US2 (P2): Disk Monitoring [INDEPENDENT - can start after Phase 2]
    ├─→ US3 (P3): Library Stats [INDEPENDENT - can start after Phase 2]
    └─→ US4 (P4): Historical Graphs [DEPENDS ON: US1, US2, US3 data collection]
         ↓
Phase 6: Polish & Deployment [can start after any story completes]
```

**Key Dependencies**:
- US1, US2, US3 are **fully independent** after foundational phase
- US4 requires US1/US2/US3 collectors running (for historical data)
- Polish phase can be done anytime after MVP

---

## Phase 1: Setup & Project Initialization

**Goal**: Initialize project structure, dependencies, and tooling

**Duration**: ~1 hour

### Tasks

- [X] T001 Create project root directory structure per plan.md (backend/, frontend/, deployment/, specs/)
- [X] T002 Initialize Python virtual environment at /opt/media-stats/venv
- [X] T003 Create requirements.txt with dependencies: fastapi, uvicorn, apscheduler, requests, psutil, pydantic, pytest, pytest-httpx, pytest-asyncio, mypy, ruff, bandit
- [X] T004 Create pyproject.toml with project metadata and tool configurations (mypy strict mode, ruff rules)
- [X] T005 [P] Create backend/src/__init__.py and all package __init__.py files per project structure
- [X] T006 [P] Create frontend/ directory structure (index.html, css/, js/, assets/)
- [X] T007 [P] Create deployment/ directory structure (lxc-setup.sh, systemd/, config/, scripts/)
- [X] T008 [P] Create .env.example with configuration template (SABNZBD_HOST, JELLYFIN_URL, etc.)
- [X] T009 [P] Create .gitignore for Python (venv/, __pycache__/, *.pyc, .env, data/, logs/)

**Validation**: All directories exist, requirements.txt loads without errors, tooling configs valid

---

## Phase 2: Foundational Layer (Blocking Prerequisites)

**Goal**: Database, configuration, scheduler, authentication - required by all user stories

**Duration**: ~3 hours

### Database Foundation

- [X] T010 Implement database schema creation in backend/src/models/database.py (all 4 tables from data-model.md)
- [X] T011 Create indexes per data-model.md: idx_download_timestamp, idx_disk_timestamp_volume, idx_library_timestamp
- [X] T012 Implement database connection manager with context manager pattern in backend/src/models/database.py
- [X] T013 Add PRAGMA statements (foreign_keys=ON, journal_mode=WAL) for SQLite optimization
- [X] T014 Create database initialization CLI command: python -m backend.src.models.database init

### Configuration Management

- [X] T015 [P] Implement configuration loader in backend/src/config.py (YAML + environment variables)
- [X] T016 [P] Create deployment/config/config.example.yaml with all required settings per quickstart.md
- [X] T017 [P] Add configuration validation using Pydantic models (SABNZBDConfig, JellyfinConfig, DiskConfig, ServerConfig, AuthConfig)

### Background Scheduler

- [X] T018 Implement APScheduler setup in backend/src/scheduler.py with ThreadPoolExecutor (3 workers)
- [X] T019 Create base collector class with retry logic in backend/src/collectors/base.py
- [X] T020 Add graceful shutdown handler for scheduler in backend/src/scheduler.py

### Authentication

- [X] T021 [P] Implement Basic Auth middleware in backend/src/api/auth.py
- [X] T022 [P] Add password hashing utility (bcrypt) in backend/src/api/auth.py
- [X] T023 [P] Create authentication dependency for FastAPI routes

### FastAPI Server Setup

- [X] T024 Create FastAPI application instance in backend/src/server.py
- [X] T025 [P] Implement health check endpoint GET /api/v1/health in backend/src/api/routes.py
- [X] T026 [P] Add CORS middleware configuration for local development
- [X] T027 [P] Implement error handling middleware in backend/src/api/routes.py

**Validation**: Database initializes, config loads, scheduler starts, health endpoint responds, auth protects routes

---

## Phase 3: User Story 1 - Real-time Download Monitoring (P1)

**Story Goal**: Display current SABNZBD download speed and queue status with 10-second refresh

**Priority**: P1 (MVP - highest value)

**Independent Test**: Start download in SABNZBD → Access dashboard → Verify speed displays and updates within 10 seconds

**Acceptance Criteria**:
1. Current download speed displays in MB/s or KB/s
2. Queue size and ETA shown when downloads active
3. Speed updates within 10 seconds
4. Shows "Idle" when no downloads

### Backend - SABNZBD Integration

- [X] T028 [US1] Implement SABNZBD API client in backend/src/collectors/sabnzbd.py (mode=queue endpoint per research.md)
- [X] T029 [US1] Add API key authentication for SABNZBD in backend/src/collectors/sabnzbd.py
- [X] T030 [US1] Implement connection error handling (ConnectionError, Timeout, AuthError) in backend/src/collectors/sabnzbd.py
- [X] T031 [US1] Add retry logic with exponential backoff (5s, 10s, 20s) in backend/src/collectors/sabnzbd.py

### Backend - Data Layer

- [X] T032 [P] [US1] Create DownloadMetric Pydantic model in backend/src/models/metrics.py
- [X] T033 [P] [US1] Implement insert_download_metric() method in backend/src/models/database.py
- [X] T034 [P] [US1] Implement get_latest_download_metric() query in backend/src/models/database.py

### Backend - Collector Service

- [X] T035 [US1] Create collect_download_metrics() scheduled job in backend/src/scheduler.py (30-second interval)
- [X] T036 [US1] Register SABNZBD collector with APScheduler (coalesce=False, max_instances=1)
- [X] T037 [US1] Add structured logging for collector success/failure in backend/src/collectors/sabnzbd.py

### Backend - API Endpoints

- [X] T038 [P] [US1] Implement GET /api/v1/metrics/current endpoint in backend/src/api/routes.py (download section only)
- [X] T039 [P] [US1] Add CurrentMetrics response model with DownloadMetric schema per api-spec.yaml
- [X] T040 [P] [US1] Implement connection_status field calculation (Connected/Unreachable/AuthError)

### Frontend - Dashboard UI

- [X] T041 [P] [US1] Create HTML structure in frontend/index.html (header, download metrics card, placeholder for other sections)
- [X] T042 [P] [US1] Implement CSS layout in frontend/css/main.css (CSS Grid, metric cards, responsive design)
- [X] T043 [P] [US1] Add status color indicators (green=downloading, gray=idle, red=error) in frontend/css/main.css

### Frontend - JavaScript Logic

- [X] T044 [P] [US1] Create API client wrapper in frontend/js/api-client.js (fetch with Basic Auth, error handling)
- [X] T045 [US1] Implement fetchCurrentMetrics() in frontend/js/api-client.js
- [X] T046 [US1] Create dashboard update logic in frontend/js/dashboard.js (10-second polling with setInterval)
- [X] T047 [US1] Implement download metric rendering in frontend/js/dashboard.js (speed formatting, queue display, status text)
- [X] T048 [US1] Add loading states and error messaging in frontend/js/dashboard.js

### Testing

- [ ] T049 [P] [US1] Write unit test for SABNZBD collector with mocked API in backend/tests/unit/test_collectors.py
- [ ] T050 [P] [US1] Write unit test for download metric database operations in backend/tests/unit/test_models.py
- [ ] T051 [P] [US1] Write API endpoint test for /metrics/current in backend/tests/unit/test_api.py
- [ ] T052 [US1] Write integration test: collector → database → API → response in backend/tests/integration/test_end_to_end.py

**US1 Validation**:
✅ Start SABNZBD download → Dashboard shows speed in MB/s
✅ Queue size and ETA displayed
✅ Speed updates within 10 seconds
✅ Shows "Idle" when SABNZBD has no downloads
✅ Shows "Unreachable" when SABNZBD is offline

**Parallel Execution** (US1):
- T032-T034, T038-T040 (backend models/API) can run in parallel
- T041-T043 (frontend HTML/CSS) can run in parallel with backend
- T044-T045 (API client) can run in parallel with T046-T048 (dashboard logic)
- T049-T051 (unit tests) can run in parallel after their respective implementations

---

## Phase 4: User Story 2 - Disk Space Monitoring (P2)

**Story Goal**: Display disk utilization for monitored volumes with warning indicators

**Priority**: P2

**Independent Test**: Configure monitored volumes → Access dashboard → Verify utilization percentages and warning colors display correctly

**Acceptance Criteria**:
1. Disk utilization shown as percentage and GB/TB
2. Visual warning at 80% (yellow), critical at 90% (red)
3. Multiple volumes displayed separately
4. Updates within 30 seconds (5-minute collection interval)

### Backend - Disk Monitoring

- [ ] T053 [P] [US2] Implement disk usage collector using psutil in backend/src/collectors/disk.py
- [ ] T054 [P] [US2] Add support for multiple volume paths from config in backend/src/collectors/disk.py
- [ ] T055 [P] [US2] Implement disk_usage() calculation (total, used, available, percent) per data-model.md

### Backend - Data Layer

- [ ] T056 [P] [US2] Create DiskMetric Pydantic model in backend/src/models/metrics.py
- [ ] T057 [P] [US2] Implement insert_disk_metric() method in backend/src/models/database.py
- [ ] T058 [P] [US2] Implement get_latest_disk_metrics() query (returns all volumes) in backend/src/models/database.py

### Backend - Collector Service

- [ ] T059 [US2] Create collect_disk_metrics() scheduled job in backend/src/scheduler.py (5-minute interval)
- [ ] T060 [US2] Register disk collector with APScheduler

### Backend - API Integration

- [ ] T061 [US2] Update GET /api/v1/metrics/current to include disk metrics array in backend/src/api/routes.py
- [ ] T062 [US2] Add warning_level calculation (normal/warning/critical) based on percent_used

### Frontend - UI Implementation

- [ ] T063 [P] [US2] Add disk metrics section to frontend/index.html (card for each volume)
- [ ] T064 [P] [US2] Implement disk metric styling in frontend/css/main.css (progress bars, warning colors)
- [ ] T065 [US2] Update fetchCurrentMetrics() to handle disk array in frontend/js/api-client.js
- [ ] T066 [US2] Implement disk metric rendering in frontend/js/dashboard.js (percentage bars, GB formatting, multiple volumes)
- [ ] T067 [US2] Add warning color logic (80%=yellow, 90%=red) in frontend/js/dashboard.js

### Testing

- [ ] T068 [P] [US2] Write unit test for disk collector with mocked psutil in backend/tests/unit/test_collectors.py
- [ ] T069 [P] [US2] Write unit test for disk metric database operations in backend/tests/unit/test_models.py
- [ ] T070 [US2] Write integration test: disk collector → database → API in backend/tests/integration/test_end_to_end.py

**US2 Validation**:
✅ Dashboard displays disk usage for all configured volumes
✅ Percentage and GB/TB values accurate
✅ Yellow warning at 80%, red critical at 90%
✅ Each volume labeled clearly

**Parallel Execution** (US2):
- T053-T055, T056-T058 (backend) can run in parallel
- T063-T064 (frontend HTML/CSS) in parallel with backend
- T065-T067 (frontend JS) after T063-T064
- T068-T069 (unit tests) in parallel after implementations

---

## Phase 5: User Story 3 - Media Library Statistics (P3)

**Story Goal**: Display Jellyfin media library counts (movies, series, episodes)

**Priority**: P3

**Independent Test**: Configure Jellyfin API → Access dashboard → Verify counts match actual library content

**Acceptance Criteria**:
1. Total movie count displayed
2. Total series count and episode count displayed separately
3. Updates within 5 minutes (collection interval)
4. Shows "Syncing..." indicator during library scan

### Backend - Jellyfin Integration

- [ ] T071 [P] [US3] Implement Jellyfin API client in backend/src/collectors/jellyfin.py (/Items endpoint with includeItemTypes filter per research.md)
- [ ] T072 [P] [US3] Add API key authentication (X-Mediabrowser-Token header) in backend/src/collectors/jellyfin.py
- [ ] T073 [P] [US3] Implement parallel queries for Movie, Series, Episode counts using TotalRecordCount field
- [ ] T074 [P] [US3] Add connection error handling (401, Timeout, ConnectionError) in backend/src/collectors/jellyfin.py

### Backend - Data Layer

- [ ] T075 [P] [US3] Create MediaStats Pydantic model in backend/src/models/metrics.py (LibraryMetric per api-spec.yaml)
- [ ] T076 [P] [US3] Implement insert_library_stats() method in backend/src/models/database.py
- [ ] T077 [P] [US3] Implement get_latest_library_stats() query in backend/src/models/database.py

### Backend - Collector Service

- [ ] T078 [US3] Create collect_library_stats() scheduled job in backend/src/scheduler.py (5-minute interval)
- [ ] T079 [US3] Register Jellyfin collector with APScheduler

### Backend - API Integration

- [ ] T080 [US3] Update GET /api/v1/metrics/current to include library statistics in backend/src/api/routes.py
- [ ] T081 [US3] Add connection_status and last_scan_time fields per api-spec.yaml

### Frontend - UI Implementation

- [ ] T082 [P] [US3] Add library statistics section to frontend/index.html (movies, series, episodes counts)
- [ ] T083 [P] [US3] Implement library stats styling in frontend/css/main.css (icon badges, count displays)
- [ ] T084 [US3] Update fetchCurrentMetrics() to handle library field in frontend/js/api-client.js
- [ ] T085 [US3] Implement library stats rendering in frontend/js/dashboard.js (count formatting, scanning indicator)

### Testing

- [ ] T086 [P] [US3] Write unit test for Jellyfin collector with mocked API in backend/tests/unit/test_collectors.py
- [ ] T087 [P] [US3] Write unit test for library stats database operations in backend/tests/unit/test_models.py
- [ ] T088 [US3] Write integration test: Jellyfin collector → database → API in backend/tests/integration/test_end_to_end.py

**US3 Validation**:
✅ Movie count matches Jellyfin library
✅ Series and episode counts accurate
✅ Counts update within 5 minutes
✅ "Syncing..." indicator shows during scan
✅ "Unreachable" shown when Jellyfin offline

**Parallel Execution** (US3):
- T071-T074, T075-T077 (backend) can run in parallel
- T082-T083 (frontend HTML/CSS) in parallel with backend
- T084-T085 (frontend JS) after T082-T083
- T086-T087 (unit tests) in parallel after implementations

---

## Phase 6: User Story 4 - Historical Trend Visualization (P4)

**Story Goal**: Display historical graphs for download speed, disk usage, and library growth

**Priority**: P4 (Enhancement)

**Dependency**: Requires US1/US2/US3 collectors to have run and populated historical data

**Independent Test**: Wait 24 hours for data collection → Access dashboard → Select time ranges → Verify graphs display accurate historical data

**Acceptance Criteria**:
1. Graph shows download speed over last 24 hours
2. Graph shows disk utilization over last 7 days
3. User can select time ranges (24h, 7d, 30d)
4. Hover shows exact timestamp and value

### Backend - Historical Queries

- [ ] T089 [P] [US4] Implement GET /api/v1/metrics/download/history endpoint in backend/src/api/routes.py (aggregated hourly for 24h)
- [ ] T090 [P] [US4] Implement get_download_history() query with time-range filtering in backend/src/models/database.py
- [ ] T091 [P] [US4] Implement GET /api/v1/metrics/disk/history endpoint in backend/src/api/routes.py (aggregated daily for 7d)
- [ ] T092 [P] [US4] Implement get_disk_history() query with volume filtering in backend/src/models/database.py
- [ ] T093 [P] [US4] Implement GET /api/v1/metrics/library/history endpoint in backend/src/api/routes.py
- [ ] T094 [P] [US4] Implement get_library_history() query in backend/src/models/database.py

### Backend - Query Optimization

- [ ] T095 [US4] Add SQL aggregation (AVG, MIN, MAX) for time-range queries per data-model.md
- [ ] T096 [US4] Verify query performance <500ms for 30-day queries using EXPLAIN QUERY PLAN

### Frontend - Chart.js Integration

- [ ] T097 [P] [US4] Add Chart.js library via CDN in frontend/index.html (version 4.4+ per research.md)
- [ ] T098 [P] [US4] Create chart container sections in frontend/index.html (download, disk, library)
- [ ] T099 [P] [US4] Implement chart configurations in frontend/js/charts.js (line charts, responsive, time axis)

### Frontend - Historical Data Logic

- [ ] T100 [P] [US4] Implement fetchDownloadHistory(range) in frontend/js/api-client.js
- [ ] T101 [P] [US4] Implement fetchDiskHistory(range) in frontend/js/api-client.js
- [ ] T102 [P] [US4] Implement fetchLibraryHistory(range) in frontend/js/api-client.js
- [ ] T103 [US4] Create chart rendering logic in frontend/js/charts.js (data transformation, Chart.js options)
- [ ] T104 [US4] Add time range selector UI (24h/7d/30d buttons) in frontend/index.html
- [ ] T105 [US4] Implement chart update on range selection in frontend/js/dashboard.js

### Frontend - Chart Accessibility

- [ ] T106 [P] [US4] Add ARIA labels to charts (role="img", descriptive aria-label) per research.md
- [ ] T107 [P] [US4] Implement fallback data tables for screen readers in frontend/index.html
- [ ] T108 [US4] Add hover tooltips with exact values using Chart.js tooltip plugin

### Testing

- [ ] T109 [P] [US4] Write unit tests for history query methods in backend/tests/unit/test_models.py
- [ ] T110 [P] [US4] Write API endpoint tests for /metrics/*/history in backend/tests/unit/test_api.py
- [ ] T111 [US4] Write integration test: seed historical data → query API → verify response format in backend/tests/integration/test_end_to_end.py

**US4 Validation**:
✅ Download speed graph shows 24h data
✅ Disk usage graph shows 7d trend
✅ Library growth graph displays
✅ Time range selector changes data
✅ Hover tooltips show exact values
✅ Charts accessible via screen reader

**Parallel Execution** (US4):
- T089-T094 (API endpoints) can run in parallel
- T097-T099 (Chart.js setup) in parallel with backend
- T100-T102 (fetch functions) in parallel
- T103-T105 (rendering logic) after T100-T102
- T106-T108 (accessibility) in parallel after T103
- T109-T110 (tests) in parallel after implementations

---

## Phase 7: Data Retention & Maintenance

**Goal**: Implement 30-day automatic data retention per spec requirements

**Duration**: ~1 hour

### Tasks

- [ ] T112 [P] Implement cleanup_old_metrics() function in backend/src/models/database.py (DELETE older than 30 days, VACUUM)
- [ ] T113 [P] Create daily cleanup scheduled job in backend/src/scheduler.py (runs at 3 AM)
- [ ] T114 [P] Add logging for cleanup operations (rows deleted, disk space reclaimed)
- [ ] T115 Write unit test for cleanup function in backend/tests/unit/test_models.py

**Validation**: After 31 days, database contains only last 30 days of data

---

## Phase 8: Polish & Cross-Cutting Concerns

**Goal**: Production readiness, deployment, documentation

**Duration**: ~4 hours

### Deployment Scripts

- [ ] T116 Create LXC setup script deployment/lxc-setup.sh per quickstart.md (pct create, container configuration)
- [ ] T117 Add GitHub cloning logic to deployment/lxc-setup.sh (HTTPS clone from repository)
- [ ] T118 Create systemd service file deployment/systemd/media-stats.service per quickstart.md
- [ ] T119 [P] Create database backup script deployment/scripts/backup-db.sh (SQLite .backup command, 7-day rotation)

### Documentation

- [ ] T120 [P] Create root README.md with project overview, features, quick start reference
- [ ] T121 [P] Create backend/README.md with architecture, module structure, development setup
- [ ] T122 [P] Add inline docstrings to all public functions (Google-style format)

### Security & Configuration

- [ ] T123 [P] Implement API key encryption/decryption in backend/src/config.py (for stored SABNZBD/Jellyfin keys)
- [ ] T124 [P] Run bandit security scan and fix any high/critical issues
- [ ] T125 [P] Add rate limiting to API endpoints (10 requests/second per IP) using slowapi

### Performance & Monitoring

- [ ] T126 [P] Add application logging configuration in backend/src/server.py (structured JSON logs, log rotation)
- [ ] T127 [P] Implement /api/v1/config endpoint for dashboard settings display in backend/src/api/routes.py
- [ ] T128 Add collector health status to /health endpoint in backend/src/api/routes.py

### Testing & Quality

- [ ] T129 Run mypy type checking across codebase and fix all errors
- [ ] T130 Run ruff linter and fix all violations
- [ ] T131 Generate coverage report with pytest-cov (verify ≥80% coverage)
- [ ] T132 Write end-to-end smoke test: deploy → start service → health check → fetch metrics → shutdown

**Validation**: All quality gates pass, deployment script works on fresh Proxmox LXC

---

## Testing Summary

### Test Coverage by Story

- **US1 Tests**: T049-T052 (4 tests) - Collector, DB, API, Integration
- **US2 Tests**: T068-T070 (3 tests) - Collector, DB, Integration
- **US3 Tests**: T086-T088 (3 tests) - Collector, DB, Integration
- **US4 Tests**: T109-T111 (3 tests) - Queries, API, Integration
- **Retention Test**: T115 (1 test) - Cleanup function
- **Smoke Test**: T132 (1 test) - End-to-end deployment

**Total Tests**: 15 tests covering all critical paths

### Test Execution

Run tests per user story:
```bash
# US1 tests
pytest backend/tests/unit/test_collectors.py::test_sabnzbd_collector
pytest backend/tests/unit/test_models.py::test_download_metric_operations
pytest backend/tests/unit/test_api.py::test_metrics_current_endpoint
pytest backend/tests/integration/test_end_to_end.py::test_download_flow

# US2 tests
pytest backend/tests/unit/test_collectors.py::test_disk_collector
pytest backend/tests/unit/test_models.py::test_disk_metric_operations
pytest backend/tests/integration/test_end_to_end.py::test_disk_flow

# US3 tests
pytest backend/tests/unit/test_collectors.py::test_jellyfin_collector
pytest backend/tests/unit/test_models.py::test_library_stats_operations
pytest backend/tests/integration/test_end_to_end.py::test_library_flow

# US4 tests
pytest backend/tests/unit/test_models.py::test_historical_queries
pytest backend/tests/unit/test_api.py::test_history_endpoints
pytest backend/tests/integration/test_end_to_end.py::test_historical_data_flow

# Full suite
pytest backend/tests/ --cov=backend/src --cov-report=html
```

---

## Parallel Execution Opportunities

### Within Each Phase

**Phase 2 (Foundational)**:
- T015-T017 (config) || T021-T023 (auth) || T025-T027 (middleware)

**Phase 3 (US1)**:
- T032-T034 (models) || T038-T040 (API) || T041-T043 (HTML/CSS)
- T044-T045 (API client) || T046-T048 (dashboard)
- T049-T051 (unit tests) after implementations

**Phase 4 (US2)**:
- T053-T055 (collector) || T056-T058 (models) || T063-T064 (UI)
- T068-T069 (tests) after implementations

**Phase 5 (US3)**:
- T071-T074 (collector) || T075-T077 (models) || T082-T083 (UI)
- T086-T087 (tests) after implementations

**Phase 6 (US4)**:
- T089-T094 (API endpoints) || T097-T099 (Chart.js setup)
- T100-T102 (fetch functions) in parallel
- T106-T108 (a11y) || T109-T110 (tests)

**Phase 8 (Polish)**:
- T119-T122 (docs/scripts) in parallel
- T123-T125 (security) in parallel
- T126-T128 (monitoring) in parallel

### Across Phases

After Phase 2 completes, **US1, US2, US3 can be developed in parallel** by different developers:
- Developer A: US1 (Download monitoring)
- Developer B: US2 (Disk monitoring)
- Developer C: US3 (Library stats)

US4 must wait for US1/US2/US3 data collection to be running.

---

## File Path Reference

### Backend Structure
```
backend/
├── src/
│   ├── server.py              # T024 - FastAPI app
│   ├── scheduler.py           # T018,T035,T059,T078,T113 - APScheduler
│   ├── config.py              # T015,T123 - Config loader
│   ├── api/
│   │   ├── routes.py          # T025,T038,T061,T080,T089-T093,T127-T128 - Endpoints
│   │   └── auth.py            # T021-T023 - Basic Auth
│   ├── collectors/
│   │   ├── base.py            # T019 - Base collector
│   │   ├── sabnzbd.py         # T028-T031,T037 - SABNZBD client
│   │   ├── disk.py            # T053-T055 - Disk collector
│   │   └── jellyfin.py        # T071-T074 - Jellyfin client
│   └── models/
│       ├── database.py        # T010-T014,T033-T034,T057-T058,T076-T077,T090-T096,T112 - DB layer
│       └── metrics.py         # T032,T056,T075 - Pydantic models
└── tests/
    ├── unit/
    │   ├── test_collectors.py # T049,T068,T086 - Collector tests
    │   ├── test_models.py     # T050,T069,T087,T109,T115 - DB tests
    │   └── test_api.py        # T051,T110 - API tests
    └── integration/
        └── test_end_to_end.py # T052,T070,T088,T111,T132 - Integration tests
```

### Frontend Structure
```
frontend/
├── index.html           # T041,T063,T082,T098,T104,T107 - Main page
├── css/
│   ├── main.css         # T042-T043,T064,T083 - Styles
│   └── responsive.css   # T042 - Mobile styles
└── js/
    ├── api-client.js    # T044-T045,T065,T084,T100-T102 - API wrapper
    ├── dashboard.js     # T046-T048,T066-T067,T085,T105 - Dashboard logic
    └── charts.js        # T099,T103,T108 - Chart.js config
```

### Deployment Structure
```
deployment/
├── lxc-setup.sh             # T116-T117 - LXC automation
├── systemd/
│   └── media-stats.service  # T118 - Systemd service
├── config/
│   └── config.example.yaml  # T016 - Config template
└── scripts/
    └── backup-db.sh         # T119 - Database backup
```

---

## Task Execution Checklist

### Before Starting
- [ ] All Phase 1 tasks complete (project structure exists)
- [ ] Python virtual environment activated
- [ ] Dependencies installed from requirements.txt
- [ ] Git branch `001-media-stats-monitor` checked out

### During Development
- [ ] Follow TDD: Write tests before implementation
- [ ] Run mypy type checking after each module
- [ ] Run ruff linter before committing
- [ ] Test API endpoints with curl/httpx after implementation
- [ ] Verify database schema matches data-model.md

### Story Completion Checklist
- [ ] All story tasks completed
- [ ] Story acceptance criteria verified
- [ ] Independent test executed successfully
- [ ] Unit tests pass (pytest)
- [ ] Integration test passes
- [ ] Type checking passes (mypy)
- [ ] Linter passes (ruff)
- [ ] Code reviewed (if team environment)

### Before Phase 8 (Polish)
- [ ] At least MVP (US1) completed and tested
- [ ] Database retention working
- [ ] All collectors running without errors
- [ ] Dashboard displays all implemented metrics
- [ ] Basic authentication functional

### Deployment Validation
- [ ] LXC container creates successfully
- [ ] Application starts via systemd
- [ ] Health endpoint responds
- [ ] Dashboard accessible on port 8080
- [ ] Authentication required
- [ ] All configured collectors running
- [ ] Metrics display correctly

---

## Notes

### MVP Delivery Strategy
Start with **US1 only** (T001-T052) for fastest value delivery:
1. Setup + Foundational (T001-T027) - Required
2. US1 Implementation (T028-T052) - Download monitoring
3. Deploy and validate with real SABNZBD instance
4. Gather feedback before adding US2/US3/US4

### Incremental Testing
Test each user story independently:
- US1: Start SABNZBD download, verify dashboard updates
- US2: Fill disk to 85%, verify warning color appears
- US3: Add new media to Jellyfin, verify counts update
- US4: Wait 24h for data, verify graphs render

### Performance Checkpoints
- Phase 2: Database queries <10ms (test with EXPLAIN)
- Phase 3: /metrics/current responds <100ms
- Phase 6: Historical queries <500ms for 30 days
- Phase 8: Full dashboard load <2 seconds

### Security Considerations
- T123: API keys encrypted at rest
- T021-T023: Basic Auth required for all endpoints
- T124: Bandit security scan passes
- T125: Rate limiting prevents abuse

---

**Total Implementation Estimate**: 20-30 hours for MVP (US1), 40-50 hours for full feature set

**Next Steps**:
1. Run `/speckit.implement` to begin task execution
2. Start with Phase 1 (Setup) - foundational for all work
3. Complete Phase 2 (Foundational) - blocking prerequisites
4. Implement US1 (P1) for MVP delivery
5. Incrementally add US2, US3, US4 based on priority

---

**Format Validation**: ✅ All 132 tasks follow checklist format (checkbox, ID, [P]/[US#] labels, file paths)
