# TruthLayer - Quick Demo Script

## 5-Minute Demo for Prospects

### What You'll Show
1. Real-time AI claim verification
2. Cryptographic proof generation  
3. Risk assessment
4. Audit trail

---

## Demo Flow

### 1. The Problem (30 seconds)

**Say**: 
> "Healthcare AI generates great answers, but how do you prove they're accurate? Manual verification takes days. Legal teams won't approve AI without proof. We solve this in under 100ms."

---

### 2. Live Demo - Happy Path (1 minute)

**Open**: http://localhost:8000/docs

**Action**: POST /v1/certify
```json
{
  "claim": "Ibuprofen maximum daily dose is 3200mg for adults",
  "domain": "pharma"
}
```

**Click**: Execute

**Point Out**:
- ✅ "Verdict: certified - verified against actual FDA data"
- ✅ "Confidence: 95% - backed by semantic search over 321 FDA facts"
- ✅ "Evidence: See the exact FDA sources we matched"
- ✅ "Proof hash: a3f5b2c... - cryptographic proof for legal defense"
- ✅ "Risk level: low - insurance/liability signal"
- ✅ "Took 80ms - faster than your AI generated the claim"

**Say**:
> "Your AI can now say 'This answer is FDA-verified' with cryptographic proof."

---

### 3. Show Risk Assessment (1 minute)

**Action**: POST /v1/certify
```json
{
  "claim": "This medication may cause fatal reactions in some patients",
  "domain": "pharma"
}
```

**Point Out**:
- ⚠️ "Risk level: HIGH - detected dangerous medical term"
- ⚠️ "Requires expert: true - routes to human review"
- ⚠️ "This protects you from liability on edge cases"

**Say**:
> "Not everything should be auto-certified. We intelligently route high-stakes claims to human experts while auto-certifying the easy 90%."

---

### 4. Show Rejection (30 seconds)

**Action**: POST /v1/certify
```json
{
  "claim": "Magical unicorn medicine cures all diseases",
  "domain": "pharma"
}
```

**Point Out**:
- ❌ "Verdict: rejected"
- ❌ "Reason: No authoritative evidence found"
- ❌ "Prevents your AI from making up medical facts"

---

### 5. Show the Data (1 minute)

**Open**: http://localhost:8080

**Login**: postgres / truthlayer / truthlayer_dev_2024

**Click**: `facts` table

**Show**:
- 321 rows of FDA data
- Real drug names (ibuprofen, aspirin, etc.)
- Categories: dosage, warnings, contraindications
- Vector embeddings for semantic search

**Say**:
> "This is live FDA data. We can ingest millions more. Vector search finds semantically similar facts, not just keyword matches."

**Click**: `certificates` table

**Show** (if any exist):
- Certificate IDs
- Proof hashes
- Timestamps
- Verdict distribution

**Say**:
> "Every verification creates an immutable audit trail. Perfect for regulatory compliance and legal proceedings."

---

### 6. The Integration (30 seconds)

**Show code example**:
```python
import httpx

# Your AI generates an answer
ai_answer = "Aspirin 325mg for pain relief"

# Verify it with TruthLayer
response = httpx.post(
    "https://api.truthlayer.com/v1/certify",
    json={"claim": ai_answer, "domain": "pharma"},
    headers={"X-API-Key": "your_key"}
)

if response.json()["verdict"] == "certified":
    # Show verified badge to user
    print(f"✅ FDA Verified (Proof: {response.json()['proof_hash'][:16]}...)")
```

**Say**:
> "3 lines of code. That's it. Your AI is now verified."

---

### 7. The Close (1 minute)

**Recap the value**:

**For Healthcare AI Companies**:
> "You go from 'untrusted AI chatbot' to 'FDA-verified medical information system'. Hospitals will buy that."

**For Insurance**:
> "You can now insure AI medical advice. The cryptographic proof makes claims disputes impossible."

**For Pharma**:
> "Your legal team reviews patient materials in seconds instead of weeks. One customer saves $2M/year."

**Next Steps**:
> "Want to try it on your data? I can have you up and running in 15 minutes. We're offering pilot pricing at $500/month for early customers."

---

## Demo Tips

### Before the Demo
1. ✅ Start the API: `python main.py`
2. ✅ Test health endpoint: http://localhost:8000/v1/health
3. ✅ Open docs in browser: http://localhost:8000/docs
4. ✅ Open Adminer in another tab: http://localhost:8080

### During the Demo
1. **Engagement**: Ask "What claims does YOUR AI generate?" and demo those
2. **Pause for impact**: Let them see the response before explaining
3. **Show, don't tell**: Let them click "Execute" if remote screen sharing
4. **Handle objections**:
   - "How accurate?" → "95%+ on FDA data, improves with more training"
   - "How fast?" → "80ms average, <100ms with caching"
   - "What about [disease]?" → "We can add any authoritative source"

### After the Demo
1. **Get feedback**: "What would make this perfect for you?"
2. **Next steps**: "Can we run a 2-week pilot on your data?"
3. **Timeline**: "How soon do you need this in production?"

---

## FAQ Responses

**Q: "What if our AI generates claims not in FDA data?"**

A: "We can ingest any authoritative source - medical journals, WHO guidelines, your proprietary data. FDA is just our starting point."

---

**Q: "What about HIPAA compliance?"**

A: "TruthLayer only processes claims, not PHI. The claim 'ibuprofen max dose 3200mg' contains no patient data. We're SOC 2 ready and can sign BAAs for enterprise."

---

**Q: "Can we run this on-premise?"**

A: "Yes, for enterprise customers. It's Docker-based, runs anywhere. We also offer air-gapped deployments for pharma."

---

**Q: "How much does it cost?"**

A: "Starts at $99/month for 1,000 verifications. Most companies spend $500-$5k/month. Enterprise is custom. What's your expected volume?"

---

**Q: "What about false positives?"**

A: "That's why we have expert review routing. High-risk or uncertain claims go to human reviewers. You control the confidence threshold."

---

**Q: "How do you compare to [competitor]?"**

A: "Most 'fact-checkers' are generic and slow. We're healthcare-specific, have cryptographic proof, and return in 80ms. Plus we give you the raw evidence, not just yes/no."

---

## Success Metrics to Track

After each demo, log:
- Company name & use case
- Demo feedback (1-10)
- Interest level (low/medium/high)
- Next steps scheduled? (Y/N)
- Pilot timeline estimate

**Goal**: 30% of demos → pilots

---

**You're ready to demo! Practice this 3 times, then start booking calls.** 🚀
