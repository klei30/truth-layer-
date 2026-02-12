# 🏗️ TruthLayer System Architecture

## 1. The Core Concept: "Semantic Verification"
TruthLayer is not just a keyword search engine. It is a **Semantic Verification Engine**. 
It understands the *meaning* of claims (e.g., "Take 2 pills") and checks them against authoritative data (e.g., "Dosage: 2 tablets") even if the words don't match exactly.

## 2. The "Source of Truth" (Data Layer)
To verify claims, we need an unquestionable source of facts.
- **OpenFDA**: We currently use the FDA's open API, specifically the **Drug Product Labeling** dataset.
- **Data Ingestion**: We download these massive, complex drug labels and break them down into small, atomic "Facts".
    - *Raw*: "Dosage: 10mg. Warning: May cause drowsiness."
    - *Atomic Facts*:
        1. "Dosage is 10mg"
        2. "Warning: May cause drowsiness"

## 3. The "Brain" (Vector Embeddings)
How does the computer understand "meaning"?
- **Tool**: `Sentence-Transformers` (Model: `all-MiniLM-L6-v2`)
- **Process**: We convert every atomic fact into a **Vector** (a list of 384 numbers).
    - `[0.123, -0.567, 0.882, ...]`
- **Storage**: These vectors are stored in **PostgreSQL** using the `pgvector` extension.
- **Magic**: The vector for *"Advil reduces fever"* is mathematically very close to the vector for *"Ibuprofen is an antipyretic"*. This allows us to find matches that keyword search would miss.

## 4. The Verification Workflow
When you send a claim (e.g., *"Ibuprofen max dose is 3200mg"*):

1.  **Embed**: The system converts your claim into a vector.
2.  **Retrieve (Semantic Search)**:
    - It searches the `pgvector` database for facts that are mathematically "close" to your claim.
    - Limit: Top 10 most relevant facts.
3.  **Validate**:
    - It checks the similarity score (0.0 to 1.0).
    - If score > 0.9: **Auto-Certified** (High confidence).
    - If score > 0.4: **Pending Review** (Found relevant info, but needs human eye).
    - If score < 0.4: **Rejected** (No evidence found).
4.  **Certify**:
    - Generates a **Cryptographic Proof** (SHA-256 hash).
    - This ensures the verification result cannot be tampered with later.

## 5. Technology Stack Summary
| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **API Framework** | **FastAPI** | High-performance Python web server |
| **Database** | **PostgreSQL** | Reliable storage for facts & logs |
| **Vector Engine** | **pgvector** | Stores & searches semantic embeddings |
| **AI Model** | **SentenceTransformers** | Converts text to vectors (local model) |
| **Caching** | **Redis** | Caches search results for speed |
| **Data Source** | **OpenFDA** | The authoritative medical data |

## 6. Future Capabilities (Planned)
- **Entity Extraction (spaCy)**: To auto-detect specific drug names and dosages more accurately.
- **HalluGraph**: A knowledge graph to detect logical contradictions (e.g., "Treats X" vs "Causes X").
