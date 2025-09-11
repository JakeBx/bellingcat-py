"""
Ollama client for local embedding generation.
"""
import logging
from typing import List

import ollama
from config.hydra_config import EmbeddingConfig

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for interacting with Ollama for embedding generation."""
    
    def __init__(self, config: EmbeddingConfig):
        """
        Initialize the Ollama client.
        
        Args:
            config: Embedding configuration containing model details
        """
        self.config = config
        self.model = config.model
        logger.info(f"Initialized Ollama client with model: {self.model}")
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate an embedding for a text string using Ollama.
        
        Args:
            text: The text to generate an embedding for
            
        Returns:
            Embedding vector as a list of floats
            
        Raises:
            Exception: If embedding generation fails
        """
        try:
            logger.debug(f"Generating embedding for text of length: {len(text)}")
            
            response = ollama.embeddings(
                model=self.model,
                prompt=text
            )
            
            embedding = response['embedding']
            logger.debug(f"Generated embedding with {len(embedding)} dimensions")
            
            # Validate embedding dimensions
            if len(embedding) != self.config.vector_dimensions:
                logger.warning(
                    f"Expected {self.config.vector_dimensions} dimensions, "
                    f"got {len(embedding)}"
                )
            
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to generate embeddings for
            
        Returns:
            List of embedding vectors
            
        Raises:
            Exception: If any embedding generation fails
        """
        embeddings = []
        
        logger.info(f"Generating embeddings for {len(texts)} texts")
        
        for i, text in enumerate(texts):
            try:
                embedding = self.generate_embedding(text)
                embeddings.append(embedding)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Generated {i + 1}/{len(texts)} embeddings")
                    
            except Exception as e:
                logger.error(f"Failed to generate embedding for text {i}: {e}")
                raise
        
        logger.info(f"Successfully generated {len(embeddings)} embeddings")
        return embeddings
    
    def health_check(self) -> bool:
        """
        Check if Ollama is available and the model is accessible.
        
        Returns:
            True if Ollama is healthy, False otherwise
        """
        try:
            # Try to generate a simple embedding as a health check
            test_embedding = self.generate_embedding("health check")
            return len(test_embedding) > 0
            
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False