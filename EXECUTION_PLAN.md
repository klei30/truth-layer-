# TruthLayer: Research-Backed Execution Plan

## Executive Summary

Build an AI verification/certification platform that validates AI-generated claims against authoritative data sources. This system addresses the **Model Collapse Problem** and the **Generative AI Trust Paradox** by providing external verification infrastructure that AI companies will increasingly require.

**Core Thesis:** AI models trained on synthetic data will collapse without external verification. TruthLayer becomes that external verifier—a necessity, not an option.

---

## Part 1: Research Foundation

### 1.1 Why This System Is Inevitable (Academic Proof)

#### Model Collapse Evidence

**Paper: "Escaping Model Collapse via Synthetic Data Verification" (arXiv:2510.16657)**
- **Key Finding:** Injecting information through an external synthetic data verifier is the ONLY way to stop model performance from deteriorating
- **Implication:** AI companies MUST use external verification or face degradation
- **Technical Requirement:** Verifier reliability is essential—imperfect verification leads to diminishing returns

**Paper: "A Theoretical Perspective: How to Prevent Model Collapse" (arXiv:2502.18865)**
- **Key Finding:** A constant proportion of clean, real data ensures convergence
- **Concept Introduced:** "Recursive Stability" - explains why some models collapse while others survive
- **Implication:** TruthLayer provides the "clean data anchor" that prevents collapse

#### The Trust Crisis

**Paper: "The Generative AI Paradox" (arXiv:2601.00306)**
- **Key Finding:** Without provenance infrastructure, societies will rationally discount ALL digital evidence
- **The Paradox:** As synthetic content becomes ubiquitous, trust collapses entirely
- **Implication:** TruthLayer IS the provenance infrastructure the world needs

### 1.2 Technical Architecture Validation

#### HalluGraph Framework (arXiv:2512.01659)
- **Method:** Graph-theoretic hallucination detection via knowledge graph alignment
- **Metrics to Implement:**
  - **Entity Grounding (EG):** Do entities in the response exist in source documents?
  - **Relation Preservation (RP):** Are asserted relationships supported by context?
- **Results:** AUC = 0.979 on structured documents with 20+ entities
- **Application:** Use for Legal/Medical verification with full audit trails

#### Agentic Verifier Research (arXiv:2512.03438)
- **Critical Finding:** "Agents invariably collapse to ungrounded solutions during RL without online verification"
- **Implication:** Real-time verification is non-negotiable for AI agents
- **Requirements:**
  - Continuous verification during operation (not just post-hoc)
  - Handle heterogeneous scoring demands
  - Context-aware, adaptive metrics

#### MathLedger: Ledger-Attested Learning (arXiv:2601.00816)
- **Concept:** Reflexive Formal Learning where updates are driven by verifier outcomes
- **Key Features:**
  - Canonical JSON hashing for deterministic records
  - Fail-closed governance triggers
  - Artifact classification for auditability
- **Application:** Implement similar proof generation for certificates

### 1.3 Regulatory & IP Moats

#### AI Model Passport (arXiv:2506.22358)
- **Framework:** Structured documentation capturing metadata across AI model lifecycle
- **Key Capability:** Creates verifiable digital identity for AI models
- **Application:** TruthLayer Certification = "Passport stamp" for AI outputs

#### TrainProVe: Data Provenance (arXiv:2503.09122)
- **Achievement:** 99% accuracy detecting unauthorized synthetic training data
- **Method:** Generalization error bounds + distribution distance analysis
- **Application:** Scanning tool for new clients to verify their AI's training data

---

## Part 2: System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                    │
│         (LLM Apps, AI Agents, Healthcare Systems, Pharma Workflows)         │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          TRUTHLAYER PUBLIC API                               │
│                              (FastAPI)                                       │
│  ┌─────────────┐  ┌─────────────────┐  ┌─────────────┐  ┌──────────────┐   │
│  │ POST /v1/   │  │ GET /v1/        │  │ GET /v1/    │  │ GET /v1/     │   │
│  │ certify     │  │ certificates/{id}│  │ status      │  │ proofs/{id}  │   │
│  └─────────────┘  └─────────────────┘  └─────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     VERIFICATION ENGINE (Research-Backed)                    │
│                                                                              │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────┐  │
│  │  RETRIEVAL       │  │  HALLU-GRAPH     │  │  CONFIDENCE SCORING      │  │
│  │  (pgvector)      │→ │  DETECTION       │→ │  (Cleanlab)              │  │
│  │                  │  │  • Entity Ground │  │  • Label quality         │  │
│  │  Semantic search │  │  • Relation Pres │  │  • Uncertainty quant     │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────────────┘  │
│           │                     │                        │                  │
│           ▼                     ▼                        ▼                  │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    CERTIFICATION DECISION ENGINE                      │  │
│  │                                                                       │  │
│  │  IF entity_grounding >= 0.95 AND relation_preservation >= 0.90       │  │
│  │     AND confidence >= 0.90 AND all_validations_passed:               │  │
│  │       → CERTIFIED                                                     │  │
│  │  ELIF needs_expert_review:                                           │  │
│  │       → ROUTE TO HUMAN AUTHORITY                                     │  │
│  │  ELSE:                                                                │  │
│  │       → REJECTED                                                      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                    │                                          │
                    ▼                                          ▼
┌───────────────────────────────────┐    ┌────────────────────────────────────┐
│     EXPERT AUTHORITY LAYER        │    │    PROOF & ATTESTATION LAYER       │
│                                   │    │    (MathLedger-Inspired)            │
│  ┌─────────────────────────────┐  │    │                                    │
│  │   Argilla (Annotation)      │  │    │  ┌──────────────────────────────┐  │
│  │   • Binary verdicts only    │  │    │  │  Canonical JSON Hashing      │  │
│  │   • No rewriting            │  │    │  │  • Deterministic proofs      │  │
│  └─────────────────────────────┘  │    │  │  • SHA-256 certificates      │  │
│  ┌─────────────────────────────┐  │    │  └──────────────────────────────┘  │
│  │   Temporal (Workflows)      │  │    │  ┌──────────────────────────────┐  │
│  │   • Async job management    │  │    │  │  Audit Trail                 │  │
│  │   • SLA enforcement         │  │    │  │  • Immutable logs            │  │
│  └─────────────────────────────┘  │    │  │  • Full reproducibility      │  │
│  ┌─────────────────────────────┐  │    │  └──────────────────────────────┘  │
│  │   Expert Pool               │  │    │  ┌──────────────────────────────┐  │
│  │   • PharmDs (medical)       │  │    │  │  AI Model Passport           │  │
│  │   • JDs (legal)             │  │    │  │  • Certificate = stamp       │  │
│  │   • CPAs (financial)        │  │    │  │  • Lifecycle tracking        │  │
│  └─────────────────────────────┘  │    │  └──────────────────────────────┘  │
└───────────────────────────────────┘    └────────────────────────────────────┘
                                                           │
                                                           ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     AUTHORITATIVE DATA LAYER (Truth Base)                    │
│                                                                              │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────────────────┐ │
│  │   Airbyte      │  │   openFDA API  │  │   Knowledge Graph Builder      │ │
│  │   (Ingestion)  │  │   (Source)     │  │   • Entity extraction          │ │
│  │                │  │                │  │   • Relation mapping           │ │
│  │   Daily sync   │  │   Drug labels  │  │   • For HalluGraph detection   │ │
│  └────────────────┘  └────────────────┘  └────────────────────────────────┘ │
│                                                                              │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────────────────┐ │
│  │   PostgreSQL   │  │   DVC          │  │   Sentence Transformers        │ │
│  │   + pgvector   │  │   (Versioning) │  │   (Embeddings)                 │ │
│  │                │  │                │  │                                │ │
│  │   Facts + KG   │  │   Immutable    │  │   all-MiniLM-L6-v2             │ │
│  └────────────────┘  └────────────────┘  └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Technology Stack

| Layer | Tool | Purpose | Research Justification |
|-------|------|---------|------------------------|
| **API** | FastAPI | REST API | Industry standard, async support |
| **Vector DB** | PostgreSQL + pgvector | Semantic search | 9x faster, 40-80% cost reduction vs specialized DBs |
| **Knowledge Graph** | Custom + NetworkX | HalluGraph detection | Paper: AUC 0.979 for entity/relation verification |
| **Validation** | Great Expectations | Rule-based checks | 60% fewer data quality incidents reported |
| **Confidence** | Cleanlab | ML uncertainty | Peer-reviewed (JAIR '21), label quality scoring |
| **Embeddings** | Sentence Transformers | Semantic similarity | 15,000+ pre-trained models on HuggingFace |
| **Expert UI** | Argilla | Human annotation | Apache 2.0, LLM-optimized, RLHF support |
| **Workflows** | Temporal | Async jobs | MIT license, used by Stripe, Netflix, Coinbase |
| **Data Pipeline** | Airbyte | ETL from FDA | 600+ connectors, agent-native SDKs |
| **Versioning** | DVC | Dataset snapshots | Git-like for data, immutable versions |
| **Cache** | Redis | Response cache | <200ms target latency |
| **Monitoring** | Prometheus + Grafana | Observability | Industry standard |

---

## Part 3: Core Algorithms (Research-Derived)

### 3.1 HalluGraph-Inspired Detection

```python
# core/detection/hallugraph.py
"""
Implements Entity Grounding (EG) and Relation Preservation (RP)
Based on arXiv:2512.01659
"""
from dataclasses import dataclass
import networkx as nx
from typing import List, Tuple

@dataclass
class HalluGraphResult:
    entity_grounding: float      # 0.0 - 1.0
    relation_preservation: float  # 0.0 - 1.0
    ungrounded_entities: List[str]
    unsupported_relations: List[Tuple[str, str, str]]
    is_hallucination: bool

class HalluGraphDetector:
    """
    Detects hallucinations via knowledge graph alignment.

    The key insight from the paper:
    - Extract KG from source documents (facts)
    - Extract KG from AI response (claim)
    - Measure structural alignment
    """

    def __init__(self, entity_extractor, relation_extractor):
        self.entity_extractor = entity_extractor
        self.relation_extractor = relation_extractor

    def build_knowledge_graph(self, text: str) -> nx.DiGraph:
        """Extract entities and relations into a directed graph"""
        G = nx.DiGraph()

        # Extract entities (nodes)
        entities = self.entity_extractor.extract(text)
        for entity in entities:
            G.add_node(entity.text, type=entity.label)

        # Extract relations (edges)
        relations = self.relation_extractor.extract(text)
        for rel in relations:
            G.add_edge(rel.subject, rel.object, relation=rel.predicate)

        return G

    def calculate_entity_grounding(
        self,
        response_kg: nx.DiGraph,
        source_kg: nx.DiGraph
    ) -> Tuple[float, List[str]]:
        """
        Entity Grounding (EG): What proportion of response entities
        exist in the source documents?

        EG = |entities_response ∩ entities_source| / |entities_response|
        """
        response_entities = set(response_kg.nodes())
        source_entities = set(source_kg.nodes())

        grounded = response_entities & source_entities
        ungrounded = response_entities - source_entities

        if not response_entities:
            return 1.0, []

        eg_score = len(grounded) / len(response_entities)
        return eg_score, list(ungrounded)

    def calculate_relation_preservation(
        self,
        response_kg: nx.DiGraph,
        source_kg: nx.DiGraph
    ) -> Tuple[float, List[Tuple[str, str, str]]]:
        """
        Relation Preservation (RP): What proportion of response relations
        are supported by source documents?

        RP = |relations_response ∩ relations_source| / |relations_response|
        """
        response_relations = set(
            (u, v, d['relation'])
            for u, v, d in response_kg.edges(data=True)
        )
        source_relations = set(
            (u, v, d['relation'])
            for u, v, d in source_kg.edges(data=True)
        )

        preserved = response_relations & source_relations
        unsupported = response_relations - source_relations

        if not response_relations:
            return 1.0, []

        rp_score = len(preserved) / len(response_relations)
        return rp_score, list(unsupported)

    def detect(
        self,
        claim: str,
        source_documents: List[str],
        eg_threshold: float = 0.95,
        rp_threshold: float = 0.90
    ) -> HalluGraphResult:
        """
        Main detection method.

        Returns hallucination detection result with interpretable metrics.
        """
        # Build KG from claim
        claim_kg = self.build_knowledge_graph(claim)

        # Build combined KG from all source documents
        source_kg = nx.DiGraph()
        for doc in source_documents:
            doc_kg = self.build_knowledge_graph(doc)
            source_kg = nx.compose(source_kg, doc_kg)

        # Calculate metrics
        eg_score, ungrounded = self.calculate_entity_grounding(claim_kg, source_kg)
        rp_score, unsupported = self.calculate_relation_preservation(claim_kg, source_kg)

        # Determine if hallucination
        is_hallucination = (eg_score < eg_threshold) or (rp_score < rp_threshold)

        return HalluGraphResult(
            entity_grounding=eg_score,
            relation_preservation=rp_score,
            ungrounded_entities=ungrounded,
            unsupported_relations=unsupported,
            is_hallucination=is_hallucination
        )
```

### 3.2 Certification Engine with Model Collapse Prevention

```python
# core/certification/engine.py
"""
Main certification engine implementing research insights:
- External verifier role (arXiv:2510.16657)
- Recursive stability via clean data (arXiv:2502.18865)
- Online verification requirement (arXiv:2512.03438)
"""
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime, timedelta
import hashlib
import json

@dataclass
class CertificationResult:
    verdict: str  # "certified", "rejected", "pending_review"
    confidence: float
    entity_grounding: float
    relation_preservation: float
    evidence: List[dict]
    certificate_id: Optional[str]
    proof_hash: Optional[str]
    requires_expert: bool
    rejection_reasons: List[str]

class CertificationEngine:
    """
    The external verifier that prevents model collapse.

    From arXiv:2510.16657:
    "Injecting information through an external synthetic data verifier
    is the only way to stop model performance from deteriorating."

    This engine IS that verifier.
    """

    def __init__(
        self,
        retriever,           # Semantic search over facts
        hallugraph_detector, # Entity/relation grounding
        confidence_scorer,   # Cleanlab integration
        rule_validator,      # Great Expectations
        expert_router,       # Temporal workflow trigger
        proof_generator      # Certificate creation
    ):
        self.retriever = retriever
        self.detector = hallugraph_detector
        self.scorer = confidence_scorer
        self.validator = rule_validator
        self.router = expert_router
        self.prover = proof_generator

        # Thresholds (from HalluGraph paper: AUC 0.979 achieved)
        self.ENTITY_GROUNDING_THRESHOLD = 0.95
        self.RELATION_PRESERVATION_THRESHOLD = 0.90
        self.CONFIDENCE_THRESHOLD = 0.90

    async def certify(
        self,
        claim: str,
        context: Optional[dict] = None,
        domain: str = "pharma"
    ) -> CertificationResult:
        """
        Main certification flow.

        This implements "online verification" as required by arXiv:2512.03438:
        "Agents invariably collapse to ungrounded solutions without online verification"
        """
        rejection_reasons = []

        # Step 1: Retrieve authoritative evidence
        # This is the "clean data anchor" from arXiv:2502.18865
        evidence = await self.retriever.retrieve(claim, domain=domain, k=10)

        if not evidence:
            return CertificationResult(
                verdict="rejected",
                confidence=0.0,
                entity_grounding=0.0,
                relation_preservation=0.0,
                evidence=[],
                certificate_id=None,
                proof_hash=None,
                requires_expert=False,
                rejection_reasons=["No authoritative evidence found"]
            )

        # Step 2: HalluGraph detection (arXiv:2512.01659)
        source_texts = [e["statement"] for e in evidence]
        detection = self.detector.detect(
            claim=claim,
            source_documents=source_texts,
            eg_threshold=self.ENTITY_GROUNDING_THRESHOLD,
            rp_threshold=self.RELATION_PRESERVATION_THRESHOLD
        )

        if detection.is_hallucination:
            if detection.entity_grounding < self.ENTITY_GROUNDING_THRESHOLD:
                rejection_reasons.append(
                    f"Entity grounding too low: {detection.entity_grounding:.2f} "
                    f"(threshold: {self.ENTITY_GROUNDING_THRESHOLD})"
                )
                rejection_reasons.append(
                    f"Ungrounded entities: {detection.ungrounded_entities}"
                )
            if detection.relation_preservation < self.RELATION_PRESERVATION_THRESHOLD:
                rejection_reasons.append(
                    f"Relation preservation too low: {detection.relation_preservation:.2f} "
                    f"(threshold: {self.RELATION_PRESERVATION_THRESHOLD})"
                )

        # Step 3: Rule validation (Great Expectations)
        validation_result = await self.validator.validate(claim, evidence, domain)
        if not validation_result.passed:
            rejection_reasons.extend(validation_result.failed_expectations)

        # Step 4: Confidence scoring (Cleanlab)
        confidence = self.scorer.score(claim, evidence, context)

        # Step 5: Certification decision
        all_checks_passed = (
            not detection.is_hallucination
            and validation_result.passed
            and confidence >= self.CONFIDENCE_THRESHOLD
        )

        # Step 6: Expert routing if needed
        requires_expert = self.router.should_route(
            confidence=confidence,
            claim=claim,
            detection_result=detection
        )

        if all_checks_passed:
            # Generate proof (MathLedger-inspired canonical hashing)
            certificate = await self.prover.create(
                claim=claim,
                evidence=evidence,
                detection=detection,
                confidence=confidence,
                validation=validation_result
            )

            return CertificationResult(
                verdict="certified",
                confidence=confidence,
                entity_grounding=detection.entity_grounding,
                relation_preservation=detection.relation_preservation,
                evidence=evidence,
                certificate_id=certificate.id,
                proof_hash=certificate.proof_hash,
                requires_expert=False,
                rejection_reasons=[]
            )

        elif requires_expert:
            # Route to human authority
            await self.router.create_expert_task(
                claim=claim,
                evidence=evidence,
                detection=detection,
                confidence=confidence
            )

            return CertificationResult(
                verdict="pending_review",
                confidence=confidence,
                entity_grounding=detection.entity_grounding,
                relation_preservation=detection.relation_preservation,
                evidence=evidence,
                certificate_id=None,
                proof_hash=None,
                requires_expert=True,
                rejection_reasons=rejection_reasons
            )

        else:
            return CertificationResult(
                verdict="rejected",
                confidence=confidence,
                entity_grounding=detection.entity_grounding,
                relation_preservation=detection.relation_preservation,
                evidence=evidence,
                certificate_id=None,
                proof_hash=None,
                requires_expert=False,
                rejection_reasons=rejection_reasons
            )
```

### 3.3 Proof Generation (MathLedger-Inspired)

```python
# core/certification/proof_generator.py
"""
Implements ledger-attested proof generation.
Based on concepts from arXiv:2601.00816 (MathLedger)

Key principles:
- Canonical JSON hashing for determinism
- Fail-closed governance
- Full audit trail reproducibility
"""
import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional
import uuid

class ProofGenerator:
    """
    Generates cryptographically verifiable certificates.

    From MathLedger: "canonical JSON hashing and artifact classification"
    enables "auditability at scale"
    """

    def __init__(self, db_session, certificate_validity_days: int = 365):
        self.db = db_session
        self.validity_days = certificate_validity_days

    def _canonical_json(self, data: dict) -> str:
        """
        Produce canonical JSON for deterministic hashing.

        Rules:
        - Keys sorted alphabetically
        - No whitespace
        - UTF-8 encoding
        - Dates as ISO 8601 strings
        """
        def serialize(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            if hasattr(obj, '__dict__'):
                return obj.__dict__
            return obj

        return json.dumps(
            data,
            sort_keys=True,
            separators=(',', ':'),
            default=serialize,
            ensure_ascii=False
        )

    def _generate_proof_hash(self, certificate_data: dict) -> str:
        """
        Generate SHA-256 hash of canonical certificate data.

        This hash is:
        - Deterministic (same input = same hash)
        - Verifiable (anyone can recompute)
        - Tamper-evident (any change = different hash)
        """
        canonical = self._canonical_json(certificate_data)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

    def _generate_certificate_id(self, domain: str) -> str:
        """Generate unique certificate ID with domain prefix"""
        timestamp = datetime.utcnow().strftime('%Y%m%d')
        unique = uuid.uuid4().hex[:8].upper()
        return f"TL-{domain.upper()}-{timestamp}-{unique}"

    async def create(
        self,
        claim: str,
        evidence: list,
        detection,
        confidence: float,
        validation,
        domain: str = "pharma",
        expert_verdict: Optional[dict] = None
    ):
        """
        Create an immutable, verifiable certificate.

        The certificate serves as an "AI Model Passport stamp" (arXiv:2506.22358)
        proving this output was verified at this point in time.
        """
        now = datetime.utcnow()
        expires = now + timedelta(days=self.validity_days)

        certificate_id = self._generate_certificate_id(domain)
        claim_hash = hashlib.sha256(claim.encode('utf-8')).hexdigest()

        # Collect all verification data for the proof
        certificate_data = {
            "certificate_id": certificate_id,
            "claim_hash": claim_hash,
            "verdict": "certified",
            "domain": domain,

            # Evidence chain
            "facts_used": sorted([e["fact_id"] for e in evidence]),
            "dataset_versions": sorted(list(set(e["source_version"] for e in evidence))),

            # Verification metrics
            "entity_grounding": round(detection.entity_grounding, 4),
            "relation_preservation": round(detection.relation_preservation, 4),
            "confidence": round(confidence, 4),

            # Validation details
            "validation_passed": validation.passed,
            "validation_checks": validation.checks_performed,

            # Expert review (if applicable)
            "expert_verdict": expert_verdict,

            # Timestamps
            "issued_at": now.isoformat(),
            "expires_at": expires.isoformat()
        }

        # Generate deterministic proof hash
        proof_hash = self._generate_proof_hash(certificate_data)
        certificate_data["proof_hash"] = proof_hash

        # Persist to database
        certificate = await self.db.create_certificate(
            id=certificate_id,
            claim_hash=claim_hash,
            claim_text=claim,
            data=certificate_data,
            proof_hash=proof_hash,
            issued_at=now,
            expires_at=expires
        )

        # Create audit log entry
        await self.db.create_audit_log(
            certificate_id=certificate_id,
            action="created",
            actor="system",
            details={"verification_metrics": {
                "entity_grounding": detection.entity_grounding,
                "relation_preservation": detection.relation_preservation,
                "confidence": confidence
            }}
        )

        return certificate

    async def verify(self, certificate_id: str) -> dict:
        """
        Verify a certificate's integrity by recomputing its proof hash.

        This enables anyone to independently verify that a certificate
        has not been tampered with.
        """
        certificate = await self.db.get_certificate(certificate_id)
        if not certificate:
            return {"valid": False, "reason": "Certificate not found"}

        # Reconstruct certificate data and recompute hash
        stored_hash = certificate.proof_hash
        certificate.proof_hash = None  # Remove for recomputation

        recomputed_hash = self._generate_proof_hash(certificate.data)

        if recomputed_hash != stored_hash:
            return {
                "valid": False,
                "reason": "Proof hash mismatch - certificate may be tampered"
            }

        # Check expiration
        if datetime.utcnow() > certificate.expires_at:
            return {
                "valid": False,
                "reason": "Certificate expired",
                "expired_at": certificate.expires_at.isoformat()
            }

        return {
            "valid": True,
            "certificate_id": certificate_id,
            "issued_at": certificate.issued_at.isoformat(),
            "expires_at": certificate.expires_at.isoformat()
        }
```

---

## Part 4: Project Structure

```
truthlayer/
├── api/                              # PUBLIC API LAYER
│   ├── v1/
│   │   ├── __init__.py
│   │   ├── certify.py               # POST /v1/certify
│   │   ├── certificates.py          # GET /v1/certificates/{id}
│   │   ├── proofs.py                # GET /v1/proofs/{id}
│   │   └── status.py                # GET /v1/status
│   ├── dependencies.py              # Auth, rate limiting
│   ├── schemas.py                   # Pydantic models
│   └── middleware.py
│
├── core/                             # VERIFICATION ENGINE
│   ├── detection/
│   │   ├── __init__.py
│   │   ├── hallugraph.py            # Entity Grounding + Relation Preservation
│   │   ├── entity_extractor.py      # NER for knowledge graph
│   │   └── relation_extractor.py    # Relation extraction
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── semantic_search.py       # pgvector queries
│   │   └── fact_matcher.py
│   ├── validation/
│   │   ├── __init__.py
│   │   ├── rules.py                 # Great Expectations integration
│   │   └── pharma_rules.py          # FDA-specific validations
│   ├── scoring/
│   │   ├── __init__.py
│   │   └── confidence.py            # Cleanlab integration
│   ├── routing/
│   │   ├── __init__.py
│   │   └── expert_router.py         # Human authority routing
│   └── certification/
│       ├── __init__.py
│       ├── engine.py                # Main certification logic
│       └── proof_generator.py       # MathLedger-inspired proofs
│
├── integrations/                     # OSS TOOL ADAPTERS
│   ├── argilla/
│   ├── cleanlab/
│   ├── great_expectations/
│   ├── pgvector/
│   └── sentence_transformers/
│
├── data/                             # DATA PIPELINES
│   ├── ingestion/
│   │   ├── fda_connector.py         # openFDA API
│   │   └── airbyte_sync.py
│   ├── processing/
│   │   ├── normalizer.py            # Fact normalization
│   │   ├── kg_builder.py            # Knowledge graph construction
│   │   └── embedder.py
│   └── versioning/
│       └── dvc_manager.py
│
├── db/
│   ├── models.py                    # SQLAlchemy models
│   ├── session.py
│   └── migrations/
│
├── workers/
│   ├── temporal_workflows.py
│   └── expert_jobs.py
│
├── config/
│   ├── settings.py
│   └── logging.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
│
├── great_expectations/              # GE configs
├── dvc/                             # DVC configs
├── main.py
├── requirements.txt
└── README.md
```

---

## Part 5: Execution Timeline

### Phase 1: Foundation (Weeks 1-2)
**Goal:** Infrastructure + FDA data ingestion

| Day | Task | Deliverable |
|-----|------|-------------|
| 1-2 | Set up dev environment | Python env, Docker, Git repo |
| 3-4 | Deploy PostgreSQL + pgvector + Redis | Running databases |
| 5-7 | Deploy Airbyte, configure openFDA connector | Daily sync running |
| 8-10 | FDA data normalization | 10K+ facts in database |
| 11-14 | Embedding generation + DVC setup | Searchable fact base |

### Phase 2: Detection Engine (Weeks 3-4)
**Goal:** Implement HalluGraph-inspired detection

| Day | Task | Deliverable |
|-----|------|-------------|
| 15-17 | Entity extraction (spaCy/custom NER) | Entity extractor working |
| 18-20 | Relation extraction | Relation extractor working |
| 21-24 | HalluGraph detector implementation | EG + RP metrics working |
| 25-28 | Great Expectations rules for pharma | Validation rules |

### Phase 3: Certification Engine (Weeks 5-6)
**Goal:** Full certification pipeline

| Day | Task | Deliverable |
|-----|------|-------------|
| 29-32 | Cleanlab confidence scoring | Scorer integrated |
| 33-35 | Certification decision engine | Engine working |
| 36-38 | Proof generator (canonical hashing) | Proofs generated |
| 39-42 | FastAPI endpoints | API working |

### Phase 4: Expert Layer (Weeks 7-8)
**Goal:** Human-in-the-loop with Argilla + Temporal

| Day | Task | Deliverable |
|-----|------|-------------|
| 43-46 | Deploy Argilla | Expert UI running |
| 47-50 | Temporal workflows | Async routing working |
| 51-54 | Expert routing logic | Full pipeline working |
| 55-56 | Integration testing | E2E tests passing |

### Phase 5: Hardening (Weeks 9-10)
**Goal:** Production-ready system

| Day | Task | Deliverable |
|-----|------|-------------|
| 57-60 | Rate limiting + auth | Security implemented |
| 61-63 | Performance optimization (<200ms) | Latency targets met |
| 64-66 | Monitoring (Prometheus + Grafana) | Dashboards working |
| 67-70 | Load testing + bug fixes | System stable |

### Phase 6: Demo & Launch (Weeks 11-12)
**Goal:** Proof-of-hallucination demo + first customers

| Day | Task | Deliverable |
|-----|------|-------------|
| 71-75 | LLM hallucination testing (1000+ facts) | Error report |
| 76-78 | Demo dashboard | Visual demo |
| 79-80 | Sales materials | Pitch deck, one-pager |
| 81-84 | Customer outreach | 10+ discovery calls |

---

## Part 6: Database Schema

```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Authoritative facts (the "clean data anchor")
CREATE TABLE facts (
    fact_id TEXT PRIMARY KEY,
    statement TEXT NOT NULL,
    source TEXT NOT NULL,
    source_version TEXT NOT NULL,
    drug_name TEXT,
    category TEXT,  -- dosage, indication, contraindication, etc.
    jurisdiction TEXT DEFAULT 'US',
    embedding vector(384),

    -- Knowledge graph components
    entities JSONB,  -- Extracted entities for HalluGraph
    relations JSONB, -- Extracted relations for HalluGraph

    metadata JSONB,
    valid_from TIMESTAMP,
    valid_to TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Vector similarity index
CREATE INDEX facts_embedding_idx ON facts
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Text search index
CREATE INDEX facts_statement_idx ON facts USING gin(to_tsvector('english', statement));

-- Certificates (immutable proofs)
CREATE TABLE certificates (
    id TEXT PRIMARY KEY,  -- TL-PHARMA-20260115-ABC123
    claim_hash TEXT NOT NULL,
    claim_text TEXT NOT NULL,
    domain TEXT NOT NULL,
    verdict TEXT NOT NULL,  -- certified, rejected

    -- Verification metrics (HalluGraph)
    entity_grounding FLOAT NOT NULL,
    relation_preservation FLOAT NOT NULL,
    confidence FLOAT NOT NULL,

    -- Evidence chain
    facts_used JSONB NOT NULL,
    dataset_versions JSONB NOT NULL,
    validation_results JSONB NOT NULL,

    -- Expert review
    expert_verdict JSONB,
    expert_id TEXT,

    -- Proof (MathLedger-inspired)
    proof_hash TEXT NOT NULL,
    certificate_data JSONB NOT NULL,

    -- Lifecycle
    issued_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    revoked_at TIMESTAMP,
    revocation_reason TEXT,

    -- Customer
    customer_id TEXT NOT NULL,

    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX certificates_customer_idx ON certificates(customer_id);
CREATE INDEX certificates_issued_idx ON certificates(issued_at);

-- Audit logs (complete traceability)
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    certificate_id TEXT REFERENCES certificates(id),
    action TEXT NOT NULL,  -- created, verified, expired, revoked
    actor TEXT NOT NULL,   -- system, expert:{id}, admin:{id}
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    timestamp TIMESTAMP DEFAULT NOW()
);

CREATE INDEX audit_logs_certificate_idx ON audit_logs(certificate_id);
CREATE INDEX audit_logs_timestamp_idx ON audit_logs(timestamp);

-- Expert review tasks (Argilla integration)
CREATE TABLE expert_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_text TEXT NOT NULL,
    claim_hash TEXT NOT NULL,
    evidence JSONB NOT NULL,

    -- Detection results
    entity_grounding FLOAT NOT NULL,
    relation_preservation FLOAT NOT NULL,
    confidence FLOAT NOT NULL,

    -- Routing
    priority TEXT DEFAULT 'normal',  -- low, normal, high, urgent
    domain TEXT NOT NULL,

    -- Status
    status TEXT DEFAULT 'pending',  -- pending, assigned, completed, expired
    assigned_to TEXT,
    argilla_task_id TEXT,

    -- Verdict
    verdict TEXT,  -- confirmed, rejected, unclear
    expert_notes TEXT,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    assigned_at TIMESTAMP,
    completed_at TIMESTAMP,
    deadline TIMESTAMP
);

CREATE INDEX expert_tasks_status_idx ON expert_tasks(status);
CREATE INDEX expert_tasks_priority_idx ON expert_tasks(priority);

-- Customers
CREATE TABLE customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    api_key TEXT UNIQUE NOT NULL,
    api_key_hash TEXT NOT NULL,

    -- Tier & limits
    tier TEXT DEFAULT 'starter',  -- starter, growth, enterprise
    monthly_certification_limit INTEGER DEFAULT 10000,
    monthly_expert_review_limit INTEGER DEFAULT 1000,

    -- Usage tracking
    certifications_this_month INTEGER DEFAULT 0,
    expert_reviews_this_month INTEGER DEFAULT 0,
    usage_reset_at TIMESTAMP,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Usage records (for billing)
CREATE TABLE usage_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id TEXT REFERENCES customers(id),
    certificate_id TEXT REFERENCES certificates(id),

    -- Type
    record_type TEXT NOT NULL,  -- certification, expert_review

    -- Billing
    billable BOOLEAN DEFAULT TRUE,
    amount_cents INTEGER,

    timestamp TIMESTAMP DEFAULT NOW()
);

CREATE INDEX usage_records_customer_idx ON usage_records(customer_id, timestamp);
```

---

## Part 7: Required Technical Documentation

### Core Framework Docs

| Document | URL | Priority |
|----------|-----|----------|
| FastAPI Tutorial | https://fastapi.tiangolo.com/tutorial/ | Critical |
| Pydantic v2 Docs | https://docs.pydantic.dev/latest/ | Critical |
| SQLAlchemy 2.0 | https://docs.sqlalchemy.org/en/20/ | Critical |
| asyncpg | https://magicstack.github.io/asyncpg/current/ | High |

### Data & ML Docs

| Document | URL | Priority |
|----------|-----|----------|
| pgvector | https://github.com/pgvector/pgvector | Critical |
| Sentence Transformers | https://www.sbert.net/docs/ | Critical |
| Cleanlab | https://docs.cleanlab.ai/stable/ | High |
| Great Expectations | https://docs.greatexpectations.io/docs/ | High |
| spaCy (NER) | https://spacy.io/usage | High |
| NetworkX (graphs) | https://networkx.org/documentation/stable/ | High |

### Data Pipeline Docs

| Document | URL | Priority |
|----------|-----|----------|
| Airbyte | https://docs.airbyte.com/ | Critical |
| openFDA API | https://open.fda.gov/apis/ | Critical |
| DVC | https://dvc.org/doc | High |

### Expert & Workflow Docs

| Document | URL | Priority |
|----------|-----|----------|
| Argilla | https://docs.argilla.io/ | High |
| Temporal Python SDK | https://docs.temporal.io/dev-guide/python | High |

### Infrastructure Docs

| Document | URL | Priority |
|----------|-----|----------|
| Redis | https://redis.io/docs/ | High |
| Docker Compose | https://docs.docker.com/compose/ | High |
| Prometheus | https://prometheus.io/docs/ | Medium |
| Grafana | https://grafana.com/docs/ | Medium |
| fastapi-limiter | https://github.com/long2ice/fastapi-limiter | High |
| Alembic | https://alembic.sqlalchemy.org/en/latest/ | High |

### Research Papers (Your Technical Foundation)

| Paper | arXiv ID | Key Insight |
|-------|----------|-------------|
| Synthetic Data Verification | 2510.16657 | External verifier prevents collapse |
| Recursive Stability | 2502.18865 | Constant real data proportion needed |
| HalluGraph | 2512.01659 | Entity Grounding + Relation Preservation |
| MathLedger | 2601.00816 | Ledger-attested learning |
| Agentic Verifier | 2512.03438 | Online verification required |
| AI Model Passport | 2506.22358 | Digital identity for AI |
| TrainProVe | 2503.09122 | 99% data provenance detection |
| GenAI Paradox | 2601.00306 | Provenance infrastructure needed |

---

## Part 8: Cost Estimates

### Development (Months 1-3)
| Item | Monthly Cost |
|------|--------------|
| Cloud (dev instances) | $500 |
| Domain + SSL | $50 |
| All tools (open source) | $0 |
| **Total** | **$550/month** |

### Production (Months 4+)
| Item | Monthly Cost |
|------|--------------|
| PostgreSQL (RDS r6g.large) | $400 |
| Redis (ElastiCache) | $150 |
| Compute (ECS/EC2) | $300 |
| S3 storage | $100 |
| Monitoring | $50 |
| **Total** | **$1,000/month** |

### Expert Costs (Variable)
| Expert Type | Rate | Estimated Monthly |
|-------------|------|-------------------|
| PharmD reviewers | $50/hr | $5,000-20,000 |

---

## Part 9: Success Metrics

### Technical KPIs
- API latency: <200ms (p95)
- Entity Grounding accuracy: >95%
- Relation Preservation accuracy: >90%
- System uptime: 99.9%
- Cache hit rate: >80%

### Business KPIs
- Time to MVP: 10 weeks
- Time to first pilot: 12 weeks
- First $50K contract: Week 14-16
- Monthly certifications: 100K+ by Month 6

---

## Part 10: Certification Specification v0.1

### TruthLayer Pharma Certification Criteria

A claim is **TruthLayer Pharma Certified** if ALL conditions are met:

#### 1. Source Requirement
- Evidence from approved FDA datasets (openFDA)
- Dataset version recorded and immutable
- DVC hash of source data captured

#### 2. Entity Grounding (HalluGraph)
- All entities in claim exist in source documents
- Score >= 0.95

#### 3. Relation Preservation (HalluGraph)
- All relationships asserted are supported by source
- Score >= 0.90

#### 4. Validation Requirement
- All Great Expectations rules pass
- No contraindication violations
- No dosage bound violations

#### 5. Confidence Requirement
- Automated confidence >= 0.90, OR
- Human expert confirmed

#### 6. Proof Requirement
- SHA-256 proof hash generated
- Canonical JSON format
- Stored in immutable audit log

#### 7. Temporal Requirement
- Certificate has valid expiration
- Underlying data not superseded

---

*Document Version: 2.0*
*Research-Backed Execution Plan*
*TruthLayer - January 2026*
