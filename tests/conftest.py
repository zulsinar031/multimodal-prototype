"""Stub out the CLIP model so tests run in a second without downloading anything."""
import sys
import types

import numpy as np
import pytest

fake = types.ModuleType("retriever")
fake.encode_text = lambda text: np.full(8, float(len(text) % 7 + 1), dtype=np.float32)
fake.encode_image = lambda path: np.full(8, 3.0, dtype=np.float32)
sys.modules["retriever"] = fake


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """Each test gets its own data/ and uploads/ folders."""
    import ingest
    import store as store_module

    monkeypatch.setattr(store_module, "DATA_DIR", tmp_path / "data")
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    monkeypatch.setattr(ingest, "UPLOAD_DIR", uploads)
    store_module.store.chunks = []
    yield tmp_path
    store_module.store.chunks = []
