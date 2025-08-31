import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set the correct path
os.environ['CHROMA_PATH'] = 'D:/chatBot/second/app/data/chroma'

# Test the main chat function
from app.graph import run_chat

print("Testing chatbot with query 'מה זה אכילאה?'...")
answer, sources, handoff = run_chat("מה זה אכילאה?", history=[])
print(f"Answer: {answer}")
print(f"Sources: {sources}")
print(f"Handoff recommended: {handoff}")

print("\nTesting chatbot with query 'שלום'...")
answer2, sources2, handoff2 = run_chat("שלום", history=[])
print(f"Answer: {answer2}")
print(f"Sources: {sources2}")
print(f"Handoff recommended: {handoff2}")
