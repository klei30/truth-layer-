import asyncio
from db.session import AsyncSessionLocal
from sqlalchemy import text

async def count():
    async with AsyncSessionLocal() as s:
        r = await s.execute(text('SELECT count(*) FROM facts'))
        print(f"FACT COUNT: {r.scalar()}")

if __name__ == "__main__":
    asyncio.run(count())
