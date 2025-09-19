"""
State management for Project Sentry.
Session-aware in-memory state store with thread-safe singleton pattern.
"""

import threading
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class StateStore:
    """Thread-safe singleton for managing session-based state."""
    
    _instance: Optional['StateStore'] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> 'StateStore':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        if hasattr(self, '_initialized'):
            return
        
        self._store: Dict[str, Dict[str, Any]] = {}
        self._store_lock = threading.RLock()
        self._initialized = True
        logger.info("StateStore initialized")
    
    def set_value(self, session_id: str, key: str, value: Any) -> None:
        """Set a value in the session's state."""
        with self._store_lock:
            if session_id not in self._store:
                self._store[session_id] = {}
            
            self._store[session_id][key] = value
            logger.debug(f"Set {key}={value} for session {session_id}")
    
    def get_value(self, session_id: str, key: str) -> Optional[Any]:
        """Get a value from the session's state."""
        with self._store_lock:
            session_data = self._store.get(session_id, {})
            value = session_data.get(key)
            logger.debug(f"Get {key}={value} for session {session_id}")
            return value
    
    def clear_session(self, session_id: str) -> None:
        """Clear all data for a specific session."""
        with self._store_lock:
            if session_id in self._store:
                del self._store[session_id]
                logger.info(f"Cleared session {session_id}")
    
    def get_session_keys(self, session_id: str) -> list[str]:
        """Get all keys for a specific session."""
        with self._store_lock:
            session_data = self._store.get(session_id, {})
            return list(session_data.keys())
    
    def session_exists(self, session_id: str) -> bool:
        """Check if a session exists."""
        with self._store_lock:
            return session_id in self._store
