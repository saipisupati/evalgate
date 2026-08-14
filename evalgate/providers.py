import os
import time
import httpx
from typing import Dict, Any, Tuple
from dotenv import load_dotenv
from evalgate.models import TelemetryData

load_dotenv()

class OpenRouterAdapter:
    """Provider adapter for OpenRouter API using httpx.AsyncClient.
    Reads OPENROUTER_API_KEY from environment variables or .env file.
    """
    def __init__(self, default_model: str = "google/gemini-2.5-flash"):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.default_model = default_model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"


    async def generate_response(self, prompt: str, model: str = None) -> Tuple[str, TelemetryData]:
        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is not set in your environment. "
                "Please run: export OPENROUTER_API_KEY='your_key_here'"
            )

        target_model = model or self.default_model
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://github.com/saipisupati/evalgate",
            "X-Title": "EvalGate Engine",
            "Content-Type": "application/json"
        }

        payload = {
            "model": target_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2
        }

        start_time = time.perf_counter()

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(self.base_url, headers=headers, json=payload)
            response.raise_for_request()

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        data = response.json()

        choices = data.get("choices", [])
        output_text = choices[0]["message"]["content"] if choices else ""

        usage = data.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)

        telemetry = TelemetryData(
            latency_ms=elapsed_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            model=target_model
        )

        return output_text, telemetry
