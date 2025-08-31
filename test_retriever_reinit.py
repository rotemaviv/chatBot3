import os
import sys
import importlib
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set the correct path
os.environ['CHROMA_PATH'] = 'D:/chatBot/second/app/data/chroma'

print("Testing retriever reinitialization...")
print(f"CHROMA_PATH: {os.environ['CHROMA_PATH']}")

# Force reimport of the retriever module
if 'app.retriever' in sys.modules:
    del sys.modules['app.retriever']
    print("Removed old retriever module from sys.modules")

# Now import the retriever module fresh
from app.retriever import retrieve, _col

print(f"Collection count: {_col.count() if _col else 'No collection'}")

# Test the retriever
print("\nTesting retriever with 'צמח'...")
result = retrieve('צמח')
print(f"Result length: {len(result)}")

if result:
    print(f"First result preview: {result[0][0][:200]}...")
    print(f"First result metadata: {result[0][1]}")
else:
    print("No results found")

print("\nTesting retriever with 'אכילאה'...")
result2 = retrieve('אכילאה')
print(f"Result length: {len(result2)}")

if result2:
    print(f"First result preview: {result2[0][0][:200]}...")
else:
    print("No results found")
