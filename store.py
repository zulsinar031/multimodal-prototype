# store.py
from dataclasses import dataclass, field
from typing import Optional
import numpy as np

@dataclass
class Chunk:
    id: str
    doc_name: str
    doc_type: str            # "text" | "pdf" | "image"
    text: Optional[str] = None        # for text/pdf chunks
    image_path: Optional[str] = None  # for image chunks
    embedding: Optional[np.ndarray] = None

class DocumentStore:
    def __init__(self):
        self.chunks: list[Chunk] = []

    def add(self, chunk: Chunk):
        self.chunks.append(chunk)

    def get_embeddings(self) -> np.ndarray:
        return np.stack([c.embedding for c in self.chunks])

    def clear(self):
        self.chunks = []

store = DocumentStore()