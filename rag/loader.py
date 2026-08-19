from langchain_community.document_loaders import DirectoryLoader , TextLoader

def document_loader () : 
    loader = DirectoryLoader(
        path="knowledge_base",
        loader_cls=TextLoader,
        glob="**/*.md",
        loader_kwargs={"encoding": "utf-8"},
    )

    documents = loader.load()

    print(f"loaded {len(documents)} documents")

    return documents

if __name__ == "__main__":
    documents = document_loader() 
    for d in documents :
        print(d.metadata)