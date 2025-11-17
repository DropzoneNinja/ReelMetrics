"""Configuration management with YAML and environment variable support.

This module provides configuration loading and validation using Pydantic models.
Configuration can be loaded from YAML files and overridden by environment variables.
"""

import os
from pathlib import Path
from typing import Any, Union

import yaml
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings


class SABNZBDConfig(BaseModel):
    """SABNZBD API configuration."""

    host: str = Field(description="SABNZBD server hostname or IP")
    port: int = Field(ge=1, le=65535, description="SABNZBD server port")
    api_key: str = Field(min_length=1, description="SABNZBD API key")

    @field_validator("host")
    @classmethod
    def validate_host(cls, v: str) -> str:
        """Validate hostname is not empty."""
        if not v.strip():
            raise ValueError("Host cannot be empty")
        return v.strip()


class JellyfinConfig(BaseModel):
    """Jellyfin API configuration."""

    base_url: str = Field(description="Jellyfin server base URL")
    api_key: str = Field(min_length=1, description="Jellyfin API key")

    @field_validator("base_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate and normalize base URL."""
        if not v.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        return v.rstrip("/")


class DiskConfig(BaseModel):
    """Disk monitoring configuration."""

    monitored_volumes: list[str] = Field(
        default_factory=lambda: ["/"],
        description="List of volume paths to monitor"
    )

    @field_validator("monitored_volumes")
    @classmethod
    def validate_volumes(cls, v: list[str]) -> list[str]:
        """Validate volume paths are not empty."""
        if not v:
            raise ValueError("At least one monitored volume required")
        return [path.rstrip("/") or "/" for path in v]


class CollectionConfig(BaseModel):
    """Metric collection interval configuration."""

    download_interval_seconds: int = Field(
        default=30,
        ge=10,
        le=300,
        description="SABNZBD collection interval in seconds"
    )
    disk_interval_minutes: int = Field(
        default=5,
        ge=1,
        le=60,
        description="Disk usage collection interval in minutes"
    )
    library_interval_minutes: int = Field(
        default=5,
        ge=1,
        le=60,
        description="Library stats collection interval in minutes"
    )


class ServerConfig(BaseModel):
    """Web server configuration."""

    host: str = Field(default="0.0.0.0", description="Server bind host")
    port: int = Field(default=8080, ge=1, le=65535, description="Server port")


class AuthConfig(BaseModel):
    """Authentication configuration."""

    username: str = Field(min_length=1, description="Basic auth username")
    password: str = Field(min_length=8, description="Basic auth password")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if v == "changeme":
            raise ValueError("Please change the default password")
        return v


class DatabaseConfig(BaseModel):
    """Database configuration."""

    path: str = Field(default="data/metrics.db", description="SQLite database path")


class RetentionConfig(BaseModel):
    """Data retention configuration."""

    retention_days: int = Field(
        default=30,
        ge=1,
        le=365,
        description="Number of days to retain metrics"
    )


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Log level")
    file: str = Field(default="logs/media-stats.log", description="Log file path")

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v_upper


class Config(BaseSettings):
    """Main application configuration."""

    sabnzbd: SABNZBDConfig
    jellyfin: JellyfinConfig
    disk: DiskConfig = Field(default_factory=DiskConfig)
    collection: CollectionConfig = Field(default_factory=CollectionConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    auth: AuthConfig
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    retention: RetentionConfig = Field(default_factory=RetentionConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    class Config:
        """Pydantic configuration."""

        env_prefix = ""
        env_nested_delimiter = "_"
        case_sensitive = False


def load_config(config_path: Union[str, Path] = "deployment/config/config.yaml") -> Config:
    """Load configuration from YAML file with environment variable overrides.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Config: Validated configuration object

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If configuration validation fails
    """
    config_file = Path(config_path)

    if not config_file.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n"
            f"Copy deployment/config/config.example.yaml to {config_path}"
        )

    # Load YAML configuration
    with open(config_file) as f:
        yaml_config = yaml.safe_load(f)

    # Merge with environment variables (env vars take precedence)
    merged_config = _merge_env_vars(yaml_config)

    # Validate and return
    return Config(**merged_config)


def _merge_env_vars(yaml_config: dict[str, Any]) -> dict[str, Any]:
    """Merge environment variables into YAML configuration.

    Environment variables take precedence over YAML values.
    Format: SECTION_KEY=value (e.g., SABNZBD_HOST=localhost)

    Args:
        yaml_config: Configuration from YAML file

    Returns:
        dict: Merged configuration
    """
    merged = yaml_config.copy()

    # Environment variable mapping
    env_mappings = {
        "SABNZBD_HOST": ("sabnzbd", "host"),
        "SABNZBD_PORT": ("sabnzbd", "port"),
        "SABNZBD_API_KEY": ("sabnzbd", "api_key"),
        "JELLYFIN_BASE_URL": ("jellyfin", "base_url"),
        "JELLYFIN_API_KEY": ("jellyfin", "api_key"),
        "SERVER_HOST": ("server", "host"),
        "SERVER_PORT": ("server", "port"),
        "AUTH_USERNAME": ("auth", "username"),
        "AUTH_PASSWORD": ("auth", "password"),
        "DATABASE_PATH": ("database", "path"),
        "RETENTION_DAYS": ("retention", "retention_days"),
        "LOG_LEVEL": ("logging", "level"),
        "LOG_FILE": ("logging", "file"),
    }

    for env_var, (section, key) in env_mappings.items():
        if env_value := os.getenv(env_var):
            if section not in merged:
                merged[section] = {}
            # Type conversion for numeric values
            if env_var.endswith("_PORT") or env_var == "RETENTION_DAYS":
                merged[section][key] = int(env_value)
            else:
                merged[section][key] = env_value

    return merged
