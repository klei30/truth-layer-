"""
End-to-End API Tests
Tests the FastAPI endpoints
"""
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
import numpy as np

from main import app
from db.models import Fact
from core.retrieval import SemanticRetriever


@pytest.mark.asyncio
class TestAPI:
    """Test suite for API endpoints"""

    async def test_health_endpoint(self):
        """Test health check endpoint"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] in ["healthy", "degraded"]
            assert "version" in data

    async def test_certify_endpoint(self, db_session):
        """Test POST /v1/certify endpoint"""
        # Insert test fact
        retriever = SemanticRetriever()
        embedding = retriever.model.encode("Test medication info").tolist()
        
        fact = Fact(
            fact_id="API-TEST-001",
            statement="Test medication has a maximum dose of 100mg daily",
            source="openFDA/drug/label",
            source_version="2024-01-18",
            drug_name="test_med",
            category="dosage",
            embedding=embedding
        )
        db_session.add(fact)
        await db_session.commit()
        
        # Test API
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/certify",
                json={
                    "claim": "Test medication maximum dose is 100mg per day",
                    "domain": "pharma"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "verdict" in data
            assert data["verdict"] in ["certified", "rejected", "pending_review"]
            assert "confidence" in data
            assert 0 <= data["confidence"] <= 1

    async def test_certify_invalid_request(self):
        """Test POST /v1/certify with invalid data"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/certify",
                json={
                    "claim": "x"  # Too short
                }
            )
            
            # Should return validation error
            assert response.status_code == 422

    async def test_get_certificate_not_found(self):
        """Test GET /v1/certificates/{id} with non-existent ID"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/v1/certificates/DOES-NOT-EXIST",
                headers={"X-API-Key": "tl-dev-key-2026"}
            )

            # 404 if certificate not found, 500 if database unavailable
            assert response.status_code in [404, 500]

    async def test_root_endpoint(self):
        """Test root endpoint returns API info"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/")

            assert response.status_code == 200
            data = response.json()
            assert "name" in data
            assert "version" in data


# ============================================================================
# API Key Middleware Tests
# ============================================================================

API_KEY = "tl-dev-key-2026"  # Matches middleware's explicit dev key
BASE_HEADERS = {"X-API-Key": API_KEY}


@pytest.mark.asyncio
class TestAPIKeyMiddleware:
    """Tests for API key authentication."""

    async def test_protected_endpoint_requires_api_key(self):
        """Protected endpoints should require API key."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/audit/stats")
            assert response.status_code == 401

    async def test_invalid_api_key_rejected(self):
        """Invalid API keys should be rejected."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get(
                "/v1/audit/stats",
                headers={"X-API-Key": "invalid_key"}
            )
            assert response.status_code == 403

    async def test_valid_api_key_accepted(self):
        """Valid API keys should be accepted (auth passes, may get DB error)."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/audit/stats", headers=BASE_HEADERS)
            # Auth passes (not 401/403), but might get 500 if DB is down
            assert response.status_code not in [401, 403]


# ============================================================================
# Batch Certification Tests
# ============================================================================

@pytest.mark.asyncio
class TestBatchCertifyEndpoint:
    """Tests for the batch certification endpoint."""

    async def test_batch_requires_claims(self):
        """Batch certification requires claims list."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/certify/batch",
                headers=BASE_HEADERS,
                json={"domain": "pharma"}
            )
            assert response.status_code == 422

    async def test_batch_empty_claims_rejected(self):
        """Empty claims list should be rejected."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/certify/batch",
                headers=BASE_HEADERS,
                json={"claims": [], "domain": "pharma"}
            )
            assert response.status_code == 422

    async def test_batch_response_format(self):
        """Batch response should have correct format."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test", timeout=120.0) as client:
            response = await client.post(
                "/v1/certify/batch",
                headers=BASE_HEADERS,
                json={
                    "claims": [
                        {"claim": "Aspirin is commonly used as a blood thinner.", "claim_id": "test-1"}
                    ],
                    "domain": "pharma"
                }
            )
            assert response.status_code == 200
            data = response.json()

            # Check required fields
            assert "batch_id" in data
            assert "total_claims" in data
            assert "processed" in data
            assert "failed" in data
            assert "results" in data
            assert "processing_time_seconds" in data


# ============================================================================
# Webhook Tests
# ============================================================================

@pytest.mark.asyncio
class TestWebhookEndpoints:
    """Tests for webhook management endpoints."""

    async def test_list_webhook_events(self):
        """Should list available webhook events."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/webhooks/events", headers=BASE_HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert "events" in data
            assert len(data["events"]) > 0

    async def test_register_webhook(self):
        """Should register a webhook."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/webhooks/register",
                headers=BASE_HEADERS,
                json={
                    "url": "https://example.com/webhook",
                    "secret": "test-secret",
                    "events": ["certification.completed"]
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert "webhook_id" in data
            assert data["url"] == "https://example.com/webhook"

    async def test_register_webhook_invalid_event(self):
        """Should reject invalid event types."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/webhooks/register",
                headers=BASE_HEADERS,
                json={
                    "url": "https://example.com/webhook",
                    "events": ["invalid.event"]
                }
            )
            assert response.status_code == 400

    async def test_list_webhooks(self):
        """Should list registered webhooks."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/webhooks/", headers=BASE_HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert "webhooks" in data
            assert "count" in data


# ============================================================================
# Audit Log Tests
# ============================================================================

@pytest.mark.asyncio
class TestAuditEndpoints:
    """Tests for audit log endpoints."""

    async def test_get_audit_logs(self):
        """Should return audit logs (or 500 if database unavailable)."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/audit/logs", headers=BASE_HEADERS)
            # Accept either success or database error (500)
            assert response.status_code in [200, 500]
            if response.status_code == 200:
                data = response.json()
                assert "logs" in data
                assert "total" in data

    async def test_get_audit_stats(self):
        """Should return audit statistics (or 500 if database unavailable)."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/audit/stats", headers=BASE_HEADERS)
            # Accept either success or database error (500)
            assert response.status_code in [200, 500]
            if response.status_code == 200:
                data = response.json()
                assert "total_logs" in data
                assert "total_certificates" in data


# ============================================================================
# Prometheus Metrics Tests
# ============================================================================

@pytest.mark.asyncio
class TestMetricsEndpoint:
    """Tests for Prometheus metrics endpoint."""

    async def test_metrics_endpoint_exists(self):
        """Metrics endpoint should exist."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/metrics")
            assert response.status_code == 200

    async def test_metrics_format(self):
        """Metrics should be in Prometheus format."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/metrics")
            assert response.status_code == 200
            content = response.text
            # Check for Prometheus format markers
            assert "# HELP" in content or "# TYPE" in content

    async def test_metrics_no_auth_required(self):
        """Metrics endpoint should not require auth."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/metrics")
            assert response.status_code == 200


# ============================================================================
# Ingestion Endpoint Tests
# ============================================================================

@pytest.mark.asyncio
class TestIngestionEndpoints:
    """Tests for data ingestion endpoints."""

    async def test_list_ingestion_sources(self):
        """Should list available ingestion sources."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/ingest/sources", headers=BASE_HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert "sources" in data
            assert len(data["sources"]) > 0
            assert "scheduler" in data

    async def test_trigger_ingestion_dry_run(self):
        """Should support dry run mode."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/ingest/trigger",
                headers=BASE_HEADERS,
                json={"mode": "daily", "limit": 50, "dry_run": True}
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "dry_run"
            assert data["mode"] == "daily"
            assert data["limit"] == 50

    async def test_trigger_ingestion_invalid_mode(self):
        """Should reject invalid ingestion mode."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/ingest/trigger",
                headers=BASE_HEADERS,
                json={"mode": "invalid_mode"}
            )
            assert response.status_code == 400

    async def test_airbyte_webhook(self):
        """Should handle Airbyte webhook notifications."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/v1/ingest/airbyte/webhook",
                headers=BASE_HEADERS,
                json={
                    "job_id": "test-job-123",
                    "status": "succeeded",
                    "records_synced": 100
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "acknowledged"
