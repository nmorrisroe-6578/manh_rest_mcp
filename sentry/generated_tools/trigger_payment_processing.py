"""
Auto-generated tool from Postman collection.
POST request to /payment/api/payment/paymentRequest
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class TriggerPaymentProcessingParams(BaseModel):
    """Request model for API call."""
    paymentrequestid: str = Field(default="{{OrderID}}9", description="Field: PaymentRequestId", alias="PaymentRequestId")
    orderid: str = Field(default="{{OrderID}}", description="Field: OrderId", alias="OrderId")
    executionmode: str = Field(default="CalculateAndExecute", description="Field: ExecutionMode", alias="ExecutionMode")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: TriggerPaymentProcessingParams) -> dict:
    """
    POST request to /payment/api/payment/paymentRequest
    
    Generated from Postman request: Trigger Payment Processing
    Method: POST
    Path: /payment/api/payment/paymentRequest
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/payment/api/payment/paymentRequest",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="trigger_payment_processing",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/payment/api/payment/paymentRequest"
        }
