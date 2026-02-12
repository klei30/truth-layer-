"""
Unit Tests for Proof Generator
Tests cryptographic proof generation and verification
"""
import pytest
from datetime import datetime, timedelta
from core.certification import ProofGenerator


class TestProofGenerator:
    """Test suite for ProofGenerator"""

    def test_canonical_json_deterministic(self):
        """Test that canonical JSON is deterministic"""
        generator = ProofGenerator()
        
        data1 = {"b": 2, "a": 1, "c": 3}
        data2 = {"c": 3, "a": 1, "b": 2}
        
        json1 = generator._canonical_json(data1)
        json2 = generator._canonical_json(data2)
        
        assert json1 == json2, "Canonical JSON should be deterministic regardless of key order"
        assert '{"a":1,"b":2,"c":3}' == json1

    def test_proof_hash_generation(self):
        """Test proof hash generation"""
        generator = ProofGenerator()
        
        cert_data = {
            "certificate_id": "TEST-001",
            "claim_hash": "abc123",
            "verdict": "certified"
        }
        
        hash1 = generator._generate_proof_hash(cert_data)
        hash2 = generator._generate_proof_hash(cert_data)
        
        assert hash1 == hash2, "Same data should produce same hash"
        assert len(hash1) == 64, "SHA-256 hash should be 64 characters"

    def test_certificate_id_generation(self):
        """Test certificate ID format"""
        generator = ProofGenerator()
        
        cert_id = generator._generate_certificate_id("pharma")
        
        assert cert_id.startswith("TL-PHARMA-"), "Certificate ID should have correct prefix"
        assert len(cert_id.split("-")) == 4, "Certificate ID should have 4 parts"

    def test_create_certificate_data(self):
        """Test certificate data creation"""
        generator = ProofGenerator()
        
        evidence = [
            {"fact_id": "FDA-001", "statement": "Test fact", "similarity": 0.95}
        ]
        
        cert_data = generator.create_certificate_data(
            claim="Test claim",
            verdict="certified",
            evidence=evidence,
            entity_grounding=0.98,
            relation_preservation=0.96,
            confidence=0.95,
            domain="pharma",
            risk_level="low"
        )
        
        assert cert_data["verdict"] == "certified"
        assert cert_data["confidence_score"] == 0.95
        assert cert_data["entity_grounding"] == 0.98
        assert cert_data["relation_preservation"] == 0.96
        assert cert_data["risk_level"] == "low"
        assert "proof_hash" in cert_data
        assert len(cert_data["proof_hash"]) == 64

    def test_proof_verification_valid(self):
        """Test proof verification with valid certificate"""
        generator = ProofGenerator()
        
        evidence = [{"fact_id": "FDA-001"}]
        cert_data = generator.create_certificate_data(
            claim="Test",
            verdict="certified",
            evidence=evidence,
            confidence=0.95,
            domain="pharma"
        )
        
        proof_hash = cert_data["proof_hash"]
        is_valid = generator.verify_proof(cert_data, proof_hash)
        
        assert is_valid is True, "Valid proof should verify"

    def test_proof_verification_tampered(self):
        """Test proof verification detects tampering"""
        generator = ProofGenerator()
        
        evidence = [{"fact_id": "FDA-001"}]
        cert_data = generator.create_certificate_data(
            claim="Test",
            verdict="certified",
            evidence=evidence,
            confidence=0.95,
            domain="pharma"
        )
        
        # Tamper with data
        cert_data["confidence_score"] = 0.50
        
        is_valid = generator.verify_proof(cert_data, cert_data["proof_hash"])
        
        assert is_valid is False, "Tampered proof should not verify"
