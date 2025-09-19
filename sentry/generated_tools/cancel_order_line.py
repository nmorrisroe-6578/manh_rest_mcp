"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/order/save
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class CancelOrderLineParams(BaseModel):
    """Request model for API call."""
    ordertype: Dict[str, Any] = Field(default={'OrderTypeId': 'CallCenter Order'}, description="Field: OrderType", alias="OrderType")
    doctype: Dict[str, Any] = Field(default={'DocTypeId': 'CustomerOrder'}, description="Field: DocType", alias="DocType")
    orderid: str = Field(default="{{OrderID}}", description="Field: OrderId", alias="OrderId")
    orderline: List[Dict[str, Any]] = Field(default=[{'OrderLineId': '4', 'UOM': 'EA', 'Quantity': '1', 'IsCancelled': True, 'CancelReason': {'ReasonId': 'CancelLine'}, 'CancelComments': 'Customer changed their mind'}], description="Field: OrderLine", alias="OrderLine")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: CancelOrderLineParams) -> dict:
    """
    POST request to /order/api/order/order/save
    
    Generated from Postman request: Cancel Order Line
    Method: POST
    Path: /order/api/order/order/save
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/order/api/order/order/save",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="cancel_order_line",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/order/api/order/order/save"
        }
