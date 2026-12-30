"""Lightweight LLM backend adapter supporting offline MOCK mode and OpenAI-compatible endpoints."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class ProviderResult:
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    provider: str


def estimate_tokens(text: str) -> int:
    """Rough token estimator (~4 chars per token) for offline demos."""
    return max(1, len(text.strip()) // 4)


async def call_upstream_model(
    model: str,
    messages: list[dict[str, str]],
    *,
    simulate_down: bool = False,
) -> ProviderResult:
    """Call either the offline mock provider or a real OpenAI-compatible upstream."""
    start = time.perf_counter()

    if simulate_down:
        raise RuntimeError(f"Upstream provider for model '{model}' is unavailable (503 simulated)")

    mode = os.getenv("LLM_MODE", "mock").strip().lower()
    user_text = " ".join(m.get("content", "") for m in messages if m.get("role") == "user").strip()

    if mode == "openai_compat":
        base_url = os.getenv("UPSTREAM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
        api_key = os.getenv("UPSTREAM_API_KEY", "ollama")
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": messages},
            )
            resp.raise_for_status()
            payload: dict[str, Any] = resp.json()
            choice_text = payload["choices"][0]["message"]["content"]
            usage = payload.get("usage", {})
            latency_ms = int((time.perf_counter() - start) * 1000)
            return ProviderResult(
                model=model,
                content=choice_text,
                prompt_tokens=int(usage.get("prompt_tokens", estimate_tokens(user_text))),
                completion_tokens=int(usage.get("completion_tokens", estimate_tokens(choice_text))),
                latency_ms=latency_ms,
                provider="openai_compat",
            )

    # Deterministic offline mock response for zero-blocker team workshops
    prompt_tokens = sum(estimate_tokens(m.get("content", "")) for m in messages) + 8
    reply = (
        f"[{model}] Helpdesk Assistant (MOCK): Received your query "
        f"'{user_text[:80]}'. Routed cleanly through the LLM Gateway."
    )
    completion_tokens = estimate_tokens(reply) + 6
    latency_ms = max(12, int((time.perf_counter() - start) * 1000) + (35 if "primary" in model or "gpt" in model else 18))

    return ProviderResult(
        model=model,
        content=reply,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        latency_ms=latency_ms,
        provider="mock",
    )
