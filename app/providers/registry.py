import logging
from typing import Dict, Optional, Type

from .base import AIProvider
from .ollama import OllamaProvider

logger = logging.getLogger(__name__)


class ProviderRegistry:
    """Registry for AI providers"""

    def __init__(self):
        self._providers: Dict[str, Type[AIProvider]] = {}
        self._instances: Dict[str, AIProvider] = {}
        self._default_provider: str = "ollama"

        # Register default providers
        self.register("ollama", OllamaProvider)

    def register(self, name: str, provider_class: Type[AIProvider]) -> None:
        """Register a provider class"""
        self._providers[name] = provider_class
        logger.info(f"Registered provider: {name}")

    def get(self, name: Optional[str] = None, config: Optional[dict] = None) -> AIProvider:
        """
        Get a provider instance.

        Args:
            name: Provider name (uses default if None)
            config: Optional configuration for the provider

        Returns:
            AIProvider instance

        Raises:
            ValueError: If provider not found
        """
        provider_name = name or self._default_provider

        if provider_name not in self._providers:
            raise ValueError(f"Provider '{provider_name}' not found. Available: {list(self._providers.keys())}")

        # Create new instance if config provided, otherwise use cached
        if config:
            return self._providers[provider_name](config)

        # Use cached instance
        if provider_name not in self._instances:
            self._instances[provider_name] = self._providers[provider_name]()

        return self._instances[provider_name]

    def list_providers(self) -> list:
        """List all registered providers"""
        return [
            {
                "name": name,
                "display_name": self.get(name).display_name,
                "is_default": name == self._default_provider,
            }
            for name in self._providers.keys()
        ]

    def set_default(self, name: str) -> None:
        """Set the default provider"""
        if name not in self._providers:
            raise ValueError(f"Provider '{name}' not found")
        self._default_provider = name
        logger.info(f"Default provider set to: {name}")

    @property
    def default_provider(self) -> str:
        """Get default provider name"""
        return self._default_provider


# Global registry instance
provider_registry = ProviderRegistry()


def get_provider(name: Optional[str] = None, config: Optional[dict] = None) -> AIProvider:
    """Convenience function to get a provider"""
    return provider_registry.get(name, config)
