"""Process-wide state (config, adapters, stores) with a reload hook."""
from __future__ import annotations

from app.adapters.registry import AdapterRegistry
from app.config import AppConfig, load_config
from app.keys import KeyStore
from app.routing import Router
from app.stats import StatsStore
from app.voices import VoiceStore


class AppState:
    def __init__(self) -> None:
        self.keys = KeyStore()
        self.voices = VoiceStore()
        self.stats = StatsStore()
        self.cfg = load_config()
        self.registry = AdapterRegistry(self.cfg.providers)
        self.router = Router(self.cfg, self.registry, self.voices, self.stats)

    def reload(self) -> None:
        self.cfg = load_config()
        self.registry = AdapterRegistry(self.cfg.providers)
        self.router = Router(self.cfg, self.registry, self.voices, self.stats)

    def snapshot(self) -> dict:
        return {
            "config": self.cfg.model_dump(),
            "providers": [
                {
                    "id": adapter.id,
                    "type": adapter.type,
                    "locality": adapter.provider.locality,
                }
                for adapter in self.registry.all()
            ],
            "adapter_errors": self.registry.errors(),
        }


state = AppState()
