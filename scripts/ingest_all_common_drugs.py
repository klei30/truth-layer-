"""
Ingest comprehensive list of most prescribed drugs in US.
Expands beyond the basic 34 to cover top 100 most common drugs.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from scripts.ingest_targeted_drugs import TargetedFDAIngester

# Top 100 most prescribed drugs in US (2024 data)
TOP_100_DRUGS = [
    # Already have (34 drugs)
    "ibuprofen", "acetaminophen", "aspirin", "naproxen", "celecoxib",
    "oxycodone", "hydrocodone", "tramadol", "morphine",
    "amoxicillin", "azithromycin", "ciprofloxacin", "doxycycline",
    "lisinopril", "metoprolol", "amlodipine", "atorvastatin", "losartan",
    "metformin", "glipizide", "insulin",
    "sertraline", "fluoxetine", "escitalopram", "alprazolam",
    "albuterol", "fluticasone", "montelukast",
    "omeprazole", "pantoprazole", "ranitidine",
    "cetirizine", "loratadine", "diphenhydramine",

    # Additional 66 common drugs
    "levothyroxine", "prednisone", "amoxicillin-clavulanate", "gabapentin",
    "omeprazole", "simvastatin", "clopidogrel", "rosuvastatin",
    "albuterol", "furosemide", "metoprolol", "hydrochlorothiazide",
    "zolpidem", "warfarin", "apixaban", "rivaroxaban",
    "metronidazole", "cephalexin", "levofloxacin", "trimethoprim",
    "prednisone", "methylprednisolone", "dexamethasone", "hydrocortisone",
    "duloxetine", "venlafaxine", "bupropion", "trazodone",
    "lamotrigine", "valproic", "carbamazepine", "levetiracetam",
    "oxybutynin", "tamsulosin", "finasteride", "sildenafil",
    "insulin glargine", "insulin lispro", "insulin aspart", "sitagliptin",
    "empagliflozin", "dapagliflozin", "canagliflozin", "semaglutide",
    "tirzepatide", "dulaglutide", "exenatide", "liraglutide",
    "budesonide", "mometasone", "beclomethasone", "ciclesonide",
    "fexofenadine", "desloratadine", "levocetirizine", "hydroxyzine",
    "famotidine", "esomeprazole", "lansoprazole", "dexlansoprazole",
    "cyclobenzaprine", "methocarbamol", "tizanidine", "baclofen",
    "meloxicam", "diclofenac", "indomethacin", "ketorolac",
]

async def main():
    """Ingest all common drugs"""
    ingester = TargetedFDAIngester()

    # Remove duplicates
    drugs = list(set([d.lower().strip() for d in TOP_100_DRUGS]))

    print(f"Ingesting {len(drugs)} drugs...")
    print("This will take approximately 30-45 minutes")
    print("="*70)

    await ingester.run(drugs)

    print("\n" + "="*70)
    print(f"INGESTION COMPLETE")
    print(f"Drugs processed: {ingester.stats['drugs_searched']}")
    print(f"Labels found: {ingester.stats['labels_found']}")
    print(f"Facts extracted: {ingester.stats['facts_extracted']}")
    print(f"Facts ingested: {ingester.stats['facts_ingested']}")
    print(f"Dosages calculated: {ingester.stats['dosages_calculated']}")
    print("="*70)

if __name__ == "__main__":
    asyncio.run(main())
