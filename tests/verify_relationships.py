#!/usr/bin/env python3
"""
Verify that relationships were stored in the database.
"""

from db import get_session, Relationships

def verify_relationships():
    """Check how many relationships were stored in the database."""
    session = get_session()
    
    try:
        # Count total relationships
        total_count = session.query(Relationships).count()
        print(f"Total relationships stored: {total_count}")
        
        # Show first 5 relationships as examples
        if total_count > 0:
            print("\nFirst 5 relationships:")
            relationships = session.query(Relationships).limit(5).all()
            for rel in relationships:
                print(f"- {rel.source_name} ({rel.source_type}) --{rel.relationship}--> {rel.target_name} ({rel.target_type})")
        else:
            print("No relationships found in database.")
            
    except Exception as e:
        print(f"Error querying relationships: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    verify_relationships()