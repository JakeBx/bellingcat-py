"""
SQLAlchemy database models for the Bellingcat Python project.
"""
from sqlalchemy import Column, String, Text, Integer, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship as db_relationship
from pgvector.sqlalchemy import Vector

# Create base class for declarative models
Base = declarative_base()


class Article(Base):
    """Article model representing scraped Bellingcat articles."""
    __tablename__ = "articles"

    url = Column(String(500), primary_key=True)
    content = Column(Text, nullable=False)
    embeddings = db_relationship("Embedding", back_populates="article", cascade="all, delete-orphan")
    relationships = db_relationship("Relationships", back_populates="article", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Article(url='{self.url}')>"


class Embedding(Base):
    """Embedding model representing text chunks and their vector embeddings."""
    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True)
    url = Column(String(500), ForeignKey("articles.url", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(768), nullable=False)  # nomic-embed-text uses 768 dimensions
    
    article = db_relationship("Article", back_populates="embeddings")
    
    def __repr__(self):
        return f"<Embedding(id={self.id}, url='{self.url}', chunk_index={self.chunk_index})>"


class Relationships(Base):
    """Relationships model representing extracted entity relationships."""
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True)
    article_url = Column(String(500), ForeignKey("articles.url", ondelete="CASCADE"), nullable=False)
    source_name = Column(String(500), nullable=False)
    source_type = Column(String(100), nullable=False)
    relationship = Column(String(100), nullable=False)
    target_name = Column(String(500), nullable=False)
    target_type = Column(String(100), nullable=False)
    properties = Column(Text, nullable=True)  # JSON string for additional properties
    
    # Add relationship to Article
    article = db_relationship("Article", back_populates="relationships")
    
    def __repr__(self):
        return f"<Relationships(id={self.id}, source_name='{self.source_name}', relationship='{self.relationship}', target_name='{self.target_name}')>"