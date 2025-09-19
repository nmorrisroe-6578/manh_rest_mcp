"""
Search and discovery tools for Project Sentry.
Provides API documentation and endpoint registry discovery.
"""

import os
import importlib
import inspect
from typing import List, Dict, Any, Optional
import json
from pathlib import Path
from pydantic import BaseModel, Field
import logging

from sentry.core.tool_registry import get_registry

logger = logging.getLogger(__name__)


class SearchApiDocumentationParams(BaseModel):
    """Parameters for searching API documentation."""
    query: str = Field(..., description="Search query to find relevant API tools and documentation")


def search_api_documentation(params: SearchApiDocumentationParams) -> dict:
    """
    Search through available API tools and their documentation.
    """
    try:
        query = params.query.lower()
        results = []
        
        # Search presets and canonicals via registry first (authoritative)
        try:
            registry = get_registry()
            for preset in registry.list_presets():
                text = " ".join([
                    preset.get("name", ""),
                    preset.get("description", ""),
                    preset.get("path", ""),
                    " ".join(preset.get("tags", [])),
                ]).lower()
                if query in text:
                    results.append({"tool_name": preset["name"], "description": preset.get("description", ""), "type": "preset"})
            for canonical in registry.list_canonicals():
                text = " ".join([
                    canonical.get("name", ""),
                    canonical.get("path", ""),
                    " ".join(canonical.get("presets", [])),
                ]).lower()
                if query in text:
                    results.append({"tool_name": canonical["name"], "description": f"Canonical for {canonical.get('path','')}", "type": "canonical"})
        except Exception as e:
            logger.debug(f"Registry search skipped: {e}")
        
        # Fallback: Search generated tools (legacy)
        generated_tools_path = os.path.join(os.path.dirname(__file__), '..', 'generated_tools')
        if os.path.exists(generated_tools_path):
            for filename in os.listdir(generated_tools_path):
                if filename.endswith('.py') and not filename.startswith('__'):
                    module_name = filename[:-3]
                    try:
                        module_path = f"sentry.generated_tools.{module_name}"
                        module = importlib.import_module(module_path)
                        if hasattr(module, 'execute'):
                            execute_func = getattr(module, 'execute')
                            doc = inspect.getdoc(execute_func) or ""
                            if query in module_name.lower() or query in doc.lower():
                                results.append({
                                    "tool_name": module_name,
                                    "description": doc,
                                    "type": "generated"
                                })
                    except Exception as e:
                        logger.warning(f"Could not inspect module {module_name}: {e}")
        
        # Search a minimal curated list of static tools
        static_tools = [
            ("state_set_value", "Store a value in the session's state store"),
            ("state_get_value", "Retrieve a value from the session's state store"),
            ("state_clear", "Clear all stored values for a specific session"),
            ("generate_test_report", "Generate a structured markdown test report"),
            ("search_api_documentation", "Search API tools and documentation"),
            ("list_endpoints", "List presets and canonical endpoint tools"),
            ("describe_endpoint", "Describe a preset or canonical tool"),
        ]
        for tool_name, description in static_tools:
            if query in tool_name.lower() or query in description.lower():
                results.append({"tool_name": tool_name, "description": description, "type": "static"})

        logger.info(f"API documentation search for '{params.query}' returned {len(results)} results")
        return {"success": True, "query": params.query, "results": results, "total_found": len(results)}
    except Exception as e:
        logger.error(f"Failed to search API documentation: {e}")
        return {"success": False, "error": str(e), "query": params.query}


class ListEndpointsParams(BaseModel):
    kind: Optional[str] = Field(default="all", description="'all'|'presets'|'canonicals'")


def list_endpoints(params: ListEndpointsParams) -> Dict[str, Any]:
    try:
        registry = get_registry()
        kind = (params.kind or "all").lower()
        result: Dict[str, Any] = {"success": True}
        if kind in ("all", "presets"):
            result["presets"] = registry.list_presets()
        if kind in ("all", "canonicals"):
            result["canonicals"] = registry.list_canonicals()
        return result
    except Exception as e:
        logger.error(f"Failed to list endpoints: {e}")
        return {"success": False, "error": str(e)}


class DescribeEndpointParams(BaseModel):
    name: str = Field(..., description="Preset or canonical tool name")


def describe_endpoint(params: DescribeEndpointParams) -> Dict[str, Any]:
    try:
        registry = get_registry()
        info = registry.describe(params.name)
        if not info:
            return {"success": False, "error": f"No endpoint found for '{params.name}'"}
        return {"success": True, "data": info}
    except Exception as e:
        logger.error(f"Failed to describe endpoint {params.name}: {e}")
        return {"success": False, "error": str(e)}
