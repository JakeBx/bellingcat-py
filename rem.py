import json
import os
from typing import List, Literal, Optional
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from time import sleep

from pydantic import BaseModel, Field, conlist
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

# Import database components
from db import get_session, Article, Relationships, get_articles_without_relationships

# Load environment variables from .env file
load_dotenv()


class Person(BaseModel):
    """An entity representing a person."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the person.")
    name: str = Field(description="The full name of the person.")
    aliases: Optional[List[str]] = Field(None, description="Known aliases or alternative names for the person.")
    date_of_birth: Optional[str] = Field(None, description="The person's date of birth in YYYY-MM-DD format.")
    gender: Optional[str] = Field(None, description="The person's gender.")
    nationality: Optional[str] = Field(None, description="The person's nationality.")


class Location(BaseModel):
    """An entity representing a geographical location."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the location.")
    name: str = Field(description="The name of the location (e.g., city, country, address, specific building).")
    coordinates: Optional[dict] = Field(None, description="Geographical coordinates of the location (latitude, longitude).")
    type: Optional[Literal["city", "country", "building", "address", "state", "region", "military base", "POI", "border crossing", "facility"]] = Field(None, description="The type of location.")


class Organization(BaseModel):
    """An entity representing an organization."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the organization.")
    name: str = Field(description="The name of the organization.")
    aliases: Optional[List[str]] = Field(None, description="Known aliases or alternative names for the organization.")
    type: Optional[Literal["company", "university", "government agency", "non profit", "startup", "military unit", "media outlet", "paramilitary group", "terrorist group", "political party"]] = Field(None, description="The type of organization.")
    industry: Optional[str] = Field(None, description="The industry or sector the organization operates in.")


class Event(BaseModel):
    """An entity representing an incident or occurrence."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the event.")
    name: str = Field(description="A descriptive name for the event.")
    type: Literal["attack", "protest", "meeting", "discovery", "incident", "statement", "deployment", "activity"] = Field(description="The type of event.")
    date: str = Field(description="The date and time of the event in ISO 8601 format.")
    location: Optional[str] = Field(None, description="The ID of the location where the event occurred.")
    description: Optional[str] = Field(None, description="A brief description of the event.")


class Document(BaseModel):
    """An entity representing a piece of evidence or report."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the document.")
    title: str = Field(description="The title or name of the document.")
    type: Literal["report", "social media post", "image", "video", "news article", "forum post", "manifesto", "satellite imagery", "map"] = Field(description="The type of document.")
    url: Optional[str] = Field(None, description="URL to the document, if available.")
    date_published: Optional[str] = Field(None, description="The date and time the document was published or created.")
    author: Optional[str] = Field(None, description="The author or creator of the document.")


class Object(BaseModel):
    """An entity representing a physical item."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the object.")
    name: str = Field(description="The name or description of the object.")
    type: Literal["vehicle", "weapon", "building", "equipment", "uniform", "flag", "ammunition"] = Field(description="The type of object.")
    serial_number: Optional[str] = Field(None, description="Serial number or other unique identifier for the object.")
    manufacturer: Optional[str] = Field(None, description="The manufacturer of the object.")


class SocialMediaAccount(BaseModel):
    """An entity representing a social media account."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for the social media account.")
    username: str = Field(description="The username or handle of the account.")
    platform: Literal["Twitter", "Facebook", "Telegram", "Instagram", "YouTube", "VK", "Reddit", "TikTok", "X"] = Field(description="The social media platform.")
    url: Optional[str] = Field(None, description="URL to the social media profile.")


class SourceTarget(BaseModel):
    """A simplified model for a source or target in a relationship."""
    id: str = Field(description="The unique identifier of the entity.")
    type: Literal["person", "organization", "location", "event", "document", "object", "social media account"] = Field(description="The type of the entity.")
    name: str = Field(description="The name of the entity.")


class Relationship(BaseModel):
    """A relationship between two entities."""
    id: str = Field(default_factory=lambda: str(uuid4()), description="A unique identifier for this specific relationship.")
    type: Literal[
        "associated with", "reported by", "member of", "commander of", "led by", "operating in",
        "present in", "produced by", "manufactured by", "published by", "owned by", "used by",
        "operated by", "identified in", "located at", "linked to", "funded by", "victim of",
        "perpetrator of", "targeted by", "witnessed", "disseminated by", "administered by",
        "involved in", "responsible for", "travelled to", "communicated with", "posted content on",
        "pictured with", "geolocated to"
    ] = Field(description="The type of relationship.")
    source: SourceTarget = Field(description="The source entity of the relationship.")
    target: SourceTarget = Field(description="The target entity of the relationship.")
    properties: dict = Field(default_factory=dict, description="Additional properties describing the relationship.")


class InvestigationReport(BaseModel):
    """The complete schema for an open-source investigation report."""
    relationships: Optional[conlist(Relationship, min_length=1)] = Field(None, description="An array of relationship objects.")
    # entities: ExtractedEntities = Field(description="A collection of all unique entities referenced in the relationships.")


def get_relationships(input_text: str) -> List[Relationship]:
    """
    Extract relationships from input text using OpenAI structured outputs.
    
    Args:
        input_text: The text to extract relationships from
        
    Returns:
        List of Relationship objects extracted from the text
    """
    # 1. Generate JSON schema from Pydantic model for structured output
    schema = InvestigationReport.model_json_schema()
    
    # 2. Provide a few-shot example. This is crucial for guiding the LLM
    # to understand the complex schema and extraction task.
    example_text = "The article 'Disinformation in the Digital Age' (published by Bellingcat) reported that an individual named 'Ivan Ivanov' used the social media account @ivan_osint on Twitter to post a video from a military base near the city of Rostov. The video showed a T-72 tank manufactured by Uralvagonzavod."

    # NOTE: The example output is pre-computed for demonstration purposes.
    example_output = {
        "relationships": [
            {"id": "rel-1", "type": "published by", "source": {"id": "doc-1", "type": "document", "name": "Disinformation in the Digital Age"}, "target": {"id": "org-1", "type": "organization", "name": "Bellingcat"}, "properties": {}},
            {"id": "rel-2", "type": "reported by", "source": {"id": "org-1", "type": "organization", "name": "Bellingcat"}, "target": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"}, "properties": {}},
            {"id": "rel-3", "type": "posted content on", "source": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"}, "target": {"id": "soc-1", "type": "social media account", "name": "@ivan_osint"}, "properties": {}},
            {"id": "rel-4", "type": "used by", "source": {"id": "soc-1", "type": "social media account", "name": "@ivan_osint"}, "target": {"id": "person-1", "type": "person", "name": "Ivan Ivanov"}, "properties": {}},
            {"id": "rel-5", "type": "present in", "source": {"id": "obj-1", "type": "object", "name": "T-72 tank"}, "target": {"id": "loc-1", "type": "location", "name": "military base"}, "properties": {}},
            {"id": "rel-6", "type": "geolocated to", "source": {"id": "event-1", "type": "event", "name": "video posting"}, "target": {"id": "loc-2", "type": "location", "name": "Rostov"}, "properties": {}},
            {"id": "rel-7", "type": "manufactured by", "source": {"id": "obj-1", "type": "object", "name": "T-72 tank"}, "target": {"id": "org-2", "type": "organization", "name": "Uralvagonzavod"}, "properties": {}}
        ]
    }

    # 3. Setup OpenAI client for OpenRouter
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ.get("OPENROUTER_API_KEY", ""),
    )

    # 4. Create the prompt for structured output
    prompt = f"""Extract all entities (people, organizations, locations, documents, social media accounts, objects, and events) and their relationships from the text, as they pertain to open-source investigations. For each extracted relationship, identify the source and target entities and the relationship type from the allowed list.

Example:

Text: {example_text}

Output: {json.dumps(example_output, indent=2)}

Now, extract from the following text:

Text: {input_text}"""
    
    try:
        # 5. Make the API call with structured output
        response = client.chat.completions.create(
            model="google/gemini-2.0-flash-001",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert at extracting structured information from text for open-source investigations. Extract entities and relationships according to the provided schema."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "investigation_report",
                    "schema": schema,
                    "strict": True
                }
            },
            temperature=0.1,
            max_tokens=4000
        )
        
        # 6. Parse the structured response directly to Pydantic model
        response_content = response.choices[0].message.content
        json_data = json.loads(response_content)
        result = InvestigationReport.model_validate(json_data)
        
        # 7. Return the relationships list, or empty list if none found
        return result.relationships or []
        
    except Exception as e:
        print(f"Error during API call or processing: {e}")
        if hasattr(e, 'response'):
            print(f"Response details: {e.response}")
        return []


def process_article(article_url: str, article_content: str) -> List[dict]:
    """
    Process a single article and extract relationships.
    
    Args:
        article_url: The URL of the article
        article_content: The content of the article
        
    Returns:
        List of relationship dictionaries to be inserted into database
    """
    try:
        # Extract relationships from article content
        relationships = get_relationships(article_content)
        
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
        
        return db_relationships
        
    except Exception as e:
        print(f"Error processing article {article_url}: {e}")
        return []


def save_relationships_batch(relationships_batch: List[dict]):
    """
    Save a batch of relationships to the database.
    
    Args:
        relationships_batch: List of relationship dictionaries to save
    """
    if not relationships_batch:
        return
        
    session = get_session()
    try:
        # Insert all relationships from this batch
        for rel_data in relationships_batch:
            db_relationship = Relationships(**rel_data)
            session.add(db_relationship)
        
        session.commit()
        
    except Exception as e:
        print(f"Error saving relationships batch: {e}")
        session.rollback()
        
    finally:
        session.close()


def rem(limit: int = None, max_workers: int = 10):
    """
    Process articles from the database and extract relationships using multithreading.
    
    Args:
        limit: Maximum number of articles to process. If None, processes all articles.
        max_workers: Maximum number of concurrent threads (default: 50)
    """
    session = get_session()
    
    try:
        # # Get articles from database
        # query = session.query(Article)
        # if limit:
        #     query = query.limit(limit)
        # articles = query.all()
        articles = get_articles_without_relationships()
        
        print(f"Processing {len(articles)} articles with {max_workers} concurrent threads...")
        
        # Create a thread-safe progress bar
        progress_bar = tqdm(total=len(articles), desc="Extracting relationships")
        progress_lock = threading.Lock()
        
        # Function to update progress safely
        def update_progress():
            with progress_lock:
                progress_bar.update(1)
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all articles for processing
            future_to_article = {
                executor.submit(process_article, article.url, article.content): article
                for article in articles
            }
            
            # Process completed futures and save results
            for future in as_completed(future_to_article):
                article = future_to_article[future]
                try:
                    # Get the relationships from the completed future
                    relationships_batch = future.result()
                    
                    # Save relationships to database
                    if relationships_batch:
                        save_relationships_batch(relationships_batch)
                    
                    # Update progress
                    update_progress()
                    
                except Exception as e:
                    print(f"Error processing article {article.url}: {e}")
                    update_progress()
                    continue
        
        progress_bar.close()
        print("Relationship extraction completed!")
        
    except Exception as e:
        print(f"Error in rem function: {e}")
        
    finally:
        session.close()


def test_rem():
    """
    Test the rem function on the first 10 articles.
    """
    from db import init_db
    
    # Initialize database to ensure tables exist
    print("Initializing database...")
    init_db()
    
    # Test rem function on first 10 articles
    print("Testing rem function on first 10 articles...")
    rem(limit=10)


if __name__ == "__main__":
    # Uncomment the line below to test the rem function on first 10 articles
    # test_rem()
    
    # Run the original main function
    rem()