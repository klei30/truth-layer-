"""
Integration Tests for Certification Engine
Tests the end-to-end certification workflow
"""
import pytest
import numpy as np
from sqlalchemy import select

from core.certification import CertificationEngine
from core.retrieval import SemanticRetriever
from db.models import Fact, Certificate


@pytest.mark.asyncio
class TestCertificationEngine:
    """Test suite for CertificationEngine"""

    async def test_certify_with_good_evidence(self, db_session):
        """Test certification with strong evidence"""
        # Insert test facts
        retriever = SemanticRetriever()
        embedding = retriever.model.encode("Ibuprofen maximum dose is 3200mg").tolist()
        
        fact = Fact(
            fact_id="TEST-FACT-001",
            statement="The maximum daily dose of ibuprofen is 3200mg for adults",
            source="openFDA/drug/label",
            source_version="2024-01-18",
            drug_name="ibuprofen",
            category="dosage",
            embedding=embedding
        )
        db_session.add(fact)
        await db_session.commit()
        
        # Test certification
        engine = CertificationEngine()
        result = await engine.certify(
            session=db_session,
            claim="Ibuprofen maximum daily dose is 3200mg for adults",
            domain="pharma"
        )
        
        assert result["verdict"] in ["certified", "pending_review"]
        assert 0 <= result["confidence"] <= 1
        assert result["risk_level"] in ["low", "medium", "high"]
        
        if result["verdict"] == "certified":
            assert result["certificate_id"] is not None
            assert result["proof_hash"] is not None
            assert len(result["evidence"]) > 0

    async def test_certify_without_evidence(self, db_session):
        """Test certification fails without evidence"""
        engine = CertificationEngine()
        
        result = await engine.certify(
            session=db_session,
            claim="This drug does not exist in the database",
            domain="pharma"
        )
        
        assert result["verdict"] == "rejected"
        assert result["confidence"] == 0.0
        assert "No authoritative evidence found" in result["rejection_reasons"]

    async def test_certify_high_risk_claim(self, db_session):
        """Test that high-risk claims route to expert review"""
        # Insert test fact
        retriever = SemanticRetriever()
        embedding = retriever.model.encode("Drug can cause death").tolist()
        
        fact = Fact(
            fact_id="TEST-RISK-001",
            statement="This medication may cause fatal reactions in some patients",
            source="openFDA/drug/label",
            source_version="2024-01-18",
            drug_name="test_drug",
            category="warning",
            embedding=embedding
        )
        db_session.add(fact)
        await db_session.commit()
        
        # Test with high-risk keyword
        engine = CertificationEngine()
        result = await engine.certify(
            session=db_session,
            claim="This drug can cause death in patients",
            domain="pharma"
        )
        
        # Should route to expert due to high-risk term
        assert result["risk_level"] == "high"
        assert result["requires_expert"] is True

    async def test_certificate_saved_to_database(self, db_session):
        """Test that certified claims save certificate to database"""
        # Insert high-quality test fact
        retriever = SemanticRetriever()
        embedding = retriever.model.encode("Aspirin 325mg for pain relief").tolist()
        
        fact = Fact(
            fact_id="TEST-CERT-001",
            statement="Aspirin is available in 325mg tablets for pain relief and fever reduction",
            source="openFDA/drug/label",
            source_version="2024-01-18",
            drug_name="aspirin",
            category="dosage",
            embedding=embedding
        )
        db_session.add(fact)
        await db_session.commit()
        
        # Certify claim
        engine = CertificationEngine()
        result = await engine.certify(
            session=db_session,
            claim="Aspirin 325mg tablets are used for pain relief",
            domain="pharma"
        )
        
        if result["verdict"] == "certified":
            # Check certificate was saved
            stmt = select(Certificate).where(Certificate.id == result["certificate_id"])
            cert_result = await db_session.execute(stmt)
            certificate = cert_result.scalar_one_or_none()
            
            assert certificate is not None
            assert certificate.verdict == "certified"
            assert certificate.proof_hash == result["proof_hash"]
