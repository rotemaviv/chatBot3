import os
import sys

# Set the correct path before importing anything
os.environ['CHROMA_PATH'] = './app/data/chroma'

# Now import the retriever module
from app.retriever import _db, _col

# Reinitialize the database connection
from chromadb import Client
from chromadb.config import Settings

# Recreate the database connection with the correct path
_db = Client(Settings(persist_directory='./app/data/chroma', anonymized_telemetry=False))
_col = _db.get_collection("pharma_kb")

print(f"Database path: {os.environ['CHROMA_PATH']}")
print(f"Collection count: {_col.count()}")

# Test the retriever function
def test_retrieve(query: str):
    from app.retriever import _embed
    print(f"\nTesting query: '{query}'")
    
    # Get the embedding
    qemb = _embed(query)
    print(f"Query embedding dimension: {len(qemb)}")
    
    # Query the database directly
    res = _col.query(query_embeddings=[qemb], n_results=3)
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    
    print(f"Found {len(docs)} results")
    
    if docs:
        print(f"First result preview: {docs[0][:200]}...")
        print(f"First result metadata: {metas[0]}")
    
    return len(docs)

# Test with different queries
test_retrieve('צמח')
test_retrieve('שלום')
test_retrieve('אכילאה')
