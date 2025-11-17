"""SABNZBD API client for collecting download metrics.

This collector fetches download speed, queue status, and estimated completion
time from the SABNZBD API using the mode=queue endpoint.
"""

import logging
from datetime import datetime
from typing import Any

import requests
from requests.exceptions import ConnectionError, HTTPError, Timeout

from backend.src.collectors.base import BaseCollector
from backend.src.config import SABNZBDConfig

logger = logging.getLogger(__name__)


class SABNZBDCollector(BaseCollector):
    """Collects download metrics from SABNZBD API."""

    def __init__(self, config: SABNZBDConfig) -> None:
        """Initialize SABNZBD collector.

        Args:
            config: SABNZBD configuration with host, port, and API key
        """
        super().__init__(name="sabnzbd", max_retries=3, backoff_factor=2.0)
        self.config = config
        self.base_url = f"http://{config.host}:{config.port}/api"

    def collect(self) -> dict[str, Any]:
        """Collect current download metrics from SABNZBD.

        Returns:
            dict: Download metrics including speed, queue size, status

        Raises:
            ConnectionError: If SABNZBD is unreachable
            HTTPError: If API returns error status
            Timeout: If request times out
            ValueError: If API response is invalid
        """
        params = {
            "mode": "queue",
            "apikey": self.config.api_key,
            "output": "json"
        }

        try:
            response = requests.get(
                self.base_url,
                params=params,
                timeout=5  # 5 second timeout
            )
            response.raise_for_status()
            data = response.json()

        except ConnectionError as e:
            self.logger.error(f"Cannot connect to SABNZBD at {self.base_url}: {e}")
            raise

        except Timeout as e:
            self.logger.error(f"SABNZBD request timed out after 5 seconds: {e}")
            raise

        except HTTPError as e:
            if e.response.status_code == 401 or e.response.status_code == 403:
                self.logger.error(f"SABNZBD API key authentication failed: {e}")
                raise ValueError("Invalid SABNZBD API key") from e
            else:
                self.logger.error(f"SABNZBD API returned error: {e}")
                raise

        except ValueError as e:
            self.logger.error(f"Invalid JSON response from SABNZBD: {e}")
            raise

        # Validate response structure
        if "queue" not in data:
            raise ValueError("SABNZBD response missing 'queue' field")

        queue = data["queue"]

        # Extract metrics
        try:
            metrics = self._parse_queue_data(queue)
            self.logger.debug(f"Collected metrics: {metrics}")
            return metrics

        except (KeyError, ValueError, TypeError) as e:
            self.logger.error(f"Failed to parse SABNZBD queue data: {e}")
            raise ValueError(f"Invalid queue data structure: {e}") from e

    def _parse_queue_data(self, queue: dict[str, Any]) -> dict[str, Any]:
        """Parse queue data into standardized metrics.

        Args:
            queue: SABNZBD queue data

        Returns:
            dict: Standardized download metrics

        Raises:
            KeyError: If required fields are missing
            ValueError: If field values are invalid
        """
        # Get download speed (kbpersec field)
        speed_kbps = float(queue.get("kbpersec", 0))
        speed_bytes_per_sec = int(speed_kbps * 1024)

        # Get queue information
        queue_size = int(queue.get("noofslots", 0))

        # Parse queue size in bytes
        size_left = queue.get("sizeleft", "0 B")
        queue_size_bytes = self._parse_size_string(size_left)

        # Parse time remaining
        time_left_str = queue.get("timeleft", "0:00:00")
        time_left_seconds = self._parse_time_string(time_left_str)

        # Determine status
        status = queue.get("status", "Idle")
        if status == "Downloading" or speed_bytes_per_sec > 0:
            status = "Downloading"
        elif status in ["Paused", "Pausing"]:
            status = "Paused"
        elif status in ["Idle", "Fetching"]:
            status = "Idle"
        else:
            status = queue.get("status", "Idle")

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "speed_bytes_per_sec": speed_bytes_per_sec,
            "queue_size": queue_size,
            "queue_size_bytes": queue_size_bytes,
            "time_left_seconds": time_left_seconds if time_left_seconds > 0 else None,
            "status": status,
            "connection_status": "Connected"
        }

    def _parse_size_string(self, size_str: str) -> int:
        """Parse SABNZBD size string to bytes.

        Examples:
            "10.5 GB" -> 11274289152
            "500 MB" -> 524288000
            "0 B" -> 0

        Args:
            size_str: Size string from SABNZBD (e.g., "10.5 GB")

        Returns:
            int: Size in bytes
        """
        if not size_str or size_str == "0 B":
            return 0

        try:
            parts = size_str.strip().split()
            if len(parts) != 2:
                return 0

            value = float(parts[0])
            unit = parts[1].upper()

            multipliers = {
                "B": 1,
                "KB": 1024,
                "MB": 1024 ** 2,
                "GB": 1024 ** 3,
                "TB": 1024 ** 4,
            }

            return int(value * multipliers.get(unit, 1))

        except (ValueError, IndexError):
            self.logger.warning(f"Could not parse size string: {size_str}")
            return 0

    def _parse_time_string(self, time_str: str) -> int:
        """Parse SABNZBD time string to seconds.

        Examples:
            "0:16:44" -> 1004
            "1:30:00" -> 5400
            "0:00:00" -> 0

        Args:
            time_str: Time string from SABNZBD (format: "H:MM:SS")

        Returns:
            int: Time in seconds
        """
        if not time_str or time_str == "0:00:00":
            return 0

        try:
            parts = time_str.split(":")
            if len(parts) != 3:
                return 0

            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = int(parts[2])

            return hours * 3600 + minutes * 60 + seconds

        except (ValueError, IndexError):
            self.logger.warning(f"Could not parse time string: {time_str}")
            return 0

    def get_connection_status(self) -> str:
        """Test connection to SABNZBD and return status.

        Returns:
            str: Connection status ("Connected", "Unreachable", "AuthError")
        """
        try:
            self.collect()
            return "Connected"
        except ValueError:  # Auth error
            return "AuthError"
        except (ConnectionError, Timeout, HTTPError):
            return "Unreachable"
        except Exception as e:
            self.logger.exception(f"Unexpected error testing connection: {e}")
            return "Unreachable"
