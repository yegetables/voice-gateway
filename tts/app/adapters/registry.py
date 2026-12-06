"""Adapter registry: provider config in, callable adapters out."""
from __future__ import annotations

from typing import Dict, List, Optional

from app.adapters.base import BaseAdapter
from app.adapters.espeak import EspeakAdapter
from app.adapters.gpt_sovits import GptSovitsAdapter
from app.adapters.mock import MockAdapter
from app.adapters.openai_speech import OpenAISpeechAdapter
from app.adapters.xiaomimimo import XiaomiMiMoAdapter
from app.config import ProviderConfig

ADAPTER_TYPES = {
    "mock": MockAdapter,
    "espeak": EspeakAdapter,
    "openai_speech": OpenAISpeechAdapter,
    "gpt_sovits": GptSovitsAdapter,
    "xiaomimimo": XiaomiMiMoAdapter,
}


class AdapterRegistry:
    def __init__(self, providers: List[ProviderConfig]) -> None:
        self._adapters: Dict[str, BaseAdapter] = {}
        self._errors: Dict[str, str] = {}
        for provider in providers:
            if not provider.enabled:
                continue
            adapter_cls = ADAPTER_TYPES.get(provider.type)
            if adapter_cls is None:
                self._errors[provider.id] = f"unknown adapter type: {provider.type}"
                continue
            self._adapters[provider.id] = adapter_cls(provider)

    def get(self, provider_id: str) -> Optional[BaseAdapter]:
        return self._adapters.get(provider_id)

    def all(self) -> List[BaseAdapter]:
        return list(self._adapters.values())

    def errors(self) -> Dict[str, str]:
        return dict(self._errors)
