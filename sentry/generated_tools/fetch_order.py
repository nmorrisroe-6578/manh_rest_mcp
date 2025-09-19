"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/order/search
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class FetchOrderParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: FetchOrderParams) -> dict:
    """
    POST request to /order/api/order/order/search
    
    Generated from Postman request: Fetch Order
    Method: POST
    Path: /order/api/order/order/search
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/order/api/order/order/search",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="fetch_order",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/order/api/order/order/search"
        }
