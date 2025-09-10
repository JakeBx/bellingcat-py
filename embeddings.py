import logging
import tiktoken
import numpy as np
import ollama
from typing import List, Dict, Tuple
from tqdm import tqdm
from db import get_session, Article, Embedding
from sqlalchemy import select
from sqlalchemy.orm import Session
# from pgvector import select

# Get logger
logger = logging.getLogger(__name__)

# Use cl100k_base tokenizer which is used by text-embedding-ada-002
TOKENIZER = tiktoken.get_encoding("cl100k_base")
EMBEDDING_MODEL = "nomic-embed-text:latest"
MAX_TOKENS_PER_CHUNK = 1000
OVERLAP_TOKENS = 200


def count_tokens(text: str) -> int:
    """
    Count the number of tokens in a text string.
    
    Args:
        text: The text to count tokens for
        
    Returns:
        Number of tokens
    """
    return len(TOKENIZER.encode(text))


def split_text_into_chunks(text: str) -> List[str]:
    """
    Split text into chunks of approximately MAX_TOKENS_PER_CHUNK tokens with OVERLAP_TOKENS overlap.
    
    Args:
        text: The text to split
        
    Returns:
        List of text chunks
    """
    tokens = TOKENIZER.encode(text)
    chunks = []
    
    i = 0
    while i < len(tokens):
        # Get chunk of tokens
        chunk_end = min(i + MAX_TOKENS_PER_CHUNK, len(tokens))
        chunk_tokens = tokens[i:chunk_end]
        
        # Convert tokens back to text
        chunk_text = TOKENIZER.decode(chunk_tokens)
        chunks.append(chunk_text)
        
        # Move to next chunk with overlap
        i += MAX_TOKENS_PER_CHUNK - OVERLAP_TOKENS
        
        # If we're near the end and the remaining tokens are less than the overlap,
        # we've effectively covered all content
        if i >= len(tokens) - OVERLAP_TOKENS:
            break
    
    logger.info(f"Split text into {len(chunks)} chunks")
    return chunks


def generate_embedding(text: str) -> List[float]:
    """
    Generate an embedding for a text string using Ollama with nomic-embedding-text model.
    
    Args:
        text: The text to generate an embedding for
        
    Returns:
        Embedding vector
    """
    try:
        response = ollama.embeddings(
            model=EMBEDDING_MODEL,
            prompt=text
        )
        embedding = response['embedding']
        return embedding
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        raise


def process_article(article: Article) -> List[Dict]:
    """
    Process an article by splitting it into chunks and generating embeddings.
    
    Args:
        article: The Article object to process
        
    Returns:
        List of dictionaries with chunk information
    """
    logger.info(f"Processing article: {article.url}")
    
    # Split article content into chunks
    chunks = split_text_into_chunks(article.content)
    
    # Generate embeddings for each chunk
    chunk_data = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Generating embedding for chunk {i+1}/{len(chunks)}")
        embedding = generate_embedding(chunk)
        
        chunk_data.append({
            "url": article.url,
            "chunk_index": i,
            "content": chunk,
            "embedding": embedding
        })
    
    return chunk_data


def save_embeddings(chunk_data: List[Dict], session: Session):
    """
    Save embeddings to the database.
    
    Args:
        chunk_data: List of dictionaries with chunk information
        session: Database session
    """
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


def process_all_articles():
    """
    Process all articles in the database by generating embeddings for each.
    """
    session = get_session()
    try:
        # Get all articles
        articles = session.query(Article).all()
        logger.info(f"Found {len(articles)} articles to process")
        
        # Process each article with progress bar
        for article in tqdm(articles, desc="Processing articles", unit="article"):
            # Check if article already has embeddings
            existing_embeddings = session.query(Embedding).filter_by(url=article.url).first()
            if existing_embeddings:
                logger.info(f"Article {article.url} already has embeddings, skipping")
                continue
                
            # Process article
            chunk_data = process_article(article)
            
            # Save embeddings
            save_embeddings(chunk_data, session)
            
        logger.info("All articles processed successfully")
        
    except Exception as e:
        logger.error(f"Error processing articles: {e}")
        raise
    finally:
        session.close()


def search_similar_content(query: str, limit: int = 5) -> List[Tuple[str, str, float]]:
    """
    Search for content similar to the query.

    Args:
        query: The query text
        limit: Maximum number of results to return

    Returns:
        List of tuples with (url, content, similarity)
    """
    # Generate embedding for the query
    query_embedding = generate_embedding(query)

    session = get_session()
    try:
        # Search for similar content using cosine similarity
        # Note: This requires the pgvector extension to be enabled
        stmt = select(Embedding, Embedding.embedding.cosine_distance(query_embedding).label('distance')).order_by(Embedding.embedding.cosine_distance(query_embedding)).limit(limit)
        results = session.execute(stmt).all()

        # Cosine distance: 0 = identical, 2 = opposite
        # Convert to similarity: 1 - (distance / 2)
        return [(row.Embedding.url, row.Embedding.content, 1 - (row.distance / 2)) for row in results]

    except Exception as e:
        logger.error(f"Error searching for similar content: {e}")
        raise
    finally:
        session.close()