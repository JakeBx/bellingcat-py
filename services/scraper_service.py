"""
Scraper service for fetching and processing Bellingcat articles.
"""
import logging
from typing import List, Dict

from config.hydra_config import ScrapingConfig
from clients.bellingcat_client import BellingcatClient
from utils.db_utils import DatabaseManager

logger = logging.getLogger(__name__)


class ScraperService:
    """Service for handling article scraping and storage."""
    
    def __init__(
        self,
        config: ScrapingConfig,
        bellingcat_client: BellingcatClient,
        db_manager: DatabaseManager
    ):
        """
        Initialize the scraper service.
        
        Args:
            config: Scraping configuration
            bellingcat_client: Bellingcat client for API operations
            db_manager: Database manager for data operations
        """
        self.config = config
        self.bellingcat_client = bellingcat_client
        self.db_manager = db_manager
        logger.info("Initialized scraper service")
    
    def fetch_and_save_articles(self, num_pages: int = None) -> Dict[str, int]:
        """
        Fetch articles and save them to the database.
        
        Args:
            num_pages: Number of pages to fetch (defaults to config default)
            
        Returns:
            Dictionary with statistics about the operation
        """
        if num_pages is None:
            num_pages = self.config.default_pages
        
        logger.info(f"Starting to fetch and save articles from {num_pages} pages")
        
        try:
            # Fetch articles
            articles = self.bellingcat_client.fetch_all_articles(num_pages)
            
            if not articles:
                logger.warning("No articles found to save")
                return {"fetched": 0, "saved": 0, "failed": 0}
            
            # Filter out articles that already exist in database
            existing_articles = self._get_existing_article_urls()
            new_articles = [
                article for article in articles 
                if article["url"] not in existing_articles
            ]
            
            logger.info(f"Found {len(articles)} total articles, {len(new_articles)} are new")
            
            if new_articles:
                # Save new articles to database
                self.db_manager.save_articles_to_db(new_articles)
                logger.info(f"Successfully saved {len(new_articles)} new articles")
            else:
                logger.info("No new articles to save")
            
            return {
                "fetched": len(articles),
                "saved": len(new_articles),
                "skipped": len(articles) - len(new_articles)
            }
            
        except Exception as e:
            logger.error(f"Error in fetch_and_save_articles: {e}")
            raise
    
    def _get_existing_article_urls(self) -> set:
        """
        Get URLs of articles that already exist in the database.
        
        Returns:
            Set of existing article URLs
        """
        try:
            existing_articles = self.db_manager.get_all_articles()
            return {article.url for article in existing_articles}
        except Exception as e:
            logger.error(f"Error getting existing article URLs: {e}")
            return set()  # Return empty set to be safe
    
    def fetch_articles_only(self, num_pages: int = None) -> List[Dict[str, str]]:
        """
        Fetch articles without saving to database.
        
        Args:
            num_pages: Number of pages to fetch (defaults to config default)
            
        Returns:
            List of dictionaries with URL and content
        """
        if num_pages is None:
            num_pages = self.config.default_pages
        
        logger.info(f"Fetching articles from {num_pages} pages (no database save)")
        
        try:
            articles = self.bellingcat_client.fetch_all_articles(num_pages)
            logger.info(f"Successfully fetched {len(articles)} articles")
            return articles
            
        except Exception as e:
            logger.error(f"Error fetching articles: {e}")
            raise
    
    def fetch_single_article(self, url: str) -> Dict[str, str]:
        """
        Fetch a single article by URL.
        
        Args:
            url: URL of the article to fetch
            
        Returns:
            Dictionary with URL and content
        """
        logger.info(f"Fetching single article: {url}")
        
        try:
            content = self.bellingcat_client.fetch_article_content(url)
            
            if content:
                article = {"url": url, "content": content}
                logger.info(f"Successfully fetched article: {url}")
                return article
            else:
                logger.warning(f"No content found for article: {url}")
                return {"url": url, "content": ""}
                
        except Exception as e:
            logger.error(f"Error fetching single article {url}: {e}")
            raise
    
    def save_single_article(self, url: str) -> bool:
        """
        Fetch and save a single article to the database.
        
        Args:
            url: URL of the article to fetch and save
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Check if article already exists
            existing_urls = self._get_existing_article_urls()
            if url in existing_urls:
                logger.info(f"Article already exists in database: {url}")
                return True
            
            # Fetch the article
            article = self.fetch_single_article(url)
            
            if article["content"]:
                # Save to database
                self.db_manager.save_articles_to_db([article])
                logger.info(f"Successfully saved article: {url}")
                return True
            else:
                logger.warning(f"No content to save for article: {url}")
                return False
                
        except Exception as e:
            logger.error(f"Error saving single article {url}: {e}")
            return False
    
    def get_scraping_stats(self) -> Dict[str, int]:
        """
        Get statistics about scraped articles.
        
        Returns:
            Dictionary with scraping statistics
        """
        try:
            articles = self.db_manager.get_all_articles()
            
            stats = {
                "total_articles": len(articles),
                "total_content_length": sum(len(article.content) for article in articles),
                "average_content_length": round(
                    sum(len(article.content) for article in articles) / len(articles)
                ) if articles else 0
            }
            
            logger.info(f"Scraping stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting scraping stats: {e}")
            raise
    
    def reset_articles(self) -> bool:
        """
        Reset all articles in the database.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.warning("Resetting all articles in database")
            self.db_manager.drop_and_recreate_tables()
            logger.info("Successfully reset all articles")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting articles: {e}")
            return False
    
    def health_check(self) -> bool:
        """
        Check if the scraper service is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Check Bellingcat client
            if not self.bellingcat_client.health_check():
                logger.error("Bellingcat client health check failed")
                return False
            
            # Check database
            if not self.db_manager.health_check():
                logger.error("Database health check failed")
                return False
            
            logger.info("Scraper service health check passed")
            return True
            
        except Exception as e:
            logger.error(f"Scraper service health check failed: {e}")
            return False