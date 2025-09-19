"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/order/save
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class CreateOrder2ItemParams(BaseModel):
    """Request model for API call."""
    customerid: Optional[Any] = Field(default=None, description="Field: CustomerId", alias="CustomerId")
    customerfirstname: str = Field(default="John", description="Field: CustomerFirstName", alias="CustomerFirstName")
    customerlastname: str = Field(default="Doe", description="Field: CustomerLastName", alias="CustomerLastName")
    customeremail: str = Field(default="jd@hotmail.com", description="Field: CustomerEmail", alias="CustomerEmail")
    customerphone: str = Field(default="(555) 555-5555", description="Field: CustomerPhone", alias="CustomerPhone")
    ordertype: Dict[str, Any] = Field(default={'OrderTypeId': 'CallCenter Order'}, description="Field: OrderType", alias="OrderType")
    isconfirmed: bool = Field(default=True, description="Field: IsConfirmed", alias="IsConfirmed")
    extended: Dict[str, Any] = Field(default={}, description="Field: Extended", alias="Extended")
    sellingchannel: Dict[str, Any] = Field(default={'SellingChannelId': 'CallCenter'}, description="Field: SellingChannel", alias="SellingChannel")
    currencycode: str = Field(default="TWD", description="Field: CurrencyCode", alias="CurrencyCode")
    doctype: Dict[str, Any] = Field(default={'DocTypeId': 'CustomerOrder'}, description="Field: DocType", alias="DocType")
    orderline: List[Dict[str, Any]] = Field(default=[{'UOM': 'UNIT', 'ItemId': 'Tops-19691-Blue-L', 'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'ShipToAddress': {'Address': {'FirstName': 'John', 'LastName': 'Doe', 'Address1': '1302 Riverview Run Lane', 'City': 'Suwanee', 'State': 'GA', 'PostalCode': '30024', 'Country': 'US', 'Phone': '2815551212', 'Email': 'yammy@rooster.net'}}, 'DeliveryMethodSubType': None, 'ShippingMethodId': 'Standard', 'ShipToLocationId': None, 'ShipFromLocationId': None, 'FulfillmentSubstitutionType': None, 'Extended': {}, 'Quantity': 1, 'QuantityDetail': None, 'Allocation': None}, {'UOM': 'UNIT', 'ItemId': 'Tops-19691-Blue-L', 'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'ShipToAddress': {'Address': {'FirstName': 'John', 'LastName': 'Doe', 'Address1': '1302 Riverview Run Lane', 'City': 'Suwanee', 'State': 'GA', 'PostalCode': '30024', 'Country': 'US', 'Phone': '2815551212', 'Email': 'yammy@rooster.net'}}, 'DeliveryMethodSubType': None, 'ShippingMethodId': 'Standard', 'ShipToLocationId': None, 'ShipFromLocationId': None, 'FulfillmentSubstitutionType': None, 'Extended': {}, 'Quantity': 1, 'QuantityDetail': None, 'Allocation': None}], description="Field: OrderLine", alias="OrderLine")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: CreateOrder2ItemParams) -> dict:
    """
    POST request to /order/api/order/order/save
    
    Generated from Postman request: Create Order - 2 Item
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
            tool_name="create_order_2_item",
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
