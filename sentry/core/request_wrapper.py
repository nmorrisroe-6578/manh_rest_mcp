"""
Request wrapper and retry decorator for Project Sentry.
Handles API requests with automatic token refresh on 401 errors.
"""

import functools
from typing import Any, Callable, Dict, Optional
import requests
import logging
from .auth import AuthManager
from .config import config
from .workflow_patterns import workflow_learner

logger = logging.getLogger(__name__)


def retry_on_401(func: Callable) -> Callable:
    """
    Decorator that retries a function once if it receives a 401 Unauthorized response.
    Invalidates the auth token and retries the function once.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        auth_manager = AuthManager()
        
        try:
            # First attempt
            return func(*args, **kwargs)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 401:
                logger.warning("Received 401, invalidating token and retrying once")
                auth_manager.invalidate_token()
                
                # Retry once
                try:
                    return func(*args, **kwargs)
                except Exception as retry_error:
                    logger.error(f"Retry failed: {retry_error}")
                    raise retry_error
            else:
                # Re-raise non-401 HTTP errors
                raise e
        except Exception as e:
            # Re-raise non-HTTP errors
            raise e
    
    return wrapper


def make_api_request(
    method: str,
    path: str,
    json: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 30,
    tool_name: Optional[str] = None,
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Make an authenticated API request to the target service.
    
    Args:
        method: HTTP method (GET, POST, PUT, DELETE, etc.)
        path: API path (e.g., "/v1/users")
        json: JSON payload for the request body
        params: Query parameters
        headers: Additional headers (Authorization will be added automatically)
        timeout: Request timeout in seconds
        tool_name: Name of the tool making this request (for workflow learning)
        session_id: Session ID for workflow pattern tracking
    
    Returns:
        Dict containing either success response or structured error information:
        - Success: {"success": True, "data": response_json, "status_code": int, "headers": dict}
        - Error: {"success": False, "error": {"status_code": int, "body": response_body, "headers": dict}}
        Enhanced with workflow suggestions when errors occur.
    
    Raises:
        requests.HTTPError: Only for 401 errors to trigger retry logic
        requests.RequestException: For network/connection errors
    """
    auth_manager = AuthManager()
    token = auth_manager.get_token()
    
    # Prepare headers
    request_headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    if headers:
        request_headers.update(headers)
    
    # Construct full URL (support absolute URLs)
    if path.startswith("http://") or path.startswith("https://"):
        url = path
    else:
        url = f"{config.api_base_url}{path}"
    
    # Log the request (mask sensitive data)
    logger.info(f"Making {method} request to {url}")
    if json:
        logger.debug(f"Request payload keys: {list(json.keys()) if isinstance(json, dict) else 'non-dict payload'}")
    
    try:
        response = requests.request(
            method=method,
            url=url,
            json=json,
            params=params,
            headers=request_headers,
            timeout=timeout
        )
        
        # Log response status
        logger.info(f"Response status: {response.status_code}")
        
        # For 401, raise to trigger retry_on_401 decorator
        if response.status_code == 401:
            logger.warning("401 Unauthorized received; raising to trigger retry handler")
            response.raise_for_status()
        
        # For successful responses (2xx), return structured success response
        if 200 <= response.status_code < 300:
            try:
                response_data = response.json() if response.text else {}
            except ValueError:
                response_data = {"raw_response": response.text}
            
            success_response = {
                "success": True,
                "data": response_data,
                "status_code": response.status_code,
                "headers": dict(response.headers)
            }
            
            # Track successful workflow patterns if tool_name and session_id provided
            if tool_name and session_id:
                from .state import StateStore
                state_store = StateStore()
                
                # Get and update workflow sequence
                previous_tools = state_store.get_value(session_id, "_workflow_sequence") or []
                updated_sequence = previous_tools + [tool_name]
                state_store.set_value(session_id, "_workflow_sequence", updated_sequence)
                
                # Record successful pattern if we have multiple steps
                if len(updated_sequence) >= 2:
                    workflow_learner.record_success(
                        tool_sequence=updated_sequence,
                        context={"session_id": session_id, "last_response": response.status_code}
                    )
            
            return success_response
        
        # For error responses (4xx, 5xx except 401), return structured error response
        else:
            try:
                error_body = response.json() if response.text else {}
            except ValueError:
                error_body = {"raw_response": response.text}
            
            # Log the error for observability
            logger.error(f"API error {response.status_code}: {response.text[:1000]}")
            
            error_response = {
                "success": False,
                "error": {
                    "status_code": response.status_code,
                    "body": error_body,
                    "headers": dict(response.headers)
                }
            }
            
            # Enhance error with workflow suggestions if tool_name and session_id provided
            if tool_name and session_id:
                from .state import StateStore
                state_store = StateStore()
                
                # Get previous tools from session state
                previous_tools = state_store.get_value(session_id, "_workflow_sequence") or []
                
                # Let workflow learner enhance the error with suggestions
                error_response = workflow_learner.record_failure(
                    attempted_tool=tool_name,
                    previous_tools=previous_tools,
                    error_response=error_response
                )
            
            return error_response
        
    except requests.RequestException as e:
        logger.error(f"API request failed: {e}")
        raise e
