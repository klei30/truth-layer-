import asyncio
from db.session import AsyncSessionLocal
from sqlalchemy import text

async def list_tables():
    async with AsyncSessionLocal() as s:
        r = await s.execute(text("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"))
        print(f"TABLES: {[row[0] for row in r]}")

if __name__ == "__main__":
    asyncio.run(list_tables())
