"""Disk usage collector using psutil.

This module collects disk usage statistics for configured volumes/mount points.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List

import psutil

from backend.src.collectors.base import BaseCollector
from backend.src.config import DiskConfig

logger = logging.getLogger(__name__)


class DiskCollector(BaseCollector):
    """Collects disk usage statistics for monitored volumes."""

    def __init__(self, config: DiskConfig) -> None:
        """Initialize disk usage collector.

        Args:
            config: Disk configuration with monitored volumes
        """
        super().__init__(name="disk", max_retries=2, backoff_factor=1.5)
        self.config = config
        self.monitored_volumes = config.monitored_volumes

    def collect(self) -> List[Dict[str, Any]]:
        """Collect disk usage for all monitored volumes.

        Returns:
            List of disk metric dictionaries, one per volume

        Raises:
            Exception: If disk usage collection fails for all volumes
        """
        timestamp = datetime.utcnow().isoformat() + "Z"
        metrics: List[Dict[str, Any]] = []
        errors: List[str] = []

        for volume_path in self.monitored_volumes:
            try:
                metric = self._collect_volume_usage(volume_path, timestamp)
                metrics.append(metric)
            except Exception as e:
                error_msg = f"Failed to collect disk usage for {volume_path}: {e}"
                self.logger.warning(error_msg)
                errors.append(error_msg)

        # If all volumes failed, raise exception
        if not metrics and errors:
            raise Exception(f"All disk collections failed: {'; '.join(errors)}")

        return metrics

    def _collect_volume_usage(self, volume_path: str, timestamp: str) -> Dict[str, Any]:
        """Collect disk usage for a single volume.

        Args:
            volume_path: Mount point path (e.g., '/', '/mnt/media')
            timestamp: ISO 8601 timestamp

        Returns:
            Dict with disk usage metrics

        Raises:
            FileNotFoundError: If volume path doesn't exist
            PermissionError: If no permission to access volume
            OSError: If disk usage query fails
        """
        # Get disk usage statistics
        usage = psutil.disk_usage(volume_path)

        # Calculate percentage used
        percent_used = (usage.used / usage.total) * 100 if usage.total > 0 else 0

        return {
            "timestamp": timestamp,
            "volume_path": volume_path,
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "available_bytes": usage.free,
            "percent_used": round(percent_used, 2)
        }

    def get_all_volumes_usage(self) -> List[Dict[str, Any]]:
        """Get disk usage for all monitored volumes with retry logic.

        This is the main entry point for scheduled collection.

        Returns:
            List of disk metrics, or empty list on failure
        """
        result = self.safe_collect()
        return result if result is not None else []
