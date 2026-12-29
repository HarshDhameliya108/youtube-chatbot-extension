from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from groq import RateLimitError
from pydantic import BaseModel, Field
from youtube_transcript_api import CouldNotRetrieveTranscript

import rag

app = FastAPI()

# Lets Chrome extensions call this server
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"chrome-extension://.*",
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


class Question(BaseModel):
    video_id: str
    question: str = Field(min_length=1, max_length=1000)


@app.post("/ask")
def ask(body: Question):
    try:
        return rag.ask(body.video_id, body.question)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except CouldNotRetrieveTranscript:
        raise HTTPException(404, "Could not get English captions for this video.")
    except RateLimitError:
        raise HTTPException(429, "Groq rate limit reached. Try again shortly.")
