import argparse
import logging
from db import init_db, reset_vector_index
from utils import fetch_and_save_articles, reset_database, get_all_articles
from embeddings import process_all_articles

# Define logger but don't configure it yet - will be configured based on args
logger = logging.getLogger(__name__)

def configure_logging(log_level):
    """Configure logging with the specified log level."""
    # Convert string log level to logging constant
    numeric_level = getattr(logging, log_level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Invalid log level: {log_level}")
    
    # Configure root logger
    logging.basicConfig(level=numeric_level, format='%(asctime)s - %(levelname)s - %(message)s')
    logger.info(f"Log level set to {log_level}")


def main():
    """Main entry point for the application."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Bellingcat Article Scraper")
    parser.add_argument(
        "--pages",
        type=int,
        default=100,
        help="Number of pages to fetch (default: 100)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset the database before fetching articles"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all articles in the database"
    )
    parser.add_argument(
        "--embeddings",
        action="store_true",
        help="Generate embeddings for all articles in the database"
    )
    parser.add_argument(
        "--reset-vectors",
        action="store_true",
        help="Reset the vector database table"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set the logging level (default: INFO)"
    )
    
    args = parser.parse_args()
    
    # Configure logging with the specified log level
    configure_logging(args.log_level)
    
    try:
        # Initialize the database
        init_db()
        
        # Reset the database if requested
        if args.reset:
            reset_database()
            logger.info("Database has been reset")
        elif args.reset_vectors:
            reset_vector_index()
            logger.info("Vector index has been reset")
            return

        # List articles if requested
        if args.list:
            articles = get_all_articles()
            logger.info(f"Found {len(articles)} articles in the database")
            for article in articles:
                logger.info(f"Article: {article.url}")
            return
            
        # Generate embeddings if requested
        if args.embeddings:
            logger.info("Generating embeddings for all articles")
            process_all_articles()
            logger.info("Embeddings generated successfully")
            return
        
        # Fetch and save articles
        logger.info(f"Fetching {args.pages} pages of articles")
        fetch_and_save_articles(args.pages)
        logger.info("Process completed successfully")
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
        raise


if __name__ == "__main__":
    main()