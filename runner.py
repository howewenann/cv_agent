from typing import Iterator
from langchain_core.messages import AIMessage, ToolMessage, AIMessageChunk
from agent import agent
from events import (
    TextEvent,
    ReasoningEvent,
    ToolCallEvent,
    ToolResultEvent,
    GuardRejectionEvent,
    AgentEvent
)

def stream_agent(user_input: str, thread_id: str) -> Iterator[AgentEvent]:

    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 50, # upperbound for agent steps (Model → Tool 1 → Model counts as 3), returns GraphRecursionError if breeched
    }

    '''
    One agent turn
    '''

    pending_tool_calls = {} 

    for event in agent.stream(
        {
            "messages": [
                {
                    "role": "user",
                    "content": f"{user_input}"
                }
            ]
        },
        stream_mode=["messages", "updates"],
        config=config,
        version="v2"
    ):

        # get items from event
        mode = event["type"]
        data = event["data"]

        if mode == "messages":
            chunk, metadata = data

            if isinstance(chunk, AIMessageChunk):

                for block in chunk.content_blocks:

                    '''
                    Content blocks example:

                    message.content_blocks
                    # [
                    #     {"type": "text", "text": "Found three documents"}
                    # ]
                    '''

                    block_type = block["type"]

                    if block_type not in ("reasoning", "text"):
                        continue

                    match block_type:

                        case "reasoning":
                            yield ReasoningEvent(content=block.get("reasoning", ""))

                        case "text":
                            yield TextEvent(content=block.get("text", ""))

        # this part is for the guard. there are no AIMessageChunk due to the guard but there is AIMessage
        # "updates" are like completed messages as opposed to "messages" which is the stream
        elif mode == "updates":
            for node, update in data.items():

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

                            # Register the tool call
                            pending_tool_calls[tool_call["id"]] = tool_call

                            yield ToolCallEvent(
                                tool_name=tool_call['name'],
                                tool_args=tool_call['args'],
                                tool_call_id=tool_call["id"],
                            )

                    elif isinstance(message, ToolMessage):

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