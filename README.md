# Multimodal RAG Pipeline

A retrieval-augmented generation system that understands and answers questions across text documents, PDFs, and images using a unified pipeline.

## Overview

Unlike traditional RAG systems that only work with text, this project uses **CLIP** (Contrastive Language-Image Pretraining) to embed both text and images into the same vector space, meaning a single search index handles all content types seamlessly.

Retrieval is powered by **cosine similarity** over CLIP embeddings, and generation is handled by **Groq** — one of the fastest LLM inference providers available. The system automatically routes queries to a vision model when images are retrieved, and a text model otherwise.

## Notes

- Document store is **in-memory** — all indexed documents are cleared on container restart
- CLIP runs on CPU by default — sufficient for prototyping
- Groq automatically switches between `llama-3.3-70b-versatile` (text) and `meta-llama/llama-4-scout-17b-16e-instruct` (vision) based on retrieved content


