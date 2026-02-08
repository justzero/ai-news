import os
import tempfile
import pytest
from src.storage.database import Database

def test_database_creates_tables():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = Database(db_path)

        # 验证表存在
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [t[0] for t in tables]

        assert "articles" in table_names
        assert "favorites" in table_names
        assert "user_preferences" in table_names
        db.close()
