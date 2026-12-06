import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from datetime import datetime, timezone
from typing import Any, Dict, Optional

def _to_decimal(val: Any) -> Decimal:
    """Safely converts input to Decimal, defaulting to 0.00 on failure."""
    try:
        if val is None:
            return Decimal("0.00")
        return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")

def _calculate_cpa_floor(stock: int, conv_rate: float, subsidy: Decimal, margin_target: float) -> Decimal:
    """Calculates max allowable CPA to maintain target margin per SKU."""
    if conv_rate <= 0 or stock <= 0:
        return Decimal("0.00")
    # Unit Price assumed 100.00 for margin waterfall calculation
    unit_price = Decimal("100.00")
    target_profit = unit_price * Decimal(str(max(0.0, margin_target / 100)))
    cpa_floor = target_profit - subsidy
    return max(cpa_floor, Decimal("0.00"))

def validate_sku_format(sku: str) -> bool:
    """Validates SKU follows TS-XXXXX-XX pattern."""
    return bool(re.match(r"^TS-\d{5}-[A-Z]{2}$", str(sku)))

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes core domain logic for TikTok Live-Commerce optimization."""
    sku = str(payload.get("sku_id", "UNKNOWN"))
    try:
        stock = int(payload.get("current_stock_level", 0))
    except (ValueError, TypeError):
        stock = 0

    if action == "sync_live_inventory_velocity":
        velocity = stock / 60.0
        return {"sku": sku, "velocity_units_per_min": round(velocity, 2), "status": "synced", "timestamp": datetime.now(timezone.utc).isoformat()}
    
    elif action == "calculate_dynamic_cpa_floor":
        cpa = _calculate_cpa_floor(
            stock, 
            float(payload.get("live_conversion_rate_pct", 0.0)),
            _to_decimal(payload.get("shipping_subsidy_per_unit")),
            float(payload.get("target_net_margin_pct", 0.0))
        )
        return {
            "sku": sku, 
            "cpa_floor": float(cpa), 
            "currency": "USD", 
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "valid_sku": validate_sku_format(sku)
        }
    
    elif action == "trigger_ad_spend_throttle":
        enabled = bool(payload.get("ad_spend_cap_enabled", False))
        reason = "low_inventory" if stock < 50 else "optimal"
        return {"sku": sku, "throttle_active": enabled, "reason": reason, "action_taken": "THROTTLE_APPLIED" if enabled else "NONE"}
    
    return {"error": "Invalid action", "action": action}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Processes incoming TikTok Shop webhooks with HMAC verification."""
    secret = tenant_ctx.get("webhook_secret", "")
    signature = tenant_ctx.get("signature", "")
    
    if secret:
        computed = hmac.new(secret.encode(), json.dumps(payload).encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(computed, signature):
            return {"handled": False, "error": "Invalid signature"}

    if event_type in ["order.created", "orders/paid"]:
        res = execute_action("sync_live_inventory_velocity", payload, tenant_ctx)
        return {"handled": True, "event_type": event_type, "data": res}
    
    elif event_type == "invoice.payment_failed":
        return {"handled": True, "event_type": event_type, "action": "SUSPEND_ADS", "severity": "CRITICAL"}
        
    return {"handled": False, "event_type": event_type, "status": "ignored"}

def get_api_client(tenant_ctx: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Returns a structure ready for authenticated TikTok API sync."""
    token = tenant_ctx.get("access_token")
    if not token:
        return None
    return {"base_url": "https://open-api.tiktokglobalshop.com", "auth": f"Bearer {token}"}