"""
Auto-generated tool from Postman collection.
POST request to /order/api/order/order/save
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class CreateOrdermonclerIssueFlatAppeasementParams(BaseModel):
    """Request model for API call."""
    alternateorderid: str = Field(default="", description="Field: AlternateOrderId", alias="AlternateOrderId")
    captureddate: str = Field(default="2024-12-17T10:15:30", description="Field: CapturedDate", alias="CapturedDate")
    currencycode: str = Field(default="USD", description="Field: CurrencyCode", alias="CurrencyCode")
    customeremail: str = Field(default="gpadilla@manh.com", description="Field: CustomerEmail", alias="CustomerEmail")
    customerfirstname: str = Field(default="Gustavo", description="Field: CustomerFirstName", alias="CustomerFirstName")
    customerlastname: str = Field(default="Padilla", description="Field: CustomerLastName", alias="CustomerLastName")
    customerid: str = Field(default="gpadilla@manh.com", description="Field: CustomerId", alias="CustomerId")
    customerphone: str = Field(default="2025013001", description="Field: CustomerPhone", alias="CustomerPhone")
    customertypeid: str = Field(default="GUEST", description="Field: CustomerTypeId", alias="CustomerTypeId")
    isconfirmed: bool = Field(default=True, description="Field: IsConfirmed", alias="IsConfirmed")
    orderactions: Dict[str, Any] = Field(default={'IsAlreadyPriced': True, 'IsAlreadyTaxed': True, 'IsAlreadyCharged': True, 'IsImport': False}, description="Field: OrderActions", alias="OrderActions")
    orderlocale: str = Field(default="en", description="Field: OrderLocale", alias="OrderLocale")
    sellingchannel: Dict[str, Any] = Field(default={'SellingChannelId': 'CallCenter'}, description="Field: SellingChannel", alias="SellingChannel")
    doctype: Dict[str, Any] = Field(default={'DocTypeId': 'CustomerOrder'}, description="Field: DocType", alias="DocType")
    orderchargedetail: List[Dict[str, Any]] = Field(default=[{'IsTaxIncluded': False, 'ChargeReferenceId': 'PercOff', 'Reason': {'ReasonId': 'Discount_Other'}, 'TaxCode': 'Discount', 'IsReturnCharge': False, 'ChargeDetailId': '', 'ChargePercent': -90, 'ChargeTotal': '', 'Comments': '', 'TaxableAmount': None, 'RequestedAmount': None, 'IsOverridden': False, 'IsPostReturn': False, 'IsOrderDiscount': False, 'ChargeSubType': None, 'ChargeSequence': 0, 'IsInformational': False, 'DiscountOn': {'DiscountOnId': 'Order'}, 'ChargeType': {'ChargeTypeId': 'Appeasement'}}], description="Field: OrderChargeDetail", alias="OrderChargeDetail")
    orderline: List[Dict[str, Any]] = Field(default=[{'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'FulfillmentGroupId': 'ITPACAdvInv0031', 'IsExchangeable': True, 'IsGift': False, 'IsHazmat': False, 'IsReturnable': True, 'IsTaxIncluded': True, 'ItemId': 'Diamond_Pendant-99100-Blue-L', 'ItemTaxCode': 'standard', 'OrderLineId': '1', 'OrderLineTotal': 1000.0, 'ProductClass': 'Coat', 'Quantity': 1.0, 'ShippingMethodId': 'STD', 'TotalTaxes': 210.0, 'UOM': 'EA', 'UnitPrice': 1000.0, 'OrderLineChargeDetail': [{'ChargeReferenceId': 'Packaging', 'ChargeTotal': 0.0, 'ChargeType': {'ChargeTypeId': 'Value Added Services'}, 'ChargeDisplayName': 'lessisenough'}], 'ShipToAddress': {'Address': {'Email': 'gpadilla@manh.com', 'FirstName': 'Gustavo', 'State': 'IT', 'Phone': '123456789', 'Address2': None, 'Address3': None, 'Country': 'IT', 'PostalCode': '21012', 'LastName': 'Padilla', 'Address1': 'Via Filodrammatici, 2', 'City': 'Milano'}}, 'OrderLineTaxDetail': {'IsInformational': True, 'TaxableAmount': 1000.0, 'TaxAmount': 210.0, 'TaxRate': 0.21, 'TaxTypeId': 'VAT'}}, {'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'FulfillmentGroupId': 'ITPACAdvInv0031', 'IsExchangeable': True, 'IsGift': False, 'IsHazmat': False, 'IsReturnable': True, 'IsTaxIncluded': True, 'ItemColorDescription': 'BLUE & WHITE', 'ItemDescription': 'Kickstream High Rain Boots', 'ItemId': 'Diamond_Pendant-99100-Blue-L', 'ItemSize': '39', 'ItemShortDescription': 'Kickstream High Rain Boots', 'ItemTaxCode': 'standard', 'OrderLineId': '2', 'OrderLineTotal': 1000.0, 'ProductClass': 'Coat', 'Quantity': 1.0, 'ShippingMethodId': 'STD', 'TotalTaxes': 210.0, 'UOM': 'EA', 'UnitPrice': 1000.0, 'OrderLineVASInstructions': [{'VasTypeId': 'Packaging', 'VasOptionId': 'lessisenough'}], 'OrderLineChargeDetail': [{'ChargeReferenceId': 'Packaging', 'ChargeTotal': 0.0, 'ChargeType': {'ChargeTypeId': 'Value Added Services'}, 'ChargeDisplayName': 'lessisenough'}], 'ShipToAddress': {'Address': {'Email': 'gpadilla@manh.com', 'FirstName': 'Gustavo', 'State': 'IT', 'Phone': '123456789', 'Address2': None, 'Address3': None, 'Country': 'IT', 'PostalCode': '21012', 'LastName': 'Padilla', 'Address1': 'Via Filodrammatici, 2', 'City': 'Milano'}}, 'OrderLineTaxDetail': {'IsInformational': True, 'TaxableAmount': 1000.0, 'TaxAmount': 210.0, 'TaxRate': 0.21, 'TaxTypeId': 'VAT'}}, {'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'FulfillmentGroupId': 'ITPACAdvInv0031', 'IsExchangeable': True, 'IsGift': False, 'IsHazmat': False, 'IsReturnable': True, 'IsTaxIncluded': True, 'ItemColorDescription': 'BLUE & WHITE', 'ItemDescription': 'Kickstream High Rain Boots', 'ItemId': 'Diamond_Pendant-99100-Blue-L', 'ItemSize': '39', 'ItemShortDescription': 'Kickstream High Rain Boots', 'ItemTaxCode': 'standard', 'OrderLineId': '3', 'OrderLineTotal': 1000.0, 'ProductClass': 'Coat', 'Quantity': 1.0, 'ShippingMethodId': 'STD', 'TotalTaxes': 210.0, 'UOM': 'EA', 'UnitPrice': 1000.0, 'OrderLineVASInstructions': [{'VasTypeId': 'Packaging', 'VasOptionId': 'lessisenough'}], 'OrderLineChargeDetail': [{'ChargeReferenceId': 'Packaging', 'ChargeTotal': 0.0, 'ChargeType': {'ChargeTypeId': 'Value Added Services'}, 'ChargeDisplayName': 'lessisenough'}], 'ShipToAddress': {'Address': {'Email': 'gpadilla@manh.com', 'FirstName': 'Gustavo', 'State': 'IT', 'Phone': '123456789', 'Address2': None, 'Address3': None, 'Country': 'IT', 'PostalCode': '21012', 'LastName': 'Padilla', 'Address1': 'Via Filodrammatici, 2', 'City': 'Milano'}}, 'OrderLineTaxDetail': {'IsInformational': True, 'TaxableAmount': 1000.0, 'TaxAmount': 210.0, 'TaxRate': 0.21, 'TaxTypeId': 'VAT'}}, {'DeliveryMethod': {'DeliveryMethodId': 'ShipToAddress'}, 'FulfillmentGroupId': 'ITPACAdvInv0031', 'IsExchangeable': True, 'IsGift': False, 'IsHazmat': False, 'IsReturnable': True, 'IsTaxIncluded': True, 'ItemColorDescription': 'BLUE & WHITE', 'ItemDescription': 'Kickstream High Rain Boots', 'ItemId': 'Diamond_Pendant-99100-Blue-L', 'ItemSize': '39', 'ItemShortDescription': 'Kickstream High Rain Boots', 'ItemTaxCode': 'standard', 'OrderLineId': '4', 'OrderLineTotal': 1000.0, 'ProductClass': 'Coat', 'Quantity': 1.0, 'ShippingMethodId': 'STD', 'TotalTaxes': 210.0, 'UOM': 'EA', 'UnitPrice': 1000.0, 'OrderLineVASInstructions': [{'VasTypeId': 'Packaging', 'VasOptionId': 'lessisenough'}], 'OrderLineChargeDetail': [{'ChargeReferenceId': 'Packaging', 'ChargeTotal': 0.0, 'ChargeType': {'ChargeTypeId': 'Value Added Services'}, 'ChargeDisplayName': 'lessisenough'}], 'ShipToAddress': {'Address': {'Email': 'gpadilla@manh.com', 'FirstName': 'Gustavo', 'State': 'IT', 'Phone': '123456789', 'Address2': None, 'Address3': None, 'Country': 'IT', 'PostalCode': '21012', 'LastName': 'Padilla', 'Address1': 'Via Filodrammatici, 2', 'City': 'Milano'}}, 'OrderLineTaxDetail': {'IsInformational': True, 'TaxableAmount': 1000.0, 'TaxAmount': 210.0, 'TaxRate': 0.21, 'TaxTypeId': 'VAT'}}], description="Field: OrderLine", alias="OrderLine")
    ordertype: Dict[str, Any] = Field(default={'OrderTypeId': 'CallCenter Order'}, description="Field: OrderType", alias="OrderType")
    payment: List[Dict[str, Any]] = Field(default=[{'PaymentMethod': [{'Amount': 400.0, 'CurrencyCode': 'USD', 'CurrentAuthAmount': 400.0, 'CurrentFailedAmount': 0, 'CurrentRefundAmount': 0, 'CurrentSettledAmount': 400.0, 'GatewayId': 'Simulator', 'IsCopied': False, 'IsModifiable': False, 'IsSuspended': False, 'PaymentMethodId': '', 'PaymentTransaction': [{'PaymentTransactionId': 'J4CFPKQWFF53W4V6', 'PaymentResponseStatus': {'PaymentResponseStatusId': 'Success'}, 'ProcessedAmount': 400.0, 'ReconciliationId': 'J4CFPKQWFF53W4V6', 'RequestId': 'J4CFPKQWFF53W4V6', 'RequestedAmount': 400.0, 'Status': {'PaymentTransactionStatusId': 'Closed'}, 'TransactionType': {'PaymentTransactionTypeId': 'Settlement'}, 'PaymentTransmissionStatus': {'PaymentTransmissionStatusId': 'Closed'}}], 'PaymentType': {'PaymentTypeId': 'Credit Card'}}]}], description="Field: Payment", alias="Payment")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: CreateOrdermonclerIssueFlatAppeasementParams) -> dict:
    """
    POST request to /order/api/order/order/save
    
    Generated from Postman request: Create Order-Moncler Issue Flat Appeasement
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
            tool_name="create_ordermoncler_issue_flat_appeasement",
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
