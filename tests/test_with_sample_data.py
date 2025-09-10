#!/usr/bin/env python3
"""
Test the updated rem function with sample article data.
"""

from db import get_session, Article, Relationships, init_db
from rem import rem

def add_sample_articles():
    """Add sample articles to test the rem function."""
    session = get_session()
    
    try:
        # Sample article data
        sample_articles = [
            {
                "url": "https://example.com/article1",
                "content": "The article 'Disinformation in the Digital Age' (published by Bellingcat) reported that an individual named 'Ivan Ivanov' used the social media account @ivan_osint on Twitter to post a video from a military base near the city of Rostov. The video showed a T-72 tank manufactured by Uralvagonzavod."
            },
            {
                "url": "https://example.com/article2", 
                "content": "The report from the Institute for the Study of War detailed that Colonel Petro Kovalev, a commander of the 10th Guards Armoured Division, was responsible for the 'Zaporizhzhia Operation' in October 2024. The operation was launched from a facility near Donetsk. Colonel Kovalev was pictured with General Anatoly Fedorov, who is linked to the Wagner Group."
            }
        ]
        
        for article_data in sample_articles:
            article = Article(
                url=article_data["url"],
                content=article_data["content"]
            )
            session.add(article)
        
        session.commit()
        print(f"Added {len(sample_articles)} sample articles to database.")
        
    except Exception as e:
        print(f"Error adding sample articles: {e}")
        session.rollback()
    finally:
        session.close()

def test_updated_rem():
    """Test the updated rem function."""
    
    # Initialize database
    print("Initializing database...")
    init_db()
    
    # Add sample articles
    add_sample_articles()
    
    # Test rem function
    print("\nTesting updated rem function...")
    rem(limit=2)
    
    # Verify results
    session = get_session()
    try:
        relationships = session.query(Relationships).all()
        print(f"\nTotal relationships extracted: {len(relationships)}")
        
        print("\nSample relationships with article URLs and JSON properties:")
        for rel in relationships[:3]:  # Show first 3
            print(f"- Article URL: {rel.article_url}")
            print(f"  {rel.source_name} ({rel.source_type}) --{rel.relationship}--> {rel.target_name} ({rel.target_type})")
            print(f"  Properties (JSON): {rel.properties}")
            print()
            
    finally:
        session.close()

if __name__ == "__main__":
    test_updated_rem()