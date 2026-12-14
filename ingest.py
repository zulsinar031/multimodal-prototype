# ingest.py
import io
import shutil
import uuid
from pathlib import Path

import pymupdf
from PIL import Image

from store import Chunk, CHUNK_WORDS, CHUNK_OVERLAP
from retriever import encode_text, encode_image

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# chunk size lives in store.py (CHUNK_WORDS / CHUNK_OVERLAP) because CLIP caps text at 77 tokens

MIN_IMAGE_SIDE = 120    # ignore icons, bullets and rules inside PDFs
MAX_PDF_IMAGES = 30     # cap per PDF so a huge document can't run away
BLANK_PAGE_CHARS = 20   # a page with less text than this and no images gets rendered


def chunk_text(text: str, chunk_size: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunks.append(" ".join(words[i:i + chunk_size]))
        i += chunk_size - overlap
    return chunks


def _text_chunks(text: str, doc_name: str, doc_type: str, page: int | None = None,
                 source_type: str | None = None) -> list[Chunk]:
    return [
        Chunk(
            id=str(uuid.uuid4()),
            doc_name=doc_name,
            doc_type=doc_type,
            text=piece,
            embedding=encode_text(piece),
            page=page,
            source_type=source_type or doc_type,
        )
        for piece in chunk_text(text)
    ]


def ingest_text(text: str, doc_name: str) -> list[Chunk]:
    return _text_chunks(text, doc_name, "text")


def _save_pil(img: Image.Image) -> Path:
    dest = UPLOAD_DIR / f"{uuid.uuid4()}.png"
    img.convert("RGB").save(dest, format="PNG")
    return dest


def ingest_pdf(file_path: Path, doc_name: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    saved_images: list[Path] = []
    seen_xrefs: set[int] = set()
    doc = pymupdf.open(file_path)
    try:
        for page in doc:
            page_no = page.number + 1
            text = page.get_text()
            chunks += _text_chunks(text, doc_name, "pdf", page=page_no)

            page_images = 0
            for info in page.get_images(full=True):
                xref = info[0]
                if xref in seen_xrefs or len(saved_images) >= MAX_PDF_IMAGES:
                    continue
                seen_xrefs.add(xref)
                try:
                    raw = doc.extract_image(xref)
                    img = Image.open(io.BytesIO(raw["image"]))
                    if min(img.size) < MIN_IMAGE_SIDE:
                        continue
                    dest = _save_pil(img)
                except Exception:
                    continue  # unreadable image: skip it, keep the rest of the PDF
                saved_images.append(dest)
                page_images += 1
                chunks.append(Chunk(
                    id=str(uuid.uuid4()), doc_name=doc_name, doc_type="image",
                    image_path=str(dest), embedding=encode_image(str(dest)),
                    page=page_no, source_type="pdf",
                ))

            # a page with no text and no embedded images is probably vector artwork
            # (charts, diagrams): render it so the vision model can still see it
            if (len(text.strip()) < BLANK_PAGE_CHARS and page_images == 0
                    and len(saved_images) < MAX_PDF_IMAGES):
                pix = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
                dest = _save_pil(Image.open(io.BytesIO(pix.tobytes("png"))))
                saved_images.append(dest)
                chunks.append(Chunk(
                    id=str(uuid.uuid4()), doc_name=doc_name, doc_type="image",
                    image_path=str(dest), embedding=encode_image(str(dest)),
                    page=page_no, source_type="pdf",
                ))
    except Exception:
        for p in saved_images:      # don't leave orphaned images behind on failure
            p.unlink(missing_ok=True)
        raise
    finally:
        doc.close()
    return chunks


def ingest_image(file_path: Path, doc_name: str) -> list[Chunk]:
    dest = UPLOAD_DIR / file_path.name
    shutil.copy(file_path, dest)
    return [Chunk(
        id=str(uuid.uuid4()), doc_name=doc_name, doc_type="image",
        image_path=str(dest), embedding=encode_image(str(dest)), source_type="image",
    )]


def ingest_file(file_path: Path, doc_name: str) -> list[Chunk]:
    """Turn a file into chunks. Nothing is stored here; the caller adds them to the store."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return ingest_pdf(file_path, doc_name)
    if suffix in (".jpg", ".jpeg", ".png", ".webp"):
        return ingest_image(file_path, doc_name)
    if suffix == ".txt":
        return ingest_text(file_path.read_text(encoding="utf-8", errors="replace"), doc_name)
    raise ValueError(f"Unsupported file type: {suffix}")
