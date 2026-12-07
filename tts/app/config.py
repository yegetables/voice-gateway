"""Runtime configuration: providers, profiles and default generation.

The config file lives at ``CONFIG_PATH`` (default ``/data/config.yaml``).
If it does not exist, a usable default is written so the container starts
without any manual setup.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
CONFIG_PATH = Path(os.getenv("CONFIG_PATH", str(DATA_DIR / "config.yaml")))
VOICES_DIR = Path(os.getenv("VOICES_DIR", str(DATA_DIR / "voices")))
TMP_DIR = Path(os.getenv("TMP_DIR", str(DATA_DIR / "tmp")))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "app.db")))

# API keys supplied through the environment (PROVIDER_API_KEY_MAP). They are
# re-applied on every load and are not written back to config.yaml.
ENV_KEY_MAP: Dict[str, str] = {}


DEFAULT_CONFIG: Dict[str, Any] = {
    "default_profile": "group-tts/auto",
    "providers": [
        {
            "id": "espeak",
            "type": "espeak",
            "locality": "local",
            "enabled": True,
            "voice": "auto",
        },
        {
            "id": "mock",
            "type": "mock",
            "locality": "local",
            "enabled": True,
        },
        {
            "id": "xiaomimimo",
            "type": "xiaomimimo",
            "locality": "online",
            "enabled": False,
            "base_url": "https://api.xiaomimimo.com/v1",
            "api_key": "",
            "model": "mimo-v2.5-tts",
            "voice": "冰糖",
        },
        {
            "id": "gpt-sovits",
            "type": "gpt_sovits",
            "locality": "local",
            "enabled": False,
            "base_url": "http://127.0.0.1:9880",
        },
    ],
    "profiles": [
        {
            "id": "group-tts/auto",
            "kind": "tts",
            "members": [
                {"provider": "espeak", "role": "primary"},
                {"provider": "mock", "role": "fallback"},
            ],
        },
        {
            "id": "group-tts/quality",
            "kind": "tts",
            "members": [
                {"provider": "gpt-sovits", "role": "primary"},
                {"provider": "espeak", "role": "fallback"},
            ],
        },
    ],
}


class ProviderConfig(BaseModel):
    id: str
    type: str
    locality: str = "local"
    enabled: bool = True
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    voice: str = ""
    command: Optional[List[str]] = None
    options: Dict[str, Any] = Field(default_factory=dict)


class ProfileMember(BaseModel):
    provider: str
    model: str = ""
    role: str = "primary"  # primary | fallback


class ProfileConfig(BaseModel):
    id: str
    kind: str = "tts"
    members: List[ProfileMember] = Field(default_factory=list)
    voices: Dict[str, str] = Field(default_factory=dict)


class AppConfig(BaseModel):
    default_profile: str = "group-tts/auto"
    providers: List[ProviderConfig] = Field(default_factory=list)
    profiles: List[ProfileConfig] = Field(default_factory=list)

    def provider(self, provider_id: str) -> Optional[ProviderConfig]:
        for p in self.providers:
            if p.id == provider_id:
                return p
        return None

    def profile(self, profile_id: str) -> Optional[ProfileConfig]:
        for p in self.profiles:
            if p.id == profile_id:
                return p
        return None


def _write_default(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        yaml.safe_dump(DEFAULT_CONFIG, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    tmp.replace(path)


def load_config() -> AppConfig:
    """Load config from disk, creating a default on first run."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    if not CONFIG_PATH.exists():
        _write_default(CONFIG_PATH)

    raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    cfg = AppConfig.model_validate(raw)

    if os.getenv("DEFAULT_PROFILE"):
        cfg.default_profile = os.getenv("DEFAULT_PROFILE", "").strip()
    if os.getenv("PROVIDER_API_KEY_MAP"):
        # small convenience: PROVIDER_API_KEY_MAP="xiaomimimo=<key>,gpt-sovits=<key>" never logged
        mapping = {}
        for pair in os.getenv("PROVIDER_API_KEY_MAP", "").split(","):
            if "=" in pair:
                k, v = pair.split("=", 1)
                mapping[k.strip()] = v.strip()
        ENV_KEY_MAP.clear()
        ENV_KEY_MAP.update(mapping)
        for provider in cfg.providers:
            if provider.id in mapping:
                provider.api_key = mapping[provider.id]

    return cfg


def save_config(cfg: AppConfig) -> None:
    """Persist config.yaml without writing environment-supplied keys to disk."""
    raw = cfg.model_dump()
    for provider in raw.get("providers", []):
        env_key = ENV_KEY_MAP.get(provider.get("id", ""))
        if env_key and provider.get("api_key") == env_key:
            provider["api_key"] = ""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(
        yaml.safe_dump(raw, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    tmp.replace(CONFIG_PATH)
