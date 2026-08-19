import chromadb
from rag.loader import document_loader
from rag.splitter import document_splitter
from rag.embedder import create_embeddings

def create_vector_store (chunks,embeddings) : 
    
    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_or_create_collection(name="db_knowledge_base")
    documents = [chunk.page_content for chunk in chunks]
    metadata = [chunk.metadata for chunk in chunks]
    ids =[f"chunk_{i}" for i in range(len(chunks))]

    collection.add(
        documents=documents,
        metadatas=metadata,
        ids=ids,
        embeddings=embeddings.tolist()
    )

    print(f"{len(documents)} chunk stored in the db")

    return collection


if __name__ == "__main__" :
    documents = document_loader()
    chunks = document_splitter(documents)
    embeddings = create_embeddings(chunks)
    collection = create_vector_store(chunks, embeddings)

    print(f"Collection count: {collection.count()}")



