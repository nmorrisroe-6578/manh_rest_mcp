"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/orderevent/receive
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class ShortOrderMonclerParams(BaseModel):
    """Request model for API call."""
    orderevent: List[Dict[str, Any]] = Field(default=[{'EventTypeId': 'Short', 'Item': 'NVIDIA', 'Quantity': 1, 'ReleaseId': '{{ReleaseID}}', 'ReleaseLineId': '4', 'ShortReasonId': '1000.000', 'UOM': 'EA'}], description="Field: OrderEvent", alias="OrderEvent")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: ShortOrderMonclerParams) -> dict:
    """
    POST request to /order/api/order/orderevent/receive
    
    Generated from Postman request: Short Order- Moncler 
    Method: POST
    Path: /order/api/order/orderevent/receive
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/order/api/order/orderevent/receive",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="short_order_moncler",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/order/api/order/orderevent/receive"
        }
