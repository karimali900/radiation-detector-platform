from typing import List, Dict, Optional
from datetime import datetime
import uuid

# In-memory alert rules + events (replace with DB in production)
_alert_rules: Dict[str, dict] = {}
_alert_events: List[dict] = []


def create_rule(rule: dict) -> dict:
    rule_id = str(uuid.uuid4())
    rule["id"] = rule_id
    rule["created_at"] = datetime.utcnow()
    rule["triggered_count"] = 0
    rule["last_triggered"] = None
    _alert_rules[rule_id] = rule
    return rule


def list_rules() -> List[dict]:
    return list(_alert_rules.values())


def get_rule(rule_id: str) -> Optional[dict]:
    return _alert_rules.get(rule_id)


def update_rule(rule_id: str, updates: dict) -> Optional[dict]:
    rule = _alert_rules.get(rule_id)
    if not rule:
        return None
    for k, v in updates.items():
        if k not in ("id", "created_at", "triggered_count", "last_triggered"):
            rule[k] = v
    return rule


def delete_rule(rule_id: str) -> bool:
    return _alert_rules.pop(rule_id, None) is not None


def _check_condition(actual: float, condition: str, threshold: float) -> bool:
    if condition == "gt":
        return actual > threshold
    if condition == "gte":
        return actual >= threshold
    if condition == "lt":
        return actual < threshold
    if condition == "lte":
        return actual <= threshold
    if condition == "eq":
        return abs(actual - threshold) < 1e-9
    return False


async def evaluate_reading_for_alerts(reading: dict) -> List[dict]:
    """Evaluate a single reading against all enabled rules.

    Returns list of triggered alert events (already persisted + broadcast by caller).
    MVP: single-shot evaluation. Sustained-duration logic (duration_seconds)
    is acknowledged as a TODO and treated as instantaneous in this version.
    """
    triggered = []
    device_id = reading.get("device_id", "")
    cpm = reading.get("cpm", 0.0)
    usv = reading.get("usv_per_hour") or 0.0

    for rule in _alert_rules.values():
        if not rule.get("enabled", True):
            continue
        if rule.get("device_id") and rule["device_id"] != device_id:
            continue
        metric = rule["metric"]
        if metric == "cpm":
            actual = cpm
        elif metric == "usv_per_hour":
            actual = usv
        elif metric == "dose_rate":
            actual = usv
        else:
            continue
        if _check_condition(actual, rule["condition"], rule["threshold"]):
            event = {
                "id": str(uuid.uuid4()),
                "rule_id": rule["id"],
                "rule_name": rule.get("name", "Unnamed rule"),
                "device_id": device_id,
                "metric": metric,
                "value": actual,
                "threshold": rule["threshold"],
                "timestamp": reading.get("timestamp", datetime.utcnow()),
                "acknowledged": False,
                "severity": _severity_from_metric(metric, actual),
            }
            _alert_events.append(event)
            rule["triggered_count"] = rule.get("triggered_count", 0) + 1
            rule["last_triggered"] = datetime.utcnow()
            triggered.append(event)
    return triggered


def _severity_from_metric(metric: str, value: float) -> str:
    if metric == "usv_per_hour":
        if value >= 10:
            return "critical"
        if value >= 1:
            return "high"
        if value >= 0.3:
            return "warning"
    return "info"


def list_events(limit: int = 100) -> List[dict]:
    return list(reversed(_alert_events))[:limit]


def acknowledge_event(event_id: str, by: str = "system") -> Optional[dict]:
    for ev in _alert_events:
        if ev["id"] == event_id:
            ev["acknowledged"] = True
            ev["acknowledged_at"] = datetime.utcnow()
            ev["acknowledged_by"] = by
            return ev
    return None