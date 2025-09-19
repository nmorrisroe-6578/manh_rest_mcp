# Order Fulfillment Workflow Test Scenario

## Test Overview
This scenario tests Project Sentry's workflow learning capabilities by creating and fulfilling a complete order, including intentional workflow violations to demonstrate error parsing and learning.

## Test Character: **Doctor Strange**
- **Customer**: Stephen Strange, MD
- **Item**: Ancient One's Cloak of Levitation (SKU: `Cloak-AncientOne-Red-XL`)
- **Scenario**: Doctor Strange needs his mystical cloak for an upcoming interdimensional mission

## Test Session Configuration
```json
{
  "session_id": "strange-cloak-mission-001",
  "test_scenario": "Order Creation and Fulfillment with Workflow Learning",
  "expected_workflow": "create → allocate → release → ship"
}
```

---

## Phase 1: Environment Setup & Context Discovery

### Step 1.1: Get Environment Configuration
**Tool**: `context_get_environment_config`
**Parameters**: `{}`
**Purpose**: Retrieve valid test data and configuration
**Expected**: Marvel-themed configuration data loaded successfully

### Step 1.2: Get Valid SKUs
**Tool**: `context_get_valid_skus`
**Parameters**: `{"category": "cloak"}`
**Purpose**: Find appropriate mystical items for Doctor Strange
**Expected**: List of cloak/cape SKUs returned

### Step 1.3: Get Default Customer Info
**Tool**: `context_get_default_customer`
**Parameters**: `{}`
**Purpose**: Get baseline customer data to customize for Doctor Strange
**Expected**: Default customer template returned

---

## Phase 2: Order Creation

### Step 2.1: Create Order for Doctor Strange
**Tool**: `create_order_1_item`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "CustomerFirstName": "Stephen",
  "CustomerLastName": "Strange",
  "CustomerEmail": "drstrange@sanctumsanctorum.org",
  "CustomerPhone": "(212) 555-MAGIC",
  "OrderType": {"OrderTypeId": "CallCenter Order"},
  "IsConfirmed": true,
  "CurrencyCode": "USD",
  "DocType": {"DocTypeId": "CustomerOrder"},
  "OrderLine": [{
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
}
```
**Purpose**: Create order and start workflow tracking
**Expected**: 
- Order created successfully
- Order ID stored in session state
- Workflow sequence starts: `["create_order_1_item"]`

### Step 2.2: Store Order ID
**Tool**: `state_setValue`
**Parameters**: 
```json
{
  "session_id": "strange-cloak-mission-001",
  "key": "order_id",
  "value": "[ORDER_ID_FROM_STEP_2.1]"
}
```
**Purpose**: Store order ID for subsequent steps
**Expected**: Order ID stored successfully

---

## Phase 3: Workflow Violation Test (Learning Opportunity)

### Step 3.1: Attempt to Ship Without Prerequisites
**Tool**: `ship_order`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "OrderId": "[ORDER_ID_FROM_STATE]",
  "OrderEvent": {
    "EventType": "Ship",
    "OrderId": "[ORDER_ID_FROM_STATE]"
  }
}
```
**Purpose**: Intentionally violate workflow to test error parsing
**Expected**:
- ❌ **API Error**: "Invalid data for the field releaseId"
- 🧠 **Workflow Learning**: Error parsed and enhanced with suggestions
- 📋 **Suggestion**: "Release the order before attempting to ship"
- 📊 **Pattern Recording**: Failed sequence `["create_order_1_item", "ship_order"]` recorded

### Step 3.2: Analyze the Workflow Error
**Tool**: `analyze_workflow_error`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "error_response": "[ERROR_FROM_STEP_3.1]",
  "failed_tool": "ship_order"
}
```
**Purpose**: Get enhanced error analysis with workflow suggestions
**Expected**:
- Detailed error analysis with enterprise pattern matching
- Suggested prerequisite: `release_order`
- Confidence score for suggestion
- Alternative workflow patterns if available

---

## Phase 4: Correct Workflow Execution

### Step 4.1: Get Workflow Suggestions
**Tool**: `get_workflow_suggestions`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "current_tool": "allocate_order"
}
```
**Purpose**: Get AI-guided next steps based on current state
**Expected**: Suggestions for proper workflow sequence

### Step 4.2: Allocate Order
**Tool**: `allocate_order`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "OrderId": "[ORDER_ID_FROM_STATE]"
}
```
**Purpose**: Allocate inventory for the mystical cloak
**Expected**: 
- ✅ Order allocated successfully
- 📊 Workflow sequence: `["create_order_1_item", "ship_order", "allocate_order"]`

### Step 4.3: Release Order
**Tool**: `release_order`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "OrderId": "[ORDER_ID_FROM_STATE]"
}
```
**Purpose**: Release order for fulfillment
**Expected**: 
- ✅ Order released successfully
- 📊 Workflow sequence: `["create_order_1_item", "ship_order", "allocate_order", "release_order"]`

### Step 4.4: Ship Order (Retry)
**Tool**: `ship_order`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001",
  "OrderId": "[ORDER_ID_FROM_STATE]",
  "OrderEvent": {
    "EventType": "Ship",
    "OrderId": "[ORDER_ID_FROM_STATE]"
  }
}
```
**Purpose**: Successfully ship the order after proper workflow
**Expected**: 
- ✅ Order shipped successfully
- 🎉 **Workflow Learning**: Successful pattern recorded
- 📊 Final sequence: `["create_order_1_item", "ship_order", "allocate_order", "release_order", "ship_order"]`

---

## Phase 5: Workflow Learning Validation

### Step 5.1: Check Learned Patterns
**Tool**: `get_learned_patterns`
**Parameters**:
```json
{
  "pattern_filter": "allocate",
  "min_confidence": 0.1
}
```
**Purpose**: Verify that workflow patterns were learned from this session
**Expected**: 
- New patterns containing `allocate_order` and `release_order`
- Success/failure counts updated
- Confidence scores calculated

### Step 5.2: Get Final Workflow Suggestions
**Tool**: `get_workflow_suggestions`
**Parameters**:
```json
{
  "session_id": "strange-cloak-mission-001"
}
```
**Purpose**: See how learned patterns influence future suggestions
**Expected**: Improved suggestions based on learned patterns

---

## Success Criteria

### ✅ **Workflow Learning**
- [ ] Failed workflow attempt properly parsed and enhanced
- [ ] Enterprise error pattern "releaseId" correctly identified
- [ ] Suggested prerequisite "release_order" provided
- [ ] Failed pattern `create → ship` recorded with failure count

### ✅ **Successful Workflow**
- [ ] Complete order fulfillment: `create → allocate → release → ship`
- [ ] Successful pattern recorded with success count
- [ ] Session state properly maintained throughout

### ✅ **Knowledge Base Growth**
- [ ] New workflow patterns stored in `workflow_patterns.json`
- [ ] Confidence scores calculated based on success/failure rates
- [ ] Future suggestions improved by learned patterns

### ✅ **Enterprise Integration**
- [ ] All API calls use proper authentication
- [ ] Error responses preserve downstream API details
- [ ] Session isolation maintained throughout test

---

## Expected Learning Outcomes

After this test, the system should have learned:

1. **❌ Anti-Pattern**: `create_order_1_item → ship_order` (fails with releaseId error)
2. **✅ Success Pattern**: `create_order_1_item → allocate_order → release_order → ship_order`
3. **🎯 Error Mapping**: "Invalid data for the field releaseId" → suggests `release_order`
4. **📈 Confidence**: Future similar workflows will have higher confidence suggestions

---

## Test Execution Notes

- **Session ID**: Use consistent `strange-cloak-mission-001` throughout
- **Error Handling**: Expect and document the intentional workflow violation
- **State Management**: Verify order ID persists across all steps
- **Pattern Storage**: Check `workflow_patterns.json` file after completion
- **Marvel Theme**: Engaging test data reduces cognitive load during evaluation

This scenario tests both the happy path and error scenarios, demonstrating the system's ability to learn from both successes and failures while maintaining the Marvel theme for engaging testing.
