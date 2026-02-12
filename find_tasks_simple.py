"""
Find Expert Tasks in Argilla - Simple version
"""

import argilla as rg

print("=" * 80)
print("FINDING EXPERT TASKS IN ARGILLA")
print("=" * 80 + "\n")

# Connect to Argilla
print("Connecting to Argilla...")
client = rg.Argilla(api_url="http://localhost:6900", api_key="owner.apikey")

print(f"Logged in as: {client.me.username}\n")

# Simple approach - check if we can get the dataset at all
print("=" * 80)
print("CHECKING ARGILLA DATASETS")
print("=" * 80 + "\n")

try:
    # Get workspaces first
    workspaces = client.workspaces
    print(f"Found {len(workspaces)} workspace(s)")

    for ws in workspaces:
        print(f"\nWorkspace: {ws.name}")

        # Try different ways to get datasets
        try:
            # Method 1: Get datasets for workspace
            print("  Attempting to list datasets...")
            # In v2, datasets are properties of workspace
            if hasattr(ws, "datasets"):
                datasets = ws.datasets
                print(f"  Found {len(datasets)} dataset(s)")

                for ds in datasets:
                    print(f"\n  Dataset: {ds.name}")
                    print(f"    ID: {ds.id}")
                    print(
                        f"    URL: http://localhost:6900/dataset/{ds.id}/annotation-mode"
                    )

                    # Try to get records
                    try:
                        records = ds.records
                        if hasattr(records, "__iter__"):
                            record_list = list(records)
                            print(f"    Records: {len(record_list)}")

                            if len(record_list) > 0:
                                print(f"\n    First 3 records:")
                                for i, record in enumerate(record_list[:3], 1):
                                    review_id = record.get(
                                        "review_id", record.get("_id", "N/A")
                                    )
                                    claim = record.get(
                                        "claim", record.get("text", "N/A")
                                    )[:60]
                                    verdict = record.get("verdict", "unlabeled")

                                    print(f"    {i}. Claim: {claim}...")
                                    print(f"       Verdict: {verdict}")
                    except Exception as e:
                        print(f"    Could not get records: {e}")
        except Exception as e:
            print(f"  Error listing datasets: {e}")

except Exception as e:
    print(f"\nError: {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 80)
print("NEXT STEPS:")
print("=" * 80 + "\n")
print("1. Find the dataset with your expert tasks above")
print("2. Click the URL provided for that dataset")
print("3. Review your pending expert tasks")
print("4. Submit verdicts: APPROVE / REJECT / NEEDS_INFO")

print("\n" + "=" * 80 + "\n")
