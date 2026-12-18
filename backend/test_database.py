import tempfile
from pathlib import Path
import database

def test_seed_and_search():
    database.init_db()
    items = database.list_products("copper")
    assert len(items) >= 1
    assert any("copper" in p["name"].lower() for p in items)

if __name__ == "__main__":
    test_seed_and_search()
    print("Database smoke test passed.")
