"""Adapter errors, mapped by the gateway into OpenAI-shaped error bodies."""
from __future__ import annotations


class AdapterError(Exception):
    def __init__(self, message: str, code: str = "provider_error", retryable: bool = True) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable
