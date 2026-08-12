from backend.llm.base import BaseLLMProvider
from backend.llm.gemini import GeminiProvider

_provider = None

def get_llm_provider() -> BaseLLMProvider:
    """
    Singleton factory function for the LLM Provider.
    """
    global _provider
    if _provider is None:
        _provider = GeminiProvider()
    return _provider
