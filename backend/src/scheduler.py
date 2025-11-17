"""Background job scheduler using APScheduler with ThreadPoolExecutor.

This module manages scheduled metric collection jobs that run in the background
without blocking the main FastAPI application.
"""

import logging
import signal
import sys
from typing import Callable, Optional

from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)


class MetricsScheduler:
    """Manages background metric collection jobs."""

    def __init__(self, max_workers: int = 3) -> None:
        """Initialize scheduler with thread pool.

        Args:
            max_workers: Maximum number of concurrent collector threads
        """
        self.scheduler = BackgroundScheduler(
            executors={"default": ThreadPoolExecutor(max_workers=max_workers)},
            job_defaults={
                "coalesce": False,  # Queue missed runs instead of skipping
                "max_instances": 1,  # Prevent overlapping executions
            },
        )
        self._setup_shutdown_handler()

    def add_job(
        self,
        func: Callable[[], None],
        interval_seconds: int,
        job_id: str,
    ) -> None:
        """Add a scheduled job.

        Args:
            func: Function to execute
            interval_seconds: Execution interval in seconds
            job_id: Unique job identifier
        """
        self.scheduler.add_job(
            func,
            "interval",
            seconds=interval_seconds,
            id=job_id,
            replace_existing=True,
        )
        logger.info(f"Scheduled job '{job_id}' every {interval_seconds}s")

    def start(self) -> None:
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started successfully")

    def shutdown(self, wait: bool = True) -> None:
        """Gracefully shutdown the scheduler.

        Args:
            wait: If True, wait for running jobs to complete
        """
        if self.scheduler.running:
            logger.info("Shutting down scheduler...")
            self.scheduler.shutdown(wait=wait)
            logger.info("Scheduler shutdown complete")

    def _setup_shutdown_handler(self) -> None:
        """Set up graceful shutdown on SIGINT/SIGTERM."""

        def signal_handler(signum: int, frame: object) -> None:
            """Handle shutdown signals."""
            logger.info(f"Received signal {signum}, initiating graceful shutdown")
            self.shutdown(wait=True)
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)


# Global scheduler instance
_scheduler: Optional[MetricsScheduler] = None


def get_scheduler(max_workers: int = 3) -> MetricsScheduler:
    """Get or create the global scheduler instance.

    Args:
        max_workers: Maximum number of concurrent threads

    Returns:
        MetricsScheduler: Global scheduler instance
    """
    global _scheduler
    if _scheduler is None:
        _scheduler = MetricsScheduler(max_workers=max_workers)
    return _scheduler
