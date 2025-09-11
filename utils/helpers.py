"""
Miscellaneous helper utilities for the Bellingcat Python project.
"""
import logging
import tiktoken
from typing import List
from config.hydra_config import EmbeddingConfig

logger = logging.getLogger(__name__)


class TokenHelper:
    """Helper class for tokenization operations."""
    
    def __init__(self, config: EmbeddingConfig):
        """
        Initialize the token helper.
        
        Args:
            config: Embedding configuration containing tokenizer details
        """
        self.config = config
        self.tokenizer = tiktoken.get_encoding(config.tokenizer)
        logger.debug(f"Initialized tokenizer: {config.tokenizer}")
    
    def count_tokens(self, text: str) -> int:
        """
        Count the number of tokens in a text string.
        
        Args:
            text: The text to count tokens for
            
        Returns:
            Number of tokens
        """
        return len(self.tokenizer.encode(text))
    
    def split_text_into_chunks(self, text: str) -> List[str]:
        """
        Split text into chunks of approximately max_tokens_per_chunk tokens with overlap.
        
        Args:
            text: The text to split
            
        Returns:
            List of text chunks
        """
        tokens = self.tokenizer.encode(text)
        chunks = []
        
        i = 0
        while i < len(tokens):
            # Get chunk of tokens
            chunk_end = min(i + self.config.max_tokens_per_chunk, len(tokens))
            chunk_tokens = tokens[i:chunk_end]
            
            # Convert tokens back to text
            chunk_text = self.tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # Move to next chunk with overlap
            i += self.config.max_tokens_per_chunk - self.config.overlap_tokens
            
            # If we're near the end and the remaining tokens are less than the overlap,
            # we've effectively covered all content
            if i >= len(tokens) - self.config.overlap_tokens:
                break
        
        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks


def configure_logging(log_level: str, log_format: str):
    """
    Configure logging with the specified level and format.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Logging format string
    """
    # Convert string log level to logging constant
    numeric_level = getattr(logging, log_level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Invalid log level: {log_level}")
    
    # Configure root logger
    logging.basicConfig(level=numeric_level, format=log_format, force=True)
    
    # Ensure all existing loggers inherit the new level
    logging.getLogger().setLevel(numeric_level)
    
    # Only log this message if level allows it
    if numeric_level <= logging.INFO:
        logger.info(f"Log level set to {log_level}")


def validate_environment():
    """
    Validate that required environment variables and dependencies are available.
    
    Returns:
        True if environment is valid, False otherwise
    """
    try:
        # Check if required packages are importable
        import ollama
        import openai
        import sqlalchemy
        import hydra
        logger.info("All required packages are available")
        return True
    except ImportError as e:
        logger.error(f"Missing required package: {e}")
        return False


def format_similarity_results(results, limit: int = None) -> str:
    """
    Format similarity search results for display.
    
    Args:
        results: List of tuples (url, content, similarity)
        limit: Maximum number of results to format
        
    Returns:
        Formatted string representation of results
    """
    if limit:
        results = results[:limit]
    
    formatted_results = [
        f"Source: {url}\nSimilarity: {sim:.3f}\n{content[:200]}{'...' if len(content) > 200 else ''}"
        for url, content, sim in results
    ]
    
    return "\n\n".join(formatted_results)


def safe_filename(filename: str) -> str:
    """
    Convert a string to a safe filename by removing/replacing problematic characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Safe filename string
    """
    import re
    # Replace problematic characters with underscores
    safe = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove multiple consecutive underscores
    safe = re.sub(r'_+', '_', safe)
    # Strip leading/trailing underscores
    safe = safe.strip('_')
    
    return safe or "unnamed"


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """
    Split a list into chunks of specified size.
    
    Args:
        lst: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to specified length with optional suffix.
    
    Args:
        text: Text to truncate
        max_length: Maximum length before truncation
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix