# main.py
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from store import store
from ingest import ingest_file
from retriever import search
from generator import generate, summarize

app = FastAPI(title="PRISM")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = Path("temp")
TEMP_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".jpg", ".jpeg", ".png", ".webp"}


class QueryRequest(BaseModel):
    query: str
    top_k: int = 6


class SummaryRequest(BaseModel):
    name: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {suffix}")

    # save to temp dir first
    temp_path = TEMP_DIR / f"{uuid.uuid4()}{suffix}"
    with temp_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        new_chunks = ingest_file(temp_path, doc_name=file.filename)
        if not new_chunks:
            raise ValueError("No readable text or images found in this file")
        store.replace_doc(file.filename, new_chunks)
        store.save()
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Ingestion failed: {e}")
    finally:
        # clean up temp file (images are already copied to uploads/)
        if temp_path.exists():
            temp_path.unlink()

    return {
        "message": f"{file.filename} ingested successfully",
        "total_chunks": len(store.chunks)
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    if not store.chunks:
        raise HTTPException(400, "No documents ingested yet")

    chunks = search(request.query, top_k=request.top_k)
    try:
        answer = generate(request.query, chunks)
    except Exception as e:
        raise HTTPException(502, f"Generation failed: {e}")

    def label(c):
        return f"{c.doc_name} · p.{c.page}" if c.page else c.doc_name

    sources = list(dict.fromkeys(label(c) for c in chunks))  # deduplicated, ranked order

    return QueryResponse(answer=answer, sources=sources)


@app.get("/documents")
async def list_docs():
    docs = {}
    for chunk in store.chunks:
        if chunk.doc_name not in docs:
            docs[chunk.doc_name] = {"type": chunk.source_type or chunk.doc_type, "chunks": 0,
                                "summary": store.summaries.get(chunk.doc_name)}
        docs[chunk.doc_name]["chunks"] += 1

    return {"documents": docs, "total_chunks": len(store.chunks)}


@app.post("/documents/summarize")
async def summarize_doc(req: SummaryRequest):
    chunks = store.chunks_for(req.name)
    if not chunks:
        raise HTTPException(404, f"No such document: {req.name}")
    try:
        summary = summarize(req.name, chunks, store.doc_text(req.name))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"Summary failed: {e}")
    store.summaries[req.name] = summary
    store.save()
    return {"name": req.name, "summary": summary}


@app.delete("/documents")
async def delete_docs(name: str | None = None):
    """With ?name=... delete one document (and its summary); without it, clear everything."""
    if name is None:
        store.clear()
        return {"message": "All documents cleared"}
    if not store.remove_doc(name):
        raise HTTPException(404, f"No such document: {name}")
    store.save()
    return {"message": f"{name} deleted"}
