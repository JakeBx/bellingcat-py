"""
Pydantic schemas for relationship extraction and entity modeling.
"""
from typing import List, Literal, Optional
from uuid import uuid4
from pydantic import BaseModel, Field, conlist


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