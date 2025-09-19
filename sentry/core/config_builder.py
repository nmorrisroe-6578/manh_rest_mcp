"""
Configuration builder for Project Sentry.
Builds config.json from real tenant API data.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .config import config
from .request_wrapper import make_api_request

logger = logging.getLogger(__name__)


@dataclass
class ConfigBuildResult:
    """Result of configuration building operation."""
    success: bool
    config_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class ConfigBuilder:
    """
    Builds configuration from tenant APIs.
    
    Fetches real data from tenant APIs and combines with static configuration
    to generate a complete config.json file.
    """
    
    def __init__(self):
        self.base_url = config.api_base_url
        self.warnings = []
        
        # Static configuration that doesn't change
        self.static_config = {
            "environment": {
                "name": "Live Tenant Environment",
                "description": "Configuration built from real tenant API data",
                "version": "2.0",
                "built_at": None  # Will be set during build
            },
            "payment_test_cards": {
                "valid": {
                    "number": "4111111111111111",
                    "expiry": "12/25",
                    "cvv": "123",
                    "name": "Test Customer"
                },
                "fraud": {
                    "number": "4000000000000002",
                    "expiry": "12/25", 
                    "cvv": "123",
                    "name": "Fraud Test"
                },
                "fail_settle": {
                    "number": "4000000000000119",
                    "expiry": "12/25",
                    "cvv": "123", 
                    "name": "Fail Settle"
                }
            },
            "default_customer": {
                "FirstName": "Test",
                "LastName": "Customer",
                "Email": "test.customer@example.com",
                "Phone": "(555) 123-4567",
                "Address": {
                    "Address1": "123 Test Street",
                    "City": "Test City",
                    "State": "NY",
                    "PostalCode": "12345",
                    "Country": "US"
                }
            }
        }
    
    def _fetch_component_entities(self) -> Dict[str, Any]:
        """Query component entity registry to enrich config.

        Uses /component/api/component/entity/search with sorting/paging and
        aggregates known fields like enterpriseCode, currency, orderType, documentType, itemId/sku.
        """
        try:
            # Build candidate URLs for component registry search
            rel_path = "/component/api/component/entity/search"
            payload = {
                "Query": "",
                "Template": {},
                "Sort": [
                    {"attribute": "CreatedTimestamp", "direction": "desc"}
                ],
                "Size": 50,
                "Page": 0
            }
            # Prefer dedicated component API base if provided
            response = None
            tried_urls = []
            if getattr(config, "component_api_base_url", None):
                abs_url = f"{config.component_api_base_url.rstrip('/')}{rel_path}"
                tried_urls.append(abs_url)
                response = make_api_request("POST", abs_url, json=payload)
                if response.get("success"):
                    pass
                else:
                    # Fall back to relative path on primary API base
                    response = make_api_request("POST", rel_path, json=payload)
                    tried_urls.append(f"{config.api_base_url.rstrip('/')}{rel_path}")
            else:
                # Only relative path available
                response = make_api_request("POST", rel_path, json=payload)
                tried_urls.append(f"{config.api_base_url.rstrip('/')}{rel_path}")
            if not response.get("success"):
                self.warnings.append(f"Component entity search unavailable; tried: {', '.join(tried_urls)}; skipping enrichment")
                return {"success": False, "error": response.get("error")}

            data = response.get("data")
            # Flexible aggregation across nested structures
            enterprise_codes = set()
            currencies = set()
            order_types = set()
            doc_types = set()
            skus: Dict[str, List[Dict[str, Any]]] = {}

            def walk(obj):
                if isinstance(obj, dict):
                    # Enterprise code
                    ec = obj.get("enterpriseCode") or obj.get("EnterpriseCode")
                    if isinstance(ec, str):
                        enterprise_codes.add(ec)
                    # Currency
                    cur = obj.get("currency") or obj.get("Currency")
                    if isinstance(cur, str):
                        currencies.add(cur)
                    # Order/doc types
                    ot = obj.get("orderType") or obj.get("OrderType")
                    if isinstance(ot, str):
                        order_types.add(ot)
                    dt = obj.get("documentType") or obj.get("DocType") or obj.get("docType")
                    if isinstance(dt, str):
                        doc_types.add(dt)
                    # Item/SKU-like
                    item_id = obj.get("itemId") or obj.get("ItemId") or obj.get("sku")
                    item_name = obj.get("itemName") or obj.get("description")
                    if isinstance(item_id, str):
                        skus.setdefault("general", []).append({
                            "id": item_id,
                            "name": item_name or item_id,
                            "category": "general",
                            "price": float(obj.get("unitPrice") or obj.get("price") or 99.99),
                            "description": item_name or ""
                        })
                    for v in obj.values():
                        walk(v)
                elif isinstance(obj, list):
                    for it in obj:
                        walk(it)

            walk(data)

            result: Dict[str, Any] = {"success": True, "data": {}}
            if enterprise_codes:
                ecs = sorted(enterprise_codes)
                result["data"]["enterprise_codes"] = {
                    "default": ecs[0],
                    "alternatives": ecs[1:]
                }
            if currencies:
                result["data"]["currencies"] = {
                    "default": next(iter(currencies)),
                    "supported": sorted(currencies)
                }
            if order_types:
                result["data"]["order_types"] = {
                    "default": next(iter(order_types)),
                    "alternatives": sorted(ot for ot in order_types if ot != next(iter(order_types)))
                }
            if doc_types:
                result["data"]["doc_types"] = {
                    "default": next(iter(doc_types)),
                    "alternatives": sorted(dt for dt in doc_types if dt != next(iter(doc_types)))
                }
            if any(skus.values()):
                result["data"]["skus"] = skus

            return result

        except Exception as e:
            logger.error(f"Failed to fetch component entities: {e}")
            self.warnings.append("Exception during component entity search; skipping enrichment")
            return {"success": False, "error": str(e)}
    
    def build_config(self) -> ConfigBuildResult:
        """
        Build complete configuration from tenant APIs.
        
        Returns:
            ConfigBuildResult with success status and config data or error info.
        """
        try:
            logger.info("Starting configuration build from tenant APIs")
            
            # Start with static config
            config_data = self.static_config.copy()
            config_data["environment"]["built_at"] = self._get_current_timestamp()
            
            # Fetch dynamic configuration from APIs
            enterprise_result = self._fetch_enterprise_config()
            if not enterprise_result["success"]:
                return ConfigBuildResult(
                    success=False,
                    error=f"Failed to fetch enterprise config: {enterprise_result['error']}"
                )
            
            currencies_result = self._fetch_currency_config()
            if not currencies_result["success"]:
                return ConfigBuildResult(
                    success=False,
                    error=f"Failed to fetch currency config: {currencies_result['error']}"
                )
            
            skus_result = self._fetch_sku_config()
            if not skus_result["success"]:
                return ConfigBuildResult(
                    success=False,
                    error=f"Failed to fetch SKU config: {skus_result['error']}"
                )
            
            order_config_result = self._fetch_order_config()
            if not order_config_result["success"]:
                return ConfigBuildResult(
                    success=False,
                    error=f"Failed to fetch order config: {order_config_result['error']}"
                )

            # Optional enrichment via component entity search
            comp_result = self._fetch_component_entities()
            if comp_result.get("success"):
                comp_data = comp_result.get("data", {})
                # Merge enterprise codes
                if "enterprise_codes" in comp_data:
                    existing_default = enterprise_result["data"].get("default")
                    merged_alts = set(enterprise_result["data"].get("alternatives", []))
                    new_default = comp_data["enterprise_codes"].get("default", existing_default)
                    merged_alts.update(comp_data["enterprise_codes"].get("alternatives", []))
                    # Remove default from alternatives
                    merged_alts.discard(new_default)
                    enterprise_result["data"] = {
                        "default": new_default,
                        "alternatives": sorted(merged_alts)
                    }
                # Merge currencies
                if "currencies" in comp_data:
                    existing_default = currencies_result["data"].get("default", "USD")
                    merged_supported = set(currencies_result["data"].get("supported", []))
                    merged_supported.update(comp_data["currencies"].get("supported", []))
                    currencies_result["data"] = {
                        "default": existing_default,
                        "supported": sorted(merged_supported)
                    }
                # Merge order/doc types
                if "order_types" in comp_data:
                    merged_order_alts = set(order_config_result["data"]["order_types"].get("alternatives", []))
                    merged_order_alts.update(comp_data["order_types"].get("alternatives", []))
                    order_config_result["data"]["order_types"]["alternatives"] = sorted(merged_order_alts)
                if "doc_types" in comp_data:
                    merged_doc_alts = set(order_config_result["data"]["doc_types"].get("alternatives", []))
                    merged_doc_alts.update(comp_data["doc_types"].get("alternatives", []))
                    order_config_result["data"]["doc_types"]["alternatives"] = sorted(merged_doc_alts)
                # Merge SKUs (if any discovered)
                if "skus" in comp_data and comp_data["skus"]:
                    merged_skus = skus_result["data"] or {}
                    for cat, items in comp_data["skus"].items():
                        existing = {i["id"] for i in merged_skus.get(cat, [])}
                        for it in items:
                            if it.get("id") and it["id"] not in existing:
                                merged_skus.setdefault(cat, []).append(it)
                    skus_result["data"] = merged_skus
            
            # Combine all fetched data
            config_data.update({
                "enterprise_codes": enterprise_result["data"],
                "currencies": currencies_result["data"],
                "skus": skus_result["data"],
                "order_types": order_config_result["data"]["order_types"],
                "doc_types": order_config_result["data"]["doc_types"]
            })
            
            logger.info("Configuration build completed successfully")
            
            return ConfigBuildResult(
                success=True,
                config_data=config_data,
                warnings=self.warnings
            )
            
        except Exception as e:
            logger.error(f"Configuration build failed: {e}")
            return ConfigBuildResult(
                success=False,
                error=f"Configuration build failed: {str(e)}"
            )
    
    def _fetch_enterprise_config(self) -> Dict[str, Any]:
        """Fetch enterprise codes from organization API."""
        try:
            # Use Config Director Export API to get organization config
            url = "/cfg/api/configDirector/export"
            
            # Request organization configuration
            payload = {
                "exportType": "organization",
                "includeSystemConfig": True
            }
            
            response = make_api_request("POST", url, json=payload)
            
            if not response["success"]:
                return {
                    "success": False,
                    "error": f"API call failed: {response.get('error', 'Unknown error')}"
                }
            
            # Extract enterprise codes from response
            org_data = response["data"]
            enterprise_codes = []
            
            # Parse organization data to extract enterprise codes
            if "organizations" in org_data:
                for org in org_data["organizations"]:
                    if "enterpriseCode" in org:
                        enterprise_codes.append(org["enterpriseCode"])
            
            if not enterprise_codes:
                # Fallback: try to get from a single organization call
                self.warnings.append("No enterprise codes found in export, using fallback")
                enterprise_codes = ["DEFAULT"]  # Will be replaced by manual config if needed
            
            return {
                "success": True,
                "data": {
                    "default": enterprise_codes[0] if enterprise_codes else "DEFAULT",
                    "alternatives": enterprise_codes[1:] if len(enterprise_codes) > 1 else []
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch enterprise config: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _fetch_currency_config(self) -> Dict[str, Any]:
        """Fetch supported currencies from organization config."""
        try:
            # Use organization API to get currency configuration
            url = "/api/organization/organization/save"
            
            # Get organization list first (using search pattern)
            search_payload = {
                "searchCriteria": {},
                "maxResults": 50
            }
            
            response = make_api_request("POST", url.replace("/save", "/search"), json=search_payload)
            
            if not response.get("success"):
                # Endpoint may not exist in some tenants; provide sensible defaults
                self.warnings.append("Organization search API unavailable; using default currencies")
                return {
                    "success": True,
                    "data": {
                        "default": "USD",
                        "supported": ["USD", "EUR", "GBP", "CAD"]
                    }
                }
            
            currencies = set()
            default_currency = "USD"
            
            # Extract currencies from organizations
            orgs = response["data"].get("organizations", [])
            for org in orgs:
                if "currency" in org:
                    currencies.add(org["currency"])
                    if not default_currency or org.get("isDefault"):
                        default_currency = org["currency"]
            
            if not currencies:
                self.warnings.append("No currencies found in organizations, using defaults")
                currencies = {"USD", "EUR", "GBP", "CAD"}
            
            return {
                "success": True,
                "data": {
                    "default": default_currency,
                    "supported": list(currencies)
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch currency config: {e}")
            # On exception, fall back to defaults instead of failing the build
            self.warnings.append("Exception fetching currencies; using default currency set")
            return {
                "success": True,
                "data": {
                    "default": "USD",
                    "supported": ["USD", "EUR", "GBP", "CAD"]
                }
            }
    
    def _fetch_sku_config(self) -> Dict[str, Any]:
        """Fetch SKUs from item search API."""
        try:
            # Use item search API to get available SKUs
            url = "/api/search/item"
            
            # Search for items with different categories
            categories_to_search = [
                {"category": "general", "searchTerm": ""},
                {"category": "apparel", "searchTerm": "shirt"},
                {"category": "electronics", "searchTerm": "phone"},
            ]
            
            all_skus = {}
            
            for category_search in categories_to_search:
                search_payload = {
                    "searchCriteria": {
                        "itemName": category_search["searchTerm"]
                    },
                    "maxResults": 20
                }
                
                response = make_api_request("POST", url, json=search_payload)
                
                if response["success"]:
                    items = response["data"].get("items", [])
                    category_skus = []
                    
                    for item in items:
                        sku_data = {
                            "id": item.get("itemId", item.get("sku", f"ITEM-{len(category_skus)+1}")),
                            "name": item.get("itemName", item.get("description", "Unknown Item")),
                            "category": category_search["category"],
                            "price": float(item.get("unitPrice", item.get("price", 99.99))),
                            "description": item.get("description", item.get("itemName", "No description"))
                        }
                        category_skus.append(sku_data)
                    
                    if category_skus:
                        all_skus[category_search["category"]] = category_skus
                else:
                    self.warnings.append(f"Failed to fetch SKUs for category {category_search['category']}")
            
            # If no SKUs found, provide minimal fallback
            if not all_skus:
                # Fallback 1: Discover SKUs from recent orders via order search API
                discovered = self._discover_skus_from_orders()
                if discovered:
                    all_skus = discovered
                else:
                    # Fallback 2: minimal hardcoded placeholder
                    self.warnings.append("No SKUs found from API or orders; using minimal fallback")
                    all_skus = {
                        "general": [
                            {
                                "id": "TEST-ITEM-001",
                                "name": "Test Item 001",
                                "category": "general",
                                "price": 99.99,
                                "description": "Test item for API validation"
                            }
                        ]
                    }
            
            return {
                "success": True,
                "data": all_skus
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch SKU config: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _discover_skus_from_orders(self) -> Dict[str, Any]:
        """Fallback: Pull recent order lines and extract ItemIds as usable SKUs.

        Returns a dict in the same shape as SKUs config, or {} if none.
        """
        try:
            search_body = {
                "Query": "",
                "Sort": {"CreatedTimestamp": "desc"},
                "Template": {
                    "OrderId": None,
                    "OrderLine": {
                        "OrderLineId": None,
                        "ItemId": None,
                        "Quantity": None
                    }
                },
                "Size": 10,
                "Page": 0
            }
            res = make_api_request("POST", "/order/api/order/order/search", json=search_body, tool_name="discover_skus_from_orders")
            if not res.get("success"):
                self.warnings.append("Order search unavailable; cannot discover SKUs from orders")
                return {}
            data = res.get("data", {})
            items = set()
            def walk(obj):
                if isinstance(obj, dict):
                    if "ItemId" in obj or "itemId" in obj:
                        val = obj.get("ItemId") or obj.get("itemId")
                        if isinstance(val, str):
                            items.add(val)
                    for v in obj.values():
                        walk(v)
                elif isinstance(obj, list):
                    for it in obj:
                        walk(it)
            walk(data)
            if not items:
                return {}
            sku_list = [{
                "id": it,
                "name": it,
                "category": "historical",
                "price": 99.99,
                "description": "Discovered from recent orders"
            } for it in sorted(items)]
            return {"historical": sku_list}
        except Exception as e:
            logger.error(f"Failed to discover SKUs from orders: {e}")
            return {}
    
    def _fetch_order_config(self) -> Dict[str, Any]:
        """Fetch order configuration from order config API."""
        try:
            # First, try to get order config list
            url = "/api/order/orderConfig"
            
            response = make_api_request("GET", url)
            
            if not response.get("success"):
                # Endpoint may not be exposed; use sensible defaults
                self.warnings.append("Order config API unavailable; using default order/doc types")
                return {
                    "success": True,
                    "data": {
                        "order_types": {
                            "default": "CallCenter Order",
                            "alternatives": ["Web Order", "API Order"]
                        },
                        "doc_types": {
                            "default": "CustomerOrder",
                            "alternatives": ["ReturnOrder", "ExchangeOrder"]
                        }
                    }
                }
            
            order_types = set()
            doc_types = set()
            
            # Extract order types and doc types from config
            configs = response["data"] if isinstance(response["data"], list) else [response["data"]]
            
            for config_item in configs:
                if "orderType" in config_item:
                    order_types.add(config_item["orderType"])
                if "documentType" in config_item:
                    doc_types.add(config_item["documentType"])
            
            # Add common defaults if none found
            if not order_types:
                self.warnings.append("No order types found, using defaults")
                order_types = {"Web Order", "Call Center Order", "API Order"}
            
            if not doc_types:
                self.warnings.append("No document types found, using defaults")
                doc_types = {"CustomerOrder", "ReturnOrder", "ExchangeOrder"}
            
            return {
                "success": True,
                "data": {
                    "order_types": {
                        "default": list(order_types)[0],
                        "alternatives": list(order_types)[1:] if len(order_types) > 1 else []
                    },
                    "doc_types": {
                        "default": list(doc_types)[0],
                        "alternatives": list(doc_types)[1:] if len(doc_types) > 1 else []
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch order config: {e}")
            # On exception, fall back to defaults
            self.warnings.append("Exception fetching order config; using default order/doc types")
            return {
                "success": True,
                "data": {
                    "order_types": {
                        "default": "CallCenter Order",
                        "alternatives": ["Web Order", "API Order"]
                    },
                    "doc_types": {
                        "default": "CustomerOrder",
                        "alternatives": ["ReturnOrder", "ExchangeOrder"]
                    }
                }
            }
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + "Z"
    
    def save_config(self, config_data: Dict[str, Any], config_path: Optional[Path] = None) -> bool:
        """
        Save configuration data to config.json file.
        
        Args:
            config_data: Configuration data to save
            config_path: Optional path to config file (defaults to project root)
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            if config_path is None:
                # Default to project root
                script_dir = Path(__file__).parent.parent.parent
                config_path = script_dir / "config.json"
            
            # Create backup of existing config
            if config_path.exists():
                backup_path = config_path.with_suffix('.json.backup')
                config_path.rename(backup_path)
                logger.info(f"Created backup at {backup_path}")
            
            # Write new config
            with open(config_path, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info(f"Configuration saved to {config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False


def build_and_save_config() -> ConfigBuildResult:
    """
    Convenience function to build and save configuration.
    
    Returns:
        ConfigBuildResult with operation status
    """
    builder = ConfigBuilder()
    result = builder.build_config()
    
    if result.success:
        saved = builder.save_config(result.config_data)
        if not saved:
            result.success = False
            result.error = "Failed to save configuration file"
    
    return result
