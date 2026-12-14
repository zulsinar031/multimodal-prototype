import io

import pymupdf
from PIL import Image

import ingest
from store import Chunk, DocumentStore, store


def make_pdf(path, with_image=True, blank_page=False):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Quarterly report. " + "Revenue grew steadily. " * 30)
    if with_image:
        buf = io.BytesIO()
        Image.new("RGB", (300, 200), (200, 30, 30)).save(buf, format="PNG")
        page.insert_image(pymupdf.Rect(72, 300, 372, 500), stream=buf.getvalue())
    if blank_page:
        doc.new_page()  # empty second page
    doc.save(path)
    doc.close()


def test_chunks_stay_under_clip_limit():
    pieces = ingest.chunk_text("word " * 500)
    assert all(len(p.split()) <= ingest.CHUNK_WORDS for p in pieces)
    assert len(pieces) > 10


def test_pdf_text_has_page_numbers(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf, with_image=False)
    chunks = ingest.ingest_file(pdf, "r.pdf")
    assert chunks and all(c.page == 1 and c.doc_type == "pdf" for c in chunks)


def test_pdf_embedded_image_is_extracted(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf)
    chunks = ingest.ingest_file(pdf, "r.pdf")
    images = [c for c in chunks if c.doc_type == "image"]
    assert len(images) == 1
    assert images[0].source_type == "pdf" and images[0].page == 1
    assert (isolated_dirs / "uploads").glob("*.png")
    assert len(list((isolated_dirs / "uploads").glob("*.png"))) == 1


def test_blank_pdf_page_is_rendered(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf, with_image=False, blank_page=True)
    chunks = ingest.ingest_file(pdf, "r.pdf")
    assert any(c.doc_type == "image" and c.page == 2 for c in chunks)


def test_small_images_are_ignored(isolated_dirs):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Some text " * 20)
    buf = io.BytesIO()
    Image.new("RGB", (30, 30), (0, 0, 0)).save(buf, format="PNG")
    page.insert_image(pymupdf.Rect(72, 200, 102, 230), stream=buf.getvalue())
    doc.save(isolated_dirs / "i.pdf")
    chunks = ingest.ingest_file(isolated_dirs / "i.pdf", "i.pdf")
    assert not [c for c in chunks if c.doc_type == "image"]


def test_save_and_reload_roundtrip(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf)
    store.replace_doc("r.pdf", ingest.ingest_file(pdf, "r.pdf"))
    store.save()
    before = len(store.chunks)

    fresh = DocumentStore()  # simulates a server restart
    assert len(fresh.chunks) == before
    assert fresh.chunks[0].embedding.shape == (8,)
    assert any(c.page == 1 for c in fresh.chunks)


def test_reupload_replaces_instead_of_duplicating(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf)
    store.replace_doc("r.pdf", ingest.ingest_file(pdf, "r.pdf"))
    first = len(store.chunks)
    store.replace_doc("r.pdf", ingest.ingest_file(pdf, "r.pdf"))
    assert len(store.chunks) == first
    assert len(list((isolated_dirs / "uploads").glob("*.png"))) == 1  # old image deleted


def test_clear_removes_files(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf)
    store.replace_doc("r.pdf", ingest.ingest_file(pdf, "r.pdf"))
    store.save()
    store.clear()
    assert not (isolated_dirs / "data" / "chunks.json").exists()
    assert not list((isolated_dirs / "uploads").glob("*.png"))
    assert DocumentStore().chunks == []


def test_corrupt_data_starts_empty(isolated_dirs):
    (isolated_dirs / "data").mkdir()
    (isolated_dirs / "data" / "chunks.json").write_text("not json")
    (isolated_dirs / "data" / "embeddings.npy").write_bytes(b"junk")
    assert DocumentStore().chunks == []


def test_delete_one_document_removes_its_summary_and_images(isolated_dirs):
    pdf = isolated_dirs / "r.pdf"
    make_pdf(pdf)
    store.replace_doc("r.pdf", ingest.ingest_file(pdf, "r.pdf"))
    store.replace_doc("n.txt", ingest.ingest_text("notes " * 100, "n.txt"))
    store.summaries = {"r.pdf": "about revenue", "n.txt": "notes"}
    store.save()

    assert store.remove_doc("r.pdf") is True
    store.save()
    assert "r.pdf" not in store.summaries and "n.txt" in store.summaries
    assert not list((isolated_dirs / "uploads").glob("*.png"))
    assert store.remove_doc("r.pdf") is False       # already gone

    fresh = DocumentStore()                          # survives a restart without the deleted one
    assert fresh.summaries == {"n.txt": "notes"}
    assert {c.doc_name for c in fresh.chunks} == {"n.txt"}


def test_reupload_invalidates_old_summary(isolated_dirs):
    store.replace_doc("n.txt", ingest.ingest_text("one " * 100, "n.txt"))
    store.summaries["n.txt"] = "old"
    store.replace_doc("n.txt", ingest.ingest_text("two " * 100, "n.txt"))
    assert "n.txt" not in store.summaries


def test_orphan_summaries_are_dropped_on_load(isolated_dirs):
    store.replace_doc("n.txt", ingest.ingest_text("one " * 100, "n.txt"))
    store.summaries = {"n.txt": "ok", "ghost.pdf": "stale"}
    store.save()
    assert DocumentStore().summaries == {"n.txt": "ok"}


def test_doc_text_removes_chunk_overlap(isolated_dirs):
    words = [f"w{i}" for i in range(100)]
    store.replace_doc("n.txt", ingest.ingest_text(" ".join(words), "n.txt"))
    assert store.doc_text("n.txt").split() == words
