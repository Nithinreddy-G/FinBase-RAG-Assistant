from app.services.chunking import Chunk
from app.services.embeddings import embed_texts
from app.services.retriever import retrieve
from app.services.vector_store import get_collection


def _seed(collection):
    chunks = [
        Chunk(
            text="The applicable foreclosure charge is 3% of the outstanding principal if closed before 24 months.",
            metadata={"source": "sample_5.pdf", "page": 21, "category": "personal_loans", "section": "Foreclosure Charges"},
        ),
        Chunk(
            text="FinBase Neo Credit Card offers flat 1.0% unlimited cashback on eligible retail transactions.",
            metadata={"source": "sample_3.pdf", "page": 2, "category": "credit_cards", "section": "Neo Credit Card"},
        ),
        Chunk(
            text="The minimum fixed deposit amount is ₹1,000 and the maximum is ₹50,00,000 per booking.",
            metadata={"source": "sample_1.pdf", "page": 1, "category": "fixed_deposits_wealth", "section": "FD Tenures"},
        ),
    ]
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)
    ids = [f"test-{i}" for i in range(len(chunks))]
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=[c.metadata for c in chunks],
    )


def test_retrieval_finds_relevant_chunk(isolated_vector_db):
    collection = get_collection()
    _seed(collection)

    results = retrieve("The applicable foreclosure charge is 3% of the outstanding principal if closed before 24 months.", top_k=3, use_category_hint=False)
    assert len(results) > 0
    assert any(r.metadata["source"] == "sample_5.pdf" for r in results)


def test_vector_store_persists_and_counts(isolated_vector_db):
    collection = get_collection()
    assert collection.count() == 0
    _seed(collection)
    assert collection.count() == 3
