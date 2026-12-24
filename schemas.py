"""
EduCycle Pydantic Validation & Serialization Schemas
Formalizes all input request contracts, query parameters, and output API response structures.
Maintains 100% strict compatibility with existing locked API specifications.
"""

from typing import List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Core / Metadata Models
# ============================================================================

class RootInfoResponse(BaseModel):
    """Platform health check and metadata response."""
    platform: str = Field(..., example="LearnLens")
    description: str = Field(..., example="Decision-support platform addressing UN SDG 12 through education analytics")
    status: str = Field(..., example="online")
    endpoints: List[str] = Field(..., example=["/api/global", "/api/countries", "/api/country/{code}", "/api/simulate"])

    model_config = ConfigDict(populate_by_name=True)


class CountryListItem(BaseModel):
    """Alphabetically sorted country directory item."""
    code: str = Field(..., description="3-letter ISO country code", example="IND")
    entity: str = Field(..., description="Country display name", example="India")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Country Summary & Profile Models
# ============================================================================

class CountrySummaryItem(BaseModel):
    """Country metrics summary for global overview list."""
    code: str = Field(..., description="3-letter ISO country code", example="IND")
    entity: str = Field(..., description="Full country name", example="India")
    erwi_score: float = Field(..., description="Educational Resource Waste Index (0-100)", example=61.4)
    lays: Optional[float] = Field(None, description="Learning-Adjusted Years of School", example=7.1)
    primary_enrolment: Optional[float] = Field(None, description="Average net primary enrolment percentage", example=94.6)
    secondary_enrolment: Optional[float] = Field(None, description="Average net secondary enrolment percentage", example=63.2)
    primary_to_secondary_drop: Optional[float] = Field(None, description="Percentage point drop between primary and secondary", example=31.4)
    total_out_of_school: Optional[int] = Field(None, description="Total number of out-of-school children and youth", example=18200000)
    gender_parity_gap: Optional[float] = Field(None, description="Absolute difference in secondary enrolment by gender", example=2.4)
    cluster_tier: str = Field(..., description="SDG 12 Intervention Tier", example="Retention Cliff")
    risk_level: str = Field(..., description="Waste Risk Level: High (>=60), Medium (35-59.9), Low (<35)", example="High")

    model_config = ConfigDict(populate_by_name=True)


class CountryProfile(CountrySummaryItem):
    """Comprehensive country profile including basic education and gender breakdown."""
    basic_edu_share_pct: Optional[float] = Field(None, description="Percentage of population with formal schooling", example=73.0)
    female_out_of_school_share: Optional[float] = Field(None, description="Percentage of total out-of-school population that is female", example=44.8)
    female_oos_share: Optional[float] = Field(None, description="Alias for female_out_of_school_share", example=44.8)

    model_config = ConfigDict(populate_by_name=True)


class GlobalSummary(BaseModel):
    """Aggregated global statistics across all monitored countries."""
    total_countries: int = Field(..., description="Total count of analyzed countries", example=204)
    avg_erwi: float = Field(..., description="Global average ERWI waste index", example=38.0)
    avg_lays: float = Field(..., description="Global average Learning-Adjusted Years of School", example=7.8)
    total_out_of_school: int = Field(..., description="Sum of out-of-school children globally", example=160228666)
    high_risk_countries_count: int = Field(..., description="Count of countries categorized as High Risk (ERWI >= 60)", example=26)

    model_config = ConfigDict(populate_by_name=True)


class GlobalApiResponse(BaseModel):
    """Top-level response payload for GET /api/global."""
    summary: GlobalSummary
    countries: List[CountrySummaryItem]
    top_priority: List[CountrySummaryItem]

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Historical Series & Forecasting Models
# ============================================================================

class BasicEduHistoryItem(BaseModel):
    """Historical record of population formal education share."""
    year: int = Field(..., example=2020)
    with_edu: Optional[float] = Field(None, example=73.0)
    no_edu: Optional[float] = Field(None, example=27.0)


class EnrolmentHistoryItem(BaseModel):
    """Historical gender-disaggregated net enrolment rates."""
    year: int = Field(..., example=2015)
    primary_male: Optional[float] = Field(None, example=95.1)
    primary_female: Optional[float] = Field(None, example=94.8)
    secondary_male: Optional[float] = Field(None, example=64.0)
    secondary_female: Optional[float] = Field(None, example=62.5)


class OutOfSchoolHistoryItem(BaseModel):
    """Historical headcounts of out-of-school children and youth."""
    year: int = Field(..., example=2015)
    male: Optional[int] = Field(None, example=9100000)
    female: Optional[int] = Field(None, example=9400000)
    total: Optional[int] = Field(None, example=18500000)


class LaysHistoryItem(BaseModel):
    """Historical World Bank Learning-Adjusted Years of School (LAYS)."""
    year: int = Field(..., example=2020)
    value: float = Field(..., example=7.1)


class HistoryContainer(BaseModel):
    """Multi-decade historical trajectory container."""
    basic_edu: List[BasicEduHistoryItem] = Field(default_factory=list)
    enrolment: List[EnrolmentHistoryItem] = Field(default_factory=list)
    out_of_school: List[OutOfSchoolHistoryItem] = Field(default_factory=list)
    lays: List[LaysHistoryItem] = Field(default_factory=list)


class ForecastItem(BaseModel):
    """5-year forward projection data point."""
    year: int = Field(..., example=2021)
    predicted: Union[float, int] = Field(..., example=64.5)


class ForecastContainer(BaseModel):
    """5-year trend projections for secondary enrolment and out-of-school populations."""
    secondary_enrolment: List[ForecastItem] = Field(default_factory=list)
    out_of_school: List[ForecastItem] = Field(default_factory=list)


# ============================================================================
# UN SDG 12 Action Plan Models
# ============================================================================

class Sdg12Intervention(BaseModel):
    """Concrete circular economy and retention intervention."""
    title: str = Field(..., example="Circular Textbook & Modular Kit Libraries")
    description: str = Field(..., example="Deploy institutional multi-year book banks...")
    sdg12_benefit: str = Field(..., example="Cuts single-use print textbook waste by 35-50%.")
    priority: str = Field(..., example="High")
    target_impact: Optional[str] = Field(None, example="Saves $42/student annually...")
    material_strategy: Optional[str] = Field(None, example="Durable binding, closed-loop return deposits...")


class Sdg12Plan(BaseModel):
    """Tailored UN SDG 12 action plan based on country bottleneck diagnosis."""
    cluster_tier: str = Field(..., example="Retention Cliff")
    bottleneck_summary: str = Field(..., example="India experiences a critical retention cliff...")
    interventions: List[Sdg12Intervention] = Field(default_factory=list)


class CountryDetailResponse(BaseModel):
    """Top-level payload for GET /api/country/{code}."""
    profile: CountryProfile
    history: HistoryContainer
    forecast: ForecastContainer
    sdg12_plan: Sdg12Plan


# ============================================================================
# Simulation Models
# ============================================================================

class SimulationRequest(BaseModel):
    """Request payload for POST /api/simulate."""
    code: str = Field(..., description="Country 3-letter ISO code (e.g. 'IND') or exact entity name", min_length=2, max_length=56, example="IND")
    retention_boost_pct: float = Field(
        ...,
        description="Target percentage reduction in primary-to-secondary drop-off (0 to 50)",
        ge=0.0,
        le=50.0,
        example=15.0
    )
    reusable_materials_pct: float = Field(
        ...,
        description="Percentage shift to circular / reusable learning materials (0 to 100)",
        ge=0.0,
        le=100.0,
        example=40.0
    )


class SimulationBaseline(BaseModel):
    """Baseline education metrics before policy intervention."""
    erwi_score: Optional[float] = Field(None, example=61.4)
    lays: Optional[float] = Field(None, example=7.1)
    secondary_enrolment: Optional[float] = Field(None, example=63.2)
    out_of_school: Optional[int] = Field(None, example=18200000)


class SimulationProjected(BaseModel):
    """Simulated post-intervention education and material efficiency metrics."""
    erwi_score: float = Field(..., example=48.9)
    lays: float = Field(..., example=8.0)
    secondary_enrolment: float = Field(..., example=67.9)
    students_retained: int = Field(..., example=2730000)
    material_waste_reduction_pct: float = Field(..., example=34.5)
    co2_and_paper_savings_note: str = Field(..., example="Clear human-readable estimate tied to SDG 12.")


class SimulationResponse(BaseModel):
    """Top-level response payload for POST /api/simulate."""
    code: str = Field(..., example="IND")
    entity: str = Field(..., example="India")
    baseline: SimulationBaseline
    projected: SimulationProjected


# ============================================================================
# Standardized Error Envelope
# ============================================================================

class ErrorDetail(BaseModel):
    """Structured error descriptor."""
    code: str = Field(..., example="NOT_FOUND")
    message: str = Field(..., example="Country 'XYZ' not found.")
    field: Optional[str] = Field(None, example="code")


class ErrorResponse(BaseModel):
    """Standardized API error envelope."""
    detail: str = Field(..., example="Resource not found")
    errors: Optional[List[ErrorDetail]] = Field(None)


# ============================================================================
# Contact Form Models
# ============================================================================

class ContactRequest(BaseModel):
    """Contact form submission payload."""
    name: str = Field(..., min_length=1, max_length=100, example="Jane Doe")
    email: str = Field(..., min_length=3, max_length=150, example="jane.doe@example.org")
    message: str = Field(..., min_length=1, max_length=5000, example="Inquiry about SDG 12 simulation data.")


class ContactResponse(BaseModel):
    """Contact form submission confirmation."""
    success: bool = Field(..., example=True)
    message: str = Field(..., example="Thank you for reaching out! Your message has been received.")


# ============================================================================
# Health & Monitoring Models (/healthz)
# ============================================================================

class PipelineIntegrity(BaseModel):
    """Integrity status of data pipeline and master data store."""
    status: str = Field(..., example="verified")
    countries_loaded: int = Field(..., example=204)
    data_files_present: bool = Field(..., example=True)


class HealthResponse(BaseModel):
    """System health, uptime, and resource monitoring metrics for load balancers."""
    status: str = Field(..., example="healthy")
    uptime_seconds: float = Field(..., example=120.5)
    memory_usage_mb: float = Field(..., example=48.2)
    pipeline_integrity: PipelineIntegrity
    timestamp: str = Field(..., example="2026-11-30T14:28:34Z")
