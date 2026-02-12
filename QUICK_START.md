# 🎯 TruthLayer Platform - LIVE DEMO URLs

## ✅ **Your Platform Is Running!**

### 🌐 **Main Access Points** (Open in Browser)

1. **🎯 API Interactive Docs** (START HERE!)
   - **URL**: http://localhost:8000/docs
   - **What**: Try API calls directly in browser
   - **Action**: Click POST /v1/certify → "Try it out" → Test claims

2. **📊 Database Admin** (View Your 321 Facts)
   - **URL**: http://localhost:8080
   - **Login**:
     - System: PostgreSQL
     - Server: `postgres`
     - User: `truthlayer`
     - Pass: `truthlayer_dev_2024`
     - Database: `truthlayer`

3. **🏥 Health Check**
   - **URL**: http://localhost:8000/v1/health
   - **Shows**: System status

---

## 🧪 **Try These Test Claims**

### In Browser (http://localhost:8000/docs):

**Test 1 - Should Auto-Certify:**
```json
{
  "claim": "Ibuprofen is used for pain relief",
  "domain": "pharma"
}
```

**Test 2 - High Risk (Expert Review):**
```json
{
  "claim": "This medication may cause death",  
  "domain": "pharma"
}
```

**Test 3 - No Evidence (Reject):**
```json
{
  "claim": "Flying unicorn medicine",
  "domain": "pharma"
}
```

---

## 📊 **Your Data**

- ✅ **321 FDA facts** with embeddings
- ✅ **100 drug labels** processed
- ✅ Semantic search ready
- ✅ Cryptographic proofs enabled

**View in database**: Click `facts` table in Adminer

---

## 🐛 **All Issues Fixed**

1. ✅ Import errors - Fixed
2. ✅ Adminer connection - Fixed  
3. ✅ Tests created - 3 test suites ready

---

**🚀 Open http://localhost:8000/docs NOW to test the platform!**
