"""
Embedding service for processing articles and generating vector embeddings.
"""
import logging
from typing import List, Dict, Tuple, Protocol

from tqdm import tqdm
from sqlalchemy import select

from config.hydra_config import EmbeddingConfig
from utils.db_utils import DatabaseManager
from utils.helpers import TokenHelper
from models.db_models import Article, Embedding

logger = logging.getLogger(__name__)


class EmbeddingBackend(Protocol):
    """Protocol for embedding generation backends."""

    def generate_embedding(self, text: str) -> List[float]:
        """Generate an embedding for the given text."""
        ...


class EmbeddingService:
    """Service for handling embedding generation and similarity search."""
    
    def __init__(
        self,
        config: EmbeddingConfig,
        embedding_backend: EmbeddingBackend,
        db_manager: DatabaseManager
    ):
        """
        Initialize the embedding service.
        
        Args:
            config: Embedding configuration
            embedding_backend: Backend that implements generate_embedding (e.g. OllamaClient)
            db_manager: Database manager for data operations
        """
        self.config = config
        self.embedding_backend = embedding_backend
        self.db_manager = db_manager
        self.token_helper = TokenHelper(config)
        logger.info("Initialized embedding service")
    
    def process_article(self, article: Article) -> List[Dict]:
        """
        Process an article by splitting it into chunks and generating embeddings.
        
        Args:
            article: The Article object to process
            
        Returns:
            List of dictionaries with chunk information
        """
        logger.info(f"Processing article: {article.url}")
        
        # Split article content into chunks
        chunks = self.token_helper.split_text_into_chunks(article.content)
        
        # Generate embeddings for each chunk
        chunk_data = []
        for i, chunk in enumerate(chunks):
            logger.debug(f"Generating embedding for chunk {i+1}/{len(chunks)}")
            embedding = self.embedding_backend.generate_embedding(chunk)
            
            chunk_data.append({
                "url": article.url,
                "chunk_index": i,
                "content": chunk,
                "embedding": embedding
            })
        
        logger.info(f"Processed article into {len(chunk_data)} chunks")
        return chunk_data
    
    def process_all_articles(self) -> None:
        """
        Process all articles in the database by generating embeddings for each.
        """
        logger.info("Starting to process all articles for embeddings")
        
        # Get all articles
        articles = self.db_manager.get_all_articles()
        logger.info(f"Found {len(articles)} articles to process")
        
        if not articles:
            logger.warning("No articles found to process")
            return
        
        # Fetch all existing embedding URLs once, before the loop.
        session = self.db_manager.get_session()
        try:
            existing_urls = {row.url for row in session.query(Embedding.url).all()}
        finally:
            session.close()
        
        articles_to_process = [
            article for article in articles
            if article.url not in existing_urls
        ]
        
        logger.info(f"Skipping {len(articles) - len(articles_to_process)} articles that already have embeddings; {len(articles_to_process)} to process")
        
        # Process each article with progress bar
        for article in tqdm(articles_to_process, desc="Processing articles", unit="article"):
            try:
                # Process article
                chunk_data = self.process_article(article)
                
                # Save embeddings
                if chunk_data:
                    self.db_manager.save_embeddings(chunk_data)
                    
            except Exception as e:
                logger.error(f"Error processing article {article.url}: {e}")
                # Continue with next article instead of failing completely
                continue
                
        logger.info("Finished processing all articles")
    
    def search_similar_content(self, query: str, limit: int = 5) -> List[Tuple[str, str, float]]:
        """
        Search for content similar to the query.

        Args:
            query: The query text
            limit: Maximum number of results to return

        Returns:
            List of tuples with (url, content, similarity)
        """
        logger.info(f"Searching for similar content to query: '{query[:50]}...'")
        
        # Generate embedding for the query
        query_embedding = self.embedding_backend.generate_embedding(query)

        session = self.db_manager.get_session()
        try:
            # Search for similar content using cosine similarity
            # Note: This requires the pgvector extension to be enabled
            stmt = select(
                Embedding, 
                Embedding.embedding.cosine_distance(query_embedding).label('distance')
            ).order_by(
                Embedding.embedding.cosine_distance(query_embedding)
            ).limit(limit)
            
            results = session.execute(stmt).all()

            # Cosine distance: 0 = identical, 2 = opposite
            # Convert to similarity: 1 - (distance / 2)
            similarity_results = [
                (row.Embedding.url, row.Embedding.content, 1 - (row.distance / 2)) 
                for row in results
            ]
            
            logger.info(f"Found {len(similarity_results)} similar content matches")
            return similarity_results

        except Exception as e:
            logger.error(f"Error searching for similar content: {e}")
            raise
        finally:
            session.close()
    
    def get_embedding_stats(self) -> Dict[str, int]:
        """
        Get statistics about embeddings in the database.
        
        Returns:
            Dictionary with embedding statistics
        """
        session = self.db_manager.get_session()
        try:
            total_embeddings = session.query(Embedding).count()
            unique_articles = session.query(Embedding.url).distinct().count()
            
            stats = {
                "total_embeddings": total_embeddings,
                "unique_articles_with_embeddings": unique_articles,
                "average_chunks_per_article": round(total_embeddings / unique_articles, 2) if unique_articles > 0 else 0
            }
            
            logger.info(f"Embedding stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting embedding stats: {e}")
            raise
        finally:
            session.close()
    
    def delete_embeddings_for_article(self, article_url: str) -> bool:
        """
        Delete all embeddings for a specific article.
        
        Args:
            article_url: URL of the article to delete embeddings for
            
        Returns:
            True if successful, False otherwise
        """
        session = self.db_manager.get_session()
        try:
            deleted_count = session.query(Embedding).filter_by(url=article_url).delete()
            session.commit()
            
            logger.info(f"Deleted {deleted_count} embeddings for article: {article_url}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting embeddings for article {article_url}: {e}")
            session.rollback()
            return False
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """
        Check if the embedding service is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Check embedding backend
            if not self.embedding_backend.health_check():
                logger.error("Embedding backend health check failed")
                return False
            
            # Check database
            if not self.db_manager.health_check():
                logger.error("Database health check failed")
                return False
            
            logger.info("Embedding service health check passed")
            return True
            
        except Exception as e:
            logger.error(f"Embedding service health check failed: {e}")
            return False
