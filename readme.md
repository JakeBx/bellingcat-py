# Bellingcat Corpus Analysis — Python Implementation

A production-oriented OSINT analysis pipeline built in Python, implementing large-scale corpus ingestion, vector embeddings, entity relationship extraction, and agentic semantic search over the Bellingcat article archive.

This project is one half of a deliberate **architectural comparison**: the same analysis pipeline is implemented in both Python (this repo) and n8n ([bellingcat-n8n](https://github.com/JakeBx/bellingcat-n8n)). The comparison is a practical guide to choosing between pro-code and low-code/no-code approaches for GenAI pipelines — covering trade-offs in flexibility, performance, maintainability, and accessibility.

---

## What this pipeline does

1. **Scrapes** the Bellingcat article archive via their FacetWP API — paginated, deduplicated, stored in PostgreSQL
2. **Embeds** articles using Ollama (local) — chunked, stored in PGVector for semantic search
3. **Extracts relationships** — LLM-powered entity relationship mapping (people, organisations, locations, events, weapons) stored in structured format
4. **Serves an agentic search dashboard** — smolagents-powered Gradio UI for natural language queries over the corpus

---

## Why two implementations?

The n8n and Python versions implement identical pipelines. The comparison surfaces real-world trade-offs that matter when advising teams on GenAI tooling choices:

| Dimension | Python (this repo) | n8n ([bellingcat-n8n](https://github.com/JakeBx/bellingcat-n8n)) |
|-----------|-------------------|-------|
| **Performance** | Optimisable — threading, multiprocessing, custom batching | Fixed execution model |
| **Flexibility** | Full Python ecosystem, arbitrary logic | Constrained to available nodes |
| **Accessibility** | Requires programming expertise | Accessible to non-engineers |
| **Debugging** | Full profiling and tracing | Visual debug, limited depth |
| **Deployment** | Docker, serverless, IaC | n8n platform dependency |
| **Prototyping speed** | Slower initial setup | Faster drag-and-drop iteration |

---

## Setup

**1. Install dependencies:**
```bash
pip install -r requirements.txt
```

**2. Environment variables** — create a `.env` file:
```env
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=5432
DB_NAME=your_db_name
PAYLOAD_TEMPLATE_PATH=./payload.json
OPENROUTER_API_KEY=your_openrouter_key
```

**3. Initialise the database:**
```bash
python main.py operation=reset
```

---

## Operations

```bash
# Scrape articles (default: 100 pages)
python main.py operation=scrape

# Scrape a specific number of pages
python main.py operation=scrape pages=50

# Generate vector embeddings for all articles
python main.py operation=embeddings

# Extract entity relationships
python main.py operation=rem

# System health check
python main.py operation=health

# View statistics
python main.py operation=stats
```

All configuration is managed through [Hydra](https://hydra.cc/) — any config value can be overridden on the CLI.

---

## Agentic Search Dashboard

Launch the smolagents-powered interactive search UI:

```bash
# Default port 7861
python dashboard.py

# Custom port
python dashboard.py dashboard.server_port=8080
```

---

## Database Schema

PostgreSQL with PGVector extension:

| Table | Purpose |
|-------|---------|
| `articles` | Scraped article content |
| `embeddings` | Vector embeddings for semantic search |
| `relationships` | Extracted entity relationship graph |

---

## Configuration

All settings managed via Hydra (`config/config.yaml`):

| Section | Controls |
|---------|---------|
| `database` | PostgreSQL connection |
| `embedding` | Ollama model, chunk size, overlap |
| `scraping` | Bellingcat API settings, pagination |
| `rem` | Relationship extraction model and prompt |
| `dashboard` | Gradio UI settings |
| `clients` | External API credentials |

---

## Dependencies

- PostgreSQL with PGVector extension
- Ollama (local embeddings)
- OpenRouter API key (relationship extraction LLM)
- Python 3.8+
