import os
import logging
from sqlalchemy import create_engine, Column, String, Text, MetaData, Table, Integer, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship as db_relationship
from sqlalchemy.sql import text
from dotenv import load_dotenv
from pgvector.sqlalchemy import Vector

# Get logger
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Database configuration
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

# Create database URL
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create SQLAlchemy engine
engine = create_engine(DATABASE_URL)

# Create base class for declarative models
Base = declarative_base()

# Define Article model
class Article(Base):
    __tablename__ = "articles"

    url = Column(String(500), primary_key=True)
    content = Column(Text, nullable=False)
    embeddings = db_relationship("Embedding", back_populates="article", cascade="all, delete-orphan")
    relationships = db_relationship("Relationships", back_populates="article", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Article(url='{self.url}')>"

# Define Embedding model
class Embedding(Base):
    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True)
    url = Column(String(500), ForeignKey("articles.url", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(768), nullable=False)  # OpenAI embeddings are 1536 dimensions
    
    article = db_relationship("Article", back_populates="embeddings")
    
    def __repr__(self):
        return f"<Embedding(id={self.id}, url='{self.url}', chunk_index={self.chunk_index})>"

# Define Relationships model
class Relationships(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True)
    article_url = Column(String(500), ForeignKey("articles.url", ondelete="CASCADE"), nullable=False)
    source_name = Column(String(500), nullable=False)
    source_type = Column(String(100), nullable=False)
    relationship = Column(String(100), nullable=False)
    target_name = Column(String(500), nullable=False)
    target_type = Column(String(100), nullable=False)
    properties = Column(Text, nullable=True)  # Changed to Text to store JSON string
    
    # Add relationship to Article
    article = db_relationship("Article", back_populates="relationships")
    
    def __repr__(self):
        return f"<Relationships(id={self.id}, source_name='{self.source_name}', relationship='{self.relationship}', target_name='{self.target_name}')>"

# Create session factory
Session = sessionmaker(bind=engine)

def enable_pgvector():
    """Enable the pgvector extension in PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()

def create_vector_index():
    """Create an index on the embedding column for faster similarity searches."""
    with engine.connect() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS embeddings_embedding_idx ON embeddings USING ivfflat (embedding vector_l2_ops)"))
        conn.commit()

def init_db():
    """Initialize the database by creating all tables."""
    enable_pgvector()
    Base.metadata.create_all(engine)
    create_vector_index()

def drop_and_recreate_tables():
    """Drop all tables and recreate them empty."""
    Base.metadata.drop_all(engine)
    enable_pgvector()
    Base.metadata.create_all(engine)
    create_vector_index()

def reset_vector_index():
    """
    Reset only the vector index by dropping and recreating it.
    This is useful when you want to rebuild the index without affecting the data.
    """
    with engine.connect() as conn:
        # Drop the existing index if it exists
        conn.execute(text("DROP INDEX IF EXISTS embeddings_embedding_idx"))
        conn.commit()

        Embedding.__table__.drop(engine)

        
        logger.info("Vector index has been reset successfully")

def get_articles_without_relationships():
    """
    Get Article objects that don't have any relationships extracted yet.
    Returns articles whose URLs are not in the relationships table.
    """
    session = get_session()
    try:
        # Get subquery for article URLs that exist in relationships table
        relationships_urls = session.query(Relationships.article_url).subquery()
        
        # Query for articles whose URLs are not in the relationships table
        articles = session.query(Article).filter(
            ~Article.url.in_(session.query(relationships_urls.c.article_url))
        ).all()
        
        return articles
    finally:
        session.close()
        

def get_session():
    """Get a new database session."""
    return Session()
