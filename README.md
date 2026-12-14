# PRISM

Ask questions about a pile of PDFs, text files and images, and get answers grounded in what you uploaded. Text and images share **one search index**, so a single question can pull up a paragraph, a photo, or a figure from a PDF.

<!--
  📸 SCREENSHOT 1 (hero) — save as docs/hero.png
  The main chat view, full window, after asking a real question about a PDF.
  It should show: the sidebar with 2-3 documents (include one image), a formatted answer
  (bold/list), and the source pills under it (like "report.pdf · p.3").
-->


<img width="1920" height="985" alt="prism-1" src="https://github.com/user-attachments/assets/4049f352-f1c1-4542-ac11-258275e0d3c3" />




## Features

- **Mixed content in one index.** PDFs, `.txt` files and images (JPG, PNG, WEBP). Images embedded inside PDFs are extracted and searchable too.
- **Answers with sources.** Every answer lists where it came from, down to the PDF page.
- **Vision when needed.** If the best matches include an image, the question goes to a vision model. Otherwise it goes to a text model.
- **Per-document summaries.** A Summary tab generates a short summary for each document on demand.
- **Manage your documents.** Upload several files at once, delete any single document (its images and summary go with it), or clear everything.
- **Survives restarts.** The index is saved to disk and reloads when the server starts.
- **Readable answers.** Replies render as markdown: lists, bold text, code blocks, tables.

<!--
  📸 SCREENSHOT 2 (summaries) — save as docs/summary.png
  The Summary tab with 2-3 documents, at least two of them already summarized
  (click "Summarize all" first). Shows the on-demand summary feature.
-->

<img width="1920" height="988" alt="prism-2" src="https://github.com/user-attachments/assets/8ce4f166-443b-4db8-8d15-9eedc4e2d7e3" />



<img width="1920" height="986" alt="prism-3" src="https://github.com/user-attachments/assets/76d5f9b8-dcfc-4486-ba89-668e9c0d2575" />



## How it works

```
upload ──► PDF / TXT ──► split into ~40-word chunks ──┐
           PDF images ─► extract (or render blank pages) ─┤
           JPG/PNG/WEBP ─────────────────────────────────┤
                                                          ▼
                                   CLIP (clip-ViT-B-32) embeds text AND images
                                   into the same vector space
                                                          ▼
                                       saved to disk (data/) ◄── survives restarts

question ──► CLIP text embedding ──► cosine similarity ──► top-k chunks
                                                              │
                         images among them? ──► vision model ─┤
                         text only?         ──► text model  ──┴──► answer + sources (file · page)
```

- **Retrieval:** [CLIP](https://huggingface.co/sentence-transformers/clip-ViT-B-32) through `sentence-transformers`, cosine similarity with NumPy. No vector database needed at this scale.
- **Generation:** [Groq](https://groq.com).
- **PDFs:** text is chunked per page, so answers cite pages. Pages with no text and no images (typically vector charts) are rendered to an image so the vision model can still see them.
- **Backend:** FastAPI. **Frontend:** React, Vite and Tailwind.

## Run it

You need Python 3.11+, Node 18+ and a free [Groq API key](https://console.groq.com).

```bash
git clone <repo-url> && cd prism        # <- replace with your repository URL

# 1. configure
cp .env.example .env                    # Windows: copy .env.example .env
# then put your key in .env

# 2. backend (terminal 1)
python -m venv venv
source venv/bin/activate                # Windows PowerShell: .\venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 3. frontend (terminal 2)
cd frontend
npm install
npm run dev                             # open http://localhost:5173
```

The first start downloads the CLIP model (a few hundred MB).

**Docker** (backend only): `docker compose up --build`, then run the frontend as in step 3.

### The title font

The big title uses [Anurati](https://www.dafont.com/anurati.font), which isn't bundled. Download it and save the file as `frontend/public/fonts/Anurati-Regular.otf` (exact capitalisation). Without it, the title falls back to a plain sans-serif.

## Configuration

Set in `.env` (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | required | Your Groq key |
| `TEXT_MODEL` | `openai/gpt-oss-120b` | Model for text-only questions |
| `VISION_MODEL` | `qwen/qwen3.8-27b` | Model used when an image is retrieved |
| `MAX_TOKENS` | `2048` | Answer length cap (reasoning models spend tokens thinking) |
| `MAX_IMAGES` | `3` | Images sent to the vision model per question |
| `SUMMARY_MAX_CHARS` | `24000` | How much of a document is sent to be summarized |
| `DATA_DIR` | `data` | Where the index is saved |

Groq retires and renames models, and which ones your key can use depends on your account. If you see a `model_not_found` error, `.env.example` has a one-liner that lists the models your key can see.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests
```

The tests replace CLIP with a stub, so they run in seconds and need no model download or API key. They cover chunking, PDF image extraction, saving and reloading the index, deleting documents and their summaries, re-upload handling, and the API endpoints.

## Design notes and limitations

- **Chunks are short on purpose.** CLIP's text encoder reads at most 77 tokens, so ~40-word chunks are used. Longer ones would be silently truncated before embedding. The cost is small context windows, which is why the default is `top_k = 6`.
- **CLIP is better at matching phrases to pictures than at finding passages in dense text.** A dedicated text embedding model would retrieve text better. Using one means two indexes and a way to merge their scores. That's the main thing I'd change next.
- **No OCR.** Scanned pages are handled by sending the page image to the vision model, which is slower and less exact than real OCR.
- **The index is saved with NumPy and JSON.** It's rewritten in full on every upload, which is fine for tens of documents and wrong for thousands. A vector store such as FAISS or Chroma would replace it.
- **Questions are independent.** There's no conversation memory, so a follow-up like "what about page 3?" doesn't know what came before.
- **Everything runs on CPU**, which is fine for a prototype.
- **No authentication.** It's meant for local use.

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/ingest` | Upload one file (multipart). Re-uploading a name replaces it |
| `POST` | `/query` | `{ "query": "...", "top_k": 6 }` → `{ answer, sources }` |
| `GET` | `/documents` | List indexed documents (with their summaries, if any) |
| `POST` | `/documents/summarize` | `{ "name": "file.pdf" }` → generate and save a summary |
| `DELETE` | `/documents?name=file.pdf` | Delete one document, its images and its summary |
| `DELETE` | `/documents` | Clear everything |
