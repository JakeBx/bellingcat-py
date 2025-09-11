"""
Bellingcat API client for article scraping.
"""
import json
import logging
from typing import List, Set, Dict, Any

import requests
from bs4 import BeautifulSoup
from html2markdown import convert
from config.hydra_config import ScrapingConfig

logger = logging.getLogger(__name__)


class BellingcatClient:
    """Client for interacting with Bellingcat's API and scraping articles."""
    
    def __init__(self, config: ScrapingConfig):
        """
        Initialize the Bellingcat client.
        
        Args:
            config: Scraping configuration
        """
        self.config = config
        self.api_url = config.api_url
        self.base_url = config.base_url
        self.payload_template_path = config.payload_template_path
        logger.info(f"Initialized Bellingcat client with API URL: {self.api_url}")
    
    def load_payload_template(self) -> Dict[str, Any]:
        """
        Load the payload template from the JSON file.
        
        Returns:
            Payload template as dictionary
            
        Raises:
            Exception: If template loading fails
        """
        try:
            with open(self.payload_template_path, "r") as f:
                # Read the first line which contains the payload template
                payload_template = f.readline().strip()
                # Remove the line number prefix if it exists
                if " | " in payload_template:
                    payload_template = payload_template.split(" | ", 1)[1]
                return json.loads(payload_template)
        except Exception as e:
            logger.error(f"Error loading payload template: {e}")
            raise
    
    def fetch_articles_links(self, num_pages: int = 100) -> Set[str]:
        """
        Fetch article links from Bellingcat API.
        
        Args:
            num_pages: Number of pages to fetch
            
        Returns:
            Set of deduplicated article URLs
            
        Raises:
            Exception: If API requests fail
        """
        article_links = set()
        payload_template = self.load_payload_template()
        
        logger.info(f"Fetching article links from {num_pages} pages")
        
        for page in range(0, num_pages):
            try:
                # Replace the page number in the payload
                payload = json.loads(json.dumps(payload_template).replace('<<idx>>', str(page)))
                
                # Make the POST request
                logger.debug(f"Fetching page {page}/{num_pages}")
                response = requests.post(self.api_url, json=payload)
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
                        
                if page % 10 == 0:
                    logger.info(f"Found {len(article_links)} unique article links so far")
                    
            except Exception as e:
                logger.error(f"Error fetching page {page}: {e}")
                # Continue with next page instead of failing completely
                continue
        
        logger.info(f"Total unique article links found: {len(article_links)}")
        return article_links
    
    def fetch_article_content(self, url: str) -> str:
        """
        Fetch and convert article content to markdown.
        
        Args:
            url: URL of the article
            
        Returns:
            Markdown content of the article
            
        Raises:
            Exception: If article fetching fails
        """
        try:
            logger.debug(f"Fetching article: {url}")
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
            logger.debug(f"Converted article to {len(markdown_content)} characters of markdown")
            return markdown_content
            
        except Exception as e:
            logger.error(f"Error fetching article {url}: {e}")
            raise
    
    def fetch_all_articles(self, num_pages: int = None) -> List[Dict[str, str]]:
        """
        Fetch all articles and their content.
        
        Args:
            num_pages: Number of pages to fetch (defaults to config default)
            
        Returns:
            List of dictionaries with URL and content
            
        Raises:
            Exception: If scraping fails
        """
        if num_pages is None:
            num_pages = self.config.default_pages
        
        # Get all article links
        article_links = self.fetch_articles_links(num_pages)
        logger.info(f"Found {len(article_links)} unique article links")
        
        # Fetch content for each article
        articles = []
        failed_count = 0
        
        for i, url in enumerate(article_links):
            try:
                content = self.fetch_article_content(url)
                if content:
                    articles.append({
                        "url": url,
                        "content": content
                    })
                else:
                    failed_count += 1
                    
                if (i + 1) % 10 == 0:
                    logger.info(f"Processed {i + 1}/{len(article_links)} articles")
                    
            except Exception as e:
                logger.error(f"Failed to fetch article {url}: {e}")
                failed_count += 1
                continue
        
        logger.info(f"Successfully fetched {len(articles)} articles, {failed_count} failed")
        return articles
    
    def health_check(self) -> bool:
        """
        Check if Bellingcat API is accessible.
        
        Returns:
            True if API is healthy, False otherwise
        """
        try:
            # Try to fetch just one page as a health check
            article_links = self.fetch_articles_links(num_pages=1)
            return len(article_links) > 0
            
        except Exception as e:
            logger.error(f"Bellingcat API health check failed: {e}")
            return False