"""HTTP layer only; the logic is in app/answer.py. Run: python main.py"""
import logging
import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.answer import reply

# Show only our own lines; library chatter appears only for warnings and errors.
logging.basicConfig(format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
for name in ("answer", "usage"):
    logging.getLogger(name).setLevel(logging.INFO)
app = FastAPI(title="Vectra KB Assistant")

# Basic rate limit to protect API cost. Held in memory, so it is per server instance.
LIMIT, WINDOW_SECONDS = 20, 60
hits: dict[str, deque] = defaultdict(deque)


class Message(BaseModel):
    role: Literal["user", "bot"]
    text: str = Field(max_length=3000)
    status: str = ""


class Question(BaseModel):
    question: str = Field(max_length=5000)
    history: list[Message] = Field([], max_length=20)  # earlier messages of this chat, from the browser


class Answer(BaseModel):
    answer: str
    citations: list[str]
    abstained: bool
    status: str  # answered | clarify | not_covered | off_topic | chat | invalid | error


@app.post("/api/answer", response_model=Answer)
def ask(body: Question, request: Request):
    # Behind Vercel's proxy the caller's IP is in x-forwarded-for.
    ip = request.headers.get("x-forwarded-for", request.client.host).split(",")[0]
    recent = hits[ip]
    now = time.time()
    while recent and now - recent[0] > WINDOW_SECONDS:
        recent.popleft()
    if len(recent) >= LIMIT:
        raise HTTPException(429, "Too many questions. Please wait a minute.")
    recent.append(now)
    return reply(body.question, [m.model_dump() for m in body.history])


if __name__ == "__main__":  # lets "python main.py" start the server locally
    import uvicorn

    uvicorn.run(app, port=8010, access_log=False)
