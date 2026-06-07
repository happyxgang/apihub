"""pytest bootstrap: pin a fresh temp SQLite DB BEFORE llmhub_common.db builds its
engine (the engine is created at import from DATABASE_URL)."""
import os
import pathlib
import tempfile

_DB = pathlib.Path(tempfile.gettempdir()) / "llmhub_pytest.db"
if _DB.exists():
    _DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
