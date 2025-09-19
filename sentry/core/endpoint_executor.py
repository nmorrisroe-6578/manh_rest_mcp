"""
Generic endpoint executor for Project Sentry.
Provides a single implementation for invoking HTTP endpoints with
structured responses, retry on 401 via the request wrapper, and
workflow sequence enrichment.
"""

from typing import Any, Dict, Optional
import logging

from .request_wrapper import make_api_request, retry_on_401

logger = logging.getLogger(__name__)


@retry_on_401
def execute_endpoint(
    method: str,
    path: str,
    payload: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
    tool_name: Optional[str] = None,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 30,
) -> Dict[str, Any]:
    """
    Execute an HTTP endpoint using the shared request helper.

    Args:
        method: HTTP method (e.g., "GET", "POST").
        path: Relative or absolute URL path.
        payload: JSON body to send for methods with a request body.
        session_id: Session identifier for workflow tracking.
        tool_name: Logical tool name used for workflow learning.
        params: Query parameters to include in the request.
        headers: Additional headers to include in the request.
        timeout: Timeout in seconds for the HTTP call.

    Returns:
        Structured response dict from make_api_request.
    """
    try:
        response = make_api_request(
            method=method,
            path=path,
            json=payload,
            params=params,
            headers=headers,
            timeout=timeout,
            tool_name=tool_name,
            session_id=session_id,
        )
        return response
    except Exception as error:  # Keep structure consistent with generated tools
        logger.error(f"Endpoint execution failed for {method} {path}: {error}", exc_info=True)
        return {
            "success": False,
            "error": str(error),
            "method": method,
            "path": path,
        }


