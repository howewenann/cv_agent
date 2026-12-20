from langchain_core.messages import AIMessageChunk, AIMessage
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
            config={"configurable": {"thread_id":thread_id}}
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


if __name__ == "__main__":
    main()                                