import logging
from time import perf_counter

from typing import AsyncIterator
from contextlib import aclosing
from langchain_core.messages import AIMessage, ToolMessage, AIMessageChunk
from .agent import agent
from .events import (
    TextEvent,
    ReasoningEvent,
    ToolCallStartEvent,
    ToolCallEvent,
    ToolResultEvent,
    GuardRejectionEvent,
    AgentEvent
)

logger = logging.getLogger(__name__)

def truncate(value, limit=500):
    # Convert structured tool data into readable text.
    text = str(value).replace("\n", "\\n")
    return text if len(text) <= limit else text[:limit] + "... [truncated]"

async def stream_agent(user_input: str, thread_id: str) -> AsyncIterator[AgentEvent]:

    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 50, # upperbound for agent steps (Model → Tool 1 → Model counts as 3), returns GraphRecursionError if breeched
    }

    '''
    One agent turn
    '''

    pending_tool_calls = {}

    start = perf_counter()
    last_activity = None
    first_text = True

    def log_step(message: str):
        logger.warning("[MIRI] %6.2fs | %s", perf_counter() - start, message)

    def log_activity(activity: str):
        nonlocal last_activity
        if activity != last_activity:
            log_step(activity)
            last_activity = activity

    log_step("Agent started")

    agent_stream = agent.astream(
        {"messages": [{"role": "user", "content": user_input}]},
        stream_mode=["messages", "updates"],
        config=config,
        version="v2"
    )

    # Explicitly close the LangGraph stream when the consumer exits.
    # Required for cancellation propagation when an SSE client disconnects.
    # See docs/cancellation.md before modifying this behaviour.
    async with aclosing(agent_stream) as stream:

        async for event in stream:

            # get items from event
            mode = event["type"]
            data = event["data"]

            if mode == "messages":
                chunk, _ = data

                if isinstance(chunk, AIMessageChunk):

                    for block in chunk.content_blocks:

                        # Example of chunk.content_blocks:
                        # [
                        #     {"type": "text", "text": "Found three documents"}
                        # ]

                        block_type = block["type"]

                        match block_type:

                            case "reasoning":
                                log_activity("Reasoning")
                                yield ReasoningEvent(content=block.get("reasoning", ""))

                            case "text":
                                if first_text:
                                    log_step("First response token")
                                    first_text = False

                                log_activity("Composing response")
                                yield TextEvent(content=block.get("text", ""))

                            case "tool_call_chunk":
                                if block.get('name'):
                                    yield ToolCallStartEvent(tool_name=block.get("name", ""))

            # this part is for the guard. there are no AIMessageChunk due to the guard but there is AIMessage
            # "updates" are like completed messages as opposed to "messages" which is the stream
            elif mode == "updates":
                for update in data.values():

                    if not isinstance(update, dict):
                        continue

                    for message in update.get("messages", []):

                        if isinstance(message, AIMessage):

                            # only prints jev guard completed messages
                            # without this, it repeats the normal AI messages
                            if message.name == "jev_guard":
                                yield GuardRejectionEvent(content=message.content_blocks)

                            # collect tool calls -> may have multiple in one message if called in parallel
                            for tool_call in message.tool_calls:

                                log_step(f"Tool call: {tool_call['name']}")
                                log_step(f"  Args: {truncate(tool_call['args'])}")

                                pending_tool_calls[tool_call["id"]] = tool_call

                                # Register the tool call
                                pending_tool_calls[tool_call["id"]] = tool_call

                                yield ToolCallEvent(
                                    tool_name=tool_call['name'],
                                    tool_args=tool_call['args'],
                                    tool_call_id=tool_call["id"],
                                )

                        elif isinstance(message, ToolMessage):
                            log_step(f"Tool result: {message.name}")
                            log_step(f"  Output: {truncate(message.content_blocks)}")

                            # Match and remove the completed tool call
                            tool_call = pending_tool_calls.pop(
                                message.tool_call_id, None
                            )

                            if tool_call is not None:

                                yield ToolResultEvent(
                                    tool_name=tool_call['name'],
                                    tool_args=tool_call['args'],
                                    tool_call_id=message.tool_call_id,
                                    tool_result=message.content_blocks                                
                                )

                            else:

                                yield ToolResultEvent(
                                    tool_name=message.name,
                                    tool_args=None,
                                    tool_call_id=message.tool_call_id,
                                    tool_result=message.content_blocks                                
                                    )

    log_step("Agent completed")
