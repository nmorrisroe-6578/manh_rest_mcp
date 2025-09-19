"""
Authentication manager for Project Sentry.
Handles OAuth2 token management with thread-safe singleton pattern.
"""

import threading
import time
from typing import Optional
import requests
import logging
from .config import config

logger = logging.getLogger(__name__)


class AuthManager:
    """Thread-safe singleton for managing authentication tokens."""
    
    _instance: Optional['AuthManager'] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> 'AuthManager':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        if hasattr(self, '_initialized'):
            return
        
        self._token: Optional[str] = None
        self._token_expiry: Optional[float] = None
        self._token_lock = threading.Lock()
        self._initialized = True
        
        # Authenticate immediately on initialization
        self._authenticate()
    
    def _authenticate(self) -> None:
        """Perform authentication and store the token."""
        try:
            auth_data = {
                "grant_type": "password",
                "username": config.username,
                "password": config.password
            }
            
            headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Basic {config.auth_basic_token}"
            }
            
            response = requests.post(
                config.auth_endpoint,
                data=auth_data,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            token_data = response.json()
            self._token = token_data.get("access_token")
            
            # Calculate expiry time (assume 1 hour if not provided)
            expires_in = token_data.get("expires_in", 3600)
            self._token_expiry = time.time() + expires_in - 60  # Refresh 1 minute early
            
            logger.info("Authentication successful")
            
        except requests.RequestException as e:
            logger.error(f"Authentication failed: {e}")
            raise RuntimeError(f"Failed to authenticate: {e}")
    
    def get_token(self) -> str:
        """Get a valid authentication token, refreshing if necessary."""
        with self._token_lock:
            # Check if token needs refresh
            if (self._token is None or 
                self._token_expiry is None or 
                time.time() >= self._token_expiry):
                logger.info("Token expired or missing, refreshing...")
                self._authenticate()
            
            if self._token is None:
                raise RuntimeError("Failed to obtain authentication token")
            
            return self._token
    
    def invalidate_token(self) -> None:
        """Invalidate the current token to force refresh on next request."""
        with self._token_lock:
            self._token = None
            self._token_expiry = None
            logger.info("Token invalidated")
