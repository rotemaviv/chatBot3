@echo off
echo Starting Pharma-Tamar Chatbot...

REM Set the correct ChromaDB path for Windows
set CHROMA_PATH=D:/chatBot/second/app/data/chroma

echo ChromaDB path set to: %CHROMA_PATH%

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Test the retriever
echo.
echo Testing retriever...
python -c "from app.retriever import retrieve; result = retrieve('צמח'); print(f'Found {len(result)} results for צמח')"

REM Test the chatbot
echo.
echo Testing chatbot...
python -c "from app.graph import run_chat; answer, sources, handoff = run_chat('מה זה אכילאה?', []); print(f'Answer: {answer}'); print(f'Sources: {len(sources)}')"

echo.
echo Chatbot is ready!
pause
