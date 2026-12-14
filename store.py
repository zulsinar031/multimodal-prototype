# store.py
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
META_FILE = "chunks.json"
EMB_FILE = "embeddings.npy"
SUMMARY_FILE = "summaries.json"

# CLIP's text encoder only reads the first 77 tokens, so text chunks must stay short.
CHUNK_WORDS = 40
CHUNK_OVERLAP = 8


@dataclass
class Chunk:
    id: str
    doc_name: str
    doc_type: str                      # "text" | "pdf" | "image"  (what this chunk is)
    text: Optional[str] = None         # for text/pdf chunks
    image_path: Optional[str] = None   # for image chunks
    embedding: Optional[np.ndarray] = None
    page: Optional[int] = None         # 1-based PDF page, if known
    source_type: Optional[str] = None  # type of the parent file ("pdf" for images pulled out of a PDF)


class DocumentStore:
    """In-memory chunk list that is mirrored to DATA_DIR so it survives restarts."""

    def __init__(self):
        self.chunks: list[Chunk] = []
        self.summaries: dict[str, str] = {}   # doc_name -> summary
        self.load()

    # ---- queries -------------------------------------------------------
    def get_embeddings(self) -> np.ndarray:
        return np.stack([c.embedding for c in self.chunks])

    def chunks_for(self, doc_name: str) -> list[Chunk]:
        return [c for c in self.chunks if c.doc_name == doc_name]

    def doc_text(self, doc_name: str) -> str:
        """The document's text in reading order, with the chunk overlap removed."""
        parts, prev_page = [], object()
        for c in self.chunks_for(doc_name):
            if c.doc_type == "image" or not c.text:
                continue
            words = c.text.split()
            if parts and c.page == prev_page:      # consecutive chunks of one page overlap
                words = words[CHUNK_OVERLAP:]
            parts.append(" ".join(words))
            prev_page = c.page
        return " ".join(parts)

    # ---- mutations -----------------------------------------------------
    def add(self, chunk: Chunk):
        self.chunks.append(chunk)

    def replace_doc(self, doc_name: str, new_chunks: list[Chunk]):
        """Swap out every chunk of a document, so re-uploading a file doesn't duplicate it."""
        self.remove_doc(doc_name)      # also drops the old summary: the content may have changed
        self.chunks.extend(new_chunks)

    def remove_doc(self, doc_name: str) -> bool:
        """Delete a document, its extracted images and its summary. Returns False if unknown."""
        old = self.chunks_for(doc_name)
        self.chunks = [c for c in self.chunks if c.doc_name != doc_name]
        self._delete_images(old)
        had_summary = self.summaries.pop(doc_name, None) is not None
        return bool(old) or had_summary

    def clear(self):
        self._delete_images(self.chunks)
        self.chunks = []
        self.summaries = {}
        self.save()

    # ---- persistence ---------------------------------------------------
    def save(self):
        meta_path = DATA_DIR / META_FILE
        emb_path = DATA_DIR / EMB_FILE
        summary_path = DATA_DIR / SUMMARY_FILE
        if self.summaries:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            summary_path.write_text(json.dumps(self.summaries), encoding="utf-8")
        else:
            summary_path.unlink(missing_ok=True)
        if not self.chunks:
            meta_path.unlink(missing_ok=True)
            emb_path.unlink(missing_ok=True)
            return

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        meta = [
            {
                "id": c.id,
                "doc_name": c.doc_name,
                "doc_type": c.doc_type,
                "text": c.text,
                "image_path": c.image_path,
                "page": c.page,
                "source_type": c.source_type,
            }
            for c in self.chunks
        ]
        # write to temp files then rename, so a crash can't leave half-written data
        meta_tmp = meta_path.with_name(META_FILE + ".tmp")
        emb_tmp = emb_path.with_name(EMB_FILE + ".tmp")
        meta_tmp.write_text(json.dumps(meta), encoding="utf-8")
        with emb_tmp.open("wb") as f:
            np.save(f, self.get_embeddings())
        os.replace(emb_tmp, emb_path)
        os.replace(meta_tmp, meta_path)

    def load(self):
        self._load_chunks()
        self._load_summaries()

    def _load_summaries(self):
        path = DATA_DIR / SUMMARY_FILE
        if not path.exists():
            return
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            names = {c.doc_name for c in self.chunks}
            self.summaries = {k: v for k, v in saved.items() if k in names}  # drop orphans
        except Exception as e:
            print(f"[store] could not load summaries ({e}); ignoring them")

    def _load_chunks(self):
        meta_path = DATA_DIR / META_FILE
        emb_path = DATA_DIR / EMB_FILE
        if not (meta_path.exists() and emb_path.exists()):
            return
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            embeddings = np.load(emb_path)
            if len(meta) != len(embeddings):
                raise ValueError("metadata and embeddings are out of sync")
            self.chunks = [Chunk(embedding=emb, **m) for m, emb in zip(meta, embeddings)]
            print(f"[store] loaded {len(self.chunks)} chunks from {DATA_DIR}/")
        except Exception as e:
            print(f"[store] could not load saved data ({e}); starting empty")
            self.chunks = []

    # ---- helpers -------------------------------------------------------
    @staticmethod
    def _delete_images(chunks: list[Chunk]):
        for c in chunks:
            if c.image_path:
                Path(c.image_path).unlink(missing_ok=True)


store = DocumentStore()
