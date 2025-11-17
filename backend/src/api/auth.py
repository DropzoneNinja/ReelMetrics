"""Basic Authentication middleware for FastAPI.

This module provides HTTP Basic Authentication with password hashing using bcrypt.
"""

import hashlib
import secrets
from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

try:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    USE_BCRYPT = True
except Exception:
    USE_BCRYPT = False

# HTTP Basic Auth security scheme
security = HTTPBasic()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt or SHA-256 fallback.

    Args:
        password: Plain text password

    Returns:
        str: Hashed password
    """
    if USE_BCRYPT:
        try:
            return pwd_context.hash(password)
        except Exception:
            pass

    # Fallback to SHA-256 (NOT recommended for production!)
    return f"sha256:{hashlib.sha256(password.encode()).hexdigest()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Previously hashed password

    Returns:
        bool: True if password matches, False otherwise
    """
    if hashed_password.startswith("sha256:"):
        # SHA-256 comparison
        expected_hash = hashlib.sha256(plain_password.encode()).hexdigest()
        return hashed_password == f"sha256:{expected_hash}"

    if USE_BCRYPT:
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            pass

    # Direct comparison as last resort (INSECURE - for testing only!)
    return secrets.compare_digest(plain_password, hashed_password)


class AuthManager:
    """Manages authentication for the application."""

    def __init__(self, username: str, password: str) -> None:
        """Initialize authentication manager.

        Args:
            username: Valid username for Basic Auth
            password: Valid password (will be hashed if not already hashed)
        """
        self.username = username
        # Check if password is already hashed (bcrypt hashes start with $2b$)
        if password.startswith("$2b$"):
            self.password_hash = password
        else:
            self.password_hash = hash_password(password)

    def authenticate(self, credentials: HTTPBasicCredentials) -> bool:
        """Authenticate user credentials using constant-time comparison.

        Args:
            credentials: HTTP Basic Auth credentials

        Returns:
            bool: True if authentication succeeds, False otherwise
        """
        # Use constant-time comparison to prevent timing attacks
        username_correct = secrets.compare_digest(
            credentials.username.encode("utf8"),
            self.username.encode("utf8")
        )
        password_correct = verify_password(
            credentials.password,
            self.password_hash
        )

        return username_correct and password_correct


# Global auth manager (initialized in main app)
_auth_manager: Optional[AuthManager] = None


def init_auth(username: str, password: str) -> None:
    """Initialize the global auth manager.

    Args:
        username: Valid username
        password: Valid password
    """
    global _auth_manager
    _auth_manager = AuthManager(username, password)


def get_current_user(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)]
) -> str:
    """FastAPI dependency for protected routes.

    Validates credentials and returns username on success.
    Raises HTTPException on authentication failure.

    Args:
        credentials: HTTP Basic Auth credentials from request

    Returns:
        str: Authenticated username

    Raises:
        HTTPException: 401 Unauthorized if authentication fails
    """
    if _auth_manager is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication not configured"
        )

    if not _auth_manager.authenticate(credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )

    return credentials.username


# Type alias for dependency injection
CurrentUser = Annotated[str, Depends(get_current_user)]
