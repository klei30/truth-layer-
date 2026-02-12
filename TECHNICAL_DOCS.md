# TruthLayer: Technical Documentation Reference

## Quick Start Reading Order

Read these in order to build the system efficiently:

### Week 1: Foundation
1. FastAPI basics
2. PostgreSQL + pgvector setup
3. Airbyte quickstart
4. openFDA API reference

### Week 2-3: Core Engine
5. Sentence Transformers usage
6. spaCy NER
7. NetworkX basics
8. Cleanlab tutorial
9. Great Expectations getting started

### Week 4: Expert Layer
10. Argilla setup
11. Temporal Python SDK

### Week 5+: Production
12. Redis caching patterns
13. Rate limiting with FastAPI
14. Docker Compose deployment

---

## 1. API Framework

### FastAPI
- **Official Tutorial**: https://fastapi.tiangolo.com/tutorial/
- **Async/Await Guide**: https://fastapi.tiangolo.com/async/
- **Dependencies**: https://fastapi.tiangolo.com/tutorial/dependencies/
- **Security (API Keys)**: https://fastapi.tiangolo.com/tutorial/security/
- **Background Tasks**: https://fastapi.tiangolo.com/tutorial/background-tasks/

**Key sections to read:**
- Path Parameters & Query Parameters
- Request Body (Pydantic models)
- Response Model
- Dependency Injection
- Middleware

### Pydantic v2
- **Documentation**: https://docs.pydantic.dev/latest/
- **Models**: https://docs.pydantic.dev/latest/concepts/models/
- **Validation**: https://docs.pydantic.dev/latest/concepts/validators/
- **Settings Management**: https://docs.pydantic.dev/latest/concepts/pydantic_settings/

---

## 2. Database Layer

### PostgreSQL + pgvector
- **pgvector GitHub**: https://github.com/pgvector/pgvector
- **pgvector Tutorial**: https://www.datacamp.com/tutorial/pgvector-tutorial
- **Supabase pgvector Guide**: https://supabase.com/docs/guides/database/extensions/pgvector
- **Vector Indexing (IVFFlat vs HNSW)**: https://github.com/pgvector/pgvector#indexing

**Key operations:**
```sql
-- Create vector column
ALTER TABLE facts ADD COLUMN embedding vector(384);

-- Create index
CREATE INDEX ON facts USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Similarity search
SELECT * FROM facts ORDER BY embedding <=> '[query_vector]' LIMIT 10;
```

### SQLAlchemy 2.0
- **Tutorial**: https://docs.sqlalchemy.org/en/20/tutorial/
- **Async Support**: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- **pgvector integration**: https://github.com/pgvector/pgvector-python

### asyncpg (async PostgreSQL driver)
- **Documentation**: https://magicstack.github.io/asyncpg/current/
- **Connection Pools**: https://magicstack.github.io/asyncpg/current/api/index.html#connection-pools

### Alembic (migrations)
- **Tutorial**: https://alembic.sqlalchemy.org/en/latest/tutorial.html
- **Auto-generate migrations**: https://alembic.sqlalchemy.org/en/latest/autogenerate.html

---

## 3. Vector Embeddings

### Sentence Transformers
- **Documentation**: https://www.sbert.net/docs/
- **Quickstart**: https://www.sbert.net/docs/quickstart.html
- **Pre-trained Models**: https://www.sbert.net/docs/pretrained_models.html
- **Semantic Search**: https://www.sbert.net/docs/usage/semantic_search.html

**Recommended model:** `all-MiniLM-L6-v2` (384 dimensions, fast, good quality)

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')
embedding = model.encode("Your text here")
```

### HuggingFace Models
- **Model Hub**: https://huggingface.co/sentence-transformers
- **MTEB Leaderboard**: https://huggingface.co/spaces/mteb/leaderboard

---

## 4. Knowledge Graph & NER (for HalluGraph Detection)

### spaCy
- **Installation**: https://spacy.io/usage
- **Named Entity Recognition**: https://spacy.io/usage/linguistic-features#named-entities
- **Training Custom NER**: https://spacy.io/usage/training
- **Pharma/Medical NER Models**: https://github.com/allenai/scispacy

```python
import spacy
nlp = spacy.load("en_core_web_sm")
doc = nlp("Ibuprofen maximum dose is 3200mg daily")
for ent in doc.ents:
    print(ent.text, ent.label_)
```

### SciSpaCy (Biomedical NER)
- **Documentation**: https://allenai.github.io/scispacy/
- **Models**: https://github.com/allenai/scispacy#available-models

**Recommended for pharma:** `en_core_sci_lg` or `en_ner_bc5cdr_md`

### NetworkX (Graph Operations)
- **Tutorial**: https://networkx.org/documentation/stable/tutorial.html
- **Graph Types**: https://networkx.org/documentation/stable/reference/classes/index.html
- **Algorithms**: https://networkx.org/documentation/stable/reference/algorithms/index.html

```python
import networkx as nx
G = nx.DiGraph()
G.add_node("ibuprofen", type="drug")
G.add_edge("ibuprofen", "3200mg", relation="max_daily_dose")
```

---

## 5. Confidence Scoring

### Cleanlab
- **Documentation**: https://docs.cleanlab.ai/stable/
- **Quickstart**: https://docs.cleanlab.ai/stable/tutorials/indepth_overview.html
- **Confidence Scoring**: https://docs.cleanlab.ai/stable/cleanlab/rank.html
- **Label Quality**: https://docs.cleanlab.ai/stable/cleanlab/filter.html

```python
from cleanlab.rank import get_label_quality_scores

scores = get_label_quality_scores(
    labels=y_train,
    pred_probs=model.predict_proba(X_train)
)
```

**Key concept:** Label quality score indicates how likely a label is correct (lower = likely wrong)

---

## 6. Data Validation

### Great Expectations
- **Getting Started**: https://docs.greatexpectations.io/docs/tutorials/quickstart/
- **Core Concepts**: https://docs.greatexpectations.io/docs/core/introduction/gx_overview
- **Expectations Gallery**: https://greatexpectations.io/expectations/
- **Custom Expectations**: https://docs.greatexpectations.io/docs/guides/expectations/custom_expectations_lp

**Example pharma expectations:**
```python
# Value in range
expect_column_values_to_be_between(column="dosage_mg", min_value=0, max_value=10000)

# Value in set
expect_column_values_to_be_in_set(column="route", value_set=["oral", "iv", "topical"])

# Not null
expect_column_values_to_not_be_null(column="drug_name")
```

---

## 7. Data Ingestion

### Airbyte
- **Quickstart**: https://docs.airbyte.com/using-airbyte/getting-started/
- **Self-hosted Deployment**: https://docs.airbyte.com/deploying-airbyte/docker-compose
- **Connector Catalog**: https://docs.airbyte.com/integrations/
- **PyAirbyte**: https://docs.airbyte.com/using-airbyte/pyairbyte/getting-started

**Deploy with Docker:**
```bash
git clone https://github.com/airbytehq/airbyte.git
cd airbyte
docker-compose up -d
# Access at http://localhost:8000
```

### openFDA API
- **Overview**: https://open.fda.gov/apis/
- **Drug Label API**: https://open.fda.gov/apis/drug/label/
- **Drug Adverse Events**: https://open.fda.gov/apis/drug/event/
- **NDC Directory**: https://open.fda.gov/apis/drug/ndc/
- **API Basics**: https://open.fda.gov/apis/query-syntax/

**Example queries:**
```bash
# Search drug labels for ibuprofen
curl "https://api.fda.gov/drug/label.json?search=openfda.generic_name:ibuprofen&limit=10"

# Get adverse events
curl "https://api.fda.gov/drug/event.json?search=patient.drug.openfda.generic_name:ibuprofen&limit=10"
```

### DVC (Data Version Control)
- **Get Started**: https://dvc.org/doc/start
- **Data Versioning**: https://dvc.org/doc/start/data-management/data-versioning
- **Remote Storage**: https://dvc.org/doc/user-guide/data-management/remote-storage
- **Python API**: https://dvc.org/doc/api-reference

```bash
# Initialize
dvc init

# Track data
dvc add data/fda_facts.parquet

# Push to remote
dvc push
```

---

## 8. Expert Review Layer

### Argilla
- **Documentation**: https://docs.argilla.io/
- **Quickstart**: https://docs.argilla.io/latest/getting_started/quickstart/
- **Python SDK**: https://docs.argilla.io/latest/reference/argilla/
- **Feedback Datasets**: https://docs.argilla.io/latest/practical_guides/create_update_dataset/feedback/

**Deploy with Docker:**
```bash
docker run -d --name argilla -p 6900:6900 argilla/argilla-quickstart:latest
```

**Create dataset:**
```python
import argilla as rg

rg.init(api_url="http://localhost:6900", api_key="admin.apikey")

dataset = rg.FeedbackDataset(
    fields=[rg.TextField(name="claim")],
    questions=[
        rg.LabelQuestion(name="verdict", labels=["confirmed", "rejected"])
    ]
)
dataset.push_to_argilla(name="pharma_review")
```

### Temporal
- **Concepts**: https://docs.temporal.io/concepts
- **Python SDK**: https://docs.temporal.io/dev-guide/python
- **Workflows**: https://docs.temporal.io/dev-guide/python/foundations#develop-workflows
- **Activities**: https://docs.temporal.io/dev-guide/python/foundations#develop-activities

**Deploy with Docker:**
```bash
docker run -d --name temporal -p 7233:7233 temporalio/auto-setup:latest
```

**Example workflow:**
```python
from temporalio import workflow, activity
from datetime import timedelta

@activity.defn
async def create_review_task(claim: str) -> str:
    # Create task in Argilla
    return task_id

@workflow.defn
class ExpertReviewWorkflow:
    @workflow.run
    async def run(self, claim: str) -> dict:
        task_id = await workflow.execute_activity(
            create_review_task,
            args=[claim],
            start_to_close_timeout=timedelta(minutes=5)
        )
        return {"task_id": task_id}
```

---

## 9. Caching & Rate Limiting

### Redis
- **Documentation**: https://redis.io/docs/
- **Python Client (redis-py)**: https://redis-py.readthedocs.io/
- **Async Client**: https://aioredis.readthedocs.io/

```python
import redis.asyncio as redis

client = redis.Redis(host='localhost', port=6379)
await client.setex("key", 3600, "value")  # 1 hour TTL
value = await client.get("key")
```

### Rate Limiting
- **fastapi-limiter**: https://github.com/long2ice/fastapi-limiter
- **slowapi**: https://slowapi.readthedocs.io/

```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter

@app.on_event("startup")
async def startup():
    await FastAPILimiter.init(redis)

@app.post("/certify", dependencies=[Depends(RateLimiter(times=100, seconds=60))])
async def certify():
    ...
```

---

## 10. Monitoring

### Prometheus
- **Getting Started**: https://prometheus.io/docs/prometheus/latest/getting_started/
- **Python Client**: https://github.com/prometheus/client_python
- **FastAPI Integration**: https://prometheus-fastapi-instrumentator.readthedocs.io/

### Grafana
- **Getting Started**: https://grafana.com/docs/grafana/latest/getting-started/
- **Dashboard Templates**: https://grafana.com/grafana/dashboards/

---

## 11. Research Papers (Full PDFs)

### Model Collapse Prevention
| Paper | Link | Key Reading |
|-------|------|-------------|
| Synthetic Data Verification | https://arxiv.org/abs/2510.16657 | Section 3: Verification framework |
| Recursive Stability | https://arxiv.org/abs/2502.18865 | Theorem 1: Data proportion bounds |

### Technical Infrastructure
| Paper | Link | Key Reading |
|-------|------|-------------|
| HalluGraph | https://arxiv.org/abs/2512.01659 | Section 4: EG and RP metrics |
| MathLedger | https://arxiv.org/abs/2601.00816 | Section 2: Ledger attestation |
| Agentic Verifier | https://arxiv.org/abs/2512.03438 | Section 3: Online verification |

### Regulatory/Trust
| Paper | Link | Key Reading |
|-------|------|-------------|
| AI Model Passport | https://arxiv.org/abs/2506.22358 | Section 3: Passport schema |
| TrainProVe | https://arxiv.org/abs/2503.09122 | Section 4: Detection method |
| GenAI Paradox | https://arxiv.org/abs/2601.00306 | Section 5: Provenance infrastructure |

---

## 12. Development Tools

### Python Environment
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### requirements.txt
```
# API
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
pydantic>=2.5.0
pydantic-settings>=2.1.0

# Database
sqlalchemy>=2.0.0
asyncpg>=0.29.0
alembic>=1.13.0
pgvector>=0.2.0

# ML/Embeddings
sentence-transformers>=2.2.0
cleanlab>=2.6.0
spacy>=3.7.0
networkx>=3.2.0

# Data Pipeline
great-expectations>=0.18.0
dvc[s3]>=3.30.0

# Async/Workers
temporalio>=1.4.0
redis>=5.0.0
aioredis>=2.0.0

# Expert UI
argilla>=1.29.0

# Security
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.0

# Rate Limiting
fastapi-limiter>=0.1.6

# Monitoring
prometheus-client>=0.19.0
prometheus-fastapi-instrumentator>=6.1.0

# Testing
pytest>=7.4.0
pytest-asyncio>=0.23.0
httpx>=0.26.0
```

### Docker Compose (Development)
```yaml
version: '3.8'

services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: truthlayer
      POSTGRES_USER: truthlayer
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  argilla:
    image: argilla/argilla-quickstart:latest
    ports:
      - "6900:6900"

  temporal:
    image: temporalio/auto-setup:latest
    ports:
      - "7233:7233"

volumes:
  pgdata:
```

---

## Summary: What to Read When

| Phase | Documentation to Read |
|-------|----------------------|
| **Starting out** | FastAPI tutorial, pgvector README, openFDA API basics |
| **Building retrieval** | Sentence Transformers quickstart, pgvector indexing |
| **Building detection** | spaCy NER, NetworkX tutorial, HalluGraph paper |
| **Building validation** | Great Expectations getting started, Cleanlab tutorials |
| **Building expert layer** | Argilla quickstart, Temporal Python SDK |
| **Production hardening** | Redis patterns, rate limiting, Prometheus/Grafana |

---

*Document Version: 1.0*
*TruthLayer Technical Documentation Reference*
