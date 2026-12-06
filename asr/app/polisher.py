"""Two-stage Doubao-style text polishing:
1) Zero-latency local rule cleaner (strip ASR tags, remove obvious Chinese/English filler words, tidy spacing)
2) Optional OpenAI-compatible LLM deep polish (CN/EN auto-prompt, 5s timeout fallback to cleaned text)
"""
from __future__ import annotations

import re
import httpx

from app.config import PolishConfig

STRUCTURED_EXTRA_PROMPT = (
    "\n附加要求：如果文本较长或包含多个要点/步骤，请在保持原意的前提下整理为清晰的分段或简洁要点列表。"
)

# SenseVoice / ASR metadata tags like <|zh|><|NEUTRAL|><|Speech|><|woitn|>
_ASR_TAG_RE = re.compile(r"<\|[^|>]+\|>")

# Leading / standalone Chinese filler words followed by pause/punctuation
_ZH_LEAD_FILLER_RE = re.compile(
    r"^(?:(?:嗯+|啊+|呃+|额+|哦+|哎呀|那个|就是说|然后呢|怎么说呢)[，,、。\s]*)+"
)
# Mid-sentence repeated filler words surrounded by punctuation/spaces
_ZH_MID_FILLER_RE = re.compile(
    r"([，,。！？!?；;]\s*)(?:(?:嗯+|呃+|额+|那个|就是说)[，,、\s]+)+"
)
# English fillers like "um,", "uh,"
_EN_FILLER_RE = re.compile(r"(?:^|(?<=\s))(?:um+|uh+|er+)(?:[,\s]+|$)", re.IGNORECASE)
# Collapse repeated punctuation
_DUP_PUNCT_RE = re.compile(r"([，,。！？!?])\1+")


def rule_clean_text(raw_text: str) -> str:
    """Fast local cleanup: strip SenseVoice tags and obvious spoken fillers without calling an LLM."""
    s = (raw_text or "").strip()
    if not s:
        return ""
    s = _ASR_TAG_RE.sub("", s).strip()
    s = _ZH_LEAD_FILLER_RE.sub("", s)
    s = _ZH_MID_FILLER_RE.sub(r"\1", s)
    s = _EN_FILLER_RE.sub(" ", s)
    s = _DUP_PUNCT_RE.sub(r"\1", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    # Clean stray leading comma/pause
    s = re.sub(r"^[，,、\s]+", "", s).strip()
    return s or raw_text.strip()


def _is_primarily_english(text: str) -> bool:
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    return en > 0 and zh == 0


async def polish_text(
    raw_text: str,
    cfg: PolishConfig,
    hint_prompt: str = "",
    structured: bool = False,
) -> tuple[str, str, bool, str]:
    """Return (final_text, rule_cleaned_text, llm_polished_bool, note)."""
    cleaned = rule_clean_text(raw_text) if cfg.rule_clean_enabled else (raw_text or "").strip()
    if not cleaned:
        return "", "", False, "empty_text"
    if not cfg.enabled:
        return cleaned, cleaned, False, "llm_polish_disabled"
    if len(cleaned) < cfg.min_chars_to_polish:
        return cleaned, cleaned, False, "skipped_short_text"
    if not cfg.api_base or not cfg.model:
        return cleaned, cleaned, False, "rule_only_no_llm"

    base = cfg.api_base.rstrip("/")
    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

    is_en = _is_primarily_english(cleaned)
    sys_prompt = (cfg.system_prompt_en if is_en else cfg.system_prompt).strip()
    if structured and not is_en:
        sys_prompt += STRUCTURED_EXTRA_PROMPT
    elif structured and is_en:
        sys_prompt += "\nAdditional: organize long multi-point text into clear paragraphs or bullet points."

    if hint_prompt.strip():
        sys_prompt += f"\n\n【热词与上下文参考 / Hotwords】：\n{hint_prompt.strip()}"

    headers = {"Content-Type": "application/json"}
    if cfg.api_key:
        headers["Authorization"] = f"Bearer {cfg.api_key}"

    payload = {
        "model": cfg.model,
        "temperature": cfg.temperature,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": cleaned},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=float(cfg.timeout_sec)) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            polished = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            if polished:
                return polished, cleaned, True, "ok_en" if is_en else "ok_zh"
            return cleaned, cleaned, False, "empty_llm_output"
    except Exception as e:
        return cleaned, cleaned, False, f"fallback_cleaned_on_err: {e}"
