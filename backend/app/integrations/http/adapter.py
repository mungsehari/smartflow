from typing import Any
import httpx


def execute_http_request(config: dict[str, Any], rendered_body: Any) -> dict[str, Any]:
    """Execute an outbound HTTP request action with a strict timeout."""
    if config.get("simulate_failure"):
        raise RuntimeError("Simulated HTTP request timeout")

    method = str(config.get("method", "POST")).upper()
    url = config.get("url")
    if not url:
        raise ValueError("HTTP request action requires a 'url' in config.")

    headers = config.get("headers") or {}
    with httpx.Client(timeout=10.0) as client:
        response = client.request(
            method=method,
            url=str(url),
            headers=headers,
            json=rendered_body if method in {"POST", "PUT", "PATCH"} else None,
        )

    if response.status_code >= 400:
        raise RuntimeError(
            f"HTTP {method} {url} failed with status {response.status_code}: {response.text[:200]}"
        )

    return {
        "status_code": response.status_code,
        "url": str(url),
        "method": method,
        "response_preview": response.text[:500],
    }
