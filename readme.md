# Bellingcat Article Scraper

A Python application that scrapes articles from Bellingcat's website, processes them with vector embeddings, extracts relationships using LLMs, and provides semantic search capabilities.

## Features

- Scrapes articles from Bellingcat's API and converts to markdown
- Stores articles in PostgreSQL with pgvector extension
- Generates vector embeddings using Ollama (nomic-embed-text model)
- Extracts entity relationships using OpenAI structured outputs  --> This does not work very well there are a lot of formatting shortfalls from the API - I really don't want to use LangChain because it is bloated but I might have to see if this improves reliability. I am not sure if just using a chat completion with a json prompt will improve it. I could also assess against different models that notionally excel at toolcalling.
- Provides semantic search via pgvector
- Interactive dashboard using Gradio

## Requirements

- Python 3.7+
- PostgreSQL with pgvector extension
- Ollama with nomic-embed-text model
- OpenAI API key (for relationship extraction)

## Installation

1. Clone the repository and install dependencies:
   ```bash
   git clone <repository-url>
   cd bellingcat
   pip install -r requirements.txt
   ```

2. Configure environment variables in `.env`:
   ```bash
   # Database
   DB_USER=postgres
   DB_PASSWORD=postgres
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=bellingcat

   # API endpoints
   API_URL=https://www.bellingcat.com/wp-json/facetwp/v1/refresh
   BASE_URL=https://www.bellingcat.com
   PAYLOAD_TEMPLATE_PATH=payload.json

   # API keys
   OPENAI_API_KEY=your_openai_api_key
   OPENROUTER_API_KEY=your_openrouter_api_key
   ```

3. Start Ollama and pull the embedding model:
   ```bash
   ollama pull nomic-embed-text:latest
   ```

## Usage

### Basic Operations

```bash
# Scrape and store articles
python main.py --pages 100

# Reset database
python main.py --reset

# Generate embeddings
python main.py --embeddings

# List stored articles
python main.py --list
```

### Dashboard

```bash
python dashboard.py
```

### Relationship Extraction

```bash
python rem.py
```

## Project Structure

- [`main.py`](main.py) - CLI entry point
- [`scraper.py`](scraper.py) - Article scraping functionality
- [`db.py`](db.py) - Database models and connections
- [`embeddings.py`](embeddings.py) - Vector embedding generation and search
- [`rem.py`](rem.py) - Relationship extraction using LLMs
- [`utils.py`](utils.py) - Database utilities
- [`dashboard.py`](dashboard.py) - Gradio web interface for chat against the vector store
- [`payload.json`](payload.json) - API request template

## TODO: Maintainability Improvements

### Project Structure
1. **Reorganize project into proper modules** - Create clear separation of concerns
   - `config/` - Centralized configuration and environment management
   - `models/` - Database models and Pydantic schemas  
   - `services/` - Business logic layer (scraping, embeddings, relationships)
   - `clients/` - External API clients (OpenAI, Ollama, Bellingcat)
   - `database/` - Database utilities, migrations, and session management

2. **Extract monolithic modules** - Break down oversized files
   - Move Pydantic models from [`rem.py`](rem.py:21-83) to `models/entities.py`
   - Extract [`get_relationships()`](rem.py:114) to `clients/llm_client.py`
   - Move database setup functions from [`db.py`](db.py:81-143) to `database/migrations.py`
   - Extract [`configure_logging()`](main.py:10) to `config/logging.py`

### Other TODO:
3. **Create centralized configuration module** - Consolidate environment variable loading and validation
4. ~~**Fix vector dimension mismatch** - Correct embedding dimension from 768 to actual model dimensions~~
5. **Standardize error handling** - Implement consistent error handling patterns across all modules
6. **Add comprehensive logging configuration** - Create unified logging setup with proper levels and formatting
7. **Create database session context manager** - Eliminate repetitive session management code
8. **Extract constants to configuration** - Move magic numbers (chunk sizes, overlaps, etc.) to config
9. **Implement proper dependency injection** - Reduce tight coupling between modules
10. **Add input validation** - Validate user inputs and environment variables at startup
11. **Separate data access from business logic** - Create repository pattern for database operations
12. ~~**Clean up unused dependencies** - Remove unused packages from requirements.txt (neomodel, neo4j, pandas, langextract, langchain)~~
13. **Optimize database queries** - Add indexes and optimize relationship queries (Haha)
14. **Add comprehensive unit tests** - Improve test coverage across all modules
15. **Implement retry mechanisms** - Add retry logic for API calls and database operations
16. **Add configuration validation** - Validate environment variables and API connectivity on startup
17. **Create proper CLI help documentation** - Improve argument parsing with better help text
18. **Implement graceful shutdown handling** - Add signal handlers for clean application shutdown