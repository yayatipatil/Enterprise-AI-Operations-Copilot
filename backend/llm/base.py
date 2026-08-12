from abc import ABC, abstractmethod
from typing import Dict, Any, List

class BaseLLMProvider(ABC):
    """
    Abstract Base Class for LLM Provider.
    This encapsulates the API calls to LLMs to allow easy switching of providers.
    """
    
    @abstractmethod
    def generate(self, 
                 prompt: str, 
                 system_instruction: str = None, 
                 temperature: float = 0.2, 
                 max_tokens: int = 2048) -> str:
        """
        Generate text response from a prompt.
        """
        pass

    @abstractmethod
    def generate_json(self, 
                      prompt: str, 
                      system_instruction: str = None, 
                      temperature: float = 0.1) -> Dict[str, Any]:
        """
        Generate structured JSON response from a prompt.
        """
        pass
