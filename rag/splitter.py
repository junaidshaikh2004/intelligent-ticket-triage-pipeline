from langchain_text_splitters import MarkdownHeaderTextSplitter , RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from rag.loader import document_loader


HEADERS_TO_SPLIT_ON = [
    ("#", "h1"),
    ("##", "h2"),
    ("###", "h3"),
]

def document_splitter(documents):
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=HEADERS_TO_SPLIT_ON,
        strip_headers=False,  # keep header text inside the chunk content too
    )

    recursive_spliiter = RecursiveCharacterTextSplitter(
        chunk_size = 1000,
        chunk_overlap = 100,
    )

    all_chunks=[]

    for doc in documents:
            header_chunks = header_splitter.split_text(doc.page_content)
    
            for header_chunk in header_chunks:
                heading_parts = [
                    header_chunk.metadata.get(level)
                    for level in ("h1", "h2", "h3")
                    if header_chunk.metadata.get(level)
                ]
                heading_path = " > ".join(heading_parts) if heading_parts else "Document root"
    
                # further split if a section is still too big (e.g. a long scenario list)
                sub_chunks = recursive_spliiter.split_text(header_chunk.page_content)
    
                for sub_chunk_text in sub_chunks:
                    merged_metadata = dict(doc.metadata)  # keeps original 'source'
                    merged_metadata["heading_path"] = heading_path
    
                    all_chunks.append(
                        Document(page_content=sub_chunk_text, metadata=merged_metadata)
                    )
    
    print(f"Created {len(all_chunks)} chunks")
    
    return all_chunks
    
    
if __name__ == "__main__":
    documents = document_loader()
    chunks = document_splitter(documents)
