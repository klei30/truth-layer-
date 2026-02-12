# TruthLayer MVP - AI Verification/Certification Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-blue.svg)](https://www.postgresql.org/)
[![pgvector](https://img.shields.io/badge/pgvector-0.2+-orange.svg)](https://github.com/pgvector/pgvector)

## Overview

TruthLayer is an AI verification/certification platform that validates AI-generated claims against authoritative data sources (starting with FDA data). It provides cryptographic proof of verification for legal/insurance purposes, addressing the **Model Collapse Problem** and the **Generative AI Trust Paradox**.

### Key Features

- ✅ **Semantic Retrieval**: Hybrid search (vector + full-text) over FDA authoritative data
- ✅ **Automated Validation**: Rule-based validation + confidence scoring
- ✅ **Risk Assessment**: Insurance/regulatory risk level classification (low/medium/high)
- ✅ **Smart Routing**: Auto-certify high-confidence claims OR route uncertain cases to expert review
- ✅ **Cryptographic Proofs**: Tamper-evident certificates with SHA-256 hashing (MathLedger-inspired)
- ✅ **Audit Trail**: Immutable logs for compliance and reproducibility

## Architecture

```
AI/Agent/Workflow
        |
        ▼
TruthLayer MVP API
        |
        ▼
Certification Engine
 ├─ Retrieval (FDA authoritative sources)
 ├─ Validation (explicit rules + confidence checks)
 ├─ Confidence Scoring (deterministic weighted average)
 ├─ Risk Assessment (low/medium/high)
 └─ Routing Logic (auto-certify vs expert review)
        |
        ▼
┌──────────────┐     ┌──────────────┐
│ Auto Certify │     │ Expert Review│
│ (high conf)  │     │ (low conf)   │
└──────────────┘     └──────────────┘
        |
        ▼
Immutable Proof Ledger + Audit Trail
        |
        ▼
Certificate Output (JSON + Cryptographic Proof)
```

## Quick Start

### Prerequisites

- Python 3.10+
- Docker & Docker Compose
- 4GB+ RAM

### 1. Clone and Setup

```bash
cd c:\Users\kleya\Desktop\truthlayer

# Copy environment template
copy .env.example .env

# Start Docker services (PostgreSQL + Redis)
docker-compose up -d

# Create Python virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Initialize Database

```bash
# Initialize database with pgvector extension
python -m db.init_db

# Verify database is ready
docker-compose ps
```

### 3. (Optional) Ingest Sample FDA Data

```bash
# Ingest drug facts from openFDA API
python scripts/ingest_fda_sample.py --limit 100
```

### 4. Start API Server

```bash
# Development mode with auto-reload
python main.py

# Or use uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Access API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/v1/health

## API Endpoints

### POST /v1/certify

Certify an AI-generated claim against authoritative sources.

**Request:**
```json
{
  "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
  "domain": "pharma",
  "context": {"drug_name": "ibuprofen"},
  "priority": "normal"
}
```

**Response (Certified):**
```json
{
  "certificate_id": "TL-PHARMA-20240118-ABC123",
  "verdict": "certified",
  "confidence": 0.95,
  "evidence": [
    {
      "fact_id": "FDA-DOSAGE-12345678",
      "statement": "The maximum daily dose of ibuprofen for adults is 3200mg",
      "source": "openFDA/drug/label",
      "similarity": 0.97
    }
  ],
  "requires_expert": false,
  "risk_level": "low",
  "proof_hash": "a1b2c3d4e5f6..."
}
```

**Response (Pending Review):**
```json
{
  "certificate_id": null,
  "verdict": "pending_review",
  "confidence": 0.75,
  "evidence": [...],
  "requires_expert": true,
  "risk_level": "high",
  "rejection_reasons": ["Confidence below threshold, requires expert review"]
}
```

### GET /v1/certificates/{id}

Retrieve full certificate details.

### GET /v1/proofs/{id}

Verify cryptographic proof of a certificate.

### GET /v1/health

Health check endpoint.

## Configuration

Edit `.env` file to configure:

- `DATABASE_URL`: PostgreSQL connection string
- `CONFIDENCE_THRESHOLD`: Minimum confidence for auto-certification (default: 0.90)
- `ENTITY_GROUNDING_THRESHOLD`: Entity grounding threshold (default: 0.95)
- `EMBEDDING_MODEL`: Sentence transformer model (default: all-MiniLM-L6-v2)

## Project Structure

```
truthlayer/
├── main.py                              # FastAPI application
├── requirements.txt                     # Python dependencies
├── docker-compose.yml                   # Docker services
├── .env.example                         # Environment template
│
├── config/
│   └── settings.py                      # Pydantic settings
│
├── db/
│   ├── models.py                        # SQLAlchemy models (w/ pgvector)
│   ├── session.py                       # Async session management
│   └── init_db.py                       # Database initialization
│
├── core/
│   ├── retrieval/
│   │   └── semantic_search.py           # Hybrid search (vector + full-text)
│   └── certification/
│       ├── engine.py                    # Main certification engine
│       └── proof_generator.py           # Cryptographic proof generation
│
├── api/
│   ├── schemas.py                       # Pydantic request/response models
│   └── v1/
│       ├── certify.py                   # POST /v1/certify
│       ├── certificates.py              # GET /v1/certificates/{id}
│       ├── proofs.py                    # GET /v1/proofs/{id}
│       └── health.py                    # GET /v1/health
│
└── scripts/
    └── ingest_fda_sample.py             # Sample data ingestion
```

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **API Framework** | FastAPI | Async REST API |
| **Database** | PostgreSQL 16 + pgvector | Vector similarity search |
| **Embeddings** | Sentence Transformers | Semantic embeddings (384d) |
| **Search** | pgvector + PostgreSQL FTS | Hybrid retrieval (RRF) |
| **Caching** | Redis | Response caching, rate limiting |
| **Proof System** | SHA-256 Hashing | Cryptographic verification |

## Development

### Run Tests

```bash
pytest tests/ -v
```

### Database Management

```bash
# Access database via Adminer
# Navigate to: http://localhost:8080
# System: PostgreSQL
# Server: postgres
# Username: truthlayer
# Password: truthlayer_dev_2024
# Database: truthlayer

# Or use psql
docker exec -it truthlayer_postgres psql -U truthlayer -d truthlayer
```

### View Logs

```bash
# API logs (in terminal)
# Database logs
docker-compose logs postgres

# Redis logs
docker-compose logs redis
```

## Roadmap

### MVP (Current)

- [x] Basic certification engine
- [x] Semantic retrieval (hybrid search)
- [x] Confidence scoring
- [x] Risk assessment
- [x] Cryptographic proofs
- [x] REST API endpoints

### Phase 2

- [ ] HalluGraph detection (Entity Grounding + Relation Preservation)
- [ ] Cleanlab integration (label quality scores)
- [ ] Great Expectations (data validation)
- [ ] FDA data ingestion pipeline (Airbyte)

### Phase 3

- [ ] Expert review layer (Argilla)
- [ ] Workflow orchestration (Temporal)
- [ ] Real-time notifications
- [ ] Advanced analytics dashboard

## Research Foundation

This platform is built on research-backed algorithms:

- **HalluGraph** (arXiv:2512.01659): Entity Grounding + Relation Preservation for hallucination detection
- **MathLedger** (arXiv:2601.00816): Canonical JSON hashing for cryptographic proofs
- **Model Collapse Prevention** (arXiv:2510.16657): External verification infrastructure
- **AI Model Passport** (arXiv:2506.22358): Certificate as verification stamp

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions, please open an issue on GitHub.

---

**Built with ❤️ using FastAPI, PostgreSQL, and pgvector**
