import logging
from db import get_session, Article, drop_and_recreate_tables
from scraper import fetch_all_articles
from typing import List, Dict
# Get logger
logger = logging.getLogger(__name__)



def reset_database():
    """Drop and recreate the database tables."""
    try:
        logger.info("Resetting database...")
        drop_and_recreate_tables()
        logger.info("Database reset successfully")
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        raise


def save_articles_to_db(articles: List[Dict[str, str]]):
    """
    Save articles to the database.
    
    Args:
        articles: List of dictionaries with URL and content
    """
    session = get_session()
    try:
        logger.info(f"Saving {len(articles)} articles to database")
        
        # Create Article objects
        article_objects = [
            Article(url=article["url"], content=article["content"])
            for article in articles
        ]
        
        # Add all articles to the session
        session.add_all(article_objects)
        
        # Commit the session
        session.commit()
        logger.info("Articles saved successfully")
        
    except Exception as e:
        logger.error(f"Error saving articles to database: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def fetch_and_save_articles(num_pages: int = 100):
    """
    Fetch articles and save them to the database.
    
    Args:
        num_pages: Number of pages to fetch
    """
    try:
        # Fetch articles
        articles = fetch_all_articles(num_pages)
        
        # Save articles to database
        if articles:
            save_articles_to_db(articles)
            logger.info(f"Successfully processed {len(articles)} articles")
        else:
            logger.warning("No articles found to save")
            
    except Exception as e:
        logger.error(f"Error in fetch_and_save_articles: {e}")
        raise


def get_all_articles():
    """
    Get all articles from the database.
    
    Returns:
        List of Article objects
    """
    session = get_session()
    try:
        articles = session.query(Article).all()
        return articles
    except Exception as e:
        logger.error(f"Error getting articles from database: {e}")
        raise
    finally:
        session.close()