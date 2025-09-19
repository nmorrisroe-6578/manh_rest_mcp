"""
Auto-generated tool from Postman collection.
POST request to /payment/api/payment/gateway/search
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401


class SearchGatewaysParams(BaseModel):
    """Request model for API call."""
    query: str = Field(default="", description="Field: Query", alias="Query")
    size: int = Field(default=5, description="Field: Size", alias="Size")
    template: Dict[str, Any] = Field(default={'GatewayId': None, 'Account': {'AccountAttribute': {'Name': None, 'Value': None}, 'AccountEncryptedAttribute': {'Name': None, 'Value': None}}, 'GatewayAttribute': {'Key': None, 'Value': None}}, description="Field: Template", alias="Template")
    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")

    class Config:
        # Allow population by field name or alias
        populate_by_name = True


@retry_on_401
def execute(params: SearchGatewaysParams) -> dict:
    """
    POST request to /payment/api/payment/gateway/search
    
    Generated from Postman request: Search Gateways
    Method: POST
    Path: /payment/api/payment/gateway/search
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="POST",
            path="/payment/api/payment/gateway/search",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="search_gateways",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "method": "POST",
            "path": "/payment/api/payment/gateway/search"
        }
