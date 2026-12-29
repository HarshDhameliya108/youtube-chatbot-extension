import re
import threading
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()

INDEX_DIR = Path(__file__).parent / "indexes"

# Loaded once, when the server starts
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
)
llm = ChatGroq(model="openai/gpt-oss-20b")

prompt = PromptTemplate.from_template(
    """You are a helpful assistant.
Answer ONLY from the transcript context below.
Each part starts with its time in the video. Mention the times you used.
If the context is insufficient, say you don't know.

{context}

Question: {question}"""
)

_cache = {}
_lock = threading.Lock()


def make_chunks(snippets, size=1000, overlap=3):
    """Group caption lines into chunks, keeping each chunk's start time."""
    chunks, group, length = [], [], 0

    def save():
        chunks.append(Document(
            page_content=" ".join(s.text for s in group),
            metadata={"start": int(group[0].start)},
        ))

    new_lines = 0
    for snippet in snippets:
        group.append(snippet)
        length += len(snippet.text) + 1
        new_lines += 1
        if length >= size:
            save()
            group = group[-overlap:]
            length = sum(len(s.text) + 1 for s in group)
            new_lines = 0
    if new_lines:
        save()
    return chunks


def build_index(video_id):
    # The ID becomes a folder name, so check it first
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("Invalid YouTube video ID")

    with _lock:
        if video_id in _cache:
            return _cache[video_id]

        path = INDEX_DIR / video_id
        if path.exists():
            # Safe here only because this server created these files
            store = FAISS.load_local(
                str(path), embeddings, allow_dangerous_deserialization=True
            )
        else:
            snippets = YouTubeTranscriptApi().fetch(video_id, languages=["en"])
            store = FAISS.from_documents(make_chunks(snippets), embeddings)
            store.save_local(str(path))

        _cache[video_id] = store
        return store


def timestamp(seconds):
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}"


def ask(video_id, question):
    docs = build_index(video_id).similarity_search(question, k=4)
    context = "\n\n".join(
        f"[{timestamp(d.metadata['start'])}] {d.page_content}" for d in docs
    )
    answer = llm.invoke(prompt.invoke({"context": context, "question": question}))
    return {
        "answer": answer.content,
        "sources": sorted(d.metadata["start"] for d in docs),
    }
