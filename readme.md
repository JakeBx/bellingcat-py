# Bellingcat Python Project

This project scrapes articles from Bellingcat and processes them for analysis.

This project serves is a reference for comparison to the n8n implementation at <<TODO: link>>

## This project does the following:

- **Article Scraping**: Automated scraping from Bellingcat website
- **Vector Embeddings**: Semantic search using Ollama embeddings
- **Relationship Extraction**: Entity relationship extraction using LLM
- **Interactive Dashboard**: Smolagents-powered search interface
- **Vizulization**: A article datamap and Sub-topic relationship maps (TODO)

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Environment variables** - Create `.env` file:
```env
# Database configuration
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=5432
DB_NAME=your_db_name

# Bellingcat, in base of project
PAYLOAD_TEMPLATE_PATH=./payload.json

# OpenRouter configuration
OPENROUTER_API_KEY=your_openrouter_key
```

3. **Initialize database:**
```bash
python main.py operation=reset
```

## Basic Operation

```bash
# Scrape articles (default: 100 pages)
python main.py operation=scrape

# Scrape specific number of pages
python main.py operation=scrape pages=50

# Generate embeddings for all articles
python main.py operation=embeddings

# Extract relationships
python main.py operation=rem

# List all articles
python main.py operation=list

# Check system health
python main.py operation=health

# Get statistics
python main.py operation=stats
```

## Advanced Configuration

```bash
# Extract relationships with custom workers
python main.py operation=rem max_workers=20

# Use different model for REM
python main.py operation=rem rem.model="anthropic/claude-3-haiku"

# Adjust embedding parameters
python main.py operation=embeddings embedding.max_tokens_per_chunk=500

# Enable debug logging
python main.py operation=scrape logging.level=DEBUG
```

### Dashboard

Launch the interactive dashboard for agentic semantic search:

```bash
# Default port 7861
python dashboard.py

# Custom port
python dashboard.py dashboard.server_port=8080
```

## Database

Example dev database deplpoyment can be found at <<TODO>>

The project uses PostgreSQL with pgvector extension:

- **`articles`** - Scraped article content
- **`embeddings`** - Vector embeddings for semantic search  
- **`relationships`** - Extracted entity relationships

## Configuration

All configuration is managed through Hydra. The main config file is `config/config.yaml` with sections for:

- **database** - PostgreSQL connection settings
- **embedding** - Ollama model and chunking parameters
- **scraping** - Bellingcat API settings
- **rem** - Relationship extraction model settings
- **dashboard** - UI configuration
- **clients** - External API credentials


### Testing

```bash
# Test specific service
python main.py operation=test_rem sample_text="Test relationship extraction"
```

## Troubleshooting

### Health Checks

```bash
# Check overall system health
python main.py operation=health
```

## Dependencies

- **PostgreSQL** with pgvector extension
- **Ollama** for local embeddings
- **Python 3.8+** with packages from requirements.txt
- **OpenRouter API** key for relationship extraction


## TODO (but probably won't)

- Do some viz --> datamap + topic entity graphs perhaps (might just make another project)
- The arctcle is writting in html not markdown - probably want to fix this...
- The REM is fragile, will need to be more robust. This is threaded because it is also slow, but this implementation I think needs more TLC.
- Scraping is pretty slow and may benefit from threading / multiprocessing. I would probably consider MP on the config using joblib to scale reliably.
- Orchestration for execution and scheduling (e.g., Argo WF). Probably won't do this though.
- May need to implement better connection handling for model calls and scraping such as retries. Probably won't do this though.
