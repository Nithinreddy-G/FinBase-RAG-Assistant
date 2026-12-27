from app.services.chunking import chunk_records
from app.services.document_loader import PageRecord


def _make_record(text: str, source="sample_5.pdf", page=3, category="personal_loans"):
    return PageRecord(text=text, metadata={"source": source, "page": page, "category": category})


def test_chunk_keeps_metadata():
    text = "Section 6.2: Foreclosure Charges & Rules\n" + ("Foreclosure is 3% before 24 months. " * 30)
    record = _make_record(text)
    chunks = chunk_records([record], chunk_size=200, chunk_overlap=20)
    assert len(chunks) > 1
    for c in chunks:
        assert c.metadata["source"] == "sample_5.pdf"
        assert c.metadata["page"] == 3
        assert c.metadata["category"] == "personal_loans"


def test_chunk_section_attaches_nearest_heading():
    text = (
        "Section 6.1: Part-Prepayment Terms\n"
        + ("Prepayment details here. " * 20)
        + "\nSection 6.2: Foreclosure Charges & Rules\n"
        + ("Foreclosure details here, the charge is 3 percent. " * 20)
    )
    record = _make_record(text)
    chunks = chunk_records([record], chunk_size=150, chunk_overlap=20)

    sections_seen = {c.metadata["section"] for c in chunks}
    assert "Section 6.1: Part-Prepayment Terms" in sections_seen
    assert "Section 6.2: Foreclosure Charges & Rules" in sections_seen

    # A chunk mentioning foreclosure should NOT be tagged with the earlier
    # prepayment heading once the foreclosure heading has appeared.
    foreclosure_chunks = [c for c in chunks if "charge is 3 percent" in c.text]
    assert all(
        c.metadata["section"] == "Section 6.2: Foreclosure Charges & Rules"
        for c in foreclosure_chunks
    )


def test_chunk_overlap_preserves_continuity():
    text = "A" * 50 + " BOUNDARY " + "B" * 50
    record = _make_record(text)
    chunks = chunk_records([record], chunk_size=60, chunk_overlap=20)
    combined = " ".join(c.text for c in chunks)
    assert "BOUNDARY" in combined
