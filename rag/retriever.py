import json

import chromadb
from sentence_transformers import SentenceTransformer

# Files that should ALWAYS be searchable regardless of product
# (they're not product-specific, they apply to everyone)
SHARED_TROUBLESHOOTING_DOCS = [
    "authentication-sso",
    "performance-and-integrations",
]

# Maps a ticket's "product" value -> the filename (no extension) of its own doc
PRODUCT_TO_OWN_DOC = {
    "CloudSync": "cloudsync",
    "DataBridge Pro": "databridge-pro",
    "AnalyticsHub": "analyticshub",
    "WorkflowEngine": "workflowengine",
    "SecureVault": "securevault",
}


def load_tickets(path="data/tickets.json"):
    with open(path, "r", encoding="utf-8") as f:
        tickets = json.load(f)
    return tickets


def load_retriever(db_path="./chroma_db", collection_name="db_knowledge_base"):
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_collection(collection_name)
    model = SentenceTransformer("all-MiniLM-L6-v2")
    return collection, model


def _resolve_allowed_sources(collection, product):
    """
    Look at every distinct 'source' path actually stored in the collection,
    and keep only the ones that belong to this product's own doc or the
    shared troubleshooting docs. Doing it this way (instead of hardcoding
    full paths) means we don't care about Windows vs Unix slashes or
    exactly which subfolder a file lives in.
    """
    all_metadata = collection.get(include=["metadatas"])["metadatas"]
    all_sources = {m.get("source", "") for m in all_metadata}

    own_doc_key = PRODUCT_TO_OWN_DOC.get(product, "").lower()
    allowed_keys = [own_doc_key] + SHARED_TROUBLESHOOTING_DOCS

    allowed_sources = [
        src for src in all_sources
        if any(key in src.lower() for key in allowed_keys if key)
    ]
    return allowed_sources


def _resolve_own_doc_source(collection, product):
    """Find the actual stored 'source' path for this product's own doc."""
    all_metadata = collection.get(include=["metadatas"])["metadatas"]
    all_sources = {m.get("source", "") for m in all_metadata}

    own_doc_key = PRODUCT_TO_OWN_DOC.get(product, "").lower()
    matches = [s for s in all_sources if own_doc_key and own_doc_key in s.lower()]
    return matches[0] if matches else None


def get_product_overview_chunks(collection, product):
    """
    Force-fetches the ticket's own product doc's Overview and Core Modules
    chunks directly, bypassing similarity search entirely. Guarantees the
    model always sees "what this product actually supports" even when
    those chunks lose on embedding similarity for a given query.
    """
    source = _resolve_own_doc_source(collection, product)
    if not source:
        return {"documents": [], "metadatas": []}

    all_data = collection.get(
        where={"source": source},
        include=["documents", "metadatas"],
    )

    docs, metas = [], []
    for doc, meta in zip(all_data["documents"], all_data["metadatas"]):
        heading = meta.get("heading_path", "")
        if "Overview" in heading or "Core Modules" in heading:
            docs.append(doc)
            metas.append(meta)

    return {"documents": docs, "metadatas": metas}


def retriever(collection, model, query, product=None, k=7):
    """
    If `product` is given, hard-filters the search to that product's own doc
    plus the shared troubleshooting docs before running similarity search.
    If `product` is None, searches the whole collection (old behaviour).
    """
    query_embedding = model.encode(query).tolist()

    where_clause = None
    if product:
        allowed_sources = _resolve_allowed_sources(collection, product)
        if allowed_sources:
            where_clause = {"source": {"$in": allowed_sources}}

    semantic_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        where=where_clause,
    )

    return semantic_results


if __name__ == "__main__":
    collection, model = load_retriever()
    tickets = load_tickets()
    ticket = tickets[2]  # TKT-10002, the CloudSync/Snowflake webhook ticket

    query = f"{ticket['product_area']} issue: {ticket['subject']} {ticket['body']}"

    results = retriever(collection, model, query, product=ticket["product"], k=7)
    overview = get_product_overview_chunks(collection, ticket["product"])

    print("=== Semantic top-k ===")
    for i, (doc, meta) in enumerate(
            zip(results["documents"][0], results["metadatas"][0])
        ):
        print(f"--- Result {i} ---")
        print(f"Source: {meta.get('source')}")
        print(f"Heading: {meta.get('heading_path')}")
        print()

    print("=== Guaranteed product overview chunks ===")
    for doc, meta in zip(overview["documents"], overview["metadatas"]):
        print(f"Heading: {meta.get('heading_path')}")
        print()