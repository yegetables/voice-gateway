"""Extensible plugin base interface and registry for asr-docker."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, FastAPI


@dataclass(frozen=True)
class PluginManifest:
    id: str
    name: str
    version: str
    description: str
    nav_label: str
    default_enabled: bool = True


class BasePlugin:
    manifest: PluginManifest

    def create_router(self, verify_admin_dep) -> APIRouter:
        raise NotImplementedError

    async def on_startup(self) -> None:
        return None

    async def on_transcription_complete(
        self,
        audio_bytes: bytes,
        filename: str,
        result: Dict[str, Any],
    ) -> None:
        return None


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: Dict[str, BasePlugin] = {}

    def register(self, plugin: BasePlugin) -> None:
        self._plugins[plugin.manifest.id] = plugin

    def all(self) -> List[BasePlugin]:
        return list(self._plugins.values())

    def get(self, plugin_id: str) -> Optional[BasePlugin]:
        return self._plugins.get(plugin_id)

    def mount_all(self, app: FastAPI, verify_admin_dep) -> None:
        for pid, plugin in self._plugins.items():
            router = plugin.create_router(verify_admin_dep)
            app.include_router(router, prefix=f"/plugins/{pid}", tags=[f"plugin:{pid}"])

    async def dispatch_transcription_complete(
        self,
        enabled_map: Dict[str, bool],
        audio_bytes: bytes,
        filename: str,
        result: Dict[str, Any],
    ) -> None:
        for pid, plugin in self._plugins.items():
            if enabled_map.get(pid, plugin.manifest.default_enabled):
                try:
                    await plugin.on_transcription_complete(audio_bytes, filename, result)
                except Exception:
                    # Never break core ASR response if a plugin hook fails
                    pass


plugin_registry = PluginRegistry()
