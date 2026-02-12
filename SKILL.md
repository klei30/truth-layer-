# TruthLayer Development Skill Guide

> **IMPORTANT**: Always consult this document before writing code. All code examples are sourced from official Context7 documentation.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Technology Stack Reference](#2-technology-stack-reference)
3. [pgvector-python: Vector Database](#3-pgvector-python-vector-database)
4. [Airbyte: Data Ingestion](#4-airbyte-data-ingestion)
5. [Argilla: Expert Annotation](#5-argilla-expert-annotation)
6. [Cleanlab: Confidence Scoring](#6-cleanlab-confidence-scoring)
7. [Great Expectations: Data Validation](#7-great-expectations-data-validation)
8. [DVC: Data Version Control](#8-dvc-data-version-control)
9. [Temporal: Workflow Orchestration](#9-temporal-workflow-orchestration)
10. [FastAPI: API Layer](#10-fastapi-api-layer)
11. [End-to-End Integration Patterns](#11-end-to-end-integration-patterns)
12. [Development Workflow](#12-development-workflow)
13. [spaCy: Entity Extraction](#13-spacy-entity-extraction)
14. [NetworkX: Knowledge Graphs](#14-networkx-knowledge-graphs)

---

## 1. Project Overview

### What We're Building

TruthLayer is an AI verification/certification platform that:
- Validates AI-generated claims against authoritative FDA data
- Uses HalluGraph-inspired detection (Entity Grounding + Relation Preservation)
- Routes uncertain cases to human experts
- Generates cryptographic proofs for legal/insurance purposes

### Core Architecture Flow

```
Client AI → FastAPI → Certification Engine → [Automated OR Expert Review] → Proof Generation
                           ↓
                    pgvector (retrieval)
                    Cleanlab (confidence)
                    Great Expectations (validation)
```

### Key Principles

1. **Always version data** - Use DVC for all FDA datasets
2. **Embed once, query often** - Pre-compute embeddings, never at request time
3. **Fail-closed** - When uncertain, route to experts, don't guess
4. **Audit everything** - Every decision must be reproducible

---

## 2. Technology Stack Reference

| Component | Tool | Context7 Library ID | Purpose |
|-----------|------|---------------------|---------|
| Vector DB | pgvector-python | `/pgvector/pgvector-python` | Semantic search over facts |
| Data Ingestion | Airbyte | `/websites/airbyte` | Sync FDA data to PostgreSQL |
| Expert Review | Argilla | `/argilla-io/argilla` | Human annotation interface |
| Confidence | Cleanlab | `/websites/cleanlab_ai` | Label quality scoring |
| Validation | Great Expectations | `/websites/greatexpectations_io` | Data quality checks |
| Versioning | DVC | `/iterative/dvc.org` | Dataset version control |
| Workflows | Temporal | `/temporalio/temporal` | Async job orchestration |

---

## 3. pgvector-python: Vector Database

### Installation

```bash
pip install pgvector sqlalchemy asyncpg psycopg[binary]
```

### 3.1 SQLAlchemy Model with Vector Column

**Source: Context7 `/pgvector/pgvector-python`**

```python
from sqlalchemy import create_engine, String, Integer, Text, DateTime, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pgvector.sqlalchemy import Vector
from datetime import datetime

class Base(DeclarativeBase):
    pass

class Fact(Base):
    """Authoritative facts from FDA data"""
    __tablename__ = 'facts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fact_id: Mapped[str] = mapped_column(String(100), unique=True)
    statement: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(200))
    source_version: Mapped[str] = mapped_column(String(50))
    drug_name: Mapped[str] = mapped_column(String(200), nullable=True)
    category: Mapped[str] = mapped_column(String(50))  # dosage, indication, etc.
    embedding: Mapped[Vector] = mapped_column(Vector(384))  # all-MiniLM-L6-v2 dimension
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

# Create tables and enable extension
engine = create_engine('postgresql://user:pass@localhost/truthlayer')
with engine.connect() as conn:
    conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
    conn.commit()

Base.metadata.create_all(engine)
```

### 3.2 Creating Vector Indexes

**Source: Context7 `/pgvector/pgvector-python`**

```python
from sqlalchemy import Index
from pgvector.sqlalchemy import Vector

# IVFFlat index for cosine distance (recommended for production)
ivfflat_index = Index(
    'facts_embedding_ivfflat_idx',
    Fact.embedding,
    postgresql_using='ivfflat',
    postgresql_with={'lists': 100},
    postgresql_ops={'embedding': 'vector_cosine_ops'}
)

# HNSW index for L2 distance (higher quality, more memory)
hnsw_index = Index(
    'facts_embedding_hnsw_idx',
    Fact.embedding,
    postgresql_using='hnsw',
    postgresql_with={'m': 16, 'ef_construction': 64},
    postgresql_ops={'embedding': 'vector_l2_ops'}
)

# Create indexes
with engine.begin() as conn:
    ivfflat_index.create(conn)
```

### 3.3 Similarity Search Operations

**Source: Context7 `/pgvector/pgvector-python`**

```python
from sqlalchemy import select
from sqlalchemy.sql import func
import numpy as np

def search_similar_facts(session: Session, query_embedding: np.ndarray, limit: int = 10):
    """
    Search for facts similar to the query embedding.
    Uses cosine distance for semantic similarity.
    """
    # Cosine distance search (lower = more similar)
    results = session.scalars(
        select(Fact)
        .order_by(Fact.embedding.cosine_distance(query_embedding))
        .limit(limit)
    ).all()
    return results


def search_with_distance(session: Session, query_embedding: np.ndarray, limit: int = 10):
    """Search and return distance scores"""
    stmt = select(
        Fact,
        Fact.embedding.cosine_distance(query_embedding).label('distance')
    ).order_by('distance').limit(limit)

    results = []
    for fact, distance in session.execute(stmt):
        results.append({
            'fact': fact,
            'distance': distance,
            'similarity': 1 - distance  # Convert distance to similarity
        })
    return results


def search_within_threshold(session: Session, query_embedding: np.ndarray, threshold: float = 0.3):
    """Search for facts within a distance threshold"""
    nearby = session.scalars(
        select(Fact)
        .filter(Fact.embedding.cosine_distance(query_embedding) < threshold)
        .order_by(Fact.embedding.cosine_distance(query_embedding))
    ).all()
    return nearby
```

### 3.4 Async Operations with asyncpg

**Source: Context7 `/pgvector/pgvector-python`**

```python
import asyncio
import psycopg
from pgvector.psycopg import register_vector_async
import numpy as np

async def setup_async_connection():
    """Setup async connection with pgvector support"""
    conn = await psycopg.AsyncConnection.connect(
        'postgresql://user:pass@localhost/truthlayer',
        autocommit=True
    )
    await conn.execute('CREATE EXTENSION IF NOT EXISTS vector')
    await register_vector_async(conn)
    return conn


async def async_similarity_search(conn, query_embedding: np.ndarray, limit: int = 5):
    """Async similarity search"""
    cursor = await conn.execute(
        'SELECT fact_id, statement, source, 1 - (embedding <=> $1) as similarity '
        'FROM facts ORDER BY embedding <=> $1 LIMIT $2',
        (query_embedding.astype(np.float32), limit)
    )
    results = await cursor.fetchall()
    return results


async def async_insert_fact(conn, fact_id: str, statement: str, embedding: np.ndarray):
    """Insert a fact with embedding"""
    await conn.execute(
        'INSERT INTO facts (fact_id, statement, embedding) VALUES ($1, $2, $3)',
        (fact_id, statement, embedding.astype(np.float32))
    )
```

### 3.5 Hybrid Search (Vector + Full-Text)

**Source: Context7 `/pgvector/pgvector-python`**

```python
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

# Setup
conn = psycopg.connect(dbname='truthlayer', autocommit=True)
conn.execute('CREATE EXTENSION IF NOT EXISTS vector')
register_vector(conn)

# Create table with both vector and full-text search support
conn.execute('''
    CREATE TABLE IF NOT EXISTS facts (
        id bigserial PRIMARY KEY,
        fact_id text UNIQUE,
        statement text,
        drug_name text,
        source text,
        embedding vector(384)
    )
''')

# Create indexes for both search methods
conn.execute("CREATE INDEX ON facts USING GIN (to_tsvector('english', statement))")
conn.execute("CREATE INDEX ON facts USING hnsw (embedding vector_cosine_ops)")

# Load sentence transformer model
model = SentenceTransformer('all-MiniLM-L6-v2')


def hybrid_search(query: str, limit: int = 10):
    """
    Combine vector similarity with full-text search.
    Uses RRF (Reciprocal Rank Fusion) for score combination.
    """
    embedding = model.encode(query)

    # Hybrid search with RRF
    results = conn.execute('''
        WITH semantic AS (
            SELECT id, fact_id, statement,
                   ROW_NUMBER() OVER (ORDER BY embedding <=> %s) as rank
            FROM facts
            ORDER BY embedding <=> %s
            LIMIT 20
        ),
        fulltext AS (
            SELECT id, fact_id, statement,
                   ROW_NUMBER() OVER (ORDER BY ts_rank(to_tsvector('english', statement),
                                                       plainto_tsquery('english', %s)) DESC) as rank
            FROM facts
            WHERE to_tsvector('english', statement) @@ plainto_tsquery('english', %s)
            LIMIT 20
        )
        SELECT COALESCE(s.id, f.id) as id,
               COALESCE(s.fact_id, f.fact_id) as fact_id,
               COALESCE(s.statement, f.statement) as statement,
               COALESCE(1.0/(60 + s.rank), 0) + COALESCE(1.0/(60 + f.rank), 0) as rrf_score
        FROM semantic s
        FULL OUTER JOIN fulltext f ON s.id = f.id
        ORDER BY rrf_score DESC
        LIMIT %s
    ''', (embedding, embedding, query, query, limit)).fetchall()

    return results
```

---

## 4. Airbyte: Data Ingestion

### Installation

```bash
# Clone and run Airbyte with Docker
git clone https://github.com/airbytehq/airbyte.git
cd airbyte
docker-compose up -d
# Access UI at http://localhost:8000
```

### 4.1 Core Concepts

**Source: Context7 `/websites/airbyte`**

| Concept | Description |
|---------|-------------|
| **Source** | Where data comes from (e.g., openFDA API) |
| **Destination** | Where data goes (e.g., PostgreSQL) |
| **Connection** | Links source to destination with sync config |
| **Stream** | A specific data type being synced (e.g., drug_labels) |
| **Sync Schedule** | When to replicate (hourly, daily, manual) |

### 4.2 Docker Commands for Connectors

**Source: Context7 `/websites/airbyte`**

```bash
# Run connector specification
docker run --rm -i <source-image-name> spec

# Check connection status
docker run --rm -i <source-image-name> check --config <config-file-path>

# Discover available streams
docker run --rm -i <source-image-name> discover --config <config-file-path>

# Read data from source
docker run --rm -i <source-image-name> read \
  --config <config-file-path> \
  --catalog <catalog-file-path> \
  [--state <state-file-path>] > message_stream.json
```

### 4.3 PostgreSQL Destination Configuration

**Source: Context7 `/websites/airbyte`**

```yaml
# postgres_destination_config.yaml
data:
  connectorType: destination
  definitionId: 25c5221d-dce2-4163-ade9-739ef790f503
  dockerImageTag: 2.0.0
  dockerRepository: airbyte/destination-postgres
  name: Postgres

# Connection settings
host: localhost
port: 5432
database: truthlayer
schema: public
username: truthlayer
password: ${POSTGRES_PASSWORD}
ssl_mode:
  mode: disable
```

### 4.4 openFDA Source Configuration

```yaml
# openfda_source_config.yaml
# Custom HTTP source configuration for openFDA API

name: openFDA Drug Labels
sourceDefinitionId: # Use HTTP API source

# API endpoints to sync
streams:
  - name: drug_labels
    url: https://api.fda.gov/drug/label.json
    http_method: GET
    request_parameters:
      limit: 100

  - name: drug_adverse_events
    url: https://api.fda.gov/drug/event.json
    http_method: GET
    request_parameters:
      limit: 100

  - name: drug_ndc
    url: https://api.fda.gov/drug/ndc.json
    http_method: GET
    request_parameters:
      limit: 100
```

### 4.5 Python Script for Custom FDA Ingestion

```python
"""
Custom FDA data ingestion script.
Use when Airbyte connector doesn't meet specific needs.
"""
import requests
import asyncpg
from sentence_transformers import SentenceTransformer
import json
from datetime import datetime

class FDADataIngester:
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.base_url = "https://api.fda.gov/drug"

    async def fetch_drug_labels(self, limit: int = 1000, skip: int = 0):
        """Fetch drug labels from openFDA API"""
        url = f"{self.base_url}/label.json?limit={limit}&skip={skip}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json().get('results', [])

    def extract_facts(self, label: dict) -> list:
        """Extract atomic facts from a drug label"""
        facts = []
        drug_name = label.get('openfda', {}).get('generic_name', ['Unknown'])[0]

        # Extract dosage information
        if 'dosage_and_administration' in label:
            for dosage in label['dosage_and_administration']:
                facts.append({
                    'fact_id': f"FDA-DOSAGE-{label.get('id', 'unknown')[:8]}",
                    'statement': dosage[:1000],  # Truncate long text
                    'drug_name': drug_name,
                    'category': 'dosage',
                    'source': 'openFDA/drug/label',
                    'source_version': datetime.now().strftime('%Y-%m-%d')
                })

        # Extract contraindications
        if 'contraindications' in label:
            for contra in label['contraindications']:
                facts.append({
                    'fact_id': f"FDA-CONTRA-{label.get('id', 'unknown')[:8]}",
                    'statement': contra[:1000],
                    'drug_name': drug_name,
                    'category': 'contraindication',
                    'source': 'openFDA/drug/label',
                    'source_version': datetime.now().strftime('%Y-%m-%d')
                })

        # Extract warnings
        if 'warnings' in label:
            for warning in label['warnings']:
                facts.append({
                    'fact_id': f"FDA-WARN-{label.get('id', 'unknown')[:8]}",
                    'statement': warning[:1000],
                    'drug_name': drug_name,
                    'category': 'warning',
                    'source': 'openFDA/drug/label',
                    'source_version': datetime.now().strftime('%Y-%m-%d')
                })

        return facts

    async def ingest_facts(self, facts: list):
        """Insert facts with embeddings into database"""
        conn = await asyncpg.connect(self.db_url)

        for fact in facts:
            embedding = self.model.encode(fact['statement'])

            await conn.execute('''
                INSERT INTO facts (fact_id, statement, drug_name, category, source, source_version, embedding)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (fact_id) DO UPDATE SET
                    statement = EXCLUDED.statement,
                    embedding = EXCLUDED.embedding,
                    source_version = EXCLUDED.source_version
            ''', fact['fact_id'], fact['statement'], fact['drug_name'],
                fact['category'], fact['source'], fact['source_version'],
                embedding.tolist())

        await conn.close()
```

---

## 5. Argilla: Expert Annotation

### Installation

```bash
pip install argilla

# Deploy with Docker
docker run -d --name argilla -p 6900:6900 argilla/argilla-quickstart:latest
```

### 5.1 Initialize Argilla Client

**Source: Context7 `/argilla-io/argilla`**

```python
import argilla as rg

# Connect to Argilla server
rg.init(
    api_url="http://localhost:6900",
    api_key="admin.apikey",
    workspace="truthlayer"
)
```

### 5.2 Create Feedback Dataset for Expert Review

**Source: Context7 `/argilla-io/argilla`**

```python
import argilla as rg

def create_expert_review_dataset():
    """
    Create a FeedbackDataset for PharmD expert review.
    Experts confirm/reject claims with optional notes.
    """
    dataset = rg.FeedbackDataset(
        guidelines="""
        ## Expert Review Guidelines

        You are reviewing AI-generated medical claims for accuracy.

        **For each claim:**
        1. Read the claim carefully
        2. Review the provided evidence from FDA sources
        3. Determine if the claim is fully supported by the evidence

        **Verdict Options:**
        - **Confirmed**: The claim is accurate and fully supported by evidence
        - **Rejected**: The claim contains errors or is not supported
        - **Unclear**: More context or evidence is needed

        **Important:** Focus on factual accuracy, not style or phrasing.
        """,
        fields=[
            rg.TextField(
                name="claim",
                title="Claim to Verify",
                use_markdown=True
            ),
            rg.TextField(
                name="evidence",
                title="Supporting Evidence (from FDA sources)",
                use_markdown=True
            ),
            rg.TextField(
                name="drug_name",
                title="Drug Name"
            ),
            rg.TextField(
                name="confidence_score",
                title="Automated Confidence Score"
            ),
        ],
        questions=[
            rg.LabelQuestion(
                name="verdict",
                title="Is this claim accurate according to FDA sources?",
                labels={
                    "confirmed": "Confirmed - Claim is accurate",
                    "rejected": "Rejected - Claim contains errors",
                    "unclear": "Unclear - Need more information"
                },
                required=True
            ),
            rg.TextQuestion(
                name="notes",
                title="Expert Notes (optional)",
                description="Add any relevant notes about your decision",
                required=False,
                use_markdown=True
            ),
            rg.TextQuestion(
                name="correction",
                title="Correction (if rejected)",
                description="If rejecting, provide the correct information",
                required=False
            )
        ]
    )

    return dataset


# Push to Argilla
dataset = create_expert_review_dataset()
remote_dataset = dataset.push_to_argilla(
    name="pharma_expert_review",
    workspace="truthlayer"
)
print(f"Dataset created: {remote_dataset.name}")
```

### 5.3 Add Records for Expert Review

**Source: Context7 `/argilla-io/argilla`**

```python
import argilla as rg
from typing import List, Dict

def create_review_records(claims: List[Dict]) -> List[rg.FeedbackRecord]:
    """
    Create Argilla records from claims that need expert review.
    """
    records = []

    for claim in claims:
        record = rg.FeedbackRecord(
            fields={
                "claim": claim["claim_text"],
                "evidence": "\n\n".join([
                    f"**Source:** {e['source']}\n{e['statement']}"
                    for e in claim["evidence"]
                ]),
                "drug_name": claim.get("drug_name", "Unknown"),
                "confidence_score": f"{claim['confidence']:.2%}"
            },
            metadata={
                "claim_hash": claim["claim_hash"],
                "entity_grounding": claim.get("entity_grounding", 0),
                "relation_preservation": claim.get("relation_preservation", 0),
                "priority": claim.get("priority", "normal")
            }
        )
        records.append(record)

    return records


def submit_for_review(dataset_name: str, claims: List[Dict]):
    """Submit claims to Argilla for expert review"""
    # Load existing dataset
    dataset = rg.FeedbackDataset.from_argilla(
        name=dataset_name,
        workspace="truthlayer"
    )

    # Create and add records
    records = create_review_records(claims)
    dataset.add_records(records)

    print(f"Added {len(records)} claims for expert review")
```

### 5.4 Retrieve Expert Verdicts

**Source: Context7 `/argilla-io/argilla`**

```python
import argilla as rg
from typing import List, Dict, Optional

def get_completed_reviews(dataset_name: str) -> List[Dict]:
    """
    Retrieve completed expert reviews from Argilla.
    """
    dataset = rg.FeedbackDataset.from_argilla(
        name=dataset_name,
        workspace="truthlayer"
    )

    completed_reviews = []

    for record in dataset.records:
        # Check if record has responses
        if record.responses:
            for response in record.responses:
                review = {
                    "claim_hash": record.metadata.get("claim_hash"),
                    "claim_text": record.fields["claim"],
                    "verdict": response.values.get("verdict", {}).get("value"),
                    "notes": response.values.get("notes", {}).get("value"),
                    "correction": response.values.get("correction", {}).get("value"),
                    "expert_id": response.user_id,
                    "submitted_at": response.submitted_at
                }
                completed_reviews.append(review)

    return completed_reviews


def process_expert_verdicts(reviews: List[Dict]) -> Dict[str, Dict]:
    """
    Process expert verdicts and prepare for certification.
    """
    results = {}

    for review in reviews:
        claim_hash = review["claim_hash"]

        if review["verdict"] == "confirmed":
            results[claim_hash] = {
                "status": "certified",
                "expert_confirmed": True,
                "expert_id": review["expert_id"],
                "notes": review["notes"]
            }
        elif review["verdict"] == "rejected":
            results[claim_hash] = {
                "status": "rejected",
                "expert_confirmed": False,
                "expert_id": review["expert_id"],
                "rejection_reason": review["notes"],
                "correction": review["correction"]
            }
        else:  # unclear
            results[claim_hash] = {
                "status": "needs_escalation",
                "expert_id": review["expert_id"],
                "notes": review["notes"]
            }

    return results
```

---

## 6. Cleanlab: Confidence Scoring

### Installation

```bash
pip install cleanlab
```

### 6.1 Get Label Quality Scores

**Source: Context7 `/websites/cleanlab_ai`**

```python
from cleanlab.rank import get_label_quality_scores
from cleanlab.filter import find_label_issues
import numpy as np

def calculate_confidence_scores(labels: np.ndarray, pred_probs: np.ndarray) -> np.ndarray:
    """
    Calculate label quality scores for each example.

    Args:
        labels: Array of labels (ground truth or predicted)
        pred_probs: Array of predicted probabilities from classifier

    Returns:
        Array of quality scores (0-1), lower = more likely to be incorrect
    """
    scores = get_label_quality_scores(
        labels=labels,
        pred_probs=pred_probs
    )
    return scores


def find_potential_errors(labels: np.ndarray, pred_probs: np.ndarray) -> np.ndarray:
    """
    Find examples that are likely mislabeled.

    Returns indices ranked by likelihood of label error.
    """
    ordered_label_issues = find_label_issues(
        labels=labels,
        pred_probs=pred_probs,
        return_indices_ranked_by='self_confidence'
    )
    return ordered_label_issues
```

### 6.2 Confidence Scoring for Verification

```python
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
import numpy as np
from cleanlab.rank import get_label_quality_scores

class VerificationConfidenceScorer:
    """
    Confidence scoring for claim verification.
    Uses Cleanlab to estimate reliability of verification decisions.
    """

    def __init__(self):
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.classifier = LogisticRegression(max_iter=1000)
        self.is_fitted = False

    def fit(self, claims: list, labels: list):
        """
        Train on historical verified claims.

        Args:
            claims: List of claim texts
            labels: List of binary labels (1 = verified correct, 0 = incorrect)
        """
        embeddings = self.encoder.encode(claims)
        self.classifier.fit(embeddings, labels)
        self.is_fitted = True

    def score(self, claim: str, evidence: list) -> float:
        """
        Calculate confidence score for a claim.

        Returns confidence between 0 and 1.
        """
        if not self.is_fitted:
            # Fallback to evidence similarity scoring
            return self._evidence_similarity_score(claim, evidence)

        claim_embedding = self.encoder.encode([claim])
        pred_probs = self.classifier.predict_proba(claim_embedding)

        # Return probability of being correct (class 1)
        return float(pred_probs[0][1])

    def _evidence_similarity_score(self, claim: str, evidence: list) -> float:
        """
        Fallback scoring based on evidence similarity.
        """
        if not evidence:
            return 0.0

        claim_embedding = self.encoder.encode(claim)
        evidence_embeddings = self.encoder.encode([e['statement'] for e in evidence])

        # Cosine similarity
        similarities = np.dot(evidence_embeddings, claim_embedding) / (
            np.linalg.norm(evidence_embeddings, axis=1) * np.linalg.norm(claim_embedding)
        )

        # Return max similarity as confidence
        return float(np.max(similarities))

    def batch_score_with_quality(
        self,
        claims: list,
        predicted_labels: list,
        pred_probs: np.ndarray
    ) -> list:
        """
        Score multiple claims and identify potentially problematic ones.

        Returns list of dicts with scores and issue flags.
        """
        # Get Cleanlab quality scores
        quality_scores = get_label_quality_scores(
            labels=np.array(predicted_labels),
            pred_probs=pred_probs
        )

        results = []
        for i, (claim, score) in enumerate(zip(claims, quality_scores)):
            results.append({
                'claim': claim,
                'confidence': float(pred_probs[i].max()),
                'label_quality': float(score),
                'needs_review': score < 0.5  # Low quality = needs expert review
            })

        return results
```

### 6.3 Integration with Verification Engine

```python
from cleanlab.filter import find_label_issues
from cleanlab.rank import get_label_quality_scores
import numpy as np

class CleanlabConfidenceAdapter:
    """
    Adapter for using Cleanlab in the certification engine.
    """

    def __init__(self, confidence_threshold: float = 0.90):
        self.threshold = confidence_threshold

    def should_route_to_expert(
        self,
        confidence_score: float,
        claim_text: str,
        high_risk_keywords: list = None
    ) -> bool:
        """
        Determine if a claim needs expert review based on confidence.
        """
        if high_risk_keywords is None:
            high_risk_keywords = [
                'dosage', 'contraindication', 'pregnancy',
                'pediatric', 'fatal', 'overdose', 'black box'
            ]

        # Low confidence -> expert review
        if confidence_score < self.threshold:
            return True

        # High-risk keywords -> expert review even with high confidence
        if any(kw in claim_text.lower() for kw in high_risk_keywords):
            return True

        return False

    def get_verification_confidence(
        self,
        evidence_similarities: list,
        validation_passed: bool,
        entity_grounding: float,
        relation_preservation: float
    ) -> float:
        """
        Calculate overall verification confidence.

        Combines multiple signals into single confidence score.
        """
        # Base confidence from evidence similarity
        if evidence_similarities:
            similarity_score = max(evidence_similarities)
        else:
            similarity_score = 0.0

        # Penalize if validation failed
        if not validation_passed:
            similarity_score *= 0.5

        # Weight with HalluGraph metrics
        combined_score = (
            0.4 * similarity_score +
            0.3 * entity_grounding +
            0.3 * relation_preservation
        )

        return min(max(combined_score, 0.0), 1.0)
```

---

## 7. Great Expectations: Data Validation

### Installation

```bash
pip install great-expectations
```

### 7.1 Initialize Context and Data Source

**Source: Context7 `/websites/greatexpectations_io`**

```python
import great_expectations as gx
import great_expectations.expectations as gxe

# Create Data Context
context = gx.get_context()

# Connect to PostgreSQL
CONNECTION_STRING = "postgresql://user:pass@localhost:5432/truthlayer"

datasource = context.data_sources.add_postgres(
    "truthlayer_db",
    connection_string=CONNECTION_STRING
)

# Add table as data asset
facts_asset = datasource.add_table_asset(
    name="facts_asset",
    table_name="facts"
)
```

### 7.2 Create Pharma Expectation Suite

**Source: Context7 `/websites/greatexpectations_io`**

```python
import great_expectations as gx
import great_expectations.expectations as gxe

def create_pharma_expectation_suite(context):
    """
    Create validation expectations for pharmaceutical data.
    """
    suite = context.suites.add(
        gx.ExpectationSuite(name="pharma_facts_validation")
    )

    # Required columns exist
    suite.add_expectation(
        gxe.ExpectTableColumnsToMatchSet(
            column_set=[
                "fact_id",
                "statement",
                "source",
                "source_version",
                "drug_name",
                "category",
                "embedding"
            ],
            exact_match=False
        )
    )

    # fact_id should be unique
    suite.add_expectation(
        gxe.ExpectColumnValuesToBeUnique(column="fact_id")
    )

    # Statement should not be null or empty
    suite.add_expectation(
        gxe.ExpectColumnValuesToNotBeNull(column="statement")
    )

    # Category should be in allowed set
    suite.add_expectation(
        gxe.ExpectColumnValuesToBeInSet(
            column="category",
            value_set=[
                "dosage",
                "indication",
                "contraindication",
                "warning",
                "adverse_effect",
                "interaction"
            ]
        )
    )

    # Source should be FDA
    suite.add_expectation(
        gxe.ExpectColumnValuesToMatchRegex(
            column="source",
            regex=r"^openFDA/.*"
        )
    )

    # Statement length should be reasonable
    suite.add_expectation(
        gxe.ExpectColumnValueLengthsToBeBetween(
            column="statement",
            min_value=10,
            max_value=5000
        )
    )

    return suite
```

### 7.3 Create and Run Checkpoint

**Source: Context7 `/websites/greatexpectations_io`**

```python
import great_expectations as gx
import pandas as pd

def validate_facts_data(context, datasource, suite_name: str = "pharma_facts_validation"):
    """
    Run validation on facts table.
    """
    # Get data asset
    data_asset = datasource.get_asset("facts_asset")

    # Create batch definition
    batch_definition = data_asset.add_batch_definition_whole_table("full_facts_batch")

    # Get the suite
    suite = context.suites.get(suite_name)

    # Create validation definition
    validation_definition = context.validation_definitions.add(
        gx.ValidationDefinition(
            name="facts_validation",
            data=batch_definition,
            suite=suite
        )
    )

    # Create and run checkpoint
    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="facts_checkpoint",
            validation_definitions=[validation_definition]
        )
    )

    result = checkpoint.run()

    return result


def format_validation_results(checkpoint_result) -> dict:
    """
    Format checkpoint results for API response.
    """
    run_result = checkpoint_result.run_results[
        list(checkpoint_result.run_results.keys())[0]
    ]

    return {
        "success": run_result["success"],
        "evaluated_expectations": run_result["statistics"]["evaluated_expectations"],
        "successful_expectations": run_result["statistics"]["successful_expectations"],
        "unsuccessful_expectations": run_result["statistics"]["unsuccessful_expectations"],
        "timestamp": run_result["meta"]["run_id"].run_time.isoformat()
    }
```

### 7.4 Validate Individual Claims

```python
import great_expectations as gx
import great_expectations.expectations as gxe
import pandas as pd

class ClaimValidator:
    """
    Validate individual claims using Great Expectations.
    """

    def __init__(self):
        self.context = gx.get_context()
        self._setup_validation_rules()

    def _setup_validation_rules(self):
        """Setup expectation suite for claim validation"""
        self.suite = self.context.suites.add(
            gx.ExpectationSuite(name="claim_validation")
        )

        # Claim should not be empty
        self.suite.add_expectation(
            gxe.ExpectColumnValuesToNotBeNull(column="claim")
        )

        # Claim should have reasonable length
        self.suite.add_expectation(
            gxe.ExpectColumnValueLengthsToBeBetween(
                column="claim",
                min_value=5,
                max_value=2000
            )
        )

    def validate_claim(self, claim: str, evidence: list) -> dict:
        """
        Validate a claim and its evidence.
        """
        # Create DataFrame for validation
        df = pd.DataFrame([{
            "claim": claim,
            "evidence_count": len(evidence),
            "has_fda_source": any('FDA' in e.get('source', '') for e in evidence)
        }])

        # Add pandas datasource
        datasource = self.context.sources.add_pandas("claim_validator")
        data_asset = datasource.add_dataframe_asset(
            name="claim_data",
            dataframe=df
        )

        batch_request = data_asset.build_batch_request()

        checkpoint = self.context.add_or_update_checkpoint(
            name="claim_checkpoint",
            batch_request=batch_request,
            expectation_suite_name="claim_validation"
        )

        result = checkpoint.run()

        return {
            "valid": result.success,
            "checks_passed": result.statistics.get("successful_expectations", 0),
            "checks_failed": result.statistics.get("unsuccessful_expectations", 0)
        }
```

---

## 8. DVC: Data Version Control

### Installation

```bash
pip install dvc[s3]  # or dvc[azure], dvc[gdrive], dvc[gs]
```

### 8.1 Initialize DVC Project

**Source: Context7 `/iterative/dvc.org`**

```bash
# Initialize Git and DVC
git init
dvc init

# Configure remote storage (S3 example)
dvc remote add -d myremote s3://truthlayer-data/dvc-store

# Or use local storage for development
dvc remote add -d localremote /path/to/local/storage
```

### 8.2 Track FDA Data with DVC

**Source: Context7 `/iterative/dvc.org`**

```bash
# Add data files to DVC tracking
dvc add data/fda_drug_labels.json
dvc add data/fda_adverse_events.json
dvc add data/embeddings.npy

# This creates .dvc files - track these with Git
git add data/fda_drug_labels.json.dvc
git add data/fda_adverse_events.json.dvc
git add data/embeddings.npy.dvc
git add .gitignore

# Commit the DVC metadata
git commit -m "Track FDA data with DVC"

# Push data to remote storage
dvc push
```

### 8.3 DVC Workflow for Data Updates

**Source: Context7 `/iterative/dvc.org`**

```bash
# 1. Pull latest data
dvc pull

# 2. Update data (e.g., run ingestion script)
python scripts/ingest_fda_data.py

# 3. Track updated files
dvc add data/fda_drug_labels.json

# 4. Commit changes
git add data/fda_drug_labels.json.dvc
git commit -m "Update FDA data - $(date +%Y-%m-%d)"

# 5. Push data and code
dvc push
git push
```

### 8.4 Python Integration for Data Versioning

```python
import subprocess
import os
from datetime import datetime
from pathlib import Path

class DVCDataManager:
    """
    Manage data versioning with DVC.
    """

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

    def track_file(self, filepath: str) -> str:
        """
        Add a file to DVC tracking.
        Returns the .dvc file path.
        """
        result = subprocess.run(
            ["dvc", "add", filepath],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            raise Exception(f"DVC add failed: {result.stderr}")

        return f"{filepath}.dvc"

    def get_current_version(self, filepath: str) -> str:
        """
        Get the current DVC hash for a file.
        """
        dvc_file = f"{filepath}.dvc"
        if not os.path.exists(dvc_file):
            return None

        with open(dvc_file) as f:
            content = f.read()
            # Extract md5 hash from .dvc file
            for line in content.split('\n'):
                if 'md5:' in line:
                    return line.split(':')[1].strip()
        return None

    def push_data(self) -> bool:
        """Push all tracked data to remote storage"""
        result = subprocess.run(
            ["dvc", "push"],
            capture_output=True,
            text=True
        )
        return result.returncode == 0

    def pull_data(self) -> bool:
        """Pull all tracked data from remote storage"""
        result = subprocess.run(
            ["dvc", "pull"],
            capture_output=True,
            text=True
        )
        return result.returncode == 0

    def create_version_tag(self, filepath: str, description: str = "") -> dict:
        """
        Create a version record for audit purposes.
        """
        version_hash = self.get_current_version(filepath)

        return {
            "filepath": filepath,
            "dvc_hash": version_hash,
            "timestamp": datetime.utcnow().isoformat(),
            "description": description
        }
```

### 8.5 Integration with Certification Engine

```python
class DataVersionTracker:
    """
    Track data versions used in certifications.
    """

    def __init__(self, dvc_manager: DVCDataManager):
        self.dvc = dvc_manager

    def get_dataset_version(self, dataset_name: str) -> str:
        """Get current version of a dataset"""
        filepath = f"data/{dataset_name}.json"
        return self.dvc.get_current_version(filepath)

    def record_certification_data(self, certificate_id: str, datasets_used: list) -> dict:
        """
        Record which data versions were used for a certification.
        This is essential for audit trails.
        """
        versions = {}
        for dataset in datasets_used:
            versions[dataset] = self.get_dataset_version(dataset)

        return {
            "certificate_id": certificate_id,
            "dataset_versions": versions,
            "recorded_at": datetime.utcnow().isoformat()
        }
```

---

## 9. Temporal: Workflow Orchestration

### Installation

```bash
pip install temporalio

# Deploy Temporal server with Docker
docker run -d --name temporal -p 7233:7233 temporalio/auto-setup:latest
```

### 9.1 Define Workflows and Activities (Python)

```python
from temporalio import workflow, activity
from temporalio.client import Client
from temporalio.worker import Worker
from datetime import timedelta
from dataclasses import dataclass
from typing import Optional
import asyncio

# Data classes for type safety
@dataclass
class ExpertReviewRequest:
    claim_hash: str
    claim_text: str
    evidence: list
    confidence: float
    priority: str = "normal"

@dataclass
class ExpertVerdict:
    claim_hash: str
    verdict: str  # confirmed, rejected, unclear
    expert_id: str
    notes: Optional[str] = None


# Activities (the actual work)
@activity.defn
async def create_argilla_task(request: ExpertReviewRequest) -> str:
    """
    Create a review task in Argilla.
    Returns the task ID.
    """
    import argilla as rg

    rg.init(api_url="http://localhost:6900", api_key="admin.apikey")

    dataset = rg.FeedbackDataset.from_argilla(
        name="pharma_expert_review",
        workspace="truthlayer"
    )

    record = rg.FeedbackRecord(
        fields={
            "claim": request.claim_text,
            "evidence": "\n".join([e['statement'] for e in request.evidence]),
            "drug_name": request.evidence[0].get('drug_name', 'Unknown') if request.evidence else 'Unknown',
            "confidence_score": f"{request.confidence:.2%}"
        },
        metadata={
            "claim_hash": request.claim_hash,
            "priority": request.priority
        }
    )

    dataset.add_records([record])

    return request.claim_hash  # Use claim_hash as task ID


@activity.defn
async def check_expert_verdict(claim_hash: str) -> Optional[ExpertVerdict]:
    """
    Check if an expert has provided a verdict.
    Returns None if still pending.
    """
    import argilla as rg

    rg.init(api_url="http://localhost:6900", api_key="admin.apikey")

    dataset = rg.FeedbackDataset.from_argilla(
        name="pharma_expert_review",
        workspace="truthlayer"
    )

    for record in dataset.records:
        if record.metadata.get("claim_hash") == claim_hash:
            if record.responses:
                response = record.responses[0]
                return ExpertVerdict(
                    claim_hash=claim_hash,
                    verdict=response.values.get("verdict", {}).get("value"),
                    expert_id=response.user_id,
                    notes=response.values.get("notes", {}).get("value")
                )

    return None


@activity.defn
async def update_certificate(claim_hash: str, verdict: ExpertVerdict) -> bool:
    """
    Update the certificate with expert verdict.
    """
    # Implementation would update database
    print(f"Updating certificate for {claim_hash} with verdict: {verdict.verdict}")
    return True


# Workflow definition
@workflow.defn
class ExpertReviewWorkflow:
    """
    Workflow for expert review of uncertain claims.

    1. Create task in Argilla
    2. Poll for completion (with timeout)
    3. Update certificate with verdict
    """

    @workflow.run
    async def run(self, request: ExpertReviewRequest) -> ExpertVerdict:
        # Create the review task
        task_id = await workflow.execute_activity(
            create_argilla_task,
            request,
            start_to_close_timeout=timedelta(minutes=5)
        )

        # Poll for verdict with timeout (24 hours max)
        deadline = workflow.now() + timedelta(hours=24)
        verdict = None

        while workflow.now() < deadline:
            verdict = await workflow.execute_activity(
                check_expert_verdict,
                task_id,
                start_to_close_timeout=timedelta(minutes=2)
            )

            if verdict is not None:
                break

            # Wait before polling again
            await asyncio.sleep(60)  # Check every minute

        if verdict is None:
            # Timeout - escalate
            verdict = ExpertVerdict(
                claim_hash=request.claim_hash,
                verdict="timeout",
                expert_id="system",
                notes="Expert review timed out after 24 hours"
            )

        # Update certificate
        await workflow.execute_activity(
            update_certificate,
            args=[request.claim_hash, verdict],
            start_to_close_timeout=timedelta(minutes=5)
        )

        return verdict
```

### 9.2 Start Worker and Execute Workflows

```python
from temporalio.client import Client
from temporalio.worker import Worker
import asyncio

async def run_worker():
    """
    Run the Temporal worker that executes workflows and activities.
    """
    client = await Client.connect("localhost:7233")

    worker = Worker(
        client,
        task_queue="expert-review-queue",
        workflows=[ExpertReviewWorkflow],
        activities=[
            create_argilla_task,
            check_expert_verdict,
            update_certificate
        ]
    )

    print("Worker started, listening for tasks...")
    await worker.run()


async def start_expert_review(request: ExpertReviewRequest) -> str:
    """
    Start an expert review workflow.
    Returns the workflow run ID.
    """
    client = await Client.connect("localhost:7233")

    handle = await client.start_workflow(
        ExpertReviewWorkflow.run,
        request,
        id=f"expert-review-{request.claim_hash}",
        task_queue="expert-review-queue"
    )

    print(f"Started workflow: {handle.id}")
    return handle.id


async def get_workflow_result(workflow_id: str) -> ExpertVerdict:
    """
    Get the result of a completed workflow.
    """
    client = await Client.connect("localhost:7233")
    handle = client.get_workflow_handle(workflow_id)
    result = await handle.result()
    return result


# Main execution
if __name__ == "__main__":
    asyncio.run(run_worker())
```

---

## 10. FastAPI: API Layer

### Installation

```bash
pip install fastapi uvicorn pydantic redis
```

### 10.1 Main Application Setup

```python
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Literal
from datetime import datetime
import redis.asyncio as redis
import hashlib
import json

app = FastAPI(
    title="TruthLayer API",
    version="1.0.0",
    description="AI Verification & Certification Platform"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis client for caching
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
```

### 10.2 API Schemas

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime

class CertificationRequest(BaseModel):
    """Request to certify an AI-generated claim"""
    claim: str = Field(..., description="The claim to verify", min_length=5, max_length=2000)
    context: Optional[dict] = Field(None, description="Additional context")
    domain: Literal["pharma"] = Field("pharma", description="Domain for verification")
    urgency: Literal["low", "high"] = Field("low", description="Urgency level")

class EvidenceItem(BaseModel):
    """Evidence supporting or refuting a claim"""
    fact_id: str
    statement: str
    source: str
    source_version: str
    similarity: float

class CertificationResponse(BaseModel):
    """Response from certification endpoint"""
    verdict: Literal["certified", "rejected", "pending_review"]
    confidence: float = Field(..., ge=0, le=1)
    entity_grounding: float = Field(..., ge=0, le=1)
    relation_preservation: float = Field(..., ge=0, le=1)
    evidence: List[EvidenceItem]
    certificate_id: Optional[str] = None
    proof_hash: Optional[str] = None
    latency_ms: int
    requires_expert_review: bool = False

class Certificate(BaseModel):
    """Full certificate record"""
    certificate_id: str
    claim_hash: str
    verdict: str
    confidence: float
    facts_used: List[str]
    dataset_version: str
    proof_hash: str
    issued_at: datetime
    expires_at: datetime
```

### 10.3 Authentication Dependency

```python
from fastapi import Header, HTTPException, Depends

async def verify_api_key(x_api_key: str = Header(...)) -> dict:
    """
    Verify API key and return customer info.
    """
    # In production, query database
    valid_keys = {
        "tl_test_key123": {"customer_id": "cust_001", "tier": "starter"},
        "tl_prod_key456": {"customer_id": "cust_002", "tier": "enterprise"}
    }

    if x_api_key not in valid_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return valid_keys[x_api_key]
```

### 10.4 Main Certification Endpoint

```python
from fastapi import APIRouter, Depends
import time
import hashlib

router = APIRouter(prefix="/v1", tags=["certification"])

@router.post("/certify", response_model=CertificationResponse)
async def certify_claim(
    request: CertificationRequest,
    customer: dict = Depends(verify_api_key)
):
    """
    Certify an AI-generated claim against authoritative sources.

    Returns:
    - **certified**: Claim is verified correct
    - **rejected**: Claim contains errors
    - **pending_review**: Sent to expert for review
    """
    start_time = time.time()

    # Check cache first
    claim_hash = hashlib.sha256(request.claim.encode()).hexdigest()
    cache_key = f"cert:{claim_hash}"

    cached = await redis_client.get(cache_key)
    if cached:
        response = CertificationResponse.parse_raw(cached)
        response.latency_ms = int((time.time() - start_time) * 1000)
        return response

    # Run certification engine
    # (This would call your actual certification logic)
    result = await run_certification_engine(
        claim=request.claim,
        context=request.context,
        domain=request.domain
    )

    # Build response
    response = CertificationResponse(
        verdict=result.verdict,
        confidence=result.confidence,
        entity_grounding=result.entity_grounding,
        relation_preservation=result.relation_preservation,
        evidence=[
            EvidenceItem(
                fact_id=e["fact_id"],
                statement=e["statement"],
                source=e["source"],
                source_version=e["source_version"],
                similarity=e["similarity"]
            )
            for e in result.evidence
        ],
        certificate_id=result.certificate_id,
        proof_hash=result.proof_hash,
        latency_ms=int((time.time() - start_time) * 1000),
        requires_expert_review=result.requires_expert
    )

    # Cache successful certifications
    if response.verdict == "certified":
        await redis_client.setex(cache_key, 3600, response.json())

    return response


@router.get("/certificates/{certificate_id}", response_model=Certificate)
async def get_certificate(
    certificate_id: str,
    customer: dict = Depends(verify_api_key)
):
    """
    Retrieve a certificate by ID.
    """
    # Query database for certificate
    certificate = await get_certificate_from_db(certificate_id)

    if not certificate:
        raise HTTPException(status_code=404, detail="Certificate not found")

    return certificate


@router.get("/proofs/{certificate_id}/verify")
async def verify_proof(
    certificate_id: str,
    customer: dict = Depends(verify_api_key)
):
    """
    Verify the integrity of a certificate's proof hash.
    """
    result = await verify_certificate_proof(certificate_id)

    return {
        "certificate_id": certificate_id,
        "valid": result["valid"],
        "reason": result.get("reason"),
        "verified_at": datetime.utcnow().isoformat()
    }
```

### 10.5 Rate Limiting

```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
import redis.asyncio as redis

@app.on_event("startup")
async def startup():
    redis_connection = redis.from_url("redis://localhost:6379")
    await FastAPILimiter.init(redis_connection)


# Apply rate limits to endpoints
@router.post(
    "/certify",
    response_model=CertificationResponse,
    dependencies=[Depends(RateLimiter(times=100, seconds=60))]  # 100 req/min
)
async def certify_claim(...):
    ...
```

---

## 11. End-to-End Integration Patterns

### 11.1 Complete Certification Flow

```python
"""
End-to-end certification flow integrating all components.
"""
from dataclasses import dataclass
from typing import List, Optional
import asyncio

@dataclass
class CertificationResult:
    verdict: str
    confidence: float
    entity_grounding: float
    relation_preservation: float
    evidence: List[dict]
    certificate_id: Optional[str]
    proof_hash: Optional[str]
    requires_expert: bool


class TruthLayerCertificationEngine:
    """
    Main certification engine integrating all components.
    """

    def __init__(
        self,
        db_url: str,
        redis_url: str,
        argilla_url: str,
        temporal_address: str
    ):
        # Initialize all components
        self.retriever = FactRetriever(db_url)  # pgvector
        self.detector = HalluGraphDetector()    # Custom
        self.scorer = VerificationConfidenceScorer()  # Cleanlab
        self.validator = ClaimValidator()       # Great Expectations
        self.proof_gen = ProofGenerator()       # Custom
        self.dvc = DVCDataManager()             # DVC

        # Thresholds
        self.EG_THRESHOLD = 0.95
        self.RP_THRESHOLD = 0.90
        self.CONFIDENCE_THRESHOLD = 0.90

    async def certify(
        self,
        claim: str,
        context: Optional[dict] = None,
        domain: str = "pharma"
    ) -> CertificationResult:
        """
        Main certification method.
        """
        # Step 1: Retrieve evidence from pgvector
        evidence = await self.retriever.search_similar_facts(
            claim,
            limit=10,
            threshold=0.3
        )

        if not evidence:
            return CertificationResult(
                verdict="rejected",
                confidence=0.0,
                entity_grounding=0.0,
                relation_preservation=0.0,
                evidence=[],
                certificate_id=None,
                proof_hash=None,
                requires_expert=False
            )

        # Step 2: HalluGraph detection
        detection = self.detector.detect(
            claim=claim,
            source_documents=[e["statement"] for e in evidence],
            eg_threshold=self.EG_THRESHOLD,
            rp_threshold=self.RP_THRESHOLD
        )

        # Step 3: Great Expectations validation
        validation = self.validator.validate_claim(claim, evidence)

        # Step 4: Cleanlab confidence scoring
        confidence = self.scorer.score(claim, evidence)

        # Step 5: Certification decision
        all_passed = (
            not detection.is_hallucination
            and validation["valid"]
            and confidence >= self.CONFIDENCE_THRESHOLD
        )

        requires_expert = (
            confidence < self.CONFIDENCE_THRESHOLD
            or any(kw in claim.lower() for kw in ['dosage', 'contraindication', 'fatal'])
        )

        if all_passed:
            # Generate certificate and proof
            dataset_version = self.dvc.get_dataset_version("fda_drug_labels")

            certificate = await self.proof_gen.create(
                claim=claim,
                evidence=evidence,
                detection=detection,
                confidence=confidence,
                dataset_version=dataset_version
            )

            return CertificationResult(
                verdict="certified",
                confidence=confidence,
                entity_grounding=detection.entity_grounding,
                relation_preservation=detection.relation_preservation,
                evidence=evidence,
                certificate_id=certificate.id,
                proof_hash=certificate.proof_hash,
                requires_expert=False
            )

        elif requires_expert:
            # Route to expert via Temporal
            await self._start_expert_review(
                claim=claim,
                evidence=evidence,
                confidence=confidence,
                detection=detection
            )

            return CertificationResult(
                verdict="pending_review",
                confidence=confidence,
                entity_grounding=detection.entity_grounding,
                relation_preservation=detection.relation_preservation,
                evidence=evidence,
                certificate_id=None,
                proof_hash=None,
                requires_expert=True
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
                requires_expert=False
            )

    async def _start_expert_review(
        self,
        claim: str,
        evidence: list,
        confidence: float,
        detection
    ):
        """Start Temporal workflow for expert review"""
        from temporalio.client import Client

        client = await Client.connect("localhost:7233")

        request = ExpertReviewRequest(
            claim_hash=hashlib.sha256(claim.encode()).hexdigest(),
            claim_text=claim,
            evidence=evidence,
            confidence=confidence,
            priority="high" if confidence < 0.7 else "normal"
        )

        await client.start_workflow(
            ExpertReviewWorkflow.run,
            request,
            id=f"expert-review-{request.claim_hash}",
            task_queue="expert-review-queue"
        )
```

---

## 12. Development Workflow

### 12.1 Initial Setup

```bash
# 1. Create project
mkdir truthlayer && cd truthlayer
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install fastapi uvicorn pydantic sqlalchemy asyncpg
pip install pgvector sentence-transformers cleanlab
pip install great-expectations argilla temporalio
pip install redis dvc[s3]

# 3. Start infrastructure
docker-compose up -d  # PostgreSQL, Redis, Argilla, Temporal

# 4. Initialize DVC
git init
dvc init
dvc remote add -d storage s3://your-bucket/dvc

# 5. Run migrations
alembic upgrade head
```

### 12.2 Development Commands

```bash
# Run API server
uvicorn main:app --reload --port 8000

# Run Temporal worker
python workers/expert_worker.py

# Run tests
pytest tests/ -v

# Run data validation
python scripts/validate_facts.py

# Update FDA data
python scripts/ingest_fda_data.py
dvc add data/fda_drug_labels.json
git add data/fda_drug_labels.json.dvc
git commit -m "Update FDA data"
dvc push
```

### 12.3 Testing Checklist

- [ ] pgvector similarity search returns relevant results
- [ ] Entity Grounding correctly identifies ungrounded entities
- [ ] Relation Preservation correctly identifies unsupported relations
- [ ] Cleanlab confidence scores are calibrated
- [ ] Great Expectations validations catch invalid data
- [ ] Argilla tasks are created and verdicts retrieved
- [ ] Temporal workflows complete successfully
- [ ] Proofs are deterministic and verifiable
- [ ] API response time < 200ms (cached)
- [ ] DVC versions are recorded in certificates
- [ ] HalluGraph metrics (EG/RP) meet thresholds

---

## 13. spaCy: Entity Extraction

### Installation

```bash
pip install spacy
python -m spacy download en_core_web_sm
# For biomedical (optional):
# pip install scispacy
# pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_sm-0.5.1.tar.gz
```

### 13.1 Basic Entity Extraction

**Source: Context7 `/websites/spacy_io`**

```python
import spacy

nlp = spacy.load("en_core_web_sm")
doc = nlp("Dr. Alex Smith prescribed Ibuprofen 200mg for joint pain.")

# Extract entities
for ent in doc.ents:
    print(f"{ent.text} ({ent.label_})")
```

### 13.2 Custom Entity Ruler (for Drugs)

```python
import spacy

nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe("entity_ruler", before="ner")

patterns = [
    {"label": "DRUG", "pattern": [{"LOWER": "ibuprofen"}]},
    {"label": "DOSAGE", "pattern": [{"LIKE_NUM": True}, {"LOWER": "mg"}]}
]
ruler.add_patterns(patterns)

doc = nlp("Patient took Ibuprofen 200 mg.")
print([(ent.text, ent.label_) for ent in doc.ents])
```

---

## 14. NetworkX: Knowledge Graphs

### Installation

```bash
pip install networkx
```

### 14.1 Creating a DiGraph

**Source: Context7 `/websites/networkx_stable`**

```python
import networkx as nx

def build_knowledge_graph(entities, relations):
    G = nx.DiGraph()
    
    # Add nodes (entities)
    for ent in entities:
        G.add_node(ent["text"], label=ent["label"])
        
    # Add edges (relations)
    for rel in relations:
        G.add_edge(rel["head"], rel["tail"], relation=rel["type"])
        
    return G

# Accessing attributes
# G.nodes['Ibuprofen'] -> {'label': 'DRUG'}
# G.edges['Ibuprofen', 'Pain'] -> {'relation': 'TREATS'}
```

---

## Quick Reference

### Context7 Library IDs

```
/pgvector/pgvector-python     - Vector operations
/websites/airbyte             - Data ingestion
/argilla-io/argilla           - Expert annotation
/websites/cleanlab_ai         - Confidence scoring
/websites/greatexpectations_io - Data validation
/iterative/dvc.org            - Data versioning
/temporalio/temporal          - Workflow orchestration
```

### Key Thresholds

```python
ENTITY_GROUNDING_THRESHOLD = 0.95      # From HalluGraph paper
RELATION_PRESERVATION_THRESHOLD = 0.90  # From HalluGraph paper
CONFIDENCE_THRESHOLD = 0.90             # For auto-certification
SIMILARITY_THRESHOLD = 0.70             # For evidence retrieval
```

### High-Risk Keywords (Route to Expert)

```python
HIGH_RISK_KEYWORDS = [
    'dosage', 'contraindication', 'pregnancy', 'pediatric',
    'fatal', 'overdose', 'black box', 'warning', 'death'
]
```

---

*SKILL.md Version: 1.0*
*Generated from Context7 Documentation*
*TruthLayer Development Guide*
