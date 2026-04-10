"""
Main entry point for the Bellingcat Python project using Hydra configuration.
"""
import logging
from enum import StrEnum
from typing import Callable, Dict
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


class Operation(StrEnum):
    """Type-safe operation names."""
    RESET = "reset"
    RESET_VECTORS = "reset_vectors"
    LIST = "list"
    EMBEDDINGS = "embeddings"
    REM = "rem"
    SCRAPE = "scrape"
    HEALTH = "health"
    STATS = "stats"
    TEST_REM = "test_rem"


# Silently capture Hydra CLI overrides via closures so lambdas don't need them as params.
_cli_pages: int = 0
_cli_limit: int = 0
_cli_max_workers: int = 0
_cli_sample_text: str = ""


def _capture_cli(pages: int, limit: int, max_workers: int, sample_text: str) -> None:
    global _cli_pages, _cli_limit, _cli_max_workers, _cli_sample_text
    _cli_pages = pages
    _cli_limit = limit
    _cli_max_workers = max_workers
    _cli_sample_text = sample_text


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


def _build_operations(
    db_manager: DatabaseManager,
    services: Dict[str, object],
    clients: Dict[str, object],
    app_config: AppConfig,
) -> Dict[str, Callable]:
    """Build the OPERATIONS registry, closing over all dependencies."""

    def op_reset():
        logger.info("Resetting database...")
        db_manager.drop_and_recreate_tables()
        logger.info("Database has been reset")

    def op_reset_vectors():
        logger.info("Resetting vector index...")
        db_manager.reset_vector_index()
        logger.info("Vector index has been reset")

    def op_list():
        articles = db_manager.get_all_articles()
        logger.info(f"Found {len(articles)} articles in the database")
        for article in articles:
            logger.info(f"Article: {article.url}")

    def op_embeddings():
        logger.info("Generating embeddings for all articles")
        services['embedding'].process_all_articles()
        logger.info("Embeddings generated successfully")

    def op_rem():
        max_workers = _cli_max_workers or app_config.rem.max_workers
        limit = _cli_limit or None
        logger.info(f"Extracting relationships with {max_workers} workers")
        stats = services['rem'].process_articles_batch(limit=limit, max_workers=max_workers)
        logger.info(f"REM processing completed: {stats}")

    def op_scrape():
        pages = _cli_pages or app_config.scraping.default_pages
        logger.info(f"Fetching {pages} pages of articles")
        stats = services['scraper'].fetch_and_save_articles(num_pages=pages)
        logger.info(f"Scraping completed: {stats}")

    def op_health():
        logger.info("Performing health checks...")
        db_healthy = db_manager.health_check()
        logger.info(f"Database health: {'OK' if db_healthy else 'FAILED'}")
        for service_name, service in services.items():
            service_healthy = service.health_check()
            logger.info(f"{service_name.title()} service health: {'OK' if service_healthy else 'FAILED'}")
        overall_health = db_healthy and all(s.health_check() for s in services.values())
        logger.info(f"Overall system health: {'OK' if overall_health else 'FAILED'}")

    def op_stats():
        logger.info("Gathering system statistics...")
        scraper_stats = services['scraper'].get_scraping_stats()
        logger.info(f"Scraper stats: {scraper_stats}")
        try:
            embedding_stats = services['embedding'].get_embedding_stats()
            logger.info(f"Embedding stats: {embedding_stats}")
        except Exception as e:
            logger.warning(f"Could not get embedding stats: {e}")
        try:
            rem_stats = services['rem'].get_relationship_stats()
            logger.info(f"REM stats: {rem_stats}")
        except Exception as e:
            logger.warning(f"Could not get REM stats: {e}")

    def op_test_rem():
        logger.info(f"Testing REM extraction on sample text: {_cli_sample_text}")
        relationships = services['rem'].test_extraction(_cli_sample_text)
        logger.info(f"Test extraction completed with {len(relationships)} relationships")

    return {
        Operation.RESET: op_reset,
        Operation.RESET_VECTORS: op_reset_vectors,
        Operation.LIST: op_list,
        Operation.EMBEDDINGS: op_embeddings,
        Operation.REM: op_rem,
        Operation.SCRAPE: op_scrape,
        Operation.HEALTH: op_health,
        Operation.STATS: op_stats,
        Operation.TEST_REM: op_test_rem,
    }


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
    sample_text = cfg.get(
        'sample_text',
        "This is a test article about John Doe from Bellingcat investigating activities in Ukraine."
    )
    
    _capture_cli(pages, limit, max_workers, sample_text)
    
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
        
        # Build operation registry and dispatch
        OPERATIONS = _build_operations(db_manager, services, clients, app_config)
        handler = OPERATIONS.get(operation)
        
        if handler is None:
            logger.error(f"Unknown operation: {operation}")
            logger.info(
                "Available operations: reset, reset_vectors, list, embeddings, rem, scrape, health, stats, test_rem"
            )
            return
        
        handler()
        logger.info("Process completed successfully")
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
        raise


if __name__ == "__main__":
    main()
