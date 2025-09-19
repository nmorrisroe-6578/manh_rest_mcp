"""
Configuration management for Project Sentry using Pydantic settings.
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SentryConfig(BaseSettings):
    """Configuration settings for Project Sentry loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Authentication Configuration
    auth_base_url: str = Field(..., description="Base URL for authentication service")
    auth_basic_token: str = Field(..., description="Basic auth token (base64 encoded)")
    username: str = Field(..., description="Username for authentication")
    password: str = Field(..., description="Password for authentication")
    
    # Target API Configuration
    api_base_url: str = Field(..., description="Base URL for target API")
    api_version: str = Field(default="v1", description="API version")
    # Optional Component Registry API Base (if different host)
    component_api_base_url: Optional[str] = Field(default=None, description="Base URL for component registry API (optional)")
    
    # Server Configuration
    host: str = Field(default="localhost", description="Server host")
    port: int = Field(default=8000, description="Server port")
    log_level: str = Field(default="INFO", description="Logging level")
    
    @property
    def auth_endpoint(self) -> str:
        """Get the full authentication endpoint URL."""
        return f"{self.auth_base_url}/oauth/token"
    
    @property
    def api_url(self) -> str:
        """Get the full API base URL."""
        return f"{self.api_base_url}"


# Global configuration instance
config = SentryConfig()
