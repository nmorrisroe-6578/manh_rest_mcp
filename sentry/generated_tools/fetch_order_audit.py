"""
Auto-generated tool from Postman collection.
GET request to /order/api/audit/?format=V2
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class FetchOrderAuditParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: FetchOrderAuditParams) -> dict:
    """
    GET request to /order/api/audit/?format=V2
    
    Generated from Postman request: Fetch Order Audit
    Method: GET
    Path: /order/api/audit/?format=V2
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="GET",
            path="/order/api/audit/?format=V2",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="fetch_order_audit",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "GET",
            "path": "/order/api/audit/?format=V2"
        }
