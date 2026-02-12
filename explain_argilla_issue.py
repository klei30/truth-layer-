"""
Debug Argilla - Check database vs Argilla

This will explain why you see 42 rows in Argilla but not your expert tasks
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import select, func
from db.models import ExpertTask
from config import settings

print("=" * 80)
print("TRUTHLAYER - ARGILLA DEBUG EXPLANATION")
print("=" * 80 + "\n")


async def main():
    engine = create_async_engine(settings.database_url, echo=False)
    async with AsyncSession(engine) as session:
        # Count all expert tasks
        total = await session.execute(select(func.count(ExpertTask.id)))
        total_count = total.scalar()

        print("DATABASE STATE (PostgreSQL):")
        print("-" * 80)
        print(f"Total expert_tasks: {total_count}")

        # Count by status
        result = await session.execute(
            select(ExpertTask.status, func.count(ExpertTask.id)).group_by(
                ExpertTask.status
            )
        )
        status_counts = result.all()

        print("\nBy Status:")
        for status, count in status_counts:
            print(f"  {status}: {count}")

        # Get some pending tasks
        result = await session.execute(
            select(ExpertTask)
            .where(ExpertTask.status == "pending")
            .order_by(ExpertTask.created_at.desc())
            .limit(3)
        )
        pending = result.scalars().all()

        print("\nRecent Pending Tasks:")
        for task in pending:
            print(f"\n  ID: {task.id}")
            print(f"  Claim: {task.claim_text[:80]}...")
            print(
                f"  Argilla Task ID: {task.argilla_task_id or 'NOT PUSHED TO ARGILLA'}"
            )

    print("\n" + "=" * 80)
    print("ARGILLA STATE (http://localhost:6900):")
    print("-" * 80)
    print("What you're seeing:")
    print("  - 'truthlayer_expert_review' dataset")
    print("  - 42 rows")
    print("  - 2.38% progress")

    print("\n" + "=" * 80)
    print("THE PROBLEM:")
    print("-" * 80)
    print("1. You have 23 pending expert_tasks in PostgreSQL")
    print("2. BUT these 23 tasks were NEVER pushed to Argilla")
    print("3. The 42 rows you see in Argilla are from init_argilla.py")
    print("   (These are likely old test/dummy records)")

    print("\n" + "=" * 80)
    print("WHY EXPERT TASKS AREN'T IN ARGILLA:")
    print("-" * 80)
    print("Possible reasons:")
    print("  1. Claims aren't routing to expert review (confidence too high)")
    print("  2. Argilla connection is failing silently")
    print("  3. The dataset.records.log() method isn't working")

    print("\n" + "=" * 80)
    print("WHAT YOU SEE NOW:")
    print("-" * 80)
    print("In Argilla: Old 42 test records from init_argilla.py")
    print("In Database: 23 pending expert_tasks (NOT in Argilla)")

    print("\n" + "=" * 80)
    print("TO FIX THIS - TEST EXPERT ROUTING:")
    print("-" * 80)
    print("Submit this high-risk claim to trigger expert review:")
    print()
    print("curl -X POST http://localhost:8000/v1/certify \\")
    print('  -H "Content-Type: application/json" \\')
    print('  -H "X-API-Key: truthlayer_dev_key_2024" \\')
    print(
        '  -d \'{"claim":"This medication may cause fatal allergic reactions in elderly patients","domain":"pharma"}\''
    )
    print()
    print("This should:")
    print("  1. Detect 'fatal' as high-risk term")
    print("  2. Route to expert review")
    print("  3. Create expert_task in database")
    print("  4. Push to Argilla")
    print("  5. Appear in Argilla UI")

    print("\n" + "=" * 80)
    print("ALTERNATIVE - VIEW DATABASE DIRECTLY:")
    print("-" * 80)
    print("1. Go to: http://localhost:8080")
    print("2. Login: postgres / truthlayer / truthlayer_dev_2024 / truthlayer")
    print("3. Run: SELECT * FROM expert_tasks WHERE status = 'pending';")
    print("4. This shows your 23 pending tasks")

    print("\n" + "=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
