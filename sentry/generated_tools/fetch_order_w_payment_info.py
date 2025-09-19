"""
Auto-generated tool from Postman collection.
GET request to /order/api/order/order/orderId/?templateName=FiscalTemplate
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class FetchOrderWPaymentInfoParams(BaseModel):
    """Empty request model."""
    pass


@retry_on_401
def execute(params: FetchOrderWPaymentInfoParams) -> dict:
    """
    GET request to /order/api/order/order/orderId/?templateName=FiscalTemplate
    
    Generated from Postman request: Fetch Order W/ Payment Info
    Method: GET
    Path: /order/api/order/order/orderId/?templateName=FiscalTemplate
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="GET",
            path="/order/api/order/order/orderId/?templateName=FiscalTemplate",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="fetch_order_w_payment_info",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "GET",
            "path": "/order/api/order/order/orderId/?templateName=FiscalTemplate"
        }
