import logging
import json
from contextlib import aclosing

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langgraph.errors import GraphRecursionError

from miri.runner import stream_agent
from miri.streaming import CancellableStreamingResponse
from miri.errors import is_cloudflare_quota_error
from miri.config import config

logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    message: str
    session_id: str

app = FastAPI()

origins = [
    "https://howewenann.github.io",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=['GET', 'POST'],
    allow_headers=["Content-Type", "Accept"],
)

@app.get("/health")
async def health():
    return {"status": "ok"}

async def stream_gen(message, session_id):
    """Convert agent events into SSE messages for the frontend."""

    # To detect change in type
    previous_type = None
        
    try:

        # Stop requests before starting the agent when MIRI is on break.
        if config.maintenance_mode:
            yield f"data: {json.dumps({'type': 'error', 'text': 'MIRI is taking a short break. Please try again later.'})}\n\n"
            return

        async with aclosing(stream_agent(message, session_id)) as stream:
            async for event in stream:

                # these are status SSE -> for the frontend to trigger status animations
                if event.event_type in ['text', 'reasoning', 'tool_call_start']:
                    if previous_type != event.event_type:
                        yield f'data: {json.dumps({'type': 'status', 'text': event.event_type})}\n\n'
                    previous_type = event.event_type

                if event.event_type == 'text':
                    yield f'data: {json.dumps({'type': 'text', 'text': event.content})}\n\n'

                elif event.event_type == 'guard_rejection':
                    # iterate through the content block
                    for result in event.content:
                        if result.get("type") == "text":
                            yield f'data: {json.dumps({'type': 'guard_rejection', 'text': result.get('text', '')})}\n\n'

    except GraphRecursionError:
        error = (
            "The agent reached its execution limit "
            "before completing the request."
        )
        yield f'data: {json.dumps({"type":"error", "text": error})}\n\n'

    # generic exception handling
    except Exception as e:
        logger.exception("Unexpected error during agent execution")

        if is_cloudflare_quota_error(e):
            error = (
                "MIRI has reached its daily AI usage limit. "
                "Please try again tomorrow."
            )
        else:
            error = (
                "Something went wrong while processing "
                "your request. Please try again."
            )

        yield f'data: {json.dumps({"type": "error", "text": error})}\n\n'

    else:
        # Signal to the frontend that the agent has completed successfully.
        yield 'data: {"type":"done"}\n\n'


@app.post("/api/chat")
async def chat(chat_request: ChatRequest) -> CancellableStreamingResponse:
    return CancellableStreamingResponse(
        stream_gen(chat_request.message, chat_request.session_id),
        media_type="text/event-stream"
    )