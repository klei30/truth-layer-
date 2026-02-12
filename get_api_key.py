import asyncio
from db.session import AsyncSessionLocal
from sqlalchemy import text

async def get_key():
    async with AsyncSessionLocal() as s:
        r = await s.execute(text('SELECT api_key FROM customers LIMIT 1'))
        print(f"API_KEY: {r.scalar()}")

if __name__ == "__main__":
    asyncio.run(get_key())
