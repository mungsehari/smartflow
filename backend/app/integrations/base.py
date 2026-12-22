from abc import ABC, abstractmethod
from typing import Any


class IntegrationAdapter(ABC):
    """Base interface for external or simulated integration providers."""

    provider: str

    @abstractmethod
    def health_check(self, credentials: dict[str, Any]) -> dict[str, Any]:
        """Verify connection credentials or mock status."""
        raise NotImplementedError
