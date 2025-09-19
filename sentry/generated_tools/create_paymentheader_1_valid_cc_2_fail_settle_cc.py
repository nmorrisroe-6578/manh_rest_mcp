"""
Auto-generated tool from Postman collection.
POST request to /payment/api/payment/paymentHeader/save?addCreditCard=true
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class CreatePaymentheader1ValidCc2FailSettleCcParams(BaseModel):
    """Request model for API call."""
    orderid: str = Field(default="{{OrderID}}", description="Field: OrderId", alias="OrderId")
    executionmode: str = Field(default="CalculateAndExecute", description="Field: ExecutionMode", alias="ExecutionMode")
    paymentmethod: List[Dict[str, Any]] = Field(default=[{'AccountDisplayNumber': 'visa ending in 3333', 'AccountNumber': '5555555555553333', 'Amount': '39.60', 'CurrencyCode': 'USD', 'CurrentAuthAmount': '0', 'CurrentRefundAmount': '0', 'CurrentSettledAmount': '0', 'CardExpiryMonth': '10', 'CardExpiryYear': '2028', 'CardType': {'CardTypeId': 'Visa'}, 'GatewayId': 'Simulator', 'IsCopied': False, 'IsModifiable': False, 'IsSuspended': False, 'IsVoided': False, 'NameOnCard': 'John Doe', 'PaymentTransaction': [], 'PaymentType': {'PaymentTypeId': 'Credit Card'}}, {'AccountDisplayNumber': 'Visa ending in 4445', 'AccountNumber': '5555555555554445', 'Amount': '15.40', 'CurrencyCode': 'USD', 'CurrentAuthAmount': '0', 'CurrentRefundAmount': '0', 'CurrentSettledAmount': '0', 'CardExpiryMonth': '10', 'CardExpiryYear': '2028', 'CardType': {'CardTypeId': 'Visa'}, 'GatewayId': 'Simulator', 'IsCopied': False, 'IsModifiable': False, 'IsSuspended': False, 'IsVoided': False, 'NameOnCard': 'John Doe', 'PaymentTransaction': [], 'PaymentType': {'PaymentTypeId': 'Credit Card'}}, {'AccountDisplayNumber': 'Visa ending in 5100', 'AccountNumber': '5105105105105100', 'Amount': '5.00', 'CurrencyCode': 'USD', 'CurrentAuthAmount': '0', 'CurrentRefundAmount': '0', 'CurrentSettledAmount': '0', 'CardExpiryMonth': '10', 'CardExpiryYear': '2028', 'CardType': {'CardTypeId': 'Visa'}, 'GatewayId': 'Simulator', 'IsCopied': False, 'IsModifiable': False, 'IsSuspended': False, 'IsVoided': False, 'NameOnCard': 'John Doe', 'PaymentTransaction': [], 'PaymentType': {'PaymentTypeId': 'Credit Card'}}], description="Field: PaymentMethod", alias="PaymentMethod")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: CreatePaymentheader1ValidCc2FailSettleCcParams) -> dict:
    """
    POST request to /payment/api/payment/paymentHeader/save?addCreditCard=true
    
    Generated from Postman request: Create paymentHeader- 1 Valid CC & 2 Fail Settle CC
    Method: POST
    Path: /payment/api/payment/paymentHeader/save?addCreditCard=true
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/payment/api/payment/paymentHeader/save?addCreditCard=true",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="create_paymentheader_1_valid_cc_2_fail_settle_cc",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/payment/api/payment/paymentHeader/save?addCreditCard=true"
        }
