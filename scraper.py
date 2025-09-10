import os
import json
import requests
from bs4 import BeautifulSoup
from html2markdown import convert
from dotenv import load_dotenv
from typing import List, Set, Dict, Any
import logging

# Get logger
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# API configuration
API_URL = os.getenv("API_URL")
BASE_URL = os.getenv("BASE_URL")
PAYLOAD_TEMPLATE_PATH = os.getenv("PAYLOAD_TEMPLATE_PATH")


def load_payload_template() -> Dict[str, Any]:
    """Load the payload template from the JSON file."""
    try:
        with open(PAYLOAD_TEMPLATE_PATH, "r") as f:
            # Read the first line which contains the payload template
            payload_template = f.readline().strip()
            # Remove the line number prefix if it exists
            if " | " in payload_template:
                payload_template = payload_template.split(" | ", 1)[1]
            return json.loads(payload_template)
    except Exception as e:
        logger.error(f"Error loading payload template: {e}")
        raise


def fetch_articles_links(num_pages: int = 100) -> Set[str]:
    """
    Fetch article links from Bellingcat API.
    
    Args:
        num_pages: Number of pages to fetch
        
    Returns:
        Set of deduplicated article URLs
    """
    article_links = set()
    payload_template = load_payload_template()
    
    for page in range(0, num_pages):
        try:
            # Replace the page number in the payload
            payload = json.loads(json.dumps(payload_template).replace('<<idx>>', str(page)))
            
            # Make the POST request
            logger.info(f"Fetching page {page}/{num_pages}")
            response = requests.post(API_URL, json=payload)
            response.raise_for_status()
            
            # Parse the response
            data = response.json()
            html_content = data.get("template", "")
            
            # Extract links using BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")
            links = soup.find_all("a", href=True)
            
            # Filter and add links to the set
            for link in links:
                href = link["href"]
                if href.startswith("https://www.bellingcat.com/news/"):
                    article_links.add(href)
                    
            logger.info(f"Found {len(article_links)} unique article links so far")
            
        except Exception as e:
            logger.error(f"Error fetching page {page}: {e}")
    
    return article_links


def fetch_article_content(url: str) -> str:
    """
    Fetch and convert article content to markdown.
    
    Args:
        url: URL of the article
        
    Returns:
        Markdown content of the article
    """
    try:
        logger.info(f"Fetching article: {url}")
        response = requests.get(url)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Find the main article content
        article_content = soup.find('div', class_="singular__content")
        if not article_content:
            logger.warning(f"Could not find article content for {url}")
            return ""
        
        # Convert to markdown
        markdown_content = convert(str(article_content))
        return markdown_content
        
    except Exception as e:
        logger.error(f"Error fetching article {url}: {e}")
        return ""


def fetch_all_articles(num_pages: int = 100) -> List[Dict[str, str]]:
    """
    Fetch all articles and their content.
    
    Args:
        num_pages: Number of pages to fetch
        
    Returns:
        List of dictionaries with URL and content
    """
    # Get all article links
    article_links = fetch_articles_links(num_pages)
    logger.info(f"Found {len(article_links)} unique article links")
    
    # Fetch content for each article
    articles = []
    for url in article_links:
        content = fetch_article_content(url)
        if content:
            articles.append({
                "url": url,
                "content": content
            })
    
    logger.info(f"Successfully fetched {len(articles)} articles")
    return articles