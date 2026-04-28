# ingest.py
import uuid
import shutil
from pathlib import Path
from PIL import Image
import fitz  # PyMuPDF

from store import store, Chunk
from retriever import encode_text, encode_image

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def ingest_text(text: str, doc_name: str):
    for chunk in chunk_text(text):
        embedding = encode_text(chunk)
        store.add(Chunk(
            id=str(uuid.uuid4()),
            doc_name=doc_name,
            doc_type="text",
            text=chunk,
            embedding=embedding
        ))

def ingest_pdf(file_path: Path, doc_name: str):
    doc = fitz.open(file_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    doc.close()

    for chunk in chunk_text(full_text):
        embedding = encode_text(chunk)
        store.add(Chunk(
            id=str(uuid.uuid4()),
            doc_name=doc_name,
            doc_type="pdf",
            text=chunk,
            embedding=embedding
        ))

def ingest_image(file_path: Path, doc_name: str):
    # save image to uploads dir
    dest = UPLOAD_DIR / file_path.name
    shutil.copy(file_path, dest)

    embedding = encode_image(str(dest))
    store.add(Chunk(
        id=str(uuid.uuid4()),
        doc_name=doc_name,
        doc_type="image",
        image_path=str(dest),
        embedding=embedding
    ))

def ingest_file(file_path: Path, doc_name: str):
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        ingest_pdf(file_path, doc_name)
    elif suffix in (".jpg", ".jpeg", ".png", ".webp"):
        ingest_image(file_path, doc_name)
    elif suffix == ".txt":
        ingest_text(file_path.read_text(), doc_name)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")