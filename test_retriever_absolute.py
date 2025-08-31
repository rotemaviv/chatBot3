import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set the absolute path with forward slashes
os.environ['CHROMA_PATH'] = 'D:/chatBot/second/app/data/chroma'

# Import and reinitialize the database connection
from chromadb import PersistentClient
from openai import OpenAI

# Recreate the database connection
db = PersistentClient(path='D:/chatBot/second/app/data/chroma')
col = db.get_collection("pharma_kb")

print(f"Database path: {os.environ['CHROMA_PATH']}")
print(f"Collection count: {col.count()}")

# Test the embedding function
client = OpenAI()
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")

def _embed(text: str):
    """Create an embedding for a single text."""
    resp = client.embeddings.create(model=EMBED_MODEL, input=[text])
    return resp.data[0].embedding

# Test the retriever function
def test_retrieve(query: str):
    print(f"\nTesting query: '{query}'")
    
    # Get the embedding
    qemb = _embed(query)
    print(f"Query embedding dimension: {len(qemb)}")
    
    # Query the database directly
    res = col.query(query_embeddings=[qemb], n_results=3)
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
