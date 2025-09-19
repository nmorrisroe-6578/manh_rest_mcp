"""
Auto-generated tool from Postman collection.
POST request to /omnifacade/api/ordermgmtconfig/order/releaseConfig/search
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class FetchReleaseConfigParams(BaseModel):
    """Request model for API call."""
    size: int = Field(default=10000, description="Field: Size", alias="Size")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: FetchReleaseConfigParams) -> dict:
    """
    POST request to /omnifacade/api/ordermgmtconfig/order/releaseConfig/search
    
    Generated from Postman request: Fetch Release Config
    Method: POST
    Path: /omnifacade/api/ordermgmtconfig/order/releaseConfig/search
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/omnifacade/api/ordermgmtconfig/order/releaseConfig/search",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="fetch_release_config",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/omnifacade/api/ordermgmtconfig/order/releaseConfig/search"
        }
