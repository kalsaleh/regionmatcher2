"""Pydantic models/schemas for the Region Classifier API."""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
from datetime import datetime, timezone
import uuid


class Account(BaseModel):
    """Model for classified account data."""
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: Optional[str] = None
    domain: Optional[str] = None
    headquarters: Optional[str] = None
    employees: Optional[str] = None
    region: Optional[str] = None
    short_justification: Optional[str] = None
    justification: Optional[str] = None
    method_used: Optional[str] = None
    confidence: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EnrichmentData(BaseModel):
    """Model for enriched company data."""
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: Optional[str] = None
    founding_date: Optional[str] = None
    founding_country: Optional[str] = None
    headquarters: Optional[str] = None
    hq_country: Optional[str] = None
    description: Optional[str] = None
    employee_count: Optional[str] = None
    employee_range: Optional[str] = None
    funding_data: Optional[str] = None
    funding_stage: Optional[str] = None
    revenue: Optional[str] = None
    revenue_range: Optional[str] = None
    business_type: Optional[str] = None
    revenue_model: Optional[str] = None
    stage: Optional[str] = None
    method_used: Optional[str] = None
    sam_score: Optional[float] = None
    sam_score_breakdown: Optional[Dict] = None
    data_confidence: Optional[float] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FileUploadResponse(BaseModel):
    """Response model for file upload endpoint."""
    accounts: List[dict]
    count: int
    columns: List[str]
    preview: List[dict]


class FieldMapping(BaseModel):
    """Model for mapping CSV columns to expected fields."""
    name: Optional[str] = None
    url: Optional[str] = None
    domain: Optional[str] = None
    headquarters: Optional[str] = None
    employees: Optional[str] = None


class AnalysisRequest(BaseModel):
    """Request model for analysis endpoint."""
    accounts: List[dict]
    methods: List[str]
    analysis_depth: str
    field_mapping: Optional[FieldMapping] = None
    mode: str = "classification"
    enrichment_fields: Optional[List[str]] = None


class ProgressResponse(BaseModel):
    """Response model for progress tracking endpoint."""
    job_id: str
    status: str
    processed: int
    total: int
    percentage: float
    message: str
