# generator.py
import base64
from pathlib import Path
from groq import Groq
from store import Chunk
import os
from dotenv import load_dotenv

load_dotenv()

# Models are configurable because Groq retires and renames them, and which ones your
# API key can use depends on your account. See .env.example.
TEXT_MODEL = os.getenv("TEXT_MODEL", "openai/gpt-oss-120b")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen/qwen3.8-27b")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2048"))  # reasoning models spend tokens "thinking"
MAX_IMAGES = int(os.getenv("MAX_IMAGES", "3"))     # images sent to the vision model per question
SUMMARY_MAX_CHARS = int(os.getenv("SUMMARY_MAX_CHARS", "24000"))  # how much of a document is summarized

_client = None


def get_client() -> Groq:
    global _client
    if _client is None:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
        _client = Groq(api_key=key)
    return _client

def _image_part(path: str) -> dict:
    data = base64.b64encode(Path(path).read_bytes()).decode("utf-8")
    suffix = Path(path).suffix.lower().strip(".")
    media_type = "jpeg" if suffix in ("jpg", "jpeg") else suffix
    return {"type": "image_url", "image_url": {"url": f"data:image/{media_type};base64,{data}"}}


def build_messages(query: str, chunks: list[Chunk]) -> list[dict]:
    text_chunks = [c for c in chunks if c.doc_type in ("text", "pdf")]
    image_chunks = [c for c in chunks if c.doc_type == "image"][:MAX_IMAGES]  # best-ranked first

    # build context from text chunks
    context = "\n\n".join(
        f"[{c.doc_name}{f' p.{c.page}' if c.page else ''}]:\n{c.text}" for c in text_chunks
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

    content.extend(_image_part(c.image_path) for c in image_chunks)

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

    response = get_client().chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        max_tokens=MAX_TOKENS
    )

    answer = response.choices[0].message.content
    if not answer:
        return "The model returned an empty answer. Try raising MAX_TOKENS in .env."
    return answer


SUMMARY_STYLE = (
    "Write a summary of 3 to 6 sentences in plain prose. "
    "Do not use markdown, bullet points, headings or bold text."
)


def summarize(doc_name: str, chunks: list[Chunk], text: str) -> str:
    """Summarize one document: its text if it has any, otherwise its image(s)."""
    images = [c for c in chunks if c.doc_type == "image"][:MAX_IMAGES]
    if text.strip():
        model = TEXT_MODEL
        messages = [
            {"role": "system", "content": f"You summarize documents. {SUMMARY_STYLE}"},
            {"role": "user", "content": f"Document: {doc_name}\n\n{text[:SUMMARY_MAX_CHARS]}"},
        ]
    elif images:
        model = VISION_MODEL
        content = [{"type": "text", "text": f"Describe what this image ({doc_name}) shows. {SUMMARY_STYLE}"}]
        content.extend(_image_part(c.image_path) for c in images)
        messages = [{"role": "user", "content": content}]
    else:
        raise ValueError("This document has nothing to summarize")

    response = get_client().chat.completions.create(
        model=model, messages=messages, temperature=0.2, max_tokens=MAX_TOKENS
    )
    summary = response.choices[0].message.content
    if not summary:
        raise ValueError("The model returned an empty summary. Try raising MAX_TOKENS in .env.")
    return summary.strip()
