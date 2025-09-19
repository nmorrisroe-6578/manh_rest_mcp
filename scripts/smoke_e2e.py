#!/usr/bin/env python3
"""
End-to-end smoke test for Project Sentry against the real non-prod environment.
Flow: create order -> allocate -> release -> ship
Uses structured responses and workflow analysis on failures.
"""

import json
import sys
from pathlib import Path
from uuid import uuid4
import argparse
from datetime import datetime

# Ensure repository root is on path
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from sentry.static_tools.state_tools import (
    state_clear,
    state_getValue,
    state_setValue,
    ClearSessionParams,
    GetValueParams,
    SetValueParams,
)
from sentry.static_tools.context_tools import (
    context_get_environment_config,
    context_get_valid_skus,
    context_get_default_customer,
    GetEnvironmentConfigParams,
    GetValidSkusParams,
    GetDefaultCustomerParams,
)
from sentry.static_tools.workflow_tools import (
    analyze_workflow_error,
    get_workflow_suggestions,
    GetWorkflowSuggestionsParams,
    AnalyzeWorkflowErrorParams,
)
from sentry.generated_tools.create_order_1_item import (
    execute as create_order_1_item,
    CreateOrder1ItemParams,
)
from sentry.generated_tools.allocate_order import (
    execute as allocate_order,
    AllocateOrderParams,
)
from sentry.generated_tools.release_order import (
    execute as release_order,
    ReleaseOrderParams,
)
from sentry.generated_tools.ship_order import (
    execute as ship_order,
    ShipOrderParams,
)
from sentry.generated_tools.confirm_order import (
    execute as confirm_order,
    ConfirmOrderParams,
)
from sentry.core.request_wrapper import make_api_request


def pretty(title: str, data):
    print(f"\n=== {title} ===")
    print(json.dumps(data, indent=2, default=str))


def main():
    parser = argparse.ArgumentParser(description="Project Sentry E2E smoke test")
    parser.add_argument("--session-id", dest="session_id", default=None, help="Optional session_id to use (UUID recommended)")
    parser.add_argument("--item-id", dest="item_id", default=None, help="Override ItemId to use for order creation")
    parser.add_argument("--release-id", dest="release_id", default=None, help="Override ReleaseId for shipping")
    parser.add_argument("--release-line-id", dest="release_line_id", default=None, help="Override ReleaseLineId for shipping")
    args = parser.parse_args()

    session_id = args.session_id or str(uuid4())
    print(f"Session: {session_id}")

    # 0) Clear session
    pretty("Clear Session", state_clear(ClearSessionParams(session_id=session_id)))

    # 1) Context discovery
    env_cfg = context_get_environment_config(GetEnvironmentConfigParams())
    pretty("Environment Config", env_cfg)
    if not env_cfg.get("success"):
        print("Config load failed; aborting.")
        return 1

    skus_res = context_get_valid_skus(GetValidSkusParams(category="cloak"))
    pretty("Valid SKUs (cloak)", skus_res)
    # Item selection precedence: CLI --item-id > tenant item search > config skus (flattened)
    item_id = args.item_id
    if item_id:
        print(f"Using provided ItemId override: {item_id}")
    else:
        # Try to prefer a real item from tenant search API
        item_id = None
        search_attempts = [
            {"category": "general", "term": "cloak"},
            {"category": "general", "term": "shirt"},
            {"category": "general", "term": ""},
        ]
        for attempt in search_attempts:
            search_body = {
                "searchCriteria": {
                    "itemName": attempt["term"]
                },
                "maxResults": 10
            }
            search_res = make_api_request(
                method="POST",
                path="/api/search/item",
                json=search_body,
                tool_name="search_item_for_order",
                session_id=session_id,
            )
            pretty(f"Item Search (term='{attempt['term']}')", search_res)
            if search_res.get("success"):
                items = search_res.get("data", {}).get("items", [])
                if items:
                    cand = items[0]
                    item_id = cand.get("itemId") or cand.get("sku") or cand.get("itemID")
                    if item_id:
                        break
        if not item_id:
            # Fallback 1: ask for all SKUs (flattened)
            all_skus_res = context_get_valid_skus(GetValidSkusParams())
            pretty("Valid SKUs (all)", all_skus_res)
            if all_skus_res.get("success") and all_skus_res["data"].get("skus"):
                item_id = all_skus_res["data"]["skus"][0]
            else:
                # Fallback 2: abort with clear guidance
                print("No valid SKUs available from tenant or config; aborting. Provide --item-id to override.")
                return 1

    cust_res = context_get_default_customer(GetDefaultCustomerParams())
    pretty("Default Customer", cust_res)
    if not cust_res.get("success"):
        print("Default customer not available; aborting.")
        return 1

    customer = cust_res["data"]["customer_info"]
    address = cust_res["data"]["default_address"]
    currency = cust_res["data"].get("currency", "USD")

    # 2) Create order
    create_params = CreateOrder1ItemParams(
        session_id=session_id,
        CustomerFirstName=customer.get("FirstName", "Stephen"),
        CustomerLastName=customer.get("LastName", "Strange"),
        CustomerEmail=customer.get("Email", "drstrange@sanctumsanctorum.org"),
        CustomerPhone=customer.get("Phone", "(212) 555-MAGIC"),
        OrderType={"OrderTypeId": env_cfg.get("data", {}).get("order_types", {}).get("default", "CallCenter Order")},
        IsConfirmed=True,
        CurrencyCode=currency,
        DocType={"DocTypeId": env_cfg.get("data", {}).get("doc_types", {}).get("default", "CustomerOrder")},
        OrderLine=[
            {
                "UOM": "EA",
                "ItemId": item_id,
                "DeliveryMethod": {"DeliveryMethodId": "ShipToAddress"},
                "ShipToAddress": {"Address": {
                    "FirstName": customer.get("FirstName", "Stephen"),
                    "LastName": customer.get("LastName", "Strange"),
                    "Address1": address.get("Address1", "177A Bleecker Street"),
                    "City": address.get("City", "New York"),
                    "State": address.get("State", "NY"),
                    "PostalCode": address.get("PostalCode", "10012"),
                    "Country": address.get("Country", "US"),
                    "Phone": customer.get("Phone", "(212) 555-MAGIC"),
                    "Email": customer.get("Email", "drstrange@sanctumsanctorum.org"),
                }},
                "ShippingMethodId": "Standard",
                "Quantity": 1,
            }
        ],
    )

    create_res = create_order_1_item(create_params)
    pretty("Create Order", create_res)
    if not create_res.get("success"):
        pretty("Analyze Create Error", analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=session_id,
            error_response=create_res,
            failed_tool="create_order_1_item",
        )))
        return 1

    # Extract OrderId, accommodating possible response envelope { data: { ... OrderId ... }, ... }
    order_payload = create_res.get("data", {}) or {}
    if isinstance(order_payload, dict) and isinstance(order_payload.get("data"), dict):
        order_data = order_payload.get("data")
    else:
        order_data = order_payload
    order_id = None
    if isinstance(order_data, dict):
        order_id = order_data.get("OrderId") or order_data.get("orderId")
    if not order_id:
        print("No OrderId returned; aborting.")
        return 1

    pretty("Store OrderId", state_setValue(SetValueParams(session_id=session_id, key="order_id", value=order_id)))
    # Inspect entity after create
    fetch_after_create = make_api_request(
        method="POST",
        path="/order/api/order/order/search",
        json={
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        },
        tool_name="fetch_order_after_create",
        session_id=session_id,
    )
    pretty("Fetch Order (after create)", fetch_after_create)

    # Optional: Confirm order to clear holds if required by tenant
    confirm_res = confirm_order(ConfirmOrderParams(session_id=session_id, orderid=order_id, isconfirmed=True))
    pretty("Confirm Order", confirm_res)
    if not confirm_res.get("success"):
        pretty("Analyze Confirm Error", analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=session_id,
            error_response=confirm_res,
            failed_tool="confirm_order",
        )))
        # continue even if confirm fails; some tenants auto-confirm on create
    # Inspect entity after confirm
    fetch_after_confirm = make_api_request(
        method="POST",
        path="/order/api/order/order/search",
        json={
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        },
        tool_name="fetch_order_after_confirm",
        session_id=session_id,
    )
    pretty("Fetch Order (after confirm)", fetch_after_confirm)

    # 3) Allocate
    alloc_res = allocate_order(AllocateOrderParams(session_id=session_id, orderids=[order_id]))
    pretty("Allocate Order", alloc_res)
    if not alloc_res.get("success"):
        pretty("Analyze Allocate Error", analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=session_id,
            error_response=alloc_res,
            failed_tool="allocate_order",
        )))
        return 1
    # Inspect entity after allocate
    pretty("Fetch Order (after allocate)", make_api_request(
        method="POST",
        path="/order/api/order/order/search",
        json={
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        },
        tool_name="fetch_order_after_allocate",
        session_id=session_id,
    ))

    # 4) Release
    rel_res = release_order(ReleaseOrderParams(session_id=session_id, orderids=[order_id]))
    pretty("Release Order", rel_res)
    if not rel_res.get("success"):
        pretty("Analyze Release Error", analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=session_id,
            error_response=rel_res,
            failed_tool="release_order",
        )))
        return 1
    # Inspect entity after release
    pretty("Fetch Order (after release)", make_api_request(
        method="POST",
        path="/order/api/order/order/search",
        json={
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        },
        tool_name="fetch_order_after_release",
        session_id=session_id,
    ))

    # 4.1) Fetch order details to discover actual ReleaseId (scoped to this order, with polling)
    def _find_key(obj, target_keys):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k.lower() in target_keys and isinstance(v, (str, int)):
                    return str(v)
                found = _find_key(v, target_keys)
                if found:
                    return found
        elif isinstance(obj, list):
            for it in obj:
                found = _find_key(it, target_keys)
                if found:
                    return found
        return None

    def _deep_find_key(obj, key_names):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in key_names and isinstance(v, (str, int)):
                    return str(v)
                found = _deep_find_key(v, key_names)
                if found:
                    return found
        elif isinstance(obj, list):
            for it in obj:
                found = _deep_find_key(it, key_names)
                if found:
                    return found
        return None

    def _fetch_order(session_id: str, order_id: str):
        search_body = {
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        }
        return make_api_request(
            method="POST",
            path="/order/api/order/order/search",
            json=search_body,
            tool_name="fetch_order_for_release",
            session_id=session_id,
        )

    def _unwrap_data(res: dict):
        d = res.get("data", {})
        # Unwrap nested 'data' envelopes
        while isinstance(d, dict) and "data" in d and isinstance(d["data"], (dict, list)):
            d = d["data"]
        return d

    def _find_order_by_id(obj, target_order_id: str):
        if isinstance(obj, dict):
            oid = obj.get("OrderId") or obj.get("orderId")
            if oid and str(oid) == str(target_order_id):
                return obj
            for v in obj.values():
                found = _find_order_by_id(v, target_order_id)
                if found:
                    return found
        elif isinstance(obj, list):
            for it in obj:
                found = _find_order_by_id(it, target_order_id)
                if found:
                    return found
        return None

    def _extract_release_info(fetch_res: dict, order_id: str, desired_item_id: str):
        """Extract (release_id, release_line_id, order_line_id) for the given order and item.
        Searches across entire order for any Release/ReleaseLine structure and matches ItemId when possible.
        """
        data_block = _unwrap_data(fetch_res)
        order_obj = _find_order_by_id(data_block, order_id)
        if not isinstance(order_obj, dict):
            return None, None, None

        # Gather possible release containers
        possible_release_keys = [
            "Release", "releases", "ReleaseList", "releaseList"
        ]
        releases = []
        for key in possible_release_keys:
            val = order_obj.get(key)
            if val:
                releases = val if isinstance(val, list) else [val]
                break

        # If still empty, try recursive search for any dict with ReleaseId or ReleaseLineId
        if not releases:
            def _find_all_release_lines(obj):
                out = []
                if isinstance(obj, dict):
                    # If this looks like a Release with nested lines
                    if any(k in obj for k in ("ReleaseId", "releaseId")):
                        out.append(obj)
                    for v in obj.values():
                        out.extend(_find_all_release_lines(v))
                elif isinstance(obj, list):
                    for it in obj:
                        out.extend(_find_all_release_lines(it))
                return out
            releases = _find_all_release_lines(order_obj)

        for rel in releases:
            rid = rel.get("ReleaseId") or rel.get("releaseId")
            lines = rel.get("ReleaseLine") or rel.get("releaseLine") or rel.get("ReleaseLineList") or rel.get("releaseLineList") or []
            lines = lines if isinstance(lines, list) else [lines] if isinstance(lines, dict) else []
            # Prefer the line matching our item
            best_line = None
            best_order_line = None
            for line in lines:
                line_item = line.get("ItemId") or line.get("itemId")
                rline = line.get("ReleaseLineId") or line.get("releaseLineId")
                oline = line.get("OrderLineId") or line.get("orderLineId")
                if desired_item_id and line_item and str(line_item) == str(desired_item_id):
                    if rid and rline:
                        return str(rid), str(rline), (str(oline) if oline else None)
                if not best_line and rline:
                    best_line = rline
                    best_order_line = oline
            if rid and best_line:
                return str(rid), str(best_line), (str(best_order_line) if best_order_line else None)
        return None, None, None

    def _poll_release_id(session_id: str, order_id: str, timeout_sec: int = 60, interval_sec: float = 3.0):
        import time
        deadline = time.time() + timeout_sec
        attempt = 1
        while time.time() < deadline:
            fetch_res = _fetch_order(session_id, order_id)
            pretty(f"Fetch Order (attempt {attempt})", fetch_res)
            attempt += 1
            if fetch_res.get("success"):
                rid, rline, oline = _extract_release_info(fetch_res, order_id, item_id)
                if rid and rline:
                    return rid, rline, oline
            # Fallback to direct GET by OrderId (Fiscal template)
            direct = make_api_request(
                method="GET",
                path=f"/order/api/order/order/{order_id}/?templateName=FiscalTemplate",
                json=None,
                tool_name="fetch_order_direct",
                session_id=session_id,
            )
            pretty("Fetch Order (direct)", direct)
            if direct.get("success"):
                rid, rline, oline = _extract_release_info(direct, order_id, item_id)
                if rid and rline:
                    return rid, rline, oline
            time.sleep(interval_sec)
        return None, None, None

    # Handle CLI overrides first
    release_id = args.release_id
    release_line_id = args.release_line_id
    order_line_id = None

    # First try: extract from the immediate release response if overrides not provided
    # Attempt direct key read first (as in Postman test which reads res.data.ReleaseId)
    if isinstance(rel_res, dict):
        release_id = release_id or _deep_find_key(rel_res.get("data", {}), {"ReleaseId", "releaseId"})
    if not release_id or not release_line_id:
        # Try structured extraction from order-shaped payloads
        rid, rline, oline = _extract_release_info(
            {"data": rel_res.get("data", {})}, order_id, item_id
        )
        release_id = release_id or rid
        release_line_id = release_line_id or rline
        order_line_id = order_line_id or oline
    if not release_id or not release_line_id:
        # Poll search API until release and its line are visible
        rid, rline, oline = _poll_release_id(session_id, order_id)
        release_id = release_id or rid
        release_line_id = release_line_id or rline
        order_line_id = order_line_id or oline

    # If we still do not have OrderLineId, attempt to derive from order lines matching item
    if not order_line_id:
        order_snapshot = _fetch_order(session_id, order_id)
        data_block = _unwrap_data(order_snapshot) if order_snapshot.get("success") else {}
        order_obj = _find_order_by_id(data_block, order_id)
        if isinstance(order_obj, dict):
            lines = order_obj.get("OrderLine") or order_obj.get("orderLine") or []
            lines = lines if isinstance(lines, list) else [lines] if isinstance(lines, dict) else []
            for line in lines:
                if str(line.get("ItemId") or line.get("itemId")) == str(item_id):
                    order_line_id = str(line.get("OrderLineId") or line.get("orderLineId")) if (line.get("OrderLineId") or line.get("orderLineId")) else None
                    if order_line_id:
                        break

    # 5) Ship
    now_iso = datetime.utcnow().isoformat()
    ship_params = ShipOrderParams(
        session_id=session_id,
        orderevent=[
            {
                "EventTypeId": "Ship",
                "Item": item_id,
                "Quantity": 1,
                "UOM": "EA",
                "ReleaseId": release_id,
                "ReleaseLineId": release_line_id,
                "FulfillmentInfo": {
                    "CarrierCode": "UPS",
                    "EventDate": now_iso,
                    "PackageDetailId": f"pkg-{order_id}",
                    "PackageId": f"pkg-{order_id}",
                    "ServiceLevelCode": "UPS_GROUND",
                    "ShipmentId": f"SHIP-{order_id}",
                    "TrackingNumber": f"TRACK-{order_id[:8]}"
                }
            }
        ]
    )

    ship_res = ship_order(ship_params)
    pretty("Ship Order", ship_res)

    if not ship_res.get("success"):
        pretty("Analyze Ship Error", analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=session_id,
            error_response=ship_res,
            failed_tool="ship_order",
        )))
        return 1
    # Inspect entity after ship
    pretty("Fetch Order (after ship)", make_api_request(
        method="POST",
        path="/order/api/order/order/search",
        json={
            "Query": f"OrderId='{order_id}'",
            "Sort": {"CreatedTimestamp": "desc"},
            "Template": {
                "OrderId": None,
                "OrderLine": {
                    "OrderLineId": None,
                    "ItemId": None
                },
                "Release": {
                    "ReleaseId": None,
                    "ReleaseLine": {
                        "ReleaseLineId": None,
                        "OrderLineId": None,
                        "ItemId": None,
                        "FulfilledQuantity": None,
                        "OpenQuantity": None
                    }
                }
            }
        },
        tool_name="fetch_order_after_ship",
        session_id=session_id,
    ))

    print("\nResult: ✅ E2E order lifecycle SUCCESS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
