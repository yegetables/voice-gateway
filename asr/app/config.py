"""Persistent runtime configuration: strict single primary + optional fallback model, per-model enable gates."""
from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List
from pydantic import BaseModel, Field

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
MODELS_DIR = Path(os.getenv("MODELS_DIR", "/data/models"))
CONFIG_PATH = DATA_DIR / "config.json"

DEFAULT_POLISH_PROMPT = """你是专业的中文/中英混合语音转文字润色助手（模仿豆包输入法智能整理）。
请严格遵守以下规则，只输出润色后的最终文本，不要解释、不要加引号、不要回答用户的话：
1. 去除口语填充词与无意义重复（如“嗯、啊、呃、那个、就是说、然后呢”），保留原意与说话语气。
2. 识别并修正口误改口（例如“明天三点不对四点开会” -> “明天四点开会”）。
3. 修正明显的同音错别字、中英文混排大小写与常见技术词拼写；若提供了热词/上下文参考，优先按参考词纠偏。
4. 补全自然准确的标点符号；长段内容按语义合理分段或分点。
5. 严禁扩写、总结改写或添加原话中不存在的信息。"""

DEFAULT_POLISH_PROMPT_EN = """You are a speech-to-text text polisher. Output ONLY the polished text without explanations or quotes.
Rules:
1. Remove filler words and stutters (um, uh, like, you know, I mean) while preserving the speaker's intent.
2. Apply self-corrections naturally (e.g. "meet at 3, no 4 PM" -> "meet at 4 PM").
3. Fix punctuation, capitalization, and technical term spelling using provided context/hotwords if any.
4. Never expand, summarize, or answer the user's utterance."""


class OnlineProviderConfig(BaseModel):
    id: str
    name: str
    # doubao_ime | openai_compat | deepgram
    type: str = "doubao_ime"
    enabled: bool = False
    # doubao_ime fields
    ws_url: str = "wss://frontier-audio-ime-ws.doubao.com/ocean/api/v1/ws"
    app_key: str = "OrnqKvSSrs"
    frame_pace_ms: int = Field(default=5, ge=0, le=20)
    # openai_compat / deepgram fields
    api_base: str = ""
    api_key: str = ""
    model: str = ""
    language: str = ""
    timeout_ms: int = Field(default=10000, ge=1000, le=60000)


class OfflineASRConfig(BaseModel):
    enabled_models: Dict[str, bool] = Field(
        default_factory=lambda: {
            "sensevoice-int8": True,
            "paraformer-zh-int8": False,
            "whisper-base-int8": False,
        }
    )
    num_threads: int = Field(default=4, ge=1, le=32)
    language: str = "auto"  # auto / zh / en / ja / ko / yue
    use_itn: bool = True
    use_vad: bool = True
    download_mirror: str = ""


class RoutingConfig(BaseModel):
    # Model ref format: "online:<id>" or "offline:<id>"; fallback_model can be "" (unset)
    primary_model: str = "online:doubao-ime-free"
    fallback_model: str = "offline:sensevoice-int8"
    fallback_timeout_ms: int = Field(default=3000, ge=500, le=60000)
    # 仅当 fallback_model 为 offline:* 时生效：请求到来时同步预跑离线模型，主模型超时/失败时零等待直接吐出离线结果
    parallel_offline_fallback: bool = False


class PolishConfig(BaseModel):
    enabled: bool = False
    rule_clean_enabled: bool = True
    api_base: str = ""
    api_key: str = ""
    model: str = ""
    temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    timeout_sec: int = Field(default=5, ge=2, le=60)
    min_chars_to_polish: int = Field(default=5, ge=0, le=100)
    system_prompt: str = DEFAULT_POLISH_PROMPT
    system_prompt_en: str = DEFAULT_POLISH_PROMPT_EN


def _default_online_providers() -> List[OnlineProviderConfig]:
    return [
        OnlineProviderConfig(
            id="doubao-ime-free",
            name="豆包输入法（免费 WS 通道）",
            type="doubao_ime",
            enabled=True,
            ws_url="wss://frontier-audio-ime-ws.doubao.com/ocean/api/v1/ws",
            app_key="OrnqKvSSrs",
            frame_pace_ms=5,
            timeout_ms=10000,
        ),
        OnlineProviderConfig(
            id="openai-compat-1",
            name="OpenAI 兼容在线 ASR（如 Groq / 硅基流动 / CF）",
            type="openai_compat",
            enabled=False,
            api_base="https://api.siliconflow.cn/v1",
            api_key="",
            model="FunAudioLLM/SenseVoiceSmall",
            language="zh",
            timeout_ms=10000,
        ),
        OnlineProviderConfig(
            id="deepgram-nova",
            name="Deepgram Nova-3（英文推荐）",
            type="deepgram",
            enabled=False,
            api_base="https://api.deepgram.com/v1/listen",
            api_key="",
            model="nova-3",
            language="en",
            timeout_ms=10000,
        ),
    ]


class ApiKeyItem(BaseModel):
    id: str
    name: str
    key: str
    enabled: bool = True
    created_at: int = Field(default_factory=lambda: int(time.time()))
    last_used_at: int = 0
    usage_count: int = 0


class AdminKeyItem(BaseModel):
    id: str
    name: str
    key: str
    enabled: bool = True
    created_at: int = Field(default_factory=lambda: int(time.time()))
    last_used_at: int = 0
    usage_count: int = 0


class AppConfig(BaseModel):
    routing: RoutingConfig = Field(default_factory=RoutingConfig)
    online_providers: List[OnlineProviderConfig] = Field(default_factory=_default_online_providers)
    offline: OfflineASRConfig = Field(default_factory=OfflineASRConfig)
    polish: PolishConfig = Field(default_factory=PolishConfig)
    api_keys: List[ApiKeyItem] = Field(default_factory=list)
    admin_keys: List[AdminKeyItem] = Field(default_factory=list)
    plugins: Dict[str, bool] = Field(default_factory=lambda: {"corpus_studio": True})

    def is_model_enabled(self, ref: str) -> bool:
        if not ref or ":" not in ref:
            return False
        kind, mid = ref.split(":", 1)
        if kind == "online":
            return any(p.id == mid and p.enabled for p in self.online_providers)
        if kind == "offline":
            return bool(self.offline.enabled_models.get(mid, False))
        return False


def get_admin_secret() -> str:
    return os.getenv("ADMIN_SECRET", "").strip()


def _env_default_config() -> AppConfig:
    cfg = AppConfig()
    if os.getenv("PRIMARY_MODEL"):
        cfg.routing.primary_model = os.getenv("PRIMARY_MODEL", "").strip()
    if os.getenv("FALLBACK_MODEL") is not None:
        cfg.routing.fallback_model = os.getenv("FALLBACK_MODEL", "").strip()
    if os.getenv("POLISH_API_BASE"):
        cfg.polish.api_base = os.getenv("POLISH_API_BASE", "").strip()
    if os.getenv("POLISH_API_KEY"):
        cfg.polish.api_key = os.getenv("POLISH_API_KEY", "").strip()
    if os.getenv("POLISH_MODEL"):
        cfg.polish.model = os.getenv("POLISH_MODEL", "").strip()
    if os.getenv("POLISH_ENABLED"):
        cfg.polish.enabled = os.getenv("POLISH_ENABLED", "true").lower() in ("1", "true", "yes")
    if os.getenv("OFFLINE_NUM_THREADS"):
        try:
            cfg.offline.num_threads = int(os.getenv("OFFLINE_NUM_THREADS", "4"))
        except ValueError:
            pass
    if os.getenv("OFFLINE_DOWNLOAD_MIRROR"):
        cfg.offline.download_mirror = os.getenv("OFFLINE_DOWNLOAD_MIRROR", "").strip()
    return cfg


class ConfigStore:
    def __init__(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        self._cfg = self._load()

    def _load(self) -> AppConfig:
        base = _env_default_config()
        if CONFIG_PATH.exists():
            try:
                raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                if "routing" not in raw:
                    # Migrate older config formats cleanly
                    raw.pop("failover", None)
                    raw.pop("active_online_id", None)
                    raw.pop("online", None)
                    if "online_providers" not in raw:
                        raw["online_providers"] = [p.model_dump() for p in base.online_providers]
                    raw["routing"] = base.routing.model_dump()
                return AppConfig.model_validate(raw)
            except Exception:
                return base
        self._save(base)
        return base

    def _save(self, cfg: AppConfig) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        tmp.replace(CONFIG_PATH)

    def get(self) -> AppConfig:
        return self._cfg

    def reload(self) -> AppConfig:
        self._cfg = self._load()
        return self._cfg

    def update(self, patch: dict[str, Any]) -> AppConfig:
        merged = self._cfg.model_dump()
        for key, val in patch.items():
            if key in ("routing", "offline", "polish") and isinstance(val, dict):
                merged[key].update(val)
            elif key == "online_providers":
                merged[key] = val
        new_cfg = AppConfig.model_validate(merged)
        self._validate_routing(new_cfg)
        self._save(new_cfg)
        self._cfg = new_cfg
        return new_cfg

    @staticmethod
    def _validate_routing(cfg: AppConfig) -> None:
        pm = cfg.routing.primary_model.strip()
        fm = cfg.routing.fallback_model.strip()
        if pm and not cfg.is_model_enabled(pm):
            raise ValueError(f"主要模型 [{pm}] 尚未启用，请先启用该模型")
        if fm and not cfg.is_model_enabled(fm):
            raise ValueError(f"备用模型 [{fm}] 尚未启用，请先启用该模型")
        if pm and fm and pm == fm:
            raise ValueError("主要模型和备用模型不能相同")
        cfg.routing.primary_model = pm
        cfg.routing.fallback_model = fm

    def upsert_online_provider(self, provider: OnlineProviderConfig) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        replaced = False
        for idx, p in enumerate(cfg.online_providers):
            if p.id == provider.id:
                cfg.online_providers[idx] = provider
                replaced = True
                break
        if not replaced:
            cfg.online_providers.append(provider)
        ref = f"online:{provider.id}"
        if not provider.enabled:
            if cfg.routing.primary_model == ref:
                cfg.routing.primary_model = ""
            if cfg.routing.fallback_model == ref:
                cfg.routing.fallback_model = ""
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def delete_online_provider(self, provider_id: str) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.online_providers = [p for p in cfg.online_providers if p.id != provider_id]
        ref = f"online:{provider_id}"
        if cfg.routing.primary_model == ref:
            cfg.routing.primary_model = ""
        if cfg.routing.fallback_model == ref:
            cfg.routing.fallback_model = ""
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def toggle_online_provider(self, provider_id: str, enabled: bool) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        found = False
        for p in cfg.online_providers:
            if p.id == provider_id:
                p.enabled = enabled
                found = True
                break
        if not found:
            raise ValueError(f"在线模型不存在: {provider_id}")
        ref = f"online:{provider_id}"
        if not enabled:
            if cfg.routing.primary_model == ref:
                cfg.routing.primary_model = ""
            if cfg.routing.fallback_model == ref:
                cfg.routing.fallback_model = ""
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def toggle_offline_model(self, model_id: str, enabled: bool) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.offline.enabled_models[model_id] = enabled
        ref = f"offline:{model_id}"
        if not enabled:
            if cfg.routing.primary_model == ref:
                cfg.routing.primary_model = ""
            if cfg.routing.fallback_model == ref:
                cfg.routing.fallback_model = ""
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def set_routing(
        self,
        primary_model: str,
        fallback_model: str,
        fallback_timeout_ms: int | None = None,
        parallel_offline_fallback: bool | None = None,
    ) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.routing.primary_model = primary_model.strip()
        cfg.routing.fallback_model = fallback_model.strip()
        if fallback_timeout_ms is not None:
            cfg.routing.fallback_timeout_ms = fallback_timeout_ms
        if parallel_offline_fallback is not None:
            cfg.routing.parallel_offline_fallback = parallel_offline_fallback
        self._validate_routing(cfg)
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def create_api_key(self, name: str = "", custom_key: str = "") -> ApiKeyItem:
        cfg = self._cfg.model_copy(deep=True)
        key_val = custom_key.strip() or f"sk-asr-{secrets.token_urlsafe(24)}"
        if any(secrets.compare_digest(k.key, key_val) for k in cfg.api_keys):
            raise ValueError("该 API Key 已存在，请换一个")
        item = ApiKeyItem(
            id=f"key-{secrets.token_hex(4)}",
            name=name.strip() or f"Key-{len(cfg.api_keys) + 1}",
            key=key_val,
            enabled=True,
        )
        cfg.api_keys.append(item)
        self._save(cfg)
        self._cfg = cfg
        return item

    def toggle_api_key(self, key_id: str, enabled: bool) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        found = False
        for k in cfg.api_keys:
            if k.id == key_id:
                k.enabled = enabled
                found = True
                break
        if not found:
            raise ValueError(f"API Key 不存在: {key_id}")
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def delete_api_key(self, key_id: str) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.api_keys = [k for k in cfg.api_keys if k.id != key_id]
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def create_admin_key(self, name: str = "", custom_key: str = "") -> AdminKeyItem:
        cfg = self._cfg.model_copy(deep=True)
        key_val = custom_key.strip() or f"sk-admin-{secrets.token_urlsafe(24)}"
        if any(secrets.compare_digest(k.key, key_val) for k in cfg.admin_keys):
            raise ValueError("该管理员密钥已存在，请换一个")
        item = AdminKeyItem(
            id=f"adm-{secrets.token_hex(4)}",
            name=name.strip() or f"Admin-{len(cfg.admin_keys) + 1}",
            key=key_val,
            enabled=True,
        )
        cfg.admin_keys.append(item)
        self._save(cfg)
        self._cfg = cfg
        return item

    def toggle_admin_key(self, key_id: str, enabled: bool) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        found = False
        for k in cfg.admin_keys:
            if k.id == key_id:
                k.enabled = enabled
                found = True
                break
        if not found:
            raise ValueError(f"管理员密钥不存在: {key_id}")
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def delete_admin_key(self, key_id: str) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.admin_keys = [k for k in cfg.admin_keys if k.id != key_id]
        self._save(cfg)
        self._cfg = cfg
        return cfg

    def verify_admin_key(self, provided: str) -> bool:
        if not provided:
            return False
        for k in self._cfg.admin_keys:
            if k.enabled and secrets.compare_digest(k.key, provided):
                k.last_used_at = int(time.time())
                k.usage_count += 1
                self._save(self._cfg)
                return True
        return False

    def verify_and_touch_api_key(self, provided: str) -> bool:
        if not provided:
            return False
        for k in self._cfg.api_keys:
            if k.enabled and secrets.compare_digest(k.key, provided):
                k.last_used_at = int(time.time())
                k.usage_count += 1
                self._save(self._cfg)
                return True
        return False

    def toggle_plugin(self, plugin_id: str, enabled: bool) -> AppConfig:
        cfg = self._cfg.model_copy(deep=True)
        cfg.plugins[plugin_id] = enabled
        self._save(cfg)
        self._cfg = cfg
        return cfg


config_store = ConfigStore()
