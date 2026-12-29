# YouTube Video Chat Extension

A Chrome extension that answers questions about the YouTube video you're watching, using Retrieval-Augmented Generation (RAG).

## Features
- Ask questions in a popup on any YouTube video with English captions
- Answers based on the video transcript
- Clickable timestamps that jump to the relevant moment
- A saved index for each video, so it's processed only once

## Tech stack
Python, FastAPI, LangChain, FAISS, Hugging Face embeddings (all-MiniLM-L6-v2), Groq (gpt-oss-20b), Chrome Manifest V3

## Setup
1. In `backend`, create and activate a virtual environment
2. Run `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add your Groq API key
4. Run `uvicorn main:app`
5. In `chrome://extensions`, enable Developer mode, click Load unpacked and select `extension`

## Limitations
- The backend must be running locally
- Each question is answered independently (no chat memory yet)
- English captions only