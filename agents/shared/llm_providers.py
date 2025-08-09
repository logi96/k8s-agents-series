"""LLM Provider Clients for Flash LLM Evaluator.

HTTP client implementations for Gemini, Claude, and OpenAI APIs
with proper error handling and response formatting.

Extracted from flash_llm_evaluator.py for better modularity and testability.
"""

import os
import logging
from typing import Dict, Any, Optional
import httpx
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

from .evaluation_models import LLMProvider

logger = logging.getLogger(__name__)


class LLMSettings(BaseSettings):
    """Settings for LLM API keys loaded from .env file."""
    
    def __init__(self, **kwargs):
        # Explicitly load .env file to ensure environment variables are available
        load_dotenv()
        super().__init__(**kwargs)
    
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


class LLMProviderClient:
    """HTTP client for LLM provider APIs."""
    
    def __init__(self, fallback_timeout_ms: float = 5000.0):
        self.fallback_timeout_ms = fallback_timeout_ms
        self.settings: Optional[LLMSettings] = None
        self._load_settings()
    
    def _load_settings(self) -> None:
        """Load LLM settings from environment."""
        try:
            self.settings = LLMSettings()
            logger.debug("LLM settings loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load LLM settings: {e}")
            self.settings = None
    
    async def call_provider(self, provider: LLMProvider, prompt: str) -> str:
        """Make API call to LLM provider."""
        # Get API key from settings
        if not self.settings:
            raise Exception(f"LLM settings not loaded - API key not available for {provider.name}")
        
        if provider.api_key_env == "GEMINI_API_KEY":
            api_key = self.settings.gemini_api_key
        elif provider.api_key_env == "ANTHROPIC_API_KEY":
            api_key = self.settings.anthropic_api_key
        elif provider.api_key_env == "OPENAI_API_KEY":
            api_key = self.settings.openai_api_key
        else:
            # Fallback to os.getenv for other keys
            api_key = os.getenv(provider.api_key_env)
        
        if not api_key:
            raise Exception(f"API key not found for {provider.name}: {provider.api_key_env}")
        
        timeout = self.fallback_timeout_ms / 1000.0
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            if "gemini" in provider.model_name.lower():
                return await self._call_gemini(client, provider, prompt, api_key)
            elif "claude" in provider.model_name.lower():
                return await self._call_anthropic(client, provider, prompt, api_key)
            elif "gpt" in provider.model_name.lower():
                return await self._call_openai(client, provider, prompt, api_key)
            else:
                raise Exception(f"Unsupported provider: {provider.name}")
    
    async def _call_gemini(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call Gemini API."""
        url = f"{provider.endpoint}?key={api_key}"
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": provider.temperature,
                "maxOutputTokens": provider.max_tokens,
                "candidateCount": 1
            }
        }
        
        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            
            result = response.json()
            return result["candidates"][0]["content"]["parts"][0]["text"]
        except httpx.HTTPStatusError as e:
            logger.error(f"Gemini API HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Gemini API error: {e.response.status_code}")
        except KeyError as e:
            logger.error(f"Unexpected Gemini response format: {e}")
            raise Exception("Unexpected Gemini response format")
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            raise
    
    async def _call_anthropic(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call Anthropic Claude API."""
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        
        payload = {
            "model": provider.model_name,
            "max_tokens": provider.max_tokens,
            "temperature": provider.temperature,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        try:
            response = await client.post(provider.endpoint, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            return result["content"][0]["text"]
        except httpx.HTTPStatusError as e:
            logger.error(f"Anthropic API HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"Anthropic API error: {e.response.status_code}")
        except KeyError as e:
            logger.error(f"Unexpected Anthropic response format: {e}")
            raise Exception("Unexpected Anthropic response format")
        except Exception as e:
            logger.error(f"Anthropic API call failed: {e}")
            raise
    
    async def _call_openai(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call OpenAI GPT API."""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": provider.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": provider.max_tokens,
            "temperature": provider.temperature
        }
        
        try:
            response = await client.post(provider.endpoint, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            logger.error(f"OpenAI API HTTP error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"OpenAI API error: {e.response.status_code}")
        except KeyError as e:
            logger.error(f"Unexpected OpenAI response format: {e}")
            raise Exception("Unexpected OpenAI response format")
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise
    
    def get_settings_status(self) -> Dict[str, Any]:
        """Get current settings status."""
        if not self.settings:
            return {"status": "not_loaded", "available_keys": []}
        
        available_keys = []
        if self.settings.gemini_api_key:
            available_keys.append("gemini")
        if self.settings.anthropic_api_key:
            available_keys.append("anthropic")
        if self.settings.openai_api_key:
            available_keys.append("openai")
        
        return {
            "status": "loaded",
            "available_keys": available_keys,
            "timeout_ms": self.fallback_timeout_ms
        }