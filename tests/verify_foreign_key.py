#!/usr/bin/env python3
"""
Verify the foreign key relationship between Articles and Relationships.
"""

from db import get_session, Article, Relationships

def verify_foreign_key():
    """Test the foreign key relationship."""
    session = get_session()
    
    try:
        # Get an article and its relationships
        article = session.query(Article).first()
        if article:
            print(f"Article URL: {article.url}")
            print(f"Article content length: {len(article.content)} characters")
            
            # Access relationships through the foreign key relationship
            relationships = session.query(Relationships).filter_by(article_url=article.url).all()
            print(f"Relationships for this article: {len(relationships)}")
            
            # Also test the SQLAlchemy relationship
            if hasattr(article, 'relationships'):
                related_count = len(article.relationships)
                print(f"Relationships via SQLAlchemy relationship: {related_count}")
            
            print("\nFirst 2 relationships:")
            for rel in relationships[:2]:
                print(f"- {rel.source_name} --{rel.relationship}--> {rel.target_name}")
                print(f"  Properties type: {type(rel.properties)}")
                
        else:
            print("No articles found.")
            
    finally:
        session.close()

if __name__ == "__main__":
    verify_foreign_key()