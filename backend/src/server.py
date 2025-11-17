"""FastAPI application and server configuration.

This is the main entry point for the Media Stats Monitor backend.
It initializes the FastAPI app, sets up middleware, and configures the server.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.src.api import routes
from backend.src.api.auth import init_auth
from backend.src.config import Config, load_config
from backend.src.models.database import Database
from backend.src.scheduler import get_scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup and shutdown.

    Handles:
    - Configuration loading
    - Database initialization
    - Authentication setup
    - Scheduler startup
    - Graceful shutdown

    Args:
        app: FastAPI application instance

    Yields:
        None: Lifespan context
    """
    # Startup
    logger.info("Starting Media Stats Monitor...")

    # Load configuration
    try:
        config: Config = load_config()
        app.state.config = config
        logger.info("Configuration loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        raise

    # Initialize database
    try:
        db = Database(config.database.path)
        db.init_schema()
        app.state.db = db
        logger.info(f"Database initialized at {config.database.path}")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

    # Initialize authentication
    try:
        init_auth(config.auth.username, config.auth.password)
        logger.info("Authentication configured")
    except Exception as e:
        logger.error(f"Failed to configure authentication: {e}")
        raise

    # Start scheduler and register collectors
    try:
        scheduler = get_scheduler(max_workers=3)

        # Register SABNZBD collector (US1)
        from backend.src.collectors.sabnzbd import SABNZBDCollector

        def collect_sabnzbd_metrics() -> None:
            """Scheduled job to collect SABNZBD metrics."""
            try:
                collector = SABNZBDCollector(config.sabnzbd)
                metrics = collector.safe_collect()

                if metrics:
                    # Store in database
                    app.state.db.insert_download_metric(
                        timestamp=metrics["timestamp"],
                        speed_bytes_per_sec=metrics["speed_bytes_per_sec"],
                        queue_size=metrics["queue_size"],
                        queue_size_bytes=metrics["queue_size_bytes"],
                        time_left_seconds=metrics.get("time_left_seconds"),
                        status=metrics["status"],
                        connection_status=metrics["connection_status"]
                    )
                    logger.debug(f"SABNZBD metrics collected and stored")
                else:
                    logger.warning("SABNZBD collector returned no data")
            except Exception as e:
                logger.exception(f"Error in SABNZBD collection job: {e}")

        scheduler.add_job(
            collect_sabnzbd_metrics,
            interval_seconds=config.collection.download_interval_seconds,
            job_id="sabnzbd_collector"
        )

        # Register Disk collector (US2)
        from backend.src.collectors.disk import DiskCollector

        def collect_disk_metrics() -> None:
            """Scheduled job to collect disk metrics."""
            try:
                collector = DiskCollector(config.disk)
                metrics_list = collector.safe_collect()

                if metrics_list:
                    # Store each volume's metrics in database
                    for metrics in metrics_list:
                        app.state.db.insert_disk_metric(
                            timestamp=metrics["timestamp"],
                            volume_path=metrics["volume_path"],
                            total_bytes=metrics["total_bytes"],
                            used_bytes=metrics["used_bytes"],
                            available_bytes=metrics["available_bytes"],
                            percent_used=metrics["percent_used"]
                        )
                    logger.debug(f"Disk metrics collected and stored for {len(metrics_list)} volume(s)")
                else:
                    logger.warning("Disk collector returned no data")
            except Exception as e:
                logger.exception(f"Error in disk collection job: {e}")

        # Convert minutes to seconds for scheduler
        disk_interval_seconds = config.collection.disk_interval_minutes * 60

        scheduler.add_job(
            collect_disk_metrics,
            interval_seconds=disk_interval_seconds,
            job_id="disk_collector"
        )

        # Register Jellyfin collector (US3)
        from backend.src.collectors.jellyfin import JellyfinCollector

        def collect_jellyfin_metrics() -> None:
            """Scheduled job to collect Jellyfin library metrics."""
            try:
                collector = JellyfinCollector(config.jellyfin)
                metrics = collector.safe_collect()

                if metrics:
                    # Store in database
                    app.state.db.insert_library_metric(
                        timestamp=metrics["timestamp"],
                        movie_count=metrics["movie_count"],
                        series_count=metrics["series_count"],
                        episode_count=metrics["episode_count"],
                        connection_status=metrics["connection_status"],
                        last_scan_time=metrics.get("last_scan_time")
                    )
                    logger.debug(f"Jellyfin metrics collected and stored")
                else:
                    logger.warning("Jellyfin collector returned no data")
            except Exception as e:
                logger.exception(f"Error in Jellyfin collection job: {e}")

        # Convert minutes to seconds for scheduler
        library_interval_seconds = config.collection.library_interval_minutes * 60

        scheduler.add_job(
            collect_jellyfin_metrics,
            interval_seconds=library_interval_seconds,
            job_id="jellyfin_collector"
        )

        # Register data retention cleanup job (US4)
        from datetime import datetime, timedelta

        def cleanup_old_metrics() -> None:
            """Scheduled job to delete old metrics based on retention policy."""
            try:
                # Calculate cutoff time based on retention_days config
                retention_days = config.database.retention_days
                cutoff_time = datetime.utcnow() - timedelta(days=retention_days)
                cutoff_time_str = cutoff_time.isoformat() + "Z"

                logger.info(f"Starting metrics cleanup (deleting data older than {retention_days} days)")

                # Delete old metrics
                result = app.state.db.delete_old_metrics(cutoff_time_str)

                if result["total"] > 0:
                    logger.info(
                        f"Cleaned up {result['total']} old metrics: "
                        f"{result['download_metrics']} download, "
                        f"{result['disk_metrics']} disk, "
                        f"{result['library_stats']} library"
                    )
                else:
                    logger.debug("No old metrics to clean up")
            except Exception as e:
                logger.exception(f"Error in metrics cleanup job: {e}")

        # Run cleanup once per day (86400 seconds = 24 hours)
        scheduler.add_job(
            cleanup_old_metrics,
            interval_seconds=86400,
            job_id="metrics_cleanup"
        )

        scheduler.start()
        app.state.scheduler = scheduler
        logger.info("Scheduler started with SABNZBD, Disk, Jellyfin collectors, and metrics cleanup")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
        raise

    logger.info("✓ Application startup complete")

    yield  # Application is running

    # Shutdown
    logger.info("Shutting down application...")

    # Stop scheduler
    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown(wait=True)
        logger.info("Scheduler stopped")

    logger.info("✓ Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Media Stats Monitor API",
    description="REST API for monitoring SABNZBD, disk usage, and media library statistics",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Configure based on environment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(routes.router, prefix="/api/v1")

# Serve frontend static files
try:
    app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
    app.mount("/js", StaticFiles(directory="frontend/js"), name="js")
    app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")
except RuntimeError:
    logger.warning("Frontend directories not found, static file serving disabled")


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    """Serve the main dashboard HTML page.

    Returns:
        FileResponse: index.html file
    """
    return FileResponse("frontend/index.html")


if __name__ == "__main__":
    import uvicorn

    # Development server
    uvicorn.run(
        "backend.src.server:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
