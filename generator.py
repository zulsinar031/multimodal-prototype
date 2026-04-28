# generator.py
import base64
from pathlib import Path
from groq import Groq
from store import Chunk
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

TEXT_MODEL = "llama-3.3-70b-versatile"
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

def build_messages(query: str, chunks: list[Chunk]) -> list[dict]:
    text_chunks = [c for c in chunks if c.doc_type in ("text", "pdf")]
    image_chunks = [c for c in chunks if c.doc_type == "image"]

    # build context from text chunks
    context = "\n\n".join(
        f"[{c.doc_name}]:\n{c.text}" for c in text_chunks
    )

    # if no images, simple text prompt
    if not image_chunks:
        return [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. "
                    "Answer the user's question using only the provided context. "
                    "If the answer is not in the context, say so."
                )
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {query}"
            }
        ]

    # if images present, build multimodal message
    content = []

    if context:
        content.append({
            "type": "text",
            "text": f"Context from documents:\n{context}\n\n"
        })

    # attach each image as base64
    for chunk in image_chunks:
        image_data = base64.b64encode(
            Path(chunk.image_path).read_bytes()
        ).decode("utf-8")
        suffix = Path(chunk.image_path).suffix.lower().strip(".")
        media_type = "jpeg" if suffix in ("jpg", "jpeg") else suffix
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/{media_type};base64,{image_data}"
            }
        })

    content.append({
        "type": "text",
        "text": f"Question: {query}"
    })

    return [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant that can read both text and images. "
                "Answer the user's question using the provided context and images."
            )
        },
        {"role": "user", "content": content}
    ]

def generate(query: str, chunks: list[Chunk]) -> str:
    has_images = any(c.doc_type == "image" for c in chunks)
    model = VISION_MODEL if has_images else TEXT_MODEL

    messages = build_messages(query, chunks)

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        max_tokens=1024
    )

    return response.choices[0].message.content