"""
Main entry point for the Bellingcat Python project using Hydra configuration.
"""
import logging
from dotenv import load_dotenv
import hydra
from omegaconf import DictConfig

from config.hydra_config import AppConfig
from clients.openai_client import OpenAIClient
from clients.ollama_client import OllamaClient
from clients.bellingcat_client import BellingcatClient
from services.embedding_service import EmbeddingService
from services.scraper_service import ScraperService
from services.rem_service import REMService
from utils.db_utils import DatabaseManager
from utils.helpers import configure_logging, validate_environment

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


def create_clients_and_services(cfg: AppConfig) -> tuple:
    """
    Create and configure all clients and services with dependency injection.
    
    Args:
        cfg: Application configuration
        
    Returns:
        Tuple of (db_manager, services_dict, clients_dict)
    """
    # Create database manager
    db_manager = DatabaseManager(cfg.database)
    
    # Create clients
    openai_client = OpenAIClient(cfg.clients.openrouter)
    ollama_client = OllamaClient(cfg.embedding)
    bellingcat_client = BellingcatClient(cfg.scraping)
    
    # Create services with dependency injection
    embedding_service = EmbeddingService(cfg.embedding, ollama_client, db_manager)
    scraper_service = ScraperService(cfg.scraping, bellingcat_client, db_manager)
    rem_service = REMService(cfg.rem, openai_client, db_manager)
    
    services = {
        'embedding': embedding_service,
        'scraper': scraper_service,
        'rem': rem_service
    }
    
    clients = {
        'openai': openai_client,
        'ollama': ollama_client,
        'bellingcat': bellingcat_client
    }
    
    return db_manager, services, clients


@hydra.main(version_base=None, config_path="config", config_name="config")
def main(cfg: DictConfig) -> None:
    """
    Main entry point for the application using Hydra configuration.
    
    Args:
        cfg: Hydra configuration object
    """
    # Extract operation parameters separately
    operation = cfg.get('operation', 'scrape')
    pages = cfg.get('pages', 100)
    limit = cfg.get('limit', None)
    max_workers = cfg.get('max_workers', None)
    sample_text = cfg.get('sample_text', "This is a test article about John Doe from Bellingcat investigating activities in Ukraine.")
    
    # Create AppConfig from only the relevant fields
    app_config = AppConfig(
        database=cfg.database,
        embedding=cfg.embedding,
        scraping=cfg.scraping,
        rem=cfg.rem,
        dashboard=cfg.dashboard,
        clients=cfg.clients,
        logging=cfg.logging
    )
    
    # Configure logging
    configure_logging(app_config.logging.level, app_config.logging.format)
    
    # Validate environment
    if not validate_environment():
        logger.error("Environment validation failed")
        return
    
    logger.info("Starting Bellingcat Python application")
    
    try:
        # Create clients and services
        db_manager, services, clients = create_clients_and_services(app_config)
        
        # Initialize the database
        db_manager.init_db()
        logger.info("Database initialized successfully")
        
        # Check what operations to perform based on Hydra overrides
        # Users can now use: python main.py operation=scrape pages=50
        # Or: python main.py operation=embeddings
        # Or: python main.py operation=rem max_workers=5
        
        if operation == 'reset':
            logger.info("Resetting database...")
            db_manager.drop_and_recreate_tables()
            logger.info("Database has been reset")
            
        elif operation == 'reset_vectors':
            logger.info("Resetting vector index...")
            db_manager.reset_vector_index()
            logger.info("Vector index has been reset")
            
        elif operation == 'list':
            articles = db_manager.get_all_articles()
            logger.info(f"Found {len(articles)} articles in the database")
            for article in articles:
                logger.info(f"Article: {article.url}")
                
        elif operation == 'embeddings':
            logger.info("Generating embeddings for all articles")
            services['embedding'].process_all_articles()
            logger.info("Embeddings generated successfully")
            
        elif operation == 'rem':
            if max_workers is None:
                max_workers = app_config.rem.max_workers
            logger.info(f"Extracting relationships with {max_workers} workers")
            stats = services['rem'].process_articles_batch(limit=limit, max_workers=max_workers)
            logger.info(f"REM processing completed: {stats}")
            
        elif operation == 'scrape':
            if pages is None:
                pages = app_config.scraping.default_pages
            logger.info(f"Fetching {pages} pages of articles")
            stats = services['scraper'].fetch_and_save_articles(num_pages=pages)
            logger.info(f"Scraping completed: {stats}")
            
        elif operation == 'health':
            logger.info("Performing health checks...")
            
            # Check database
            db_healthy = db_manager.health_check()
            logger.info(f"Database health: {'OK' if db_healthy else 'FAILED'}")
            
            # Check services
            for service_name, service in services.items():
                service_healthy = service.health_check()
                logger.info(f"{service_name.title()} service health: {'OK' if service_healthy else 'FAILED'}")
            
            overall_health = db_healthy and all(service.health_check() for service in services.values())
            logger.info(f"Overall system health: {'OK' if overall_health else 'FAILED'}")
            
        elif operation == 'stats':
            logger.info("Gathering system statistics...")
            
            # Get scraping stats
            scraper_stats = services['scraper'].get_scraping_stats()
            logger.info(f"Scraper stats: {scraper_stats}")
            
            # Get embedding stats
            try:
                embedding_stats = services['embedding'].get_embedding_stats()
                logger.info(f"Embedding stats: {embedding_stats}")
            except Exception as e:
                logger.warning(f"Could not get embedding stats: {e}")
            
            # Get REM stats
            try:
                rem_stats = services['rem'].get_relationship_stats()
                logger.info(f"REM stats: {rem_stats}")
            except Exception as e:
                logger.warning(f"Could not get REM stats: {e}")
                
        elif operation == 'test_rem':
            logger.info(f"Testing REM extraction on sample text: {sample_text}")
            relationships = services['rem'].test_extraction(sample_text)
            logger.info(f"Test extraction completed with {len(relationships)} relationships")
            
        else:
            logger.error(f"Unknown operation: {operation}")
            logger.info("Available operations: scrape, embeddings, rem, reset, reset_vectors, list, health, stats, test_rem")
            return
        
        logger.info("Process completed successfully")
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
        raise


if __name__ == "__main__":
    main()