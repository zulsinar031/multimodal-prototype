import io

import numpy as np
import pymupdf
from fastapi.testclient import TestClient
from PIL import Image

import sys
import retriever  # the stub from conftest


def pdf_bytes():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello world. " * 40)
    buf = io.BytesIO()
    Image.new("RGB", (300, 200), (10, 120, 200)).save(buf, format="PNG")
    page.insert_image(pymupdf.Rect(72, 300, 372, 500), stream=buf.getvalue())
    return doc.tobytes()


def client(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "temp").mkdir(exist_ok=True)
    retriever.search = lambda q, top_k=6: __import__("store").store.chunks[:top_k]
    import main
    monkeypatch.setattr(main, "search", retriever.search)
    return main, TestClient(main.app)


def test_full_flow(monkeypatch, tmp_path):
    main, c = client(monkeypatch, tmp_path)
    assert c.post("/query", json={"query": "hi"}).status_code == 400  # nothing ingested

    r = c.post("/ingest", files={"file": ("report.pdf", pdf_bytes(), "application/pdf")})
    assert r.status_code == 200

    docs = c.get("/documents").json()["documents"]
    assert docs["report.pdf"]["type"] == "pdf"   # not "image", even though it has an image

    monkeypatch.setattr(main, "generate", lambda q, chunks: "an answer")
    body = c.post("/query", json={"query": "hi"}).json()
    assert body["answer"] == "an answer"
    assert any(s.startswith("report.pdf · p.1") for s in body["sources"])

    # same file again must not duplicate
    n = c.get("/documents").json()["total_chunks"]
    c.post("/ingest", files={"file": ("report.pdf", pdf_bytes(), "application/pdf")})
    assert c.get("/documents").json()["total_chunks"] == n

    assert c.delete("/documents").status_code == 200
    assert c.get("/documents").json()["total_chunks"] == 0


def test_generation_error_is_reported(monkeypatch, tmp_path):
    main, c = client(monkeypatch, tmp_path)
    c.post("/ingest", files={"file": ("a.txt", b"some text here", "text/plain")})

    def boom(q, chunks):
        raise RuntimeError("model_not_found")
    monkeypatch.setattr(main, "generate", boom)
    r = c.post("/query", json={"query": "hi"})
    assert r.status_code == 502 and "model_not_found" in r.json()["detail"]


def test_unsupported_and_empty_files(monkeypatch, tmp_path):
    main, c = client(monkeypatch, tmp_path)
    assert c.post("/ingest", files={"file": ("x.exe", b"1", "application/octet-stream")}).status_code == 400
    assert c.post("/ingest", files={"file": ("empty.txt", b"", "text/plain")}).status_code == 400


def test_summarize_and_delete_flow(monkeypatch, tmp_path):
    main, c = client(monkeypatch, tmp_path)
    c.post("/ingest", files={"file": ("a.txt", b"alpha beta gamma " * 30, "text/plain")})
    c.post("/ingest", files={"file": ("b.txt", b"delta epsilon " * 30, "text/plain")})

    seen = {}
    def fake_summarize(name, chunks, text):
        seen[name] = text
        return f"summary of {name}"
    monkeypatch.setattr(main, "summarize", fake_summarize)

    assert c.post("/documents/summarize", json={"name": "a.txt"}).json()["summary"] == "summary of a.txt"
    assert "alpha" in seen["a.txt"]
    docs = c.get("/documents").json()["documents"]
    assert docs["a.txt"]["summary"] == "summary of a.txt" and docs["b.txt"]["summary"] is None
    assert c.post("/documents/summarize", json={"name": "nope.txt"}).status_code == 404

    # deleting a document takes its summary with it, and leaves the other one alone
    assert c.delete("/documents", params={"name": "a.txt"}).status_code == 200
    docs = c.get("/documents").json()["documents"]
    assert "a.txt" not in docs and "b.txt" in docs
    assert c.delete("/documents", params={"name": "a.txt"}).status_code == 404
    assert main.store.summaries == {}


def test_summary_error_is_reported(monkeypatch, tmp_path):
    main, c = client(monkeypatch, tmp_path)
    c.post("/ingest", files={"file": ("a.txt", b"some text here", "text/plain")})
    def boom(*a):
        raise RuntimeError("rate_limit")
    monkeypatch.setattr(main, "summarize", boom)
    r = c.post("/documents/summarize", json={"name": "a.txt"})
    assert r.status_code == 502 and "rate_limit" in r.json()["detail"]
