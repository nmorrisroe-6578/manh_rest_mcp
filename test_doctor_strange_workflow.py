#!/usr/bin/env python3
"""
Test script for the Doctor Strange workflow learning scenario.
This script validates Project Sentry's workflow learning capabilities.
"""

import json
import sys
from pathlib import Path

# Add the sentry package to the path
sys.path.insert(0, str(Path(__file__).parent / "sentry"))

from sentry.static_tools.context_tools import (
    context_get_environment_config, 
    context_get_valid_skus, 
    context_get_default_customer,
    GetEnvironmentConfigParams,
    GetValidSkusParams,
    GetDefaultCustomerParams
)
from sentry.static_tools.workflow_tools import (
    get_workflow_suggestions, 
    analyze_workflow_error, 
    get_learned_patterns,
    GetWorkflowSuggestionsParams,
    AnalyzeWorkflowErrorParams,
    GetLearnedPatternsParams
)
from sentry.static_tools.state_tools import (
    state_setValue, 
    state_getValue, 
    state_clear,
    SetValueParams,
    GetValueParams,
    ClearSessionParams
)
from sentry.generated_tools.create_order_1_item import execute as create_order_1_item, CreateOrder1ItemParams
from sentry.generated_tools.ship_order import execute as ship_order, ShipOrderParams
from sentry.generated_tools.allocate_order import execute as allocate_order, AllocateOrderParams
from sentry.generated_tools.release_order import execute as release_order, ReleaseOrderParams

# Test session configuration
SESSION_ID = "strange-cloak-mission-001"

def print_step(step_num, description):
    """Print a formatted test step."""
    print(f"\n{'='*60}")
    print(f"STEP {step_num}: {description}")
    print('='*60)

def print_result(result, step_name):
    """Print formatted result."""
    print(f"\n[{step_name}] Result:")
    print(json.dumps(result, indent=2, default=str))

def main():
    """Execute the Doctor Strange workflow learning test scenario."""
    
    print("🧙‍♂️ Doctor Strange Order Fulfillment Workflow Test")
    print("Testing Project Sentry's workflow learning capabilities")
    
    # Clear any existing session state
    print_step("0", "Session Setup")
    clear_result = state_clear(ClearSessionParams(session_id=SESSION_ID))
    print_result(clear_result, "Clear Session")
    
    # Phase 1: Environment Setup & Context Discovery
    print_step("1.1", "Get Environment Configuration")
    try:
        env_config = context_get_environment_config(GetEnvironmentConfigParams())
        print_result(env_config, "Environment Config")
    except Exception as e:
        print(f"Error: {e}")
    
    print_step("1.2", "Get Valid SKUs")
    try:
        skus = context_get_valid_skus(GetValidSkusParams(category="cloak"))
        print_result(skus, "Valid SKUs")
    except Exception as e:
        print(f"Error: {e}")
    
    print_step("1.3", "Get Default Customer Info")
    try:
        customer = context_get_default_customer(GetDefaultCustomerParams())
        print_result(customer, "Default Customer")
    except Exception as e:
        print(f"Error: {e}")
    
    # Phase 2: Order Creation
    print_step("2.1", "Create Order for Doctor Strange")
    
    order_params = CreateOrder1ItemParams(
        session_id=SESSION_ID,
        CustomerFirstName="Stephen",
        CustomerLastName="Strange",
        CustomerEmail="drstrange@sanctumsanctorum.org",
        CustomerPhone="(212) 555-MAGIC",
        OrderType={"OrderTypeId": "CallCenter Order"},
        IsConfirmed=True,
        CurrencyCode="USD",
        DocType={"DocTypeId": "CustomerOrder"},
        OrderLine=[{
            "UOM": "UNIT",
            "ItemId": "Cloak-AncientOne-Red-XL",
            "DeliveryMethod": {"DeliveryMethodId": "ShipToAddress"},
            "ShipToAddress": {
                "Address": {
                    "FirstName": "Stephen",
                    "LastName": "Strange",
                    "Address1": "177A Bleecker Street",
                    "City": "New York",
                    "State": "NY",
                    "PostalCode": "10012",
                    "Country": "US",
                    "Phone": "(212) 555-MAGIC",
                    "Email": "drstrange@sanctumsanctorum.org"
                }
            },
            "ShippingMethodId": "Mystical Portal",
            "Quantity": 1
        }]
    )
    
    try:
        # This will likely fail due to authentication, but we can test the workflow logic
        order_result = create_order_1_item(order_params)
        print_result(order_result, "Create Order")
        
        # Store order ID if successful
        if order_result.get("success") and "data" in order_result:
            order_id = order_result["data"].get("OrderId")
            if order_id:
                state_setValue(SetValueParams(
                    session_id=SESSION_ID,
                    key="order_id", 
                    value=order_id
                ))
                print(f"✅ Order ID stored: {order_id}")
        
    except Exception as e:
        print(f"Expected error (authentication): {e}")
        # For testing purposes, let's simulate an order ID
        fake_order_id = "ORD-STRANGE-001"
        state_setValue(SetValueParams(
            session_id=SESSION_ID,
            key="order_id",
            value=fake_order_id
        ))
        print(f"🧪 Using simulated order ID for testing: {fake_order_id}")
    
    # Phase 3: Workflow Violation Test (Learning Opportunity)
    print_step("3.1", "Attempt to Ship Without Prerequisites (Intentional Failure)")
    
    # Get the order ID from state
    order_id_result = state_getValue(GetValueParams(session_id=SESSION_ID, key="order_id"))
    order_id = order_id_result.get("value", "ORD-STRANGE-001")
    
    ship_params = ShipOrderParams(
        session_id=SESSION_ID,
        OrderEvent=[{
            "EventTypeId": "Ship",
            "Item": "Cloak-AncientOne-Red-XL",
            "Quantity": "1",
            "UOM": "EA",
            "ReleaseId": f"{order_id}1",
            "ReleaseLineId": "1"
        }]
    )
    
    try:
        ship_result = ship_order(ship_params)
        print_result(ship_result, "Ship Order (Expected to Fail)")
        
        # If it failed, analyze the workflow error
        if not ship_result.get("success", True):
            print_step("3.2", "Analyze the Workflow Error")
            
            error_analysis = analyze_workflow_error(AnalyzeWorkflowErrorParams(
                session_id=SESSION_ID,
                error_response=ship_result,
                failed_tool="ship_order"
            ))
            print_result(error_analysis, "Error Analysis")
            
    except Exception as e:
        print(f"Expected error: {e}")
        
        # Simulate an error response for testing
        simulated_error = {
            "success": False,
            "error": {
                "status_code": 400,
                "body": {"message": "Invalid data for the field releaseId"},
                "headers": {}
            }
        }
        
        print_step("3.2", "Analyze the Workflow Error (Simulated)")
        error_analysis = analyze_workflow_error(AnalyzeWorkflowErrorParams(
            session_id=SESSION_ID,
            error_response=simulated_error,
            failed_tool="ship_order"
        ))
        print_result(error_analysis, "Error Analysis")
    
    # Phase 4: Get Workflow Suggestions
    print_step("4.1", "Get Workflow Suggestions")
    
    suggestions = get_workflow_suggestions(GetWorkflowSuggestionsParams(
        session_id=SESSION_ID,
        current_tool="allocate_order"
    ))
    print_result(suggestions, "Workflow Suggestions")
    
    # Phase 5: Check Learned Patterns
    print_step("5.1", "Check Learned Patterns")
    
    patterns = get_learned_patterns(GetLearnedPatternsParams(
        pattern_filter="allocate",
        min_confidence=0.1
    ))
    print_result(patterns, "Learned Patterns")
    
    print("\n🎉 Doctor Strange workflow learning test completed!")
    print("Check the results above to validate workflow learning capabilities.")

if __name__ == "__main__":
    main()
