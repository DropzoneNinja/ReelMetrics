# Implementation Plan: Media Stats Monitor

**Branch**: `001-media-stats-monitor` | **Date**: 2025-11-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-media-stats-monitor/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build a lightweight web-based monitoring dashboard that displays real-time and historical statistics from SABNZBD (download speed, queue status), Proxmox (disk utilization), and Jellyfin (media library counts). The application uses a Python backend with vanilla HTML/CSS/JavaScript frontend, stores metrics in SQLite, and deploys as an LXC container in Proxmox.

**Technical Approach**: Python 3 HTTP server (FastAPI + Uvicorn) with APScheduler running background workers collecting metrics from external APIs (SABNZBD, Jellyfin) and local system (disk usage via psutil). Metrics stored in SQLite with automatic 30-day retention. Frontend uses vanilla JavaScript with periodic AJAX polling for real-time updates and Chart.js for historical visualization.

## Technical Context

**Language/Version**: Python 3.11+ (available in modern Debian/Ubuntu LXC containers)

**Primary Dependencies**:
- Backend: FastAPI (web framework), Uvicorn (ASGI server), APScheduler (background scheduling), requests (HTTP client), psutil (system metrics), sqlite3 (built-in), pydantic (data validation)
- Frontend: Vanilla HTML5/CSS3/JavaScript (ES6+), Chart.js (via CDN for historical graphs)

**Storage**: SQLite 3 (single file database at `/opt/media-stats/data/metrics.db`, no separate database server needed)

**Testing**: pytest (unit tests), pytest-httpx (API mocking), pytest-asyncio (async tests)

**Target Platform**: Linux (Debian 12+ or Ubuntu 22.04+ LXC container in Proxmox VE 7+)

**Project Type**: Web application (single-page dashboard with backend API)

**Performance Goals**:
- API response time: <100ms for current metrics, <500ms for historical data queries
- Dashboard load time: <2 seconds
- Support 5-10 concurrent users (single household/admin use case)
- Metric collection overhead: <5% CPU, <100MB RAM
- Background collectors: 30s interval (download speed), 5min interval (disk/library)

**Constraints**:
- No external dependencies requiring compilation (pure Python)
- Must run without internet access after initial setup (frontend assets served locally)
- Single-file deployment preferred where possible (SQLite, minimal Python files)
- Container size: <200MB
- Vanilla JavaScript only (no build pipeline, no npm/webpack)

**Scale/Scope**:
- Single user/household deployment
- ~2.5M metric data points over 30 days (download: 86,400 points; disk: 17,280 points; library: 8,640 points)
- 3 external API integrations (SABNZBD, Jellyfin, Proxmox/psutil for disk stats)
- Database size: ~20MB with 30 days of data + indexes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Quality Gates (from Constitution v1.0.0)

1. **✅ Tests Pass**: TDD approach - tests written for all API endpoints, metric collectors, and database operations
2. **✅ Coverage**: Target 80% minimum coverage for Python backend; frontend JavaScript has integration tests via pytest-httpx
3. **✅ Linting**: Python: `ruff` (fast, modern); JavaScript: `eslint` with airbnb-base config
4. **✅ Type Checking**: Python: `mypy` with strict mode, type hints for all functions and API models
5. **✅ Performance**: APScheduler with ThreadPoolExecutor prevents blocking; SQLite indexed queries; no N+1 issues; efficient DOM updates
6. **✅ Security Scan**: `bandit` for Python security scan; Basic Auth for dashboard; no external user input (config-driven); API keys stored securely
7. **✅ Code Review**: All code undergoes review before merge (GitHub PR workflow)
8. **✅ Build Success**: Python package with `pyproject.toml`; systemd service; LXC deployment script tested
9. **✅ Accessibility**: Dashboard meets WCAG 2.1 Level AA (semantic HTML, ARIA labels, keyboard navigation, 4.5:1 contrast ratio, responsive design)

### Principle Alignment

- **Code Quality First**: Pure Python with comprehensive type hints, clear module separation (collectors/models/api), documented functions with docstrings
- **Test-Driven Development**: Tests written before implementation for all metric collectors, API endpoints, and database queries; pytest fixtures for reproducibility
- **User Experience Consistency**: Responsive CSS Grid layout, consistent status colors (green/yellow/red), loading states for all async operations, mobile-optimized touch targets
- **Performance Requirements**: Background metric collection via APScheduler prevents UI blocking; indexed SQLite queries (<100ms); frontend uses requestAnimationFrame for smooth updates
- **Simplicity and Maintainability**: Minimal dependencies (FastAPI, APScheduler, psutil), no framework overhead on frontend, single SQLite file for persistence, vanilla JS eliminates build tooling

### Violations/Justifications

**None**: This architecture aligns with all constitutional principles. The choice of vanilla JavaScript over React/Vue is deliberate to minimize complexity and dependencies, consistent with Principle V (Simplicity and Maintainability).

## Project Structure

### Documentation (this feature)

```text
specs/001-media-stats-monitor/
├── spec.md              # Feature specification (user stories, requirements)
├── plan.md              # This file - implementation plan
├── research.md          # API research (SABNZBD, Jellyfin, scheduling)
├── data-model.md        # Database schema and entities
├── quickstart.md        # Deployment guide
├── contracts/
│   └── api-spec.yaml    # OpenAPI 3.0 specification
└── tasks.md             # Task breakdown (generated by /speckit.tasks)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── __init__.py
│   ├── server.py           # FastAPI application + Uvicorn server
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py       # API endpoints (/metrics/*, /health, /config)
│   │   └── auth.py         # Basic authentication middleware
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── base.py         # Base collector class with retry logic
│   │   ├── sabnzbd.py      # SABNZBD API client (download metrics)
│   │   ├── jellyfin.py     # Jellyfin API client (library stats)
│   │   └── disk.py         # Disk usage collector (psutil)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── database.py     # SQLite connection, schema creation, migrations
│   │   └── metrics.py      # Metric data classes and query methods
│   ├── scheduler.py        # APScheduler background job manager
│   └── config.py           # Configuration loading (YAML + env vars)
├── tests/
│   ├── unit/
│   │   ├── test_collectors.py   # Collector unit tests with mocked APIs
│   │   ├── test_models.py       # Database model tests
│   │   └── test_api.py          # API endpoint tests
│   ├── integration/
│   │   └── test_end_to_end.py   # Full workflow tests
│   └── conftest.py              # pytest fixtures (mock DB, test client)
├── requirements.txt        # Python dependencies
├── pyproject.toml          # Project metadata, tool configs (mypy, ruff)
└── README.md               # Backend setup and architecture

frontend/
├── index.html              # Main dashboard page (single-page app)
├── css/
│   ├── main.css            # Dashboard styles (CSS Grid layout)
│   └── responsive.css      # Mobile/tablet media queries
├── js/
│   ├── app.js              # Main application logic, initialization
│   ├── api-client.js       # API communication layer (fetch wrapper)
│   ├── dashboard.js        # Dashboard rendering and real-time updates
│   └── charts.js           # Chart.js configurations for historical graphs
└── assets/
    └── favicon.ico

deployment/
├── lxc-setup.sh            # LXC container creation and setup script
├── systemd/
│   └── media-stats.service  # systemd service file
├── config/
│   └── config.example.yaml # Example configuration file
└── scripts/
    └── backup-db.sh        # Daily database backup script

.
├── pyproject.toml          # Root project configuration
├── requirements.txt        # Python dependencies
├── README.md               # Project overview and quick start
└── .env.example            # Environment variables template
```

**Structure Decision**: Web application structure selected (backend + frontend separation). Backend serves frontend static files and provides JSON API endpoints. This structure supports:
- Clear separation of concerns (API logic vs. presentation)
- Independent testing of backend and frontend
- Simple deployment (single Python process serves everything)
- LXC container compatibility (all files in one directory tree)

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

**No violations** - Architecture is straightforward:
- Single Python process (FastAPI + APScheduler)
- SQLite file database (no external DB server)
- Vanilla JavaScript (no build pipeline)
- Three well-documented external APIs (SABNZBD, Jellyfin, psutil)
- Standard web application patterns (REST API, polling for updates)
