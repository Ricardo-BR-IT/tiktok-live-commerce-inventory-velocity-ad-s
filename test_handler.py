import pytest
import hmac
import hashlib
import json
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "sku_id": "TS-99821-BR",
        "current_stock_level": 450,
        "live_conversion_rate_pct": 3.2,
        "shipping_subsidy_per_unit": 12.5,
        "target_net_margin_pct": 18.5,
        "ad_spend_cap_enabled": True
    }

def test_sync_live_inventory_velocity(base_payload):
    """Test inventory velocity calculation logic."""
    result = execute_action("sync_live_inventory_velocity", base_payload, {})
    assert result["sku"] == "TS-99821-BR"
    assert result["velocity_units_per_min"] == 7.5
    assert result["status"] == "synced"
    assert "timestamp" in result

def test_calculate_dynamic_cpa_floor_logic(base_payload):
    """Test CPA floor calculation with standard B2B inputs."""
    result = execute_action("calculate_dynamic_cpa_floor", base_payload, {})
    # target_profit = 100 * 0.185 = 18.5. CPA = 18.5 - 12.5 = 6.0
    assert result["cpa_floor"] == 6.0
    assert result["valid_sku"] is True
    assert result["currency"] == "USD"

def test_trigger_ad_spend_throttle_edge_cases():
    """Test throttle logic for low vs high inventory."""
    # Low inventory (< 50)
    res_low = execute_action("trigger_ad_spend_throttle", {"sku_id": "TS-12345-US", "current_stock_level": 10, "ad_spend_cap_enabled": True}, {})
    assert res_low["reason"] == "low_inventory"
    assert res_low["action_taken"] == "THROTTLE_APPLIED"
    
    # High inventory
    res_high = execute_action("trigger_ad_spend_throttle", {"sku_id": "TS-12345-US", "current_stock_level": 100, "ad_spend_cap_enabled": False}, {})
    assert res_high["reason"] == "optimal"
    assert res_high["action_taken"] == "NONE"

def test_handle_webhook_with_signature():
    """Test webhook processing with HMAC verification."""
    secret = "super-secret-key"
    payload = {"order_id": "12345"}
    signature = hmac.new(secret.encode(), json.dumps(payload).encode(), hashlib.sha256).hexdigest()
    
    ctx = {"webhook_secret": secret, "signature": signature}
    result = handle_webhook("orders/paid", payload, ctx)
    
    assert result["handled"] is True
    assert result["event_type"] == "orders/paid"

def test_handle_webhook_invalid_signature():
    """Test webhook rejection on bad signature."""
    ctx = {"webhook_secret": "secret", "signature": "wrong-sig"}
    result = handle_webhook("orders/paid", {}, ctx)
    assert result["handled"] is False
    assert result["error"] == "Invalid signature"

def test_boundary_and_invalid_values():
    """Test resilience against zero/negative/malformed inputs."""
    # Zero stock
    res = execute_action("calculate_dynamic_cpa_floor", {"current_stock_level": 0}, {})
    assert res["cpa_floor"] == 0.0
    
    # Invalid SKU format
    res = execute_action("calculate_dynamic_cpa_floor", {"sku_id": "INVALID-SKU"}, {})
    assert res["valid_sku"] is False
    
    # Malformed action
    res = execute_action("unknown_action", {}, {})
    assert "error" in res
    assert res["action"] == "unknown_action"

def test_webhook_ignored_event():
    """Test that unsupported events return ignored status."""
    result = handle_webhook("unknown.event", {}, {})
    assert result["handled"] is False
    assert result["status"] == "ignored"