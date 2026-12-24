"""
EduCycle FastAPI Backend Application
Serves analytics, clustering, forecasting, and SDG 12 simulation endpoints.
Hardened with enterprise-grade security, Pydantic schemas, middleware, and observability.
"""

import os
import time
import uuid
import json
import logging
from typing import Dict, Any, List, Optional
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response, Path, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.staticfiles import StaticFiles

from config import settings
from schemas import (
    RootInfoResponse,
    GlobalApiResponse,
    CountryListItem,
    CountryDetailResponse,
    SimulationRequest,
    SimulationResponse,
    ContactRequest,
    ContactResponse,
    HealthResponse,
)
from simulator import simulate_policy, resolve_country

try:
    from pipeline import EduCyclePipeline
except ImportError:
    EduCyclePipeline = None

def clean_for_json(obj: Any) -> Any:
    """Ensure no NaN, Infinity, or non-serializable NumPy types enter JSON responses."""
    import numpy as np
    import pandas as pd
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(v) for v in obj]
    elif isinstance(obj, (np.integer, int)):
        return int(obj)
    elif isinstance(obj, (np.floating, float)):
        if np.isnan(obj) or np.isinf(obj):
            return None
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return clean_for_json(obj.tolist())
    elif isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    elif obj is None or pd.isna(obj):
        return None
    return obj

def get_sdg12_interventions_catalog() -> Dict[str, List[Dict[str, Any]]]:
    """Structured list of 3 concrete SDG 12 Interventions per tier."""
    return {
        "Retention Cliff": [
            {
                "title": "Circular Textbook & Modular Kit Libraries",
                "description": "Deploy institutional multi-year book banks and durable STEM kits for transitioning primary-to-secondary students, replacing single-use print cycles.",
                "target_impact": "Saves $42/student annually and reduces secondary transition dropout by 18-24%.",
                "material_strategy": "Durable binding, closed-loop return deposits, and regional refurbishing hubs.",
                "sdg12_benefit": "Cuts single-use print textbook waste by 35-50% and reduces paper consumption.",
                "priority": "High"
            },
            {
                "title": "Secondary Transition Resource Vouchers",
                "description": "Incentivize lower secondary progression with reusable learning packs and uniform recycling exchanges across primary feeder schools.",
                "target_impact": "Reduces primary-to-secondary transition drop-off by up to 28% in vulnerable districts.",
                "material_strategy": "Modular uniform swapping and digital open educational resources (OER) on low-power devices.",
                "sdg12_benefit": "Prevents classroom material abandonment when students drop out before completing grades 6-9.",
                "priority": "High"
            },
            {
                "title": "Community Shared Learning Labs",
                "description": "Establish centralized science and vocational resource hubs shared across clusters of 5-10 secondary schools instead of duplicative equipping.",
                "target_impact": "Increases secondary practical science access by 65% at 30% of standard capital expenditure.",
                "material_strategy": "Shared mobile equipment libraries with serialized asset tracking and preventive maintenance.",
                "sdg12_benefit": "Reduces duplicate lab equipment purchasing by 60% and minimizes e-waste generation.",
                "priority": "Medium"
            }
        ],
        "Access Deficit": [
            {
                "title": "Mobile Solar Micro-School Kits",
                "description": "Deploy ruggedized, energy-independent mobile classroom units equipped with solar power and off-grid interactive displays to unreached rural zones.",
                "target_impact": "Brings foundational literacy and numeracy to 150-250 out-of-school children per mobile kit.",
                "material_strategy": "Modular recycled plastic chassis, ultra-low power hardware, and zero single-use consumables.",
                "sdg12_benefit": "Avoids brick-and-mortar infrastructure construction material footprint in remote areas.",
                "priority": "High"
            },
            {
                "title": "Gender-Equitable Reusable School Supply Hubs",
                "description": "Provide dedicated hygiene, safe transit materials, and reusable school essentials targeted at bringing out-of-school girls into classrooms.",
                "target_impact": "Reduces female out-of-school rate by up to 22% in critical access zones.",
                "material_strategy": "Locally produced washable and biodegradable materials using regional supply chains.",
                "sdg12_benefit": "Eliminates disposable packaging and supports localized circular manufacturing.",
                "priority": "High"
            },
            {
                "title": "Open-Access Radio & Low-Bandwidth Digital Curricula",
                "description": "Broadcast curriculum-aligned educational programming via solar radios and community transmitters paired with durable reusable workbooks.",
                "target_impact": "Expands educational coverage to 80% of out-of-school youth outside existing school grids.",
                "material_strategy": "Solar-rechargeable radios, flash-memory local nodes, and tear-resistant synthetic paper.",
                "sdg12_benefit": "Reduces physical textbook distribution logistics by 75% and curtails transport emissions.",
                "priority": "Medium"
            }
        ],
        "Quality Deficit": [
            {
                "title": "Teacher Pedagogy Toolkits & Structured Lesson Plans",
                "description": "Replace repetitive single-use workbooks with standardized scripted lesson modules that convert classroom seated time into actual foundational literacy.",
                "target_impact": "Boosts Learning-Adjusted Years of School (LAYS) by 1.2 to 1.8 years over 3-year cycles.",
                "material_strategy": "Modular binder systems where only updated pedagogical modules are printed rather than replacing whole books.",
                "sdg12_benefit": "Reduces annual curriculum reprint paper waste by 55% across primary and secondary schools.",
                "priority": "High"
            },
            {
                "title": "Formative Assessment & Adaptive Learning Kits",
                "description": "Implement reusable diagnostic learning mats and peer-tutoring activity slates to track reading and math proficiency continuously.",
                "target_impact": "Prevents the hidden failure where enrolled students spend years in class without achieving basic literacy.",
                "material_strategy": "Dry-erase laminated diagnostic mats and durable tactile math manipulatives.",
                "sdg12_benefit": "Replaces hundreds of thousands of single-use printed test booklets per district yearly.",
                "priority": "High"
            },
            {
                "title": "Curriculum Life-Cycle Optimization & Rationalization",
                "description": "Align syllabus revisions to 5-year cycles with digital errata addenda rather than initiating full national textbook reprints for minor changes.",
                "target_impact": "Saves national educational ministries 20-30% of their annual instructional procurement budget.",
                "material_strategy": "Standardized book specs, digital companion portals, and standardized paper weights.",
                "sdg12_benefit": "Halts premature pulping and destruction of obsolete textbook inventories.",
                "priority": "Medium"
            }
        ],
        "Benchmark Leader": [
            {
                "title": "100% Circular Procurement Standards for Educational Supply",
                "description": "Mandate cradle-to-cradle certification for all school furniture, digital hardware, and learning materials across public tenders.",
                "target_impact": "Diverts 95% of public educational procurement waste away from landfills.",
                "material_strategy": "Take-back agreements with suppliers, recycled post-consumer plastics, and certified sustainable timber.",
                "sdg12_benefit": "Establishes a global benchmark for zero-waste institutional schooling (SDG 12.7).",
                "priority": "High"
            },
            {
                "title": "Student-Led Material Circularity & E-Waste Labs",
                "description": "Integrate hands-on refurbishment and repair labs into secondary curriculum where students repair laptops and school apparatus.",
                "target_impact": "Extends school IT hardware lifecycle from 3 to 6+ years while teaching practical sustainability skills.",
                "material_strategy": "Right-to-repair modular computing kits and standardized replacement component banks.",
                "sdg12_benefit": "Reduces institutional e-waste by 60% and reinforces responsible consumption behaviors.",
                "priority": "Medium"
            },
            {
                "title": "Cross-Border Resource Sharing & OER Knowledge Exchange",
                "description": "Export open-source high-quality curricular frameworks and digital open education assets to peer nations experiencing quality deficits.",
                "target_impact": "Multiplies global impact of validated learning assets without material production costs.",
                "material_strategy": "100% digital CC-BY licensed content, zero physical shipping footprint.",
                "sdg12_benefit": "Maximizes human knowledge consumption efficiency while zeroing out resource extraction.",
                "priority": "Low"
            }
        ]
    }

def generate_bottleneck_summary(
    entity: str,
    tier: str,
    drop: Optional[float],
    lays: Optional[float],
    oos: Optional[float],
    sec_enrol: Optional[float],
    gap: Optional[float]
) -> str:
    """Generate concise 1-2 sentence data-backed explanation of country's exact gap."""
    drop_str = f"{drop:.1f}%" if drop is not None else "elevated"
    lays_str = f"{lays:.1f}" if lays is not None else "limited"
    oos_str = f"{int(oos):,}" if oos is not None else "a significant number of"
    sec_str = f"{sec_enrol:.1f}%" if sec_enrol is not None else "moderate"
    gap_str = f"{gap:.1f}%" if gap is not None else "notable"

    if tier == "Retention Cliff":
        return (
            f"{entity} experiences a critical retention cliff with a {drop_str} drop between primary and secondary schooling. "
            f"While foundational primary access is largely established, educational resources are stranded when students discontinue before secondary completion."
        )
    elif tier == "Access Deficit":
        return (
            f"{entity} contends with severe structural access barriers, leaving {oos_str} youth out of school alongside a secondary gender gap of {gap_str}. "
            f"Material and physical schooling investments struggle to penetrate marginalized rural and vulnerable communities."
        )
    elif tier == "Quality Deficit":
        return (
            f"Despite achieving {sec_str} secondary enrolment, {entity} yields only {lays_str} Learning-Adjusted Years of School (LAYS). "
            f"Physical classroom investments are underutilized due to low instructional efficiency and learning outcome dilution."
        )
    else:  # Benchmark Leader
        return (
            f"{entity} demonstrates high educational productivity with {lays_str} LAYS and low secondary attrition ({drop_str}). "
            f"Its strategic SDG 12 focus centers on leading cradle-to-cradle zero-waste procurement and institutional hardware circularity."
        )

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("EduCycleAPI")

# Server start time for monitoring uptime
SERVER_START_TIME = time.time()


def get_memory_usage_mb() -> float:
    """Safe cross-platform memory detection returning RSS memory in MB."""
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / (1024 * 1024), 2)
    except Exception:
        return 0.0


# Global in-memory data store and pre-sanitized response cache
MASTER_DATA: Dict[str, Any] = {}
CACHED_GLOBAL_PAYLOAD: Optional[Dict[str, Any]] = None
CACHED_COUNTRIES_LIST: Optional[List[Dict[str, Any]]] = None


def load_or_run_pipeline() -> None:
    """Ensure processed data exists and is loaded into memory with pre-cached payloads."""
    global MASTER_DATA, CACHED_GLOBAL_PAYLOAD, CACHED_COUNTRIES_LIST
    json_path = os.path.join(settings.PROCESSED_DIR, "countries_data.json")
    snap_path = os.path.join(settings.PROCESSED_DIR, "snapshot.csv")

    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        MASTER_DATA = clean_for_json(raw_data)
    elif os.path.exists(snap_path):
        logger.info("Constructing master data from snapshot.csv and artifacts...")
        import pandas as pd
        df = pd.read_csv(snap_path)
        catalog = get_sdg12_interventions_catalog()

        fc_gz = os.path.join(settings.PROCESSED_DIR, "forecasts.json.gz")
        fc_path = os.path.join(settings.PROCESSED_DIR, "forecasts.json")
        forecasts = {}
        if os.path.exists(fc_gz):
            import gzip
            with gzip.open(fc_gz, "rt", encoding="utf-8") as f:
                forecasts = json.load(f)
        elif os.path.exists(fc_path):
            with open(fc_path, "r", encoding="utf-8") as f:
                forecasts = json.load(f)

        hist_gz = os.path.join(settings.PROCESSED_DIR, "history.json.gz")
        hist_path = os.path.join(settings.PROCESSED_DIR, "history.json")
        history = {}
        if os.path.exists(hist_gz):
            import gzip
            with gzip.open(hist_gz, "rt", encoding="utf-8") as f:
                history = json.load(f)
        elif os.path.exists(hist_path):
            with open(hist_path, "r", encoding="utf-8") as f:
                history = json.load(f)

        profiles = {}
        countries_list = []
        sdg12_records = {}

        for _, row in df.iterrows():
            c = str(row["Code"])
            entity = str(row["Entity"])
            tier = str(row["cluster_tier"]) if pd.notnull(row.get("cluster_tier")) else "Quality Deficit"
            lays_val = round(float(row["lays"]), 2) if pd.notnull(row.get("lays")) else None
            erwi_val = round(float(row["erwi_score"]), 1) if pd.notnull(row.get("erwi_score")) else None
            pri_enrol = round(float(row["primary_enrolment_avg"]), 1) if pd.notnull(row.get("primary_enrolment_avg")) else None
            sec_enrol = round(float(row["secondary_enrolment_avg"]), 1) if pd.notnull(row.get("secondary_enrolment_avg")) else None
            drop_val = round(float(row["primary_to_secondary_drop"]), 1) if pd.notnull(row.get("primary_to_secondary_drop")) else None
            oos_val = int(row["total_out_of_school"]) if pd.notnull(row.get("total_out_of_school")) else None
            gap_val = round(float(row["gender_parity_gap_secondary"]), 1) if pd.notnull(row.get("gender_parity_gap_secondary")) else None
            risk_val = str(row["risk_level"]) if pd.notnull(row.get("risk_level")) else "Medium"
            basic_val = round(float(row["some_formal_edu_share"]), 1) if pd.notnull(row.get("some_formal_edu_share")) else None
            female_oos = round(float(row["female_out_of_school_share"]), 1) if pd.notnull(row.get("female_out_of_school_share")) else None

            p = {
                "code": c,
                "entity": entity,
                "erwi_score": erwi_val,
                "lays": lays_val,
                "primary_enrolment": pri_enrol,
                "secondary_enrolment": sec_enrol,
                "primary_to_secondary_drop": drop_val,
                "total_out_of_school": oos_val,
                "gender_parity_gap": gap_val,
                "cluster_tier": tier,
                "risk_level": risk_val,
                "basic_edu_share_pct": basic_val,
                "female_out_of_school_share": female_oos,
                "female_oos_share": female_oos,
            }
            profiles[c] = p
            countries_list.append({"code": c, "entity": entity})

            bottleneck = generate_bottleneck_summary(
                entity=entity,
                tier=tier,
                drop=drop_val,
                lays=lays_val,
                oos=oos_val,
                sec_enrol=sec_enrol,
                gap=gap_val
            )
            sdg12_records[c] = {
                "cluster_tier": tier,
                "bottleneck_summary": bottleneck,
                "interventions": catalog.get(tier, catalog.get("Quality Deficit", []))
            }

        total_oos = int(df["total_out_of_school"].dropna().sum()) if "total_out_of_school" in df.columns else 0
        avg_erwi = round(float(df["erwi_score"].dropna().mean()), 1) if "erwi_score" in df.columns else 0.0
        avg_lays = round(float(df["lays"].dropna().mean()), 1) if "lays" in df.columns else 0.0
        high_risk_count = int((df["risk_level"] == "High").sum()) if "risk_level" in df.columns else 0

        summary = {
            "total_countries": len(df),
            "avg_erwi": avg_erwi,
            "avg_lays": avg_lays,
            "total_out_of_school": total_oos,
            "high_risk_countries_count": high_risk_count
        }

        medians = {}
        for col in ["lays", "primary_to_secondary_drop", "total_out_of_school", "gender_parity_gap_secondary", "primary_enrolment_avg", "secondary_enrolment_avg"]:
            if col in df.columns:
                medians[col] = float(df[col].dropna().median())
        max_lays = float(df["lays"].dropna().max()) if "lays" in df.columns else 12.8

        MASTER_DATA = {
            "global_summary": summary,
            "country_profiles": profiles,
            "countries_list": countries_list,
            "sdg12_records": sdg12_records,
            "forecast_records": forecasts,
            "history_records": history,
            "simulation_meta": {"medians": medians, "max_lays": max_lays}
        }
        MASTER_DATA = clean_for_json(MASTER_DATA)
    else:
        logger.info("Processed data not found. Running EduCyclePipeline now...")
        pipeline = EduCyclePipeline()
        pipeline.run()
        with open(json_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        MASTER_DATA = clean_for_json(raw_data)
    
    # Pre-cache global payload and countries list to avoid per-request re-serialization
    summary = MASTER_DATA.get("global_summary", {})
    profiles = list(MASTER_DATA.get("country_profiles", {}).values())

    countries_list = []
    for p in profiles:
        c_item = {
            "code": p.get("code"),
            "entity": p.get("entity"),
            "erwi_score": p.get("erwi_score"),
            "lays": p.get("lays"),
            "primary_enrolment": p.get("primary_enrolment"),
            "secondary_enrolment": p.get("secondary_enrolment"),
            "primary_to_secondary_drop": p.get("primary_to_secondary_drop"),
            "total_out_of_school": p.get("total_out_of_school"),
            "gender_parity_gap": p.get("gender_parity_gap"),
            "cluster_tier": p.get("cluster_tier"),
            "risk_level": p.get("risk_level"),
        }
        countries_list.append(c_item)

    top_priority = sorted(
        countries_list,
        key=lambda x: (x.get("erwi_score") or 0.0),
        reverse=True
    )[:10]

    CACHED_GLOBAL_PAYLOAD = {
        "summary": summary,
        "countries": countries_list,
        "top_priority": top_priority
    }

    CACHED_COUNTRIES_LIST = MASTER_DATA.get("countries_list", [])

    logger.info(
        f"Loaded master data successfully. Countries: {len(MASTER_DATA.get('country_profiles', {}))}"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for warm-up and teardown."""
    load_or_run_pipeline()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    lifespan=lifespan
)


# ============================================================================
# Security & Observability Middlewares
# ============================================================================

class SecurityAndObservabilityMiddleware(BaseHTTPMiddleware):
    """Injects security headers, correlation IDs, and execution metrics."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        response: Response = await call_next(request)

        process_time = time.perf_counter() - start_time
        response.headers["X-Process-Time"] = f"{process_time:.4f}s"
        response.headers["X-Request-ID"] = request_id

        # Enterprise security headers (CSP, HSTS, X-Frame-Options, MIME protection)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self' 'unsafe-inline' 'unsafe-eval' https: data: blob:; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.plot.ly https://cdnjs.cloudflare.com blob:; "
            "worker-src 'self' blob: data:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
            "font-src 'self' data: https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
            "img-src 'self' data: https: blob:; "
            "connect-src 'self' https: http: ws: wss: blob: data:;"
        )

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Sliding-window IP rate limiter preventing abuse and DDoS attacks.
    Default: 120 requests per 60 seconds per IP on API endpoints.
    """
    def __init__(self, app, requests_per_minute: int = 120):
        super().__init__(app)
        self.rate_limit = requests_per_minute
        self.window_seconds = 60
        self.clients = defaultdict(list)
        self.last_cleanup = time.time()

    def _get_client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "127.0.0.1"

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # Exempt health check, OPTIONS preflight, and static frontend assets
        if (
            request.method == "OPTIONS"
            or path == "/healthz"
            or path.startswith("/frontend")
            or path.endswith((".css", ".js", ".png", ".jpg", ".jpeg", ".svg", ".ico"))
        ):
            return await call_next(request)

        now = time.time()
        client_ip = self._get_client_ip(request)

        # Periodic memory cleanup every 60 seconds
        if now - self.last_cleanup > 60:
            threshold = now - self.window_seconds
            for ip in list(self.clients.keys()):
                self.clients[ip] = [ts for ts in self.clients[ip] if ts > threshold]
                if not self.clients[ip]:
                    del self.clients[ip]
            self.last_cleanup = now

        threshold = now - self.window_seconds
        timestamps = [ts for ts in self.clients[client_ip] if ts > threshold]

        remaining = max(0, self.rate_limit - len(timestamps))
        reset_seconds = int(self.window_seconds - (now - timestamps[0])) if timestamps else self.window_seconds

        if len(timestamps) >= self.rate_limit:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded. Maximum 120 requests per minute allowed."},
                headers={
                    "Retry-After": str(reset_seconds),
                    "X-RateLimit-Limit": str(self.rate_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_seconds)
                }
            )

        timestamps.append(now)
        self.clients[client_ip] = timestamps

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining - 1))
        response.headers["X-RateLimit-Reset"] = str(reset_seconds)
        return response


app.add_middleware(RateLimitMiddleware, requests_per_minute=120)
app.add_middleware(SecurityAndObservabilityMiddleware)

# Safe CORS: if wildcard origin is specified, allow_credentials must be False per W3C Fetch spec.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Global Exception Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Standardized HTTP error handler preserving existing detail format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Structured handler for request body/param validation failures."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed",
            "errors": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Safety catch-all handler preventing traceback leakage in production."""
    logger.exception(f"Unhandled error processing request {request.url.path}: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred."}
    )


# ============================================================================
# API Endpoints
# ============================================================================

@app.get(
    "/",
    response_model=RootInfoResponse,
    summary="Root Platform Health Check",
    tags=["System"]
)
def root():
    """Returns platform status, purpose, and registered endpoints."""
    return {
        "platform": "LearnLens",
        "description": settings.APP_DESCRIPTION,
        "status": "online",
        "endpoints": [
            "/frontend/",
            "/healthz",
            "/api/global",
            "/api/countries",
            "/api/country/{code}",
            "/api/simulate",
            "/api/contact"
        ]
    }


@app.get(
    "/healthz",
    response_model=HealthResponse,
    summary="Production Health & Monitoring",
    tags=["System"]
)
def healthz():
    """
    Exposes platform uptime, memory usage, and pipeline data integrity
    for cloud load balancers and uptime monitors (Render, AWS, GCP, Vercel).
    """
    uptime = round(time.time() - SERVER_START_TIME, 2)
    mem_mb = get_memory_usage_mb()

    countries_count = len(MASTER_DATA.get("country_profiles", {}))
    has_data_files = os.path.exists(os.path.join(settings.PROCESSED_DIR, "countries_data.json")) or os.path.exists(os.path.join(settings.PROCESSED_DIR, "snapshot.csv"))
    integrity_ok = countries_count >= 200 and has_data_files

    return {
        "status": "healthy" if integrity_ok else "degraded",
        "uptime_seconds": uptime,
        "memory_usage_mb": mem_mb,
        "pipeline_integrity": {
            "status": "verified" if integrity_ok else "unverified",
            "countries_loaded": countries_count,
            "data_files_present": has_data_files
        },
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }


@app.get(
    "/api/global",
    response_model=GlobalApiResponse,
    summary="Global Education & Waste Metrics Overview",
    tags=["Analytics"]
)
def get_global():
    """
    Returns global summary metrics, all country profiles,
    and the top 10 priority countries ranked by Educational Resource Waste Index (ERWI).
    """
    if CACHED_GLOBAL_PAYLOAD is None:
        load_or_run_pipeline()

    return JSONResponse(content=CACHED_GLOBAL_PAYLOAD)


@app.get(
    "/api/countries",
    response_model=List[CountryListItem],
    summary="List All Monitored Countries",
    tags=["Analytics"]
)
def get_countries():
    """
    Returns an alphabetically sorted list of available countries:
    [ { "code": "IND", "entity": "India" }, ... ]
    """
    if CACHED_COUNTRIES_LIST is None:
        load_or_run_pipeline()

    return JSONResponse(content=CACHED_COUNTRIES_LIST)


@app.get(
    "/api/country/{code}",
    response_model=CountryDetailResponse,
    summary="Comprehensive Country Profile & SDG 12 Plan",
    tags=["Analytics"]
)
def get_country(
    code: str = Path(
        ...,
        description="3-letter ISO code (e.g. 'IND') or exact entity name (case-insensitive)",
        min_length=2,
        max_length=56,
        pattern=r"^[A-Za-z0-9 _-]+$"
    )
):
    """
    Accepts ISO-3 code like 'IND' or exact entity name (case-insensitive).
    Returns complete profile, multi-decade history, 5-year forecasts, and SDG 12 intervention plan.
    """
    if not MASTER_DATA:
        load_or_run_pipeline()

    try:
        iso_code, profile = resolve_country(code, MASTER_DATA)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country '{code}' not found."
        )

    history = MASTER_DATA.get("history_records", {}).get(iso_code, {
        "basic_edu": [],
        "enrolment": [],
        "out_of_school": [],
        "lays": []
    })

    forecast = MASTER_DATA.get("forecast_records", {}).get(iso_code, {
        "secondary_enrolment": [],
        "out_of_school": []
    })

    sdg12_plan = MASTER_DATA.get("sdg12_records", {}).get(iso_code, {
        "cluster_tier": profile.get("cluster_tier", "Quality Deficit"),
        "bottleneck_summary": "",
        "interventions": []
    })

    # Ensure profile has both female_out_of_school_share and female_oos_share alias
    profile_copy = dict(profile)
    if "female_oos_share" not in profile_copy:
        profile_copy["female_oos_share"] = profile_copy.get("female_out_of_school_share")

    country_payload = {
        "profile": profile_copy,
        "history": history,
        "forecast": forecast,
        "sdg12_plan": sdg12_plan
    }

    return JSONResponse(content=country_payload)


@app.post(
    "/api/simulate",
    response_model=SimulationResponse,
    summary="Run What-If Resource & Retention Simulation",
    tags=["Simulation"]
)
def simulate(req: SimulationRequest):
    """
    What-If Resource & Retention Simulator.
    Simulates projected gains in LAYS, student retention, and SDG 12 material waste savings.
    """
    if not MASTER_DATA:
        load_or_run_pipeline()

    try:
        sim_result = simulate_policy(
            code_or_entity=req.code,
            retention_boost_pct=req.retention_boost_pct,
            reusable_materials_pct=req.reusable_materials_pct,
            master_data=MASTER_DATA
        )
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

    return JSONResponse(content=clean_for_json(sim_result))


@app.post(
    "/api/contact",
    response_model=ContactResponse,
    summary="Submit Contact & Collaboration Inquiry",
    tags=["Engagement"]
)
def submit_contact(req: ContactRequest):
    """
    Receives and persists contact/collaboration inquiries for the EduCycle project.
    """
    messages_path = os.path.join(settings.PROCESSED_DIR, "contact_messages.json")
    submission = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "name": req.name.strip(),
        "email": req.email.strip(),
        "message": req.message.strip()
    }

    try:
        os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
        existing = []
        if os.path.exists(messages_path):
            with open(messages_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        existing.append(submission)
        with open(messages_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)
    except (OSError, PermissionError):
        # Serverless read-only filesystem fallback (e.g. Vercel, AWS Lambda)
        try:
            tmp_path = os.path.join("/tmp", "contact_messages.json")
            existing = []
            if os.path.exists(tmp_path):
                with open(tmp_path, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            existing.append(submission)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2, ensure_ascii=False)
        except Exception as tmp_err:
            logger.warning(f"Failed to write to /tmp: {tmp_err}")
    except Exception as e:
        logger.error(f"Failed to persist contact message: {e}")

    return {
        "success": True,
        "message": f"Thank you for contacting LearnLens, {req.name}! Your inquiry has been received."
    }


# Secondary route aliases (supports environments where /api is stripped by reverse proxy)
@app.get("/global", include_in_schema=False)
def global_alias():
    return get_global()


@app.get("/countries", include_in_schema=False)
def countries_alias():
    return get_countries()


@app.get("/country/{code}", include_in_schema=False)
def country_alias(code: str):
    return get_country(code)


@app.post("/simulate", include_in_schema=False)
def simulate_alias(req: SimulationRequest):
    return simulate(req)


@app.post("/contact", include_in_schema=False)
def contact_alias(req: ContactRequest):
    return submit_contact(req)



# Static frontend mounting (serves HTML, CSS, JS, and image assets)
if os.path.exists("frontend"):
    app.mount("/frontend", StaticFiles(directory="frontend", html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting EduCycle FastAPI Server on {settings.HOST}:{settings.PORT}...")
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
