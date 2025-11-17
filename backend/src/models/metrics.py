"""Pydantic models for metric data validation and serialization.

This module defines data models for all metric types: downloads, disk usage,
and media library statistics.
"""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class DownloadMetric(BaseModel):
    """Download metric from SABNZBD."""

    timestamp: str = Field(
        description="ISO 8601 timestamp with timezone",
        examples=["2025-11-17T14:30:00Z"]
    )
    speed_bytes_per_sec: int = Field(
        ge=0,
        description="Download speed in bytes per second"
    )
    queue_size: int = Field(
        ge=0,
        description="Number of items in download queue"
    )
    queue_size_bytes: int = Field(
        ge=0,
        description="Total size of queued downloads in bytes"
    )
    time_left_seconds: Optional[int] = Field(
        default=None,
        ge=0,
        description="Estimated completion time in seconds (null if idle)"
    )
    status: Literal["Downloading", "Idle", "Paused", "Error"] = Field(
        description="Current download status"
    )
    connection_status: Literal["Connected", "Unreachable", "AuthError"] = Field(
        description="SABNZBD connection status"
    )

    @property
    def speed_mbps(self) -> float:
        """Get download speed in megabits per second."""
        return (self.speed_bytes_per_sec * 8) / (1024 * 1024)

    @property
    def queue_size_gb(self) -> float:
        """Get queue size in gigabytes."""
        return self.queue_size_bytes / (1024 ** 3)

    @property
    def time_left_formatted(self) -> Optional[str]:
        """Get time remaining as formatted string (HH:MM:SS)."""
        if self.time_left_seconds is None:
            return None

        hours = self.time_left_seconds // 3600
        minutes = (self.time_left_seconds % 3600) // 60
        seconds = self.time_left_seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class DiskMetric(BaseModel):
    """Disk usage metric for a storage volume."""

    timestamp: str = Field(
        description="ISO 8601 timestamp with timezone"
    )
    volume_path: str = Field(
        description="Mount point path",
        examples=["/", "/mnt/media"]
    )
    total_bytes: int = Field(
        gt=0,
        description="Total volume capacity in bytes"
    )
    used_bytes: int = Field(
        ge=0,
        description="Used space in bytes"
    )
    available_bytes: int = Field(
        ge=0,
        description="Available space in bytes"
    )
    percent_used: float = Field(
        ge=0,
        le=100,
        description="Usage percentage (0-100)"
    )

    @property
    def total_gb(self) -> float:
        """Get total capacity in gigabytes."""
        return self.total_bytes / (1024 ** 3)

    @property
    def used_gb(self) -> float:
        """Get used space in gigabytes."""
        return self.used_bytes / (1024 ** 3)

    @property
    def available_gb(self) -> float:
        """Get available space in gigabytes."""
        return self.available_bytes / (1024 ** 3)

    @property
    def warning_level(self) -> Literal["normal", "warning", "critical"]:
        """Get warning level based on usage percentage."""
        if self.percent_used >= 90:
            return "critical"
        elif self.percent_used >= 80:
            return "warning"
        else:
            return "normal"


class MediaStats(BaseModel):
    """Media library statistics from Jellyfin."""

    timestamp: str = Field(
        description="ISO 8601 timestamp with timezone"
    )
    movie_count: int = Field(
        ge=0,
        description="Total movies in library"
    )
    series_count: int = Field(
        ge=0,
        description="Total TV series in library"
    )
    episode_count: int = Field(
        ge=0,
        description="Total episodes in library"
    )
    connection_status: Literal["Connected", "Unreachable", "AuthError"] = Field(
        description="Jellyfin connection status"
    )
    last_scan_time: Optional[str] = Field(
        default=None,
        description="Last library scan timestamp from Jellyfin"
    )


class CurrentMetricsResponse(BaseModel):
    """Response model for /api/v1/metrics/current endpoint."""

    timestamp: str = Field(
        description="Response generation timestamp"
    )
    download: DownloadMetric = Field(
        description="Current download metrics from SABNZBD"
    )
    disk: List[DiskMetric] = Field(
        description="Current disk usage for all monitored volumes"
    )
    library: MediaStats = Field(
        description="Current media library statistics from Jellyfin"
    )


class HealthResponse(BaseModel):
    """Response model for /api/v1/health endpoint."""

    status: Literal["healthy", "degraded", "unavailable"] = Field(
        description="Overall service health status"
    )
    timestamp: str = Field(
        description="Health check timestamp"
    )
    service: str = Field(
        default="media-stats-monitor",
        description="Service name"
    )
    version: str = Field(
        default="0.1.0",
        description="Service version"
    )
