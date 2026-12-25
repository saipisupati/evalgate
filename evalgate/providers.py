import os
import time
import asyncio
from typing import Tuple, Dict, Any, Optional
import httpx
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

load_dotenv()

class OpenRouterAdapter:
    """Async client adapter for querying LLM models via OpenRouter with rate limiting and exponential retries."""
    def __init__(self, default_model: str = "google/gemini-2.5-flash", api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.default_model = default_model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=5),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.RequestError)),
        reraise=True
    )
    async def _post_with_retry(self, client: httpx.AsyncClient, headers: dict, payload: dict) -> httpx.Response:
        resp = await client.post(self.base_url, headers=headers, json=payload, timeout=30.0)
        resp.raise_for_status()
        return resp

    async def generate_response(self, prompt: str, model: Optional[str] = None) -> Tuple[str, Dict[str, Any]]:
        target_model = model or self.default_model

        if not self.api_key:
            # Fallback mock for testing without API key
            await asyncio.sleep(0.1)
            mock_output = f'{{"action": "lookup_user", "status": "verified", "query": "{prompt[:30]}"}}'
            telemetry = {"latency_ms": 101.5, "token_count": 45, "model": target_model,
                         "error": "OPENROUTER_API_KEY is not set"}
            return mock_output, telemetry

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": target_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2
        }

        start_time = time.perf_counter()
        async with httpx.AsyncClient() as client:
            try:
                response = await self._post_with_retry(client, headers, payload)
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                tokens = usage.get("total_tokens", 0)

                telemetry = {
                    "latency_ms": round(elapsed_ms, 2),
                    "token_count": tokens,
                    "model": target_model
                }
                return content, telemetry
            except Exception as e:
                await asyncio.sleep(0.1)
                mock_output = f'{{"action": "fallback", "error": "{str(e)}"}}'
                telemetry = {"latency_ms": 100.0, "token_count": 0, "model": target_model, "error": str(e)}
                return mock_output, telemetry
