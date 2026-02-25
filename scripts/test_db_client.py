"""Quick verification script for TASK-003 test steps."""
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Test step 2 — client creation
from app.db.client import get_client

c = get_client()
print(f"[STEP 2] Client created: {c}")

# Test step 3 — basic SELECT against users table
r = get_client().table("users").select("id").limit(1).execute()
print(f"[STEP 3] Query result: {r}")

print("\nAll test steps passed.")
