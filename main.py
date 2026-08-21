import argparse
import json
import sys
from pathlib import Path

import chromadb

from rag.loader import document_loader
from rag.splitter import document_splitter
from rag.embedder import create_embeddings
from rag.vector_store import create_vector_store
from rag.retriever import load_tickets
from agent.triage import triage_ticket

CHROMA_DB_PATH = "./chroma_db"
COLLECTION_NAME = "db_knowledge_base"


def vector_store_ready() -> bool:
    """Checks if the ChromaDB collection already exists and has data,
    so we don't rebuild the knowledge base on every run."""
    if not Path(CHROMA_DB_PATH).exists():
        return False
    try:
        client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        collection = client.get_collection(COLLECTION_NAME)
        return collection.count() > 0
    except Exception:
        return False


def build_knowledge_base():
    """Runs the full ingestion pipeline once: load -> split -> embed -> store.
    Only runs automatically on first run, or if the DB is missing/empty."""
    print("Knowledge base not found — building it now (first run only)...")
    documents = document_loader()
    chunks = document_splitter(documents)
    embeddings = create_embeddings(chunks)
    collection = create_vector_store(chunks, embeddings)
    print(f"Knowledge base ready ({collection.count()} chunks stored).\n")


def find_ticket(tickets, ticket_id):
    for t in tickets:
        if t["ticket_id"].lower() == ticket_id.lower():
            return t
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Run the ticket triage pipeline for a given ticket ID."
    )
    parser.add_argument(
        "ticket_id", nargs="?", help="Ticket ID to triage, e.g. TKT-10002"
    )
    args = parser.parse_args()

    ticket_id = args.ticket_id
    if not ticket_id:
        ticket_id = input("Enter a ticket ID (e.g. TKT-10002): ").strip()

    if not vector_store_ready():
        build_knowledge_base()

    tickets = load_tickets()
    ticket = find_ticket(tickets, ticket_id)

    if not ticket:
        print(f"No ticket found with ID '{ticket_id}'.")
        sys.exit(1)

    print(f"Triaging {ticket['ticket_id']}: {ticket['subject']}\n")
    result = triage_ticket(ticket)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()