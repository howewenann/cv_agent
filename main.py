from langchain_core.messages import AIMessageChunk, AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from agent import agent

def main():

    '''
    Thread id outside convesation loop
    This is to keep all messages of one sesssion under one thread
    '''
    from datetime import datetime
    from uuid import uuid4

    thread_id = (
        datetime.now().astimezone().strftime("%Y%m%d-%H%M%S%z")
        + "-"
        + uuid4().hex[:8]
    )

    '''
    Streaming output
    '''

    while True:
        user_input = input("\nYou: ")

        if user_input.lower() == "exit":
            break

        '''
        One agent turn
        '''
        previous_type = None
        pending_tool_calls = {}

        try:

            for mode, data in agent.stream(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": f"{user_input}"
                        }
                    ]
                },
                stream_mode=["messages", "updates"],
                config={
                    "configurable": {"thread_id":thread_id},
                    "recursion_limit": 50, # upperbound for agent steps (Model → Tool 1 → Model counts as 3), returns GraphRecursionError if breeched
                    }
            ):

                if mode == "messages":
                    chunk, metadata = data

                    if isinstance(chunk, AIMessageChunk):
                        for block in chunk.content_blocks:

                            block_type = block["type"]

                            if block_type not in ("reasoning", "text"):
                                continue

                            # upon change of block type, attach at title and line break
                            if previous_type != block_type:
                                print(f"\n\n[{block_type.upper()}]")
                                previous_type = block_type

                            match block_type:

                                case "reasoning":
                                    print(block.get("reasoning", ""), end="", flush=True)

                                case "text":
                                    print(block.get("text", ""), end="", flush=True)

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
                                    print(message.content)

                                # collect tool calls -> may have multiple in one message if called in parallel
                                for tool_call in message.tool_calls:

                                    # Register the tool call
                                    pending_tool_calls[tool_call["id"]] = tool_call

                                    print("\n\n[TOOL CALL]")
                                    print(f"Name: {tool_call['name']}")
                                    print(f"Args: {tool_call['args']}")

                                    # we need to change the previous type in cases the same type of block comes after tool call
                                    # this gives it a header
                                    previous_type = "tool_call"

                            elif isinstance(message, ToolMessage):

                                # Match and remove the completed tool call
                                tool_call = pending_tool_calls.pop(
                                    message.tool_call_id, None
                                )

                                print("\n\n[TOOL RESULT]")

                                if tool_call is not None:
                                    print(f"Name: {tool_call['name']}")
                                    print(f"Args: {tool_call['args']}")
                                else:
                                    print(f"Name: {message.name}")

                                print(f"Result: {message.content}")

                                previous_type = "tool_result"

        except GraphRecursionError:
            print(
                "\n[ERROR] The agent reached its execution limit "
                "before completing the request."
            )

        # generic exception handling
        except Exception as exc:
            print(
                "\n[ERROR] Something went wrong while processing "
                "your request. Please try again."
            )
            print(f"[DEBUG] {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()                                