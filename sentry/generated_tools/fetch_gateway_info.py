"""
Auto-generated tool from Postman collection.
GET request to /payment/api/payment/gateway/gatewayId/search
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class FetchGatewayInfoParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: FetchGatewayInfoParams) -> dict:
    """
    GET request to /payment/api/payment/gateway/gatewayId/search
    
    Generated from Postman request: Fetch Gateway Info
    Method: GET
    Path: /payment/api/payment/gateway/gatewayId/search
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="GET",
            path="/payment/api/payment/gateway/gatewayId/search",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="fetch_gateway_info",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "GET",
            "path": "/payment/api/payment/gateway/gatewayId/search"
        }
