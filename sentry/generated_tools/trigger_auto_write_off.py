"""
Auto-generated tool from Postman collection.
PUT request to /order/api/order/internal/order/orderId/writeOff?mode=automatic&preview=false
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class TriggerAutoWriteOffParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: TriggerAutoWriteOffParams) -> dict:
    """
    PUT request to /order/api/order/internal/order/orderId/writeOff?mode=automatic&preview=false
    
    Generated from Postman request: Trigger Auto Write Off
    Method: PUT
    Path: /order/api/order/internal/order/orderId/writeOff?mode=automatic&preview=false
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="PUT",
            path="/order/api/order/internal/order/orderId/writeOff?mode=automatic&preview=false",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="trigger_auto_write_off",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "PUT",
            "path": "/order/api/order/internal/order/orderId/writeOff?mode=automatic&preview=false"
        }
