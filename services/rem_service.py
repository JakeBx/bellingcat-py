"""
REM (Relationship Extraction and Management) service for processing articles and extracting entity relationships.
"""
import json
import logging
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from tqdm import tqdm

from config.hydra_config import REMConfig
from clients.openai_client import OpenAIClient
from utils.db_utils import DatabaseManager
from models.schemas import InvestigationReport, Relationship

logger = logging.getLogger(__name__)


class REMService:
    """Service for handling relationship extraction and management."""
    
    def __init__(
        self,
        config: REMConfig,
        openai_client: OpenAIClient,
        db_manager: DatabaseManager
    ):
        """
        Initialize the REM service.
        
        Args:
            config: REM configuration
            openai_client: OpenAI client for LLM operations
            db_manager: Database manager for data operations
        """
        self.config = config
        self.openai_client = openai_client
        self.db_manager = db_manager
        logger.info("Initialized REM service")
    
    @staticmethod
    def _get_rem_system_prompt() -> str:
        """Return the system prompt used for relationship extraction."""
        return (
            "You are an expert at extracting structured information from text "
            "for open-source investigations. Extract entities and relationships "
            "according to the provided schema."
        )
    
    @staticmethod
    def _build_rem_prompt(input_text: str) -> str:
        """Build the user-prompt f-string for relationship extraction."""
        example_text = (
            "The article 'Disinformation in the Digital Age' (published by Bellingcat) "
            "reported that an individual named 'Ivan Ivanov' used the social media "
            "account @ivan_osint on Twitter to post a video from a military base near "
            "the city of Rostov. The video showed a T-72 tank manufactured by "
            "Uralvagonzavod."
        )
        example_output = {
            "relationships": [
                {"id": "rel-1", "type": "published by",
                 "source": {"id": "doc-1", "type": "document", "name": "Disinformation in the Digital Age"},
                 "target": {"id": "org-1", "type": "organization", "name": "Bellingcat"},
                 "properties": {}},
                {"id": "rel-2", "type": "reported by",
                 "source": {"id": "org-1", "type": "organization", "name": "Bellingcat"},
                 "target": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"},
                 "properties": {}},
                {"id": "rel-3", "type": "posted content on",
                 "source": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"},
                 "target": {"id": "soc-1", "type": "social media account", "name": "@ivan_osint"},
                 "properties": {}},
                {"id": "rel-4", "type": "used by",
                 "source": {"id": "soc-1", "type": "social media account", "name": "@ivan_osint"},
                 "target": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"},
                 "properties": {}},
                {"id": "rel-5", "type": "present in",
                 "source": {"id": "obj-1", "type": "object", "name": "T-72 tank"},
                 "target": {"id": "loc-1", "type": "location", "name": "military base"},
                 "properties": {}},
                {"id": "rel-6", "type": "geolocated to",
                 "source": {"id": "event-1", "type": "event", "name": "video posting"},
                 "target": {"id": "loc-2", "type": "location", "name": "Rostov"},
                 "properties": {}},
                {"id": "rel-7", "type": "manufactured by",
                 "source": {"id": "obj-1", "type": "object", "name": "T-72 tank"},
                 "target": {"id": "org-2", "type": "organization", "name": "Uralvagonzavod"},
                 "properties": {}},
            ]
        }
        return (
            "Extract all entities (people, organizations, locations, documents, social media "
            "accounts, objects, and events) and their relationships from the text, as they "
            "pertain to open-source investigations. For each extracted relationship, identify "
            "the source and target entities and the relationship type from the allowed list.\n\n"
            "Example:\n\n"
            f"Text: {example_text}\n\n"
            f"Output: {json.dumps(example_output, indent=2)}\n\n"
            "Now, extract from the following text:\n\n"
            f"Text: {input_text}"
        )
    
    def get_relationships(self, input_text: str) -> List[Relationship]:
        """
        Extract relationships from input text using OpenAI structured outputs.
        
        Args:
            input_text: The text to extract relationships from
            
        Returns:
            List of Relationship objects extracted from the text
        """
        schema = InvestigationReport.model_json_schema()
        
        messages = [
            {
                "role": "system",
                "content": self._get_rem_system_prompt()
            },
            {
                "role": "user",
                "content": self._build_rem_prompt(input_text)
            }
        ]
        
        try:
            # Make the API call with structured output
            json_data = self.openai_client.create_structured_completion(
                model=self.config.model,
                messages=messages,
                schema=schema,
                schema_name="investigation_report",
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens
            )
            
            # Parse the structured response directly to Pydantic model
            result = InvestigationReport.model_validate(json_data)
            
            relationships = result.relationships or []
            logger.debug(f"Extracted {len(relationships)} relationships from text")
            return relationships
            
        except Exception as e:
            logger.error(f"Error during relationship extraction: {e}")
            return []
    
    def process_article(self, article_url: str, article_content: str) -> List[dict]:
        """
        Process a single article and extract relationships.
        
        Args:
            article_url: The URL of the article
            article_content: The content of the article
            
        Returns:
            List of relationship dictionaries to be inserted into database
        """
        try:
            logger.debug(f"Processing article for relationships: {article_url}")
            
            # Extract relationships from article content
            relationships = self.get_relationships(article_content)
            
            # Convert to database format
            db_relationships = []
            for rel in relationships:
                db_rel = {
                    'article_url': article_url,
                    'source_name': rel.source.name,
                    'source_type': rel.source.type,
                    'relationship': rel.type,
                    'target_name': rel.target.name,
                    'target_type': rel.target.type,
                    'properties': None  # Currently not storing properties
                }
                db_relationships.append(db_rel)
            
            logger.debug(f"Converted {len(db_relationships)} relationships to database format")
            return db_relationships
            
        except Exception as e:
            logger.error(f"Error processing article {article_url}: {e}")
            return []
    
    def process_articles_batch(self, limit: int = None, max_workers: int = None) -> Dict[str, int]:
        """
        Process articles from the database and extract relationships using multithreading.
        
        Args:
            limit: Maximum number of articles to process. If None, processes all articles.
            max_workers: Maximum number of concurrent threads (defaults to config value)
            
        Returns:
            Dictionary with processing statistics
        """
        if max_workers is None:
            max_workers = self.config.max_workers
        
        # Get articles without relationships
        articles = self.db_manager.get_articles_without_relationships()
        
        if limit:
            articles = articles[:limit]
        
        if not articles:
            logger.info("No articles found that need relationship extraction")
            return {"processed": 0, "failed": 0, "relationships_extracted": 0}
        
        logger.info(f"Processing {len(articles)} articles with {max_workers} concurrent threads...")
        
        # Create a thread-safe progress bar
        progress_bar = tqdm(total=len(articles), desc="Extracting relationships")
        progress_lock = threading.Lock()
        
        # Statistics tracking
        stats = {"processed": 0, "failed": 0, "relationships_extracted": 0}
        stats_lock = threading.Lock()
        
        # Function to update progress safely
        def update_progress():
            with progress_lock:
                progress_bar.update(1)
        
        def update_stats(processed=0, failed=0, relationships=0):
            with stats_lock:
                stats["processed"] += processed
                stats["failed"] += failed
                stats["relationships_extracted"] += relationships
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all articles for processing
            future_to_article = {
                executor.submit(self.process_article, article.url, article.content): article
                for article in articles
            }
            
            # Process completed futures and save results
            for future in as_completed(future_to_article):
                article = future_to_article[future]
                try:
                    # Get the relationships from the completed future
                    relationships_batch = future.result()
                    
                    # Save relationships to database if any were found
                    if relationships_batch:
                        self.db_manager.save_relationships_batch(relationships_batch)
                        update_stats(processed=1, relationships=len(relationships_batch))
                    else:
                        update_stats(processed=1)
                    
                    # Update progress
                    update_progress()
                    
                except Exception as e:
                    logger.error(f"Error processing article {article.url}: {e}")
                    update_stats(failed=1)
                    update_progress()
                    continue
        
        progress_bar.close()
        logger.info(f"Relationship extraction completed! Stats: {stats}")
        return stats
    
    def get_relationship_stats(self) -> Dict[str, int]:
        """
        Get statistics about relationships in the database.
        
        Returns:
            Dictionary with relationship statistics
        """
        session = self.db_manager.get_session()
        try:
            from models.db_models import Relationships
            
            total_relationships = session.query(Relationships).count()
            unique_articles = session.query(Relationships.article_url).distinct().count()
            
            # Get relationship type counts
            from sqlalchemy import func
            relationship_types = session.query(
                Relationships.relationship,
                func.count(Relationships.id).label('count')
            ).group_by(Relationships.relationship).all()
            
            stats = {
                "total_relationships": total_relationships,
                "unique_articles_with_relationships": unique_articles,
                "average_relationships_per_article": round(
                    total_relationships / unique_articles, 2
                ) if unique_articles > 0 else 0,
                "relationship_types": {rel_type: count for rel_type, count in relationship_types}
            }
            
            logger.info(f"Relationship stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting relationship stats: {e}")
            raise
        finally:
            session.close()
    
    def test_extraction(self, sample_text: str) -> List[Relationship]:
        """
        Test relationship extraction on a sample text.
        
        Args:
            sample_text: Text to test extraction on
            
        Returns:
            List of extracted relationships
        """
        logger.info("Testing relationship extraction on sample text")
        
        try:
            relationships = self.get_relationships(sample_text)
            logger.info(f"Test extraction found {len(relationships)} relationships")
            
            for i, rel in enumerate(relationships):
                logger.info(f"Relationship {i+1}: {rel.source.name} --{rel.type}--> {rel.target.name}")
            
            return relationships
            
        except Exception as e:
            logger.error(f"Error in test extraction: {e}")
            raise
    
    def health_check(self) -> bool:
        """
        Check if the REM service is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Lightweight check: verify the OpenAI/OpenRouter endpoint is reachable
            # via the /models list call — no LLM tokens consumed.
            models = self.openai_client.client.models.list()
            if not models.data:
                logger.error("OpenAI client health check failed: no models returned")
                return False
            
            # Check database
            if not self.db_manager.health_check():
                logger.error("Database health check failed")
                return False
            
            logger.info("REM service health check passed")
            return True
            
        except Exception as e:
            logger.error(f"REM service health check failed: {e}")
            return False
