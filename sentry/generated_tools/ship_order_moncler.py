"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/orderevent/receive
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class ShipOrderMonclerParams(BaseModel):
    """Request model for API call."""
    orderevent: List[Dict[str, Any]] = Field(default=[{'EventTypeId': 'Ship', 'Item': 'Diamond_Pendant-99100-Blue-L', 'Quantity': 1, 'ReleaseId': 'CALLCENTER1912749538080166419691', 'ReleaseLineId': '3', 'UOM': 'EA', 'FulfillmentInfo': {'EventDate': '2025-05-22T14:11:53', 'PackageDetailId': 'CALLCENTER1912749538080166419691', 'PackageId': 'CALLCENTER1912749538080166419691_2100-48-912-48', 'FulfillmentId': 'FUL-CALLCENTER1912749538080166419691', 'SerialNumber': '8053308449318000621000158', 'ServiceLevelCode': 'EXP', 'ShipmentId': 'SHIP-CALLCENTER1912749538080166419691'}}, {'EventTypeId': 'Ship', 'Item': 'Diamond_Pendant-99100-Blue-L', 'Quantity': 1, 'ReleaseId': 'CALLCENTER1912749538080166419691', 'ReleaseLineId': '2', 'UOM': 'EA', 'FulfillmentInfo': {'EventDate': '2025-05-22T14:11:53', 'PackageDetailId': 'CALLCENTER1912749538080166419691', 'PackageId': 'CALLCENTER1912749538080166419691_2100-48-912-48', 'FulfillmentId': 'FUL-CALLCENTER1912749538080166419691', 'SerialNumber': '8053308449301000621000221', 'ServiceLevelCode': 'EXP', 'ShipmentId': 'SHIP-CALLCENTER1912749538080166419691'}}, {'EventTypeId': 'Ship', 'Item': 'Diamond_Pendant-99100-Blue-L', 'Quantity': 1, 'ReleaseId': 'CALLCENTER1912749538080166419691', 'ReleaseLineId': '1', 'UOM': 'EA', 'FulfillmentInfo': {'EventDate': '2025-05-22T14:11:53', 'PackageDetailId': 'CALLCENTER1912749538080166419691', 'PackageId': 'CALLCENTER1912749538080166419691_2100-48-912-48', 'FulfillmentId': 'FUL-CALLCENTER1912749538080166419691', 'SerialNumber': '8053308449318000621000157', 'ServiceLevelCode': 'EXP', 'ShipmentId': 'SHIP-CALLCENTER1912749538080166419691'}}], description="Field: OrderEvent", alias="OrderEvent")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: ShipOrderMonclerParams) -> dict:
    """
    POST request to /order/api/order/orderevent/receive
    
    Generated from Postman request: Ship Order - Moncler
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
            tool_name="ship_order_moncler",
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
