"""
Auto-generated tool from Postman collection.
GET request to /order/api/order/order/orderId/permittedModTypes
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class GetOrderModTypesParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: GetOrderModTypesParams) -> dict:
    """
    GET request to /order/api/order/order/orderId/permittedModTypes
    
    Generated from Postman request: Get Order Mod Types
    Method: GET
    Path: /order/api/order/order/orderId/permittedModTypes
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="GET",
            path="/order/api/order/order/orderId/permittedModTypes",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="get_order_mod_types",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "GET",
            "path": "/order/api/order/order/orderId/permittedModTypes"
        }
