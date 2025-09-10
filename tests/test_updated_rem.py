#!/usr/bin/env python3
"""
Test script for the updated rem function with URL foreign key and JSON properties.
"""

from db import drop_and_recreate_tables, get_session, Relationships
from rem import rem

def test_updated_implementation():
    """Test the updated rem function with new schema."""
    
    # Recreate tables with new schema
    print("Recreating database tables with updated schema...")
    drop_and_recreate_tables()
    
    # Test rem function on first 5 articles (smaller number for quicker test)
    print("Testing updated rem function on first 5 articles...")
    rem(limit=5)
    
    # Verify the relationships were stored with article URLs and JSON properties
    session = get_session()
    try:
        relationships = session.query(Relationships).limit(3).all()
        print(f"\nSample relationships with article URLs:")
        for rel in relationships:
            print(f"- Article: {rel.article_url}")
            print(f"  {rel.source_name} ({rel.source_type}) --{rel.relationship}--> {rel.target_name} ({rel.target_type})")
            print(f"  Properties: {rel.properties}")
            print()
    finally:
        session.close()

if __name__ == "__main__":
    test_updated_implementation()