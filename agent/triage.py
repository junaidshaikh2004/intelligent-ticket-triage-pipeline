import os
import json

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from rag.retriever import load_retriever, retriever, load_tickets, get_product_overview_chunks
from .prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from .schemas import TriageOutput

load_dotenv()

_collection, _embed_model = load_retriever()


def create_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("MODEL"),
        api_key=os.getenv("GEMINI_API_KEY"),
        temperature=0,
    )


_llm = create_llm()
_structured_llm = _llm.with_structured_output(TriageOutput)


def _merge_and_format_context(semantic_results, overview_chunks) -> str:
    seen = set()
    chunks = []

    def add(doc, meta):
        key = (meta.get("source", ""), meta.get("heading_path", ""))
        if key in seen:
            return
        seen.add(key)
        source = meta.get("source", "unknown")
        heading = meta.get("heading_path", "")
        chunks.append(f"[Source: {source} | {heading}]\n{doc}")

    # Guaranteed product context goes first, so the model sees "what this
    # product actually supports" before it sees the fuzzier similarity matches
    for doc, meta in zip(overview_chunks["documents"], overview_chunks["metadatas"]):
        add(doc, meta)

    for doc, meta in zip(semantic_results["documents"][0], semantic_results["metadatas"][0]):
        add(doc, meta)

    if not chunks:
        return "No relevant knowledge base content was retrieved."
    return "\n\n---\n\n".join(chunks)


def triage_ticket(ticket: dict) -> dict:
    query = f"{ticket['product_area']} issue: {ticket['subject']} {ticket['body']}"
    semantic_results = retriever(_collection, _embed_model, query, product=ticket["product"], k=7)
    overview_chunks = get_product_overview_chunks(_collection, ticket["product"])

    context = _merge_and_format_context(semantic_results, overview_chunks)

    user_prompt = USER_PROMPT_TEMPLATE.format(
        ticket_id=ticket["ticket_id"],
        subject=ticket["subject"],
        body=ticket["body"],
        context=context,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ]

    result: TriageOutput = _structured_llm.invoke(messages)
    return result.model_dump()


if __name__ == "__main__":
    tickets = load_tickets()
    ticket = tickets[2]  # TKT-10002, Snowflake ticket

    result = triage_ticket(ticket)
    print(json.dumps(result, indent=2))