import os
import sys

# Set the correct path before importing the retriever
os.environ['CHROMA_PATH'] = './app/data/chroma'

# Now import and test the retriever
from app.retriever import retrieve

print("Testing retriever with query 'צמח'...")
result = retrieve('צמח')
print(f'Result length: {len(result)}')

if result:
    print(f'First result text preview: {result[0][0][:200]}...')
    print(f'First result metadata: {result[0][1]}')
else:
    print("No results found")

print("\nTesting retriever with query 'שלום'...")
result2 = retrieve('שלום')
print(f'Result length: {len(result2)}')

if result2:
    print(f'First result text preview: {result2[0][0][:200]}...')
else:
    print("No results found")
