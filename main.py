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
from generator import generate

app = FastAPI(title="Multimodal RAG")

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
    top_k: int = 3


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
        ingest_file(temp_path, doc_name=file.filename)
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
    answer = generate(request.query, chunks)
    sources = list(dict.fromkeys(c.doc_name for c in chunks))  # deduplicated

    return QueryResponse(answer=answer, sources=sources)


@app.get("/documents")
async def list_docs():
    docs = {}
    for chunk in store.chunks:
        if chunk.doc_name not in docs:
            docs[chunk.doc_name] = {"type": chunk.doc_type, "chunks": 0}
        docs[chunk.doc_name]["chunks"] += 1

    return {"documents": docs, "total_chunks": len(store.chunks)}


@app.delete("/documents")
async def clear_docs():
    store.clear()
    return {"message": "All documents cleared"}