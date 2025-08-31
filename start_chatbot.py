#!/usr/bin/env python3
"""
Startup script for the Pharma-Tamar Chatbot
This script sets the correct environment variables and starts the chatbot
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Set the correct ChromaDB path for Windows
os.environ['CHROMA_PATH'] = 'D:/chatBot/second/app/data/chroma'

print("Starting Pharma-Tamar Chatbot...")
print(f"ChromaDB path: {os.environ['CHROMA_PATH']}")

# Test the retriever
print("\nTesting retriever...")
from app.retriever import retrieve
result = retrieve('צמח')
print(f"Retriever test - Found {len(result)} results for 'צמח'")

# Test the chatbot
print("\nTesting chatbot...")
from app.graph import run_chat

# Test a plant query
print("\nQuery: 'מה זה אכילאה?'")
answer, sources, handoff = run_chat("מה זה אכילאה?", history=[])
print(f"Answer: {answer}")
print(f"Sources: {len(sources)} sources")
if sources:
    for i, source in enumerate(sources[:3]):  # Show first 3 sources
        print(f"  Source {i+1}: {source}")

# Test a general query
print("\nQuery: 'שלום'")
answer2, sources2, handoff2 = run_chat("שלום", history=[])
print(f"Answer: {answer2}")

print("\nChatbot is ready!")
print("You can now use the chatbot with proper knowledge retrieval.")
