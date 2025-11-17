"""API routes for Media Stats Monitor.

This module defines all REST API endpoints for the application.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, Request

from backend.src.api.auth import CurrentUser

logger = logging.getLogger(__name__)

# Create API router
router = APIRouter()


@router.get("/health", tags=["System"])
async def health_check() -> dict[str, Any]:
    """Health check endpoint (no authentication required).

    Returns service health status and timestamp.

    Returns:
        dict: Health status information
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service": "media-stats-monitor",
        "version": "0.1.0"
    }


@router.get("/metrics/current", tags=["Metrics"])
async def get_current_metrics(
    request: Request,
    username: CurrentUser
) -> dict[str, Any]:
    """Get current metrics from all collectors.

    Requires authentication.

    Args:
        request: FastAPI request object (contains app state)
        username: Authenticated user (from dependency)

    Returns:
        dict: Current metrics for download, disk, and library

    Raises:
        HTTPException: If metrics collection fails
    """
    try:
        db = request.app.state.db

        # Get latest download metric from database
        download_data = db.get_latest_download_metric()

        if download_data is None:
            # No data collected yet
            download_metric = {
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "speed_bytes_per_sec": 0,
                "queue_size": 0,
                "queue_size_bytes": 0,
                "time_left_seconds": None,
                "status": "Idle",
                "connection_status": "Unreachable",
                "message": "No data collected yet. Waiting for first collection cycle."
            }
        else:
            download_metric = download_data

        # Calculate derived fields for download metric
        download_metric["speed_mbps"] = round(
            (download_metric["speed_bytes_per_sec"] * 8) / (1024 * 1024), 2
        )
        download_metric["queue_size_gb"] = round(
            download_metric["queue_size_bytes"] / (1024 ** 3), 2
        )

        # Format time_left as HH:MM:SS
        if download_metric.get("time_left_seconds"):
            seconds = download_metric["time_left_seconds"]
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60
            download_metric["time_left"] = f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            download_metric["time_left"] = None

        # Get latest disk metrics from database (US2)
        disk_metrics_data = db.get_latest_disk_metrics()
        disk_metrics = []

        for disk_data in disk_metrics_data:
            # Calculate derived fields
            disk_metric = disk_data.copy()
            disk_metric["total_gb"] = round(disk_metric["total_bytes"] / (1024 ** 3), 2)
            disk_metric["used_gb"] = round(disk_metric["used_bytes"] / (1024 ** 3), 2)
            disk_metric["available_gb"] = round(disk_metric["available_bytes"] / (1024 ** 3), 2)

            # Determine warning level
            percent = disk_metric["percent_used"]
            if percent >= 90:
                disk_metric["warning_level"] = "critical"
            elif percent >= 80:
                disk_metric["warning_level"] = "warning"
            else:
                disk_metric["warning_level"] = "normal"

            disk_metrics.append(disk_metric)

        # Get latest library metrics from database (US3)
        library_data = db.get_latest_library_metric()

        if library_data is None:
            # No data collected yet
            library_metric = {
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "movie_count": 0,
                "series_count": 0,
                "episode_count": 0,
                "connection_status": "Unreachable",
                "last_scan_time": None,
                "message": "No data collected yet. Waiting for first collection cycle."
            }
        else:
            library_metric = library_data

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "download": download_metric,
            "disk": disk_metrics,
            "library": library_metric
        }

    except Exception as e:
        logger.exception(f"Failed to fetch current metrics: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch metrics"
        )


@router.get("/metrics/history/download", tags=["Metrics"])
async def get_download_history(
    request: Request,
    username: CurrentUser,
    hours: int = Query(default=24, ge=1, le=720, description="Number of hours of history to fetch")
) -> dict[str, Any]:
    """Get historical download metrics.

    Requires authentication.

    Args:
        request: FastAPI request object
        username: Authenticated user
        hours: Number of hours of history (1-720, default: 24)

    Returns:
        dict: Historical download metrics

    Raises:
        HTTPException: If query fails
    """
    try:
        db = request.app.state.db

        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        # Query historical data
        metrics = db.get_download_metrics_history(
            start_time=start_time.isoformat() + "Z",
            end_time=end_time.isoformat() + "Z"
        )

        # Calculate derived fields
        for metric in metrics:
            metric["speed_mbps"] = round((metric["speed_bytes_per_sec"] * 8) / (1024 * 1024), 2)
            metric["queue_size_gb"] = round(metric["queue_size_bytes"] / (1024 ** 3), 2)

        return {
            "start_time": start_time.isoformat() + "Z",
            "end_time": end_time.isoformat() + "Z",
            "hours": hours,
            "count": len(metrics),
            "metrics": metrics
        }

    except Exception as e:
        logger.exception(f"Failed to fetch download history: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch download history"
        )


@router.get("/metrics/history/disk", tags=["Metrics"])
async def get_disk_history(
    request: Request,
    username: CurrentUser,
    hours: int = Query(default=24, ge=1, le=720, description="Number of hours of history to fetch"),
    volume: Optional[str] = Query(default=None, description="Filter by volume path")
) -> dict[str, Any]:
    """Get historical disk metrics.

    Requires authentication.

    Args:
        request: FastAPI request object
        username: Authenticated user
        hours: Number of hours of history (1-720, default: 24)
        volume: Optional volume path filter

    Returns:
        dict: Historical disk metrics

    Raises:
        HTTPException: If query fails
    """
    try:
        db = request.app.state.db

        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        # Query historical data
        metrics = db.get_disk_metrics_history(
            start_time=start_time.isoformat() + "Z",
            end_time=end_time.isoformat() + "Z",
            volume_path=volume
        )

        # Calculate derived fields
        for metric in metrics:
            metric["total_gb"] = round(metric["total_bytes"] / (1024 ** 3), 2)
            metric["used_gb"] = round(metric["used_bytes"] / (1024 ** 3), 2)
            metric["available_gb"] = round(metric["available_bytes"] / (1024 ** 3), 2)

        return {
            "start_time": start_time.isoformat() + "Z",
            "end_time": end_time.isoformat() + "Z",
            "hours": hours,
            "volume_filter": volume,
            "count": len(metrics),
            "metrics": metrics
        }

    except Exception as e:
        logger.exception(f"Failed to fetch disk history: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch disk history"
        )


@router.get("/metrics/history/library", tags=["Metrics"])
async def get_library_history(
    request: Request,
    username: CurrentUser,
    hours: int = Query(default=24, ge=1, le=720, description="Number of hours of history to fetch")
) -> dict[str, Any]:
    """Get historical library metrics.

    Requires authentication.

    Args:
        request: FastAPI request object
        username: Authenticated user
        hours: Number of hours of history (1-720, default: 24)

    Returns:
        dict: Historical library metrics

    Raises:
        HTTPException: If query fails
    """
    try:
        db = request.app.state.db

        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        # Query historical data
        metrics = db.get_library_metrics_history(
            start_time=start_time.isoformat() + "Z",
            end_time=end_time.isoformat() + "Z"
        )

        # Calculate total items for each record
        for metric in metrics:
            metric["total_items"] = metric["movie_count"] + metric["series_count"] + metric["episode_count"]

        return {
            "start_time": start_time.isoformat() + "Z",
            "end_time": end_time.isoformat() + "Z",
            "hours": hours,
            "count": len(metrics),
            "metrics": metrics
        }

    except Exception as e:
        logger.exception(f"Failed to fetch library history: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch library history"
        )
