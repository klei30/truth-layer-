"""Test main app import."""
import sys
sys.path.insert(0, ".")

try:
    print("Importing main app...")
    from main import app, PROMETHEUS_AVAILABLE
    print(f"App imported successfully")
    print(f"Prometheus available: {PROMETHEUS_AVAILABLE}")
    print(f"App routes: {len(app.routes)}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
