
import sys
import os

# Add project root to python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import asyncio
from sqlalchemy import text
from db.session import AsyncSessionLocal
from core.retrieval.semantic_search import get_retriever
# from sentences_transformers import SentenceTransformer  <-- Removing unused/typo import
import numpy as np

async def verify_system():
    print("🚀 Verifying TruthLayer System Compliance...")
    
    # 1. Check Database & Vector Registration
    print("\n[1/3] Checking Database...")
    try:
        async with AsyncSessionLocal() as session:
            # Check for pgvector extension
            print("   Connecting to database...")
            result = await session.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'"))
            if result.scalar():
                print("   ✅ pgvector extension found")
            else:
                print("   ❌ pgvector extension MISSING")
                
            # Check if vector type is registered (implicit check by running a vector query)
            try:
                # Use a dummy embedding
                print("   Loading retriever model...")
                retriever = get_retriever()
                
                # Check model loaded
                if retriever.model:
                     print("   ✅ Embedding model loaded")
                
                # Run a test retrieval
                print("   Running test vector search (query='ibuprofen')...")
                results = await retriever.retrieve(session, "ibuprofen dosage", k=1)
                
                if results:
                    print(f"   ✅ Vector search SUCCESS (Found {len(results)} results)")
                    print(f"   Top result: {results[0]['statement'][:50]}...")
                else:
                    print("   ⚠️ Vector search returned 0 results")
                    
            except Exception as e:
                print(f"   ❌ Vector search FAILED: {str(e)}")
                import traceback
                traceback.print_exc()

    except Exception as e:
        print(f"   ❌ Database connection failed: {str(e)}")

    # 2. Check Cache
    print("\n[2/3] Checking Redis Cache...")
    try:
        from core.cache import get_cache
        cache = await get_cache()
        if cache.client:
             if await cache.client.ping():
                 print("   ✅ Redis connection SUCCESS")
        else:
             print("   ⚠️ Redis client not initialized")
        await cache.close()
    except Exception as e:
        print(f"   ❌ Redis check failed: {str(e)}")

    print("\n✅ Verification Complete")

if __name__ == "__main__":
    try:
        asyncio.run(verify_system())
    except KeyboardInterrupt:
        print("Cancelled")
