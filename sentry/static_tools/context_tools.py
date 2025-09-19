"""
Context tools for Project Sentry.
Provides environment-specific configuration data to AI agents.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class GetEnvironmentConfigParams(BaseModel):
    """Parameters for getting environment configuration."""
    pass  # No parameters needed - returns all config


def context_get_environment_config(params: GetEnvironmentConfigParams) -> Dict[str, Any]:
    """
    Get environment-specific configuration data for API testing.
    
    This tool provides essential configuration values that AI agents need
    to construct valid API payloads, including:
    - Valid enterprise codes, store IDs, and currencies
    - Test SKUs for product orders
    - Default customer and address information
    - Valid enum values for order types, delivery methods, etc.
    - Test credit card numbers for payment testing
    
    Returns:
        Dict containing all environment configuration data, or error info if config cannot be loaded.
    """
    try:
        # Find config.json relative to project root
        script_dir = Path(__file__).parent.parent.parent  # Go up from static_tools/sentry/
        config_path = script_dir / "config.json"
        
        if not config_path.exists():
            logger.error(f"Configuration file not found at {config_path}")
            return {
                "success": False,
                "error": f"Configuration file not found at {config_path}",
                "suggestion": "Ensure config.json exists in the project root directory"
            }
        
        # Load configuration
        with open(config_path, 'r') as f:
            config_data = json.load(f)
        
        logger.info("Successfully loaded environment configuration")
        
        return {
            "success": True,
            "data": config_data,
            "description": "Environment configuration loaded successfully. Use these values to construct valid API requests."
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in config file: {e}")
        return {
            "success": False,
            "error": f"Invalid JSON in configuration file: {e}",
            "suggestion": "Check config.json for syntax errors"
        }
        
    except Exception as e:
        logger.error(f"Failed to load environment configuration: {e}")
        return {
            "success": False,
            "error": f"Failed to load configuration: {e}",
            "suggestion": "Check file permissions and path"
        }


class GetValidSkusParams(BaseModel):
    """Parameters for getting valid SKUs."""
    category: Optional[str] = Field(default=None, description="Optional category filter (e.g., 'weapons', 'suits')")


def context_get_valid_skus(params: GetValidSkusParams) -> Dict[str, Any]:
    """
    Get a list of valid test SKUs for product orders.
    
    This is a convenience method that extracts just the SKU information
    from the environment configuration.
    
    Args:
        category: Optional filter for SKU category
        
    Returns:
        Dict containing valid SKUs or error info.
    """
    try:
        # Get full config first
        config_result = context_get_environment_config(GetEnvironmentConfigParams())
        
        if not config_result.get("success"):
            return config_result
        
        # Get SKUs from the nested structure
        all_skus = config_result["data"].get("skus", {})
        
        # Apply category filter if specified
        if params.category:
            category_skus = all_skus.get(params.category, [])
            filtered_skus = [sku["id"] for sku in category_skus]
            return {
                "success": True,
                "data": {
                    "skus": filtered_skus,
                    "category": params.category,
                    "total_count": len(filtered_skus)
                }
            }
        
        # Return all SKUs flattened
        all_sku_ids = []
        for category_skus in all_skus.values():
            all_sku_ids.extend([sku["id"] for sku in category_skus])
        
        return {
            "success": True,
            "data": {
                "skus": all_sku_ids,
                "total_count": len(all_sku_ids)
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get valid SKUs: {e}")
        return {
            "success": False,
            "error": f"Failed to get SKUs: {e}"
        }


class GetDefaultCustomerParams(BaseModel):
    """Parameters for getting default customer info."""
    pass


def context_get_default_customer(params: GetDefaultCustomerParams) -> Dict[str, Any]:
    """
    Get default customer information for test orders.
    
    Returns pre-configured customer data that can be used directly
    in order creation requests.
    
    Returns:
        Dict containing default customer info and address.
    """
    try:
        config_result = context_get_environment_config(GetEnvironmentConfigParams())
        
        if not config_result.get("success"):
            return config_result
        
        config_data = config_result["data"]
        
        # Map to current config.json structure
        default_customer = config_data.get("default_customer", {})
        default_address = default_customer.get("Address", {})
        customer_info = {
            k: v for k, v in default_customer.items() if k != "Address"
        }
        enterprise_code = (config_data.get("enterprise_codes", {}) or {}).get("default")
        currency = (config_data.get("currencies", {}) or {}).get("default")
        store_id = config_data.get("default_store_id")  # optional, may be None
        
        return {
            "success": True,
            "data": {
                "customer_info": customer_info,
                "default_address": default_address,
                "enterprise_code": enterprise_code,
                "store_id": store_id,
                "currency": currency,
            },
        }
        
    except Exception as e:
        logger.error(f"Failed to get default customer info: {e}")
        return {
            "success": False,
            "error": f"Failed to get customer info: {e}"
        }
