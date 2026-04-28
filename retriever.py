# retriever.py
import numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer
from store import store, Chunk

model = SentenceTransformer("clip-ViT-B-32")

def encode_text(text: str) -> np.ndarray:
    return model.encode(text, convert_to_numpy=True)

def encode_image(image_path: str) -> np.ndarray:
    image = Image.open(image_path).convert("RGB")
    return model.encode(image, convert_to_numpy=True)

def search(query: str, top_k: int = 3) -> list[Chunk]:
    if not store.chunks:
        return []

    query_embedding = encode_text(query)
    all_embeddings = store.get_embeddings()

    # cosine similarity
    query_norm = query_embedding / np.linalg.norm(query_embedding)
    all_norms = all_embeddings / np.linalg.norm(all_embeddings, axis=1, keepdims=True)
    scores = all_norms @ query_norm

    top_indices = np.argsort(scores)[::-1][:top_k]
    return [store.chunks[i] for i in top_indices]