"""
Find Expert Tasks in Argilla - Simplified
"""

import argilla as rg

print("=" * 80)
print("FINDING YOUR EXPERT TASKS IN ARGILLA")
print("=" * 80 + "\n")

# Connect to Argilla
print("Connecting to Argilla...")
client = rg.Argilla(api_url="http://localhost:6900", api_key="owner.apikey")

print(f"Logged in as: {client.me.username}\n")

# Try to get the specific dataset directly
print("=" * 80)
print("TRYING TO ACCESS 'truthlayer_expert_review' DATASET")
print("=" * 80 + "\n")

try:
    # Get dataset by name
    dataset = client.datasets(name="truthlayer_expert_review")[0]

    print(f"✅ Found dataset: {dataset.name}")
    print(f"   Type: {type(dataset).__name__}")

    # Get records
    try:
        print(f"\nFetching records...")
        records = list(dataset.records)
        print(f"✅ Total records: {len(records)}")

        if len(records) > 0:
            print(f"\nFIRST 5 RECORDS:")
            print("-" * 80)

            for i, record in enumerate(records[:5], 1):
                review_id = record.get("review_id", record.get("_id", "N/A"))
                claim = record.get("claim", record.get("text", "N/A"))[:80]
                verdict = record.get("verdict", "unlabeled")

                print(f"\n{i}. Review ID: {review_id}")
                print(f"   Claim: {claim}...")
                print(f"   Verdict: {verdict}")

                # Check if this matches your pending task IDs
                if review_id and review_id.startswith("da") and len(review_id) == 36:
                    print(
                        f"   ⭐ MATCH: This looks like one of your pending expert tasks!"
                    )

    except Exception as e:
        print(f"❌ Error fetching records: {e}")
        import traceback

        traceback.print_exc()

    print(f"\n" + "=" * 80)
    print(f"DATASET URL:")
    print(f"-" * 80)
    print(
        f"Open in browser: http://localhost:6900/dataset/{dataset.id}/annotation-mode"
    )

except Exception as e:
    print(f"❌ Error accessing dataset: {e}")
    import traceback

    traceback.print_exc()

    print("\n" + "=" * 80)
    print("TRYING TO LIST ALL DATASETS")
    print("=" * 80 + "\n")

    # Try listing all datasets
    try:
        workspace = client.workspaces(name="truthlayer")[0]
        datasets = workspace.datasets
        print(f"Found {len(datasets)} dataset(s) in 'truthlayer' workspace:\n")

        for ds in datasets:
            print(f"  - {ds.name}")
            print(f"    Records: {len(list(ds.records))}")
            print(f"    URL: http://localhost:6900/dataset/{ds.id}/annotation-mode\n")

    except Exception as e2:
        print(f"❌ Error listing datasets: {e2}")

print("\n" + "=" * 80 + "\n")
