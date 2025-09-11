"""
Hydra configuration dataclasses for the Bellingcat Python project.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class DatabaseConfig:
    """Database configuration."""
    host: str
    port: int
    name: str
    user: str
    password: str


@dataclass
class EmbeddingConfig:
    """Embedding service configuration."""
    model: str
    tokenizer: str
    max_tokens_per_chunk: int
    overlap_tokens: int
    vector_dimensions: int


@dataclass
class ScrapingConfig:
    """Scraping service configuration."""
    api_url: str
    base_url: str
    payload_template_path: str
    default_pages: int


@dataclass
class REMConfig:
    """REM service configuration."""
    model: str
    temperature: float
    max_tokens: int
    max_workers: int


@dataclass
class DashboardConfig:
    """Dashboard configuration."""
    model: str
    server_port: int
    search_limit: int


@dataclass
class OpenRouterConfig:
    """OpenRouter client configuration."""
    api_key: str
    base_url: str


@dataclass
class ClientsConfig:
    """Clients configuration."""
    openrouter: OpenRouterConfig


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str
    format: str


@dataclass
class AppConfig:
    """Main application configuration."""
    database: DatabaseConfig
    embedding: EmbeddingConfig
    scraping: ScrapingConfig
    rem: REMConfig
    dashboard: DashboardConfig
    clients: ClientsConfig
    logging: LoggingConfig