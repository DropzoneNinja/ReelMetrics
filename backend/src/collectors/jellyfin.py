"""Jellyfin API client for collecting media library statistics.

This collector fetches movie, series, and episode counts from the Jellyfin
API using the Items/Counts endpoint.
"""

import logging
from datetime import datetime
from typing import Any

import requests
from requests.exceptions import ConnectionError, HTTPError, Timeout

from backend.src.collectors.base import BaseCollector
from backend.src.config import JellyfinConfig

logger = logging.getLogger(__name__)


class JellyfinCollector(BaseCollector):
    """Collects media library statistics from Jellyfin API."""

    def __init__(self, config: JellyfinConfig) -> None:
        """Initialize Jellyfin collector.

        Args:
            config: Jellyfin configuration with base URL and API key
        """
        super().__init__(name="jellyfin", max_retries=3, backoff_factor=2.0)
        self.config = config
        self.base_url = config.base_url

    def collect(self) -> dict[str, Any]:
        """Collect current library statistics from Jellyfin.

        Returns:
            dict: Library metrics including movie, series, and episode counts

        Raises:
            ConnectionError: If Jellyfin is unreachable
            HTTPError: If API returns error status
            Timeout: If request times out
            ValueError: If API response is invalid
        """
        headers = {
            "X-Emby-Token": self.config.api_key,
            "Accept": "application/json"
        }

        try:
            # Get item counts from Jellyfin
            response = requests.get(
                f"{self.base_url}/Items/Counts",
                headers=headers,
                timeout=10  # 10 second timeout
            )
            response.raise_for_status()
            counts_data = response.json()

        except ConnectionError as e:
            self.logger.error(f"Cannot connect to Jellyfin at {self.base_url}: {e}")
            raise

        except Timeout as e:
            self.logger.error(f"Jellyfin request timed out after 10 seconds: {e}")
            raise

        except HTTPError as e:
            if e.response.status_code == 401 or e.response.status_code == 403:
                self.logger.error(f"Jellyfin API key authentication failed: {e}")
                raise ValueError("Invalid Jellyfin API key") from e
            else:
                self.logger.error(f"Jellyfin API returned error: {e}")
                raise

        except ValueError as e:
            self.logger.error(f"Invalid JSON response from Jellyfin: {e}")
            raise

        # Parse response and extract metrics
        try:
            metrics = self._parse_counts_data(counts_data)
            self.logger.debug(f"Collected metrics: {metrics}")
            return metrics

        except (KeyError, ValueError, TypeError) as e:
            self.logger.error(f"Failed to parse Jellyfin counts data: {e}")
            raise ValueError(f"Invalid counts data structure: {e}") from e

    def _parse_counts_data(self, counts_data: dict[str, Any]) -> dict[str, Any]:
        """Parse counts data into standardized metrics.

        Args:
            counts_data: Jellyfin counts data

        Returns:
            dict: Standardized library metrics

        Raises:
            KeyError: If required fields are missing
            ValueError: If field values are invalid
        """
        # Extract counts from response
        movie_count = int(counts_data.get("MovieCount", 0))
        series_count = int(counts_data.get("SeriesCount", 0))
        episode_count = int(counts_data.get("EpisodeCount", 0))

        # Get last scan time (if available in the response)
        # Note: Jellyfin doesn't always provide this in Counts endpoint
        last_scan_time = None

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "movie_count": movie_count,
            "series_count": series_count,
            "episode_count": episode_count,
            "connection_status": "Connected",
            "last_scan_time": last_scan_time
        }

    def get_connection_status(self) -> str:
        """Test connection to Jellyfin and return status.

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
