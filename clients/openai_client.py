"""
OpenAI client for OpenRouter API integration.
"""
import json
import logging
from typing import Dict, Any, Optional

from openai import OpenAI
from config.hydra_config import OpenRouterConfig

logger = logging.getLogger(__name__)


class OpenAIClient:
    """Client for interacting with OpenAI/OpenRouter API."""
    
    def __init__(self, config: OpenRouterConfig):
        """
        Initialize the OpenAI client.
        
        Args:
            config: OpenRouter configuration
        """
        self.config = config
        self.client = OpenAI(
            base_url=config.base_url,
            api_key=config.api_key,
        )
        logger.info(f"Initialized OpenAI client with base URL: {config.base_url}")
    
    def create_chat_completion(
        self,
        model: str,
        messages: list,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: float = 0.1,
        max_tokens: int = 4000
    ) -> str:
        """
        Create a chat completion using the OpenAI API.
        
        Args:
            model: The model to use for completion
            messages: List of message dictionaries
            response_format: Optional response format specification
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            
        Returns:
            The response content from the API
            
        Raises:
            Exception: If the API call fails
        """
        try:
            logger.debug(f"Creating chat completion with model: {model}")
            
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            
            if response_format:
                kwargs["response_format"] = response_format
            
            response = self.client.chat.completions.create(**kwargs)
            
            content = response.choices[0].message.content
            logger.debug(f"Received response with {len(content)} characters")
            return content
            
        except Exception as e:
            logger.error(f"Error during OpenAI API call: {e}")
            if hasattr(e, 'response'):
                logger.error(f"Response details: {e.response}")
            raise
    
    def create_structured_completion(
        self,
        model: str,
        messages: list,
        schema: Dict[str, Any],
        schema_name: str = "structured_output",
        temperature: float = 0.1,
        max_tokens: int = 4000
    ) -> Dict[str, Any]:
        """
        Create a structured completion with JSON schema validation.
        
        Args:
            model: The model to use for completion
            messages: List of message dictionaries
            schema: JSON schema for structured output
            schema_name: Name for the schema
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            Exception: If the API call fails or JSON parsing fails
        """
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "schema": schema,
                "strict": True
            }
        }
        
        response_content = self.create_chat_completion(
            model=model,
            messages=messages,
            response_format=response_format,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        try:
            return json.loads(response_content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response content: {response_content}")
            raise