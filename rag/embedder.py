from rag.loader import document_loader
from rag.splitter import document_splitter

from sentence_transformers import SentenceTransformer

def create_embeddings(chunks) : 
    model = SentenceTransformer("all-MiniLM-L6-v2")

    text = [chunk.page_content for chunk in chunks]

    embedding = model.encode(text)

    print(f"Created embeddings for {len(embedding)} chunks")

    return embedding

if __name__ == "__main__" :
    documents = document_loader()
    chunks = document_splitter(documents)
    embedding = create_embeddings(chunks)
