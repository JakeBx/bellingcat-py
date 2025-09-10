#!/usr/bin/env python3
"""
Check what articles exist in the database.
"""

from db import get_session, Article

def check_articles():
    """Check how many articles are in the database."""
    session = get_session()
    
    try:
        # Count total articles
        total_count = session.query(Article).count()
        print(f"Total articles in database: {total_count}")
        
        # Show first 3 articles as examples
        if total_count > 0:
            print("\nFirst 3 articles:")
            articles = session.query(Article).limit(3).all()
            for article in articles:
                print(f"- URL: {article.url}")
                print(f"  Content length: {len(article.content)} characters")
                print()
        else:
            print("No articles found in database.")
            print("You may need to run the scraper or import articles first.")
            
    except Exception as e:
        print(f"Error querying articles: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    check_articles()