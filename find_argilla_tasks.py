"""
Find Expert Tasks in Argilla

This will locate your 23 pending expert tasks in Argilla
"""

import argilla as rg

print("=" * 80)
print("FINDING YOUR EXPERT TASKS IN ARGILLA")
print("=" * 80 + "\n")

# Connect to Argilla
print("Connecting to Argilla...")
client = rg.Argilla(api_url="http://localhost:6900", api_key="owner.apikey")

print(f"Logged in as: {client.me.username}\n")

# List all workspaces
print("=" * 80)
print("WORKSPACES:")
print("=" * 80 + "\n")
for ws in client.workspaces:
    print(f"Workspace: {ws.name}")
    print(f"  ID: {ws.id}")

    # List all datasets in this workspace
    print(f"\n  Datasets in this workspace:")
    print("-" * 80)

    # List all datasets in this workspace
    # Note: datasets() returns all datasets, we filter by workspace
    datasets = client.datasets()

    for dataset in datasets:
        # Only show datasets in truthlayer workspace
        if (
            hasattr(dataset, "workspace")
            and dataset.workspace
            and dataset.workspace.name == ws.name
        ):
            print(f"\n  Dataset: {dataset.name}")
            print(f"    Records: {len(list(dataset.records))}")

            # Check if this has your expert tasks
            records = list(dataset.records)

            # Look for records with your pending task IDs
            if len(records) > 0:
                print(f"\n    Checking first 5 records for review_id/_id field...")

                for i, record in enumerate(records[:5], 1):
                    # Check various ID fields
                    review_id = record.get("review_id", record.get("_id", "N/A"))
                    claim = record.get("claim", record.get("text", "N/A"))[:80]
                    verdict = record.get("verdict", "unlabeled")

                    print(f"\n    Record {i}:")
                    print(f"      Review ID: {review_id}")
                    print(f"      Claim: {claim}...")
                    print(f"      Verdict: {verdict}")
        print(f"\n  Dataset: {dataset.name}")
        print(f"    Records: {len(list(dataset.records))}")
        print(f"    Settings: {dataset.settings}")

        # Check if this has your expert tasks
        records = list(dataset.records)

        # Look for records with your pending task IDs
        if len(records) > 0:
            print(f"\n    Checking first 5 records for review_id/_id field...")

            for i, record in enumerate(records[:5], 1):
                # Check various ID fields
                review_id = record.get("review_id", record.get("_id", "N/A"))
                claim = record.get("claim", record.get("text", "N/A"))[:80]
                verdict = record.get("verdict", "unlabeled")

                print(f"\n    Record {i}:")
                print(f"      Review ID: {review_id}")
                print(f"      Claim: {claim}...")
                print(f"      Verdict: {verdict}")

print("\n" + "=" * 80)
print("INSTRUCTIONS:")
print("=" * 80 + "\n")

print("1. Find the dataset with your 23 expert tasks above")
print("2. Click on that dataset in Argilla")
print("3. You should see all pending tasks there")
print("4. Each task shows:")
print("   - Claim text")
print("   - Evidence from FDA")
print("   - Metrics (EG, RP, confidence)")
print("   - Verdict question (APPROVE/REJECT/NEEDS_INFO)")

print("\n" + "=" * 80)
print("DIRECT URL TO EXPERT TASKS:")
print("=" * 80 + "\n")

print("After finding the dataset name above, go to:")
print("http://localhost:6900/dataset/{dataset_id}/annotation-mode")
print("\nReplace {dataset_id} with the actual ID from the output above.")

print("\n" + "=" * 80 + "\n")
