import json
import logging
import time
import re
from typing import Dict, Any, List
from google import genai
from google.genai import types
from backend.config import settings
from backend.llm.base import BaseLLMProvider

logger = logging.getLogger(__name__)

class GeminiProvider(BaseLLMProvider):
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.client = None
        self._initialize_client()

    def _initialize_client(self):
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.error("GEMINI_API_KEY is not configured in environment settings.")
            return

        try:
            self.client = genai.Client(api_key=self.api_key)
            logger.info("Gemini LLM Provider initialized successfully via google.genai SDK.")
        except Exception as e:
            logger.error("Failed to initialize Gemini LLM Provider.", exc_info=True)

    def _verify_initialization(self):
        if not self.client:
            # Recheck environment variable in case it was set dynamically
            import os
            key = os.getenv("GEMINI_API_KEY", "")
            if key and key != "your_gemini_api_key_here":
                self.api_key = key
                self._initialize_client()
            
            if not self.client:
                raise ValueError("GEMINI_API_KEY is missing or unconfigured. Please add GEMINI_API_KEY to your .env file.")

    def _sanitize_error(self, error: Exception) -> str:
        """Remove sensitive information such as API keys from error messages."""
        msg = str(error)
        if self.api_key and self.api_key in msg:
            msg = msg.replace(self.api_key, "[REDACTED_API_KEY]")
        return msg

    def generate(self, 
                 prompt: str, 
                 system_instruction: str = None, 
                 temperature: float = 0.2, 
                 max_tokens: int = 2048) -> str:
        self._verify_initialization()
        model_name = settings.GEMINI_MODEL
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_tokens
        )
        
        max_retries = 3
        backoff = 2
        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config
                )
                
                if not response or not hasattr(response, "text") or not response.text or not response.text.strip():
                    raise RuntimeError("Gemini API returned an empty response.")
                
                return response.text
            except Exception as e:
                sanitized_msg = self._sanitize_error(e)
                err_lower = sanitized_msg.lower()
                
                if "429" in sanitized_msg or "resource_exhausted" in err_lower or "quota" in err_lower:
                    if attempt < max_retries - 1:
                        logger.warning(f"Gemini API rate limit hit (Attempt {attempt + 1}/{max_retries}). Retrying in {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    else:
                        raise RuntimeError("Gemini API Error: Quota or rate limit exceeded. Please try again later.")
                
                if "invalid" in err_lower or "api_key" in err_lower or "unauthenticated" in err_lower or "permission_denied" in err_lower or "400" in sanitized_msg or "403" in sanitized_msg:
                    logger.error("Gemini API Authentication Error: Invalid or unauthorized API key.")
                    raise RuntimeError("Gemini API Error: Invalid or unauthorized API key.")
                
                if "empty response" in err_lower:
                    logger.error("Gemini API Error: Empty response received.")
                    raise RuntimeError("Gemini API Error: Empty response received.")

                logger.error(f"Error during Gemini text generation: {sanitized_msg}")
                raise RuntimeError(f"Gemini API Error: {sanitized_msg}")

    def generate_json(self, 
                      prompt: str, 
                      system_instruction: str = None, 
                      temperature: float = 0.1) -> Dict[str, Any]:
        self._verify_initialization()
        model_name = settings.GEMINI_MODEL
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json"
        )
        
        max_retries = 3
        backoff = 2
        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config
                )
                
                if not response or not hasattr(response, "text") or not response.text or not response.text.strip():
                    raise RuntimeError("Gemini API returned an empty response.")
                
                response_text = response.text.strip()
                if response_text.startswith("```"):
                    response_text = re.sub(r"^```(?:json)?\s*", "", response_text, flags=re.IGNORECASE)
                    response_text = re.sub(r"\s*```$", "", response_text)

                try:
                    return json.loads(response_text)
                except json.JSONDecodeError:
                    match = re.search(r'\{.*\}', response_text, re.DOTALL)
                    if match:
                        return json.loads(match.group(0))
                    raise
            except json.JSONDecodeError:
                logger.error("Gemini returned invalid JSON.")
                raise RuntimeError("Gemini failed to return valid JSON format.")
            except Exception as e:
                sanitized_msg = self._sanitize_error(e)
                err_lower = sanitized_msg.lower()
                
                if "429" in sanitized_msg or "resource_exhausted" in err_lower or "quota" in err_lower:
                    if attempt < max_retries - 1:
                        logger.warning(f"Gemini API rate limit hit (Attempt {attempt + 1}/{max_retries}). Retrying in {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    else:
                        raise RuntimeError("Gemini API Error: Quota or rate limit exceeded. Please try again later.")
                
                if "invalid" in err_lower or "api_key" in err_lower or "unauthenticated" in err_lower or "permission_denied" in err_lower or "400" in sanitized_msg or "403" in sanitized_msg:
                    logger.error("Gemini API Authentication Error: Invalid or unauthorized API key.")
                    raise RuntimeError("Gemini API Error: Invalid or unauthorized API key.")

                if "empty response" in err_lower:
                    logger.error("Gemini API Error: Empty response received.")
                    raise RuntimeError("Gemini API Error: Empty response received.")

                logger.error(f"Error during Gemini JSON generation: {sanitized_msg}")
                raise RuntimeError(f"Gemini API Error: {sanitized_msg}")


