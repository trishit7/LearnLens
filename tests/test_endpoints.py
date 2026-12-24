"""
Comprehensive End-to-End Enterprise Verification Suite for EduCycle API
Validates HTTP response codes, Pydantic schemas, NaN safety, boundary conditions,
security headers, CORS preflight, and simulation logic across test countries (IND, NGA, AFG, FIN).
"""

import sys
import os
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import json
from fastapi.testclient import TestClient
from main import app
from schemas import (
    RootInfoResponse,
    GlobalApiResponse,
    CountryListItem,
    CountryDetailResponse,
    SimulationResponse,
    ContactRequest,
    ContactResponse,
    HealthResponse,
)

client = TestClient(app)


def test_root_and_security_headers():
    res = client.get("/")
    assert res.status_code == 200, f"Root failed: {res.status_code}"
    data = res.json()
    validated = RootInfoResponse.model_validate(data)
    assert validated.status == "online"
    assert "/api/global" in validated.endpoints
    assert "/api/countries" in validated.endpoints
    assert "/api/country/{code}" in validated.endpoints
    assert "/api/simulate" in validated.endpoints
    assert "/api/contact" in validated.endpoints
    assert "/healthz" in validated.endpoints

    # Verify security, rate limit, and observability headers
    assert "x-process-time" in res.headers, "Missing X-Process-Time header"
    assert "x-request-id" in res.headers, "Missing X-Request-ID header"
    assert res.headers.get("x-content-type-options") == "nosniff", "Missing or invalid X-Content-Type-Options"
    assert res.headers.get("x-frame-options") == "DENY", "Missing or invalid X-Frame-Options"
    assert "strict-transport-security" in res.headers, "Missing HSTS header"
    assert "content-security-policy" in res.headers, "Missing CSP header"
    assert "x-ratelimit-limit" in res.headers, "Missing X-RateLimit-Limit header"
    print("✓ GET / -> 200 OK (Validated schema, security headers, HSTS, CSP & rate limits)")


def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200, f"Healthz failed: {res.status_code}"
    data = res.json()
    validated = HealthResponse.model_validate(data)
    assert validated.status == "healthy"
    assert validated.uptime_seconds >= 0.0
    assert validated.memory_usage_mb >= 0.0
    assert validated.pipeline_integrity.status == "verified"
    assert validated.pipeline_integrity.countries_loaded == 204
    assert validated.pipeline_integrity.data_files_present is True
    print(f"✓ GET /healthz -> 200 OK (Status: {validated.status}, Uptime: {validated.uptime_seconds}s, Memory: {validated.memory_usage_mb}MB, Countries: {validated.pipeline_integrity.countries_loaded})")


def test_global():
    res = client.get("/api/global")
    assert res.status_code == 200, f"Global failed: {res.status_code}"
    data = res.json()
    
    # Validate against strict Pydantic model
    validated = GlobalApiResponse.model_validate(data)
    assert validated.summary.total_countries > 0
    assert len(validated.top_priority) == 10
    assert len(validated.countries) == validated.summary.total_countries

    # Check JSON validity (no NaN or Infinity)
    dumped = json.dumps(data)
    assert "NaN" not in dumped and "Infinity" not in dumped, "Global response contains NaN/Infinity"
    print(f"✓ GET /api/global -> 200 OK ({validated.summary.total_countries} countries, avg ERWI: {validated.summary.avg_erwi})")


def test_countries():
    res = client.get("/api/countries")
    assert res.status_code == 200, f"Countries failed: {res.status_code}"
    data = res.json()
    assert isinstance(data, list) and len(data) > 0, "countries list is empty"
    
    # Validate every item against CountryListItem
    validated_list = [CountryListItem.model_validate(item) for item in data]
    assert len(validated_list) == len(data)

    dumped = json.dumps(data)
    assert "NaN" not in dumped and "Infinity" not in dumped, "Countries response contains NaN/Infinity"
    print(f"✓ GET /api/countries -> 200 OK ({len(validated_list)} countries)")


def test_country_profiles():
    test_codes = ["IND", "NGA", "AFG", "FIN", "india", "finland"]
    for code in test_codes:
        res = client.get(f"/api/country/{code}")
        assert res.status_code == 200, f"Country {code} failed: {res.status_code}, {res.text}"
        data = res.json()

        # Validate against strict CountryDetailResponse
        validated = CountryDetailResponse.model_validate(data)
        assert validated.profile.code is not None
        assert validated.sdg12_plan.cluster_tier is not None
        assert len(validated.sdg12_plan.interventions) == 3

        dumped = json.dumps(data)
        assert "NaN" not in dumped and "Infinity" not in dumped, f"{code} contains NaN/Infinity"
        print(f"✓ GET /api/country/{code} -> 200 OK (tier: {validated.sdg12_plan.cluster_tier}, ERWI: {validated.profile.erwi_score})")


def test_unknown_country_and_validation():
    # 404 for unknown country
    res_404 = client.get("/api/country/UNKNOWN_XYZ")
    assert res_404.status_code == 404, f"Expected 404, got {res_404.status_code}"
    assert "not found" in res_404.json().get("detail", "").lower()
    print("✓ GET /api/country/UNKNOWN_XYZ -> 404 Not Found (Correct)")

    # 422 for single character code violating min_length=2
    res_422 = client.get("/api/country/X")
    assert res_422.status_code == 422, f"Expected 422, got {res_422.status_code}"
    print("✓ GET /api/country/X (invalid length) -> 422 Validation Error (Correct)")


def test_simulation_scenarios():
    test_codes = ["IND", "NGA", "AFG", "FIN"]
    for code in test_codes:
        payload = {
            "code": code,
            "retention_boost_pct": 15.0,
            "reusable_materials_pct": 40.0
        }
        res = client.post("/api/simulate", json=payload)
        assert res.status_code == 200, f"Simulate {code} failed: {res.status_code}, {res.text}"
        data = res.json()

        # Validate against SimulationResponse schema
        validated = SimulationResponse.model_validate(data)
        assert validated.projected.material_waste_reduction_pct == 34.5
        assert validated.projected.erwi_score >= 0.0

        dumped = json.dumps(data)
        assert "NaN" not in dumped and "Infinity" not in dumped, f"Simulate {code} contains NaN/Infinity"
        print(f"✓ POST /api/simulate for {code} -> 200 OK (baseline ERWI: {validated.baseline.erwi_score} -> projected: {validated.projected.erwi_score}, retained: {validated.projected.students_retained:,})")


def test_simulation_boundary_and_validation():
    # 1. Boundary: 0% boost and 0% reusable
    res_zero = client.post("/api/simulate", json={"code": "IND", "retention_boost_pct": 0.0, "reusable_materials_pct": 0.0})
    assert res_zero.status_code == 200
    assert res_zero.json()["projected"]["material_waste_reduction_pct"] == 0.0
    print("✓ POST /api/simulate boundary (0%, 0%) -> 200 OK (waste reduction: 0.0%)")

    # 2. Boundary: Max allowable boost (50%) and 100% reusable
    res_max = client.post("/api/simulate", json={"code": "IND", "retention_boost_pct": 50.0, "reusable_materials_pct": 100.0})
    assert res_max.status_code == 200
    assert res_max.json()["projected"]["material_waste_reduction_pct"] > 80.0
    print("✓ POST /api/simulate boundary (50%, 100%) -> 200 OK (waste reduction: high)")

    # 3. Validation: Exceeding max retention_boost_pct (e.g. 55 > 50)
    res_invalid_retention = client.post("/api/simulate", json={"code": "IND", "retention_boost_pct": 55.0, "reusable_materials_pct": 40.0})
    assert res_invalid_retention.status_code == 422, "Expected 422 for retention_boost_pct > 50"
    print("✓ POST /api/simulate invalid retention > 50 -> 422 Unprocessable Entity (Correct)")

    # 4. Validation: Negative reusable percentage
    res_invalid_reusable = client.post("/api/simulate", json={"code": "IND", "retention_boost_pct": 10.0, "reusable_materials_pct": -5.0})
    assert res_invalid_reusable.status_code == 422, "Expected 422 for negative reusable_materials_pct"
    print("✓ POST /api/simulate invalid reusable < 0 -> 422 Unprocessable Entity (Correct)")


def test_cors_preflight():
    res = client.options(
        "/api/global",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert res.status_code == 200, f"CORS preflight failed: {res.status_code}"
    assert "access-control-allow-origin" in res.headers
    print("✓ CORS preflight OPTIONS /api/global -> 200 OK")


def test_openapi_schema_generation():
    res = client.get("/openapi.json")
    assert res.status_code == 200, "OpenAPI generation failed"
    schema = res.json()
    assert "paths" in schema
    assert "/api/global" in schema["paths"]
    assert "/api/countries" in schema["paths"]
    assert "/api/country/{code}" in schema["paths"]
    assert "/api/simulate" in schema["paths"]
    assert "/api/contact" in schema["paths"]
    print("✓ GET /openapi.json -> 200 OK (OpenAPI spec complete and valid)")


def test_contact_endpoint():
    # 1. Valid submission
    payload = {
        "name": "Trishit & Krimsi",
        "email": "shahgamer2007@gmail.com",
        "message": "Testing EduCycle SDG 12 collaboration inquiry."
    }
    res = client.post("/api/contact", json=payload)
    assert res.status_code == 200, f"Contact failed: {res.status_code}, {res.text}"
    data = res.json()
    validated = ContactResponse.model_validate(data)
    assert validated.success is True
    assert "Thank you" in validated.message
    print("✓ POST /api/contact valid payload -> 200 OK (Validated schema & message receipt)")

    # 2. Validation error: missing fields
    res_err = client.post("/api/contact", json={"name": ""})
    assert res_err.status_code == 422, f"Expected 422 for empty name, got {res_err.status_code}"
    print("✓ POST /api/contact invalid payload -> 422 Unprocessable Entity (Correct)")


def test_frontend_static_serving():
    res = client.get("/frontend/")
    assert res.status_code == 200, f"Frontend static serving failed: {res.status_code}"
    assert "<!DOCTYPE html>" in res.text
    assert "LearnLens" in res.text or "EduCycle" in res.text

    res_css = client.get("/frontend/style.css")
    assert res_css.status_code == 200, f"Frontend style.css failed: {res_css.status_code}"

    res_mock = client.get("/frontend/mock_data.js")
    assert res_mock.status_code == 200, f"Frontend mock_data.js failed: {res_mock.status_code}"
    assert "MOCK_DB" in res_mock.text
    print("✓ Static files mounted at /frontend/ -> 200 OK (HTML, CSS, JS served correctly)")


if __name__ == "__main__":
    print("Starting Comprehensive EduCycle Enterprise Verification Suite...\n")
    test_root_and_security_headers()
    test_global()
    test_countries()
    test_country_profiles()
    test_unknown_country_and_validation()
    test_simulation_scenarios()
    test_simulation_boundary_and_validation()
    test_cors_preflight()
    test_openapi_schema_generation()
    test_contact_endpoint()
    test_frontend_static_serving()
    test_healthz()
    print("\n=================================================================")
    print("ALL ENTERPRISE VERIFICATION CHECKS PASSED WITH 100% SUCCESS!")
    print("=================================================================")
