from typing import Any


def get_nested_value(data: dict[str, Any], path: str) -> Any:
    """Resolve a dot-separated field path like 'lead.name' from a payload dict."""
    current: Any = data
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def evaluate_conditions(conditions: list[dict[str, Any]], payload: dict[str, Any]) -> bool:
    """Evaluate all workflow conditions against the trigger payload (AND semantics)."""
    for cond in conditions:
        field = str(cond.get("field", ""))
        operator = str(cond.get("operator", "eq")).lower()
        expected = cond.get("value")
        actual = get_nested_value(payload, field)

        if operator == "eq" and actual != expected:
            return False
        if operator == "neq" and actual == expected:
            return False
        if operator == "contains":
            if actual is None or str(expected) not in str(actual):
                return False
        if operator == "exists" and actual is None:
            return False
    return True
