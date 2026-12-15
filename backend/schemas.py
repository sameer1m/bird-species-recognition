"""Pydantic response schemas for the WingWatch AI FastAPI backend."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class TopPrediction(BaseModel):
    species: str
    raw_species: str
    confidence: float
    confidence_percent: str


class BirdDetectionBox(BaseModel):
    bird_index: int
    box: List[float]
    detection_score: float
    detection_percent: str
    top_species: str
    confidence: float
    confidence_percent: str
    is_uncertain: bool


class SpeciesInfo(BaseModel):
    common_name: str
    scientific_name: str
    order: str = "Aves"
    family: str = ""
    category: str
    status_in_india: str
    iucn_status: str
    conservation_status: str = ""
    continents: List[str] = []
    region: str = ""
    habitat: str
    diet: str
    distribution: str
    behaviour: str
    description: str = ""
    interesting_facts: str = ""
    migration_details: str
    reference_source: str
    image_url: Optional[str] = None
    image_attribution: Optional[str] = None
    is_featured: bool = False


class IdentificationResult(BaseModel):
    analysis_id: Optional[str] = None
    filename: str
    dimensions: str
    file_size_bytes: int
    detection_status: str
    bird_detected: bool
    is_uncertain: bool
    predicted_species: str
    scientific_name: str
    confidence: float
    confidence_percent: str
    confidence_status: str
    status_message: str
    normalized_entropy: float
    top_3_predictions: List[TopPrediction]
    detected_birds: List[BirdDetectionBox]
    detected_non_birds: List[Dict[str, Any]]
    species_info: Optional[SpeciesInfo] = None
    annotated_image_b64: Optional[str] = None
    model_limitations: str
    error: Optional[str] = None
