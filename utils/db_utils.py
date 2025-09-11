"""
Database utilities and session management for the Bellingcat Python project.
"""
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from config.hydra_config import DatabaseConfig
from models.db_models import Base, Article, Embedding, Relationships

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Database manager for handling connections and operations."""
    
    def __init__(self, config: DatabaseConfig):
        """
        Initialize the database manager.
        
        Args:
            config: Database configuration
        """
        self.config = config
        self.database_url = f"postgresql://{config.user}:{config.password}@{config.host}:{config.port}/{config.name}"
        self.engine = create_engine(self.database_url)
        self.Session = sessionmaker(bind=self.engine)
        logger.info(f"Initialized database manager for {config.host}:{config.port}/{config.name}")
    
    def get_session(self):
        """
        Get a new database session.
        
        Returns:
            SQLAlchemy session
        """
        return self.Session()
    
    def enable_pgvector(self):
        """Enable the pgvector extension in PostgreSQL."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                conn.commit()
            logger.info("pgvector extension enabled")
        except Exception as e:
            logger.error(f"Error enabling pgvector: {e}")
            raise
    
    def create_vector_index(self):
        """Create an index on the embedding column for faster similarity searches."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("CREATE INDEX IF NOT EXISTS embeddings_embedding_idx ON embeddings USING ivfflat (embedding vector_l2_ops)"))
                conn.commit()
            logger.info("Vector index created")
        except Exception as e:
            logger.error(f"Error creating vector index: {e}")
            raise
    
    def init_db(self):
        """Initialize the database by creating all tables."""
        try:
            logger.info("Initializing database...")
            self.enable_pgvector()
            Base.metadata.create_all(self.engine)
            self.create_vector_index()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def drop_and_recreate_tables(self):
        """Drop all tables and recreate them empty."""
        try:
            logger.info("Dropping and recreating all tables...")
            Base.metadata.drop_all(self.engine)
            self.enable_pgvector()
            Base.metadata.create_all(self.engine)
            self.create_vector_index()
            logger.info("Tables dropped and recreated successfully")
        except Exception as e:
            logger.error(f"Error dropping and recreating tables: {e}")
            raise
    
    def reset_vector_index(self):
        """
        Reset only the vector index by dropping and recreating it.
        This is useful when you want to rebuild the index without affecting the data.
        """
        try:
            logger.info("Resetting vector index...")
            with self.engine.connect() as conn:
                # Drop the existing index if it exists
                conn.execute(text("DROP INDEX IF EXISTS embeddings_embedding_idx"))
                conn.commit()
            
            # Drop and recreate the embeddings table
            Embedding.__table__.drop(self.engine)
            Base.metadata.create_all(self.engine)
            self.create_vector_index()
            
            logger.info("Vector index reset successfully")
        except Exception as e:
            logger.error(f"Error resetting vector index: {e}")
            raise
    
    def get_articles_without_relationships(self):
        """
        Get Article objects that don't have any relationships extracted yet.
        Returns articles whose URLs are not in the relationships table.
        
        Returns:
            List of Article objects without relationships
        """
        session = self.get_session()
        try:
            # Get subquery for article URLs that exist in relationships table
            relationships_urls = session.query(Relationships.article_url).subquery()
            
            # Query for articles whose URLs are not in the relationships table
            articles = session.query(Article).filter(
                ~Article.url.in_(session.query(relationships_urls.c.article_url))
            ).all()
            
            logger.info(f"Found {len(articles)} articles without relationships")
            return articles
        except Exception as e:
            logger.error(f"Error getting articles without relationships: {e}")
            raise
        finally:
            session.close()
    
    def get_all_articles(self):
        """
        Get all articles from the database.
        
        Returns:
            List of Article objects
        """
        session = self.get_session()
        try:
            articles = session.query(Article).all()
            logger.info(f"Retrieved {len(articles)} articles")
            return articles
        except Exception as e:
            logger.error(f"Error getting all articles: {e}")
            raise
        finally:
            session.close()
    
    def save_articles_to_db(self, articles):
        """
        Save articles to the database.
        
        Args:
            articles: List of dictionaries with URL and content
        """
        session = self.get_session()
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
    
    def save_embeddings(self, chunk_data):
        """
        Save embeddings to the database.
        
        Args:
            chunk_data: List of dictionaries with chunk information
        """
        session = self.get_session()
        try:
            logger.info(f"Saving {len(chunk_data)} embeddings to database")
            
            # Create Embedding objects
            embedding_objects = [
                Embedding(
                    url=chunk["url"],
                    chunk_index=chunk["chunk_index"],
                    content=chunk["content"],
                    embedding=chunk["embedding"]
                )
                for chunk in chunk_data
            ]
            
            # Add all embeddings to the session
            session.add_all(embedding_objects)
            
            # Commit the session
            session.commit()
            logger.info("Embeddings saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving embeddings to database: {e}")
            session.rollback()
            raise
        finally:
            session.close()
    
    def save_relationships_batch(self, relationships_batch):
        """
        Save a batch of relationships to the database.
        
        Args:
            relationships_batch: List of relationship dictionaries to save
        """
        if not relationships_batch:
            return
            
        session = self.get_session()
        try:
            logger.info(f"Saving {len(relationships_batch)} relationships to database")
            
            # Insert all relationships from this batch
            for rel_data in relationships_batch:
                db_relationship = Relationships(**rel_data)
                session.add(db_relationship)
            
            session.commit()
            logger.debug(f"Relationships batch saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving relationships batch: {e}")
            session.rollback()
            raise
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """
        Check if database is accessible and healthy.
        
        Returns:
            True if database is healthy, False otherwise
        """
        try:
            session = self.get_session()
            # Try a simple query
            session.execute(text("SELECT 1"))
            session.close()
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False