"""Base collector class with retry logic and error handling.

This module provides a base class for all metric collectors with
built-in retry logic, exponential backoff, and structured logging.
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

logger = logging.getLogger(__name__)


class BaseCollector(ABC):
    """Abstract base class for metric collectors."""

    def __init__(self, name: str, max_retries: int = 3, backoff_factor: float = 2.0) -> None:
        """Initialize base collector.

        Args:
            name: Collector name for logging
            max_retries: Maximum number of retry attempts
            backoff_factor: Exponential backoff multiplier (e.g., 2.0 = 1s, 2s, 4s)
        """
        self.name = name
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.logger = logging.getLogger(f"{__name__}.{name}")

    @abstractmethod
    def collect(self) -> Any:
        """Collect metrics (to be implemented by subclasses).

        Returns:
            Any: Collected metric data

        Raises:
            Exception: If collection fails
        """
        pass

    def collect_with_retry(self) -> Optional[Any]:
        """Collect metrics with retry logic and exponential backoff.

        Returns:
            Optional[Any]: Collected data on success, None on failure

        Logs all attempts and final outcome.
        """
        last_exception: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                start_time = time.time()
                result = self.collect()
                duration = time.time() - start_time

                self.logger.info(
                    f"Collection successful (attempt {attempt}/{self.max_retries}, "
                    f"duration: {duration:.2f}s)"
                )
                return result

            except Exception as e:
                last_exception = e
                self.logger.warning(
                    f"Collection failed (attempt {attempt}/{self.max_retries}): "
                    f"{type(e).__name__}: {e}"
                )

                if attempt < self.max_retries:
                    # Calculate backoff delay: 1s, 2s, 4s, etc.
                    delay = self.backoff_factor ** (attempt - 1)
                    self.logger.debug(f"Retrying in {delay:.1f}s...")
                    time.sleep(delay)

        # All retries exhausted
        self.logger.error(
            f"Collection failed after {self.max_retries} attempts: {last_exception}"
        )
        return None

    def safe_collect(self) -> Optional[Any]:
        """Safely collect metrics without raising exceptions.

        This is the entry point for scheduled jobs. It catches all exceptions
        and returns None on failure to prevent scheduler from crashing.

        Returns:
            Optional[Any]: Collected data or None on error
        """
        try:
            return self.collect_with_retry()
        except Exception as e:
            self.logger.exception(f"Unexpected error in collector: {e}")
            return None
