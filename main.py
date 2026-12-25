from langgraph.errors import GraphRecursionError
from miri.runner import stream_agent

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

    while True:
        user_input = input("\nYou: ")

        if user_input.lower() == "exit":
            break   

        '''
        One agent turn
        '''
        previous_type = None

        try:

            for event in stream_agent(user_input, thread_id):
                # outputs an event type for each row see events.py
                # handle all the event types here

                # streaming types
                if event.event_type in ['text', 'reasoning']:

                    # upon change of block type, attach at title and line break
                    if previous_type != event.event_type:
                        print(f"\n\n[{event.event_type.upper()}]")
                        previous_type = event.event_type

                    print(event.content, end="", flush=True)

                # updates types [tool calls]
                if event.event_type == 'tool_call':
                    print("\n\n[TOOL CALL]")
                    print(f"Name: {event.tool_name}")
                    print(f"Args: {event.tool_args}")
                    print(f"ID: {event.tool_call_id}")
                    previous_type = event.event_type

                # updates types [tool result]
                if event.event_type == 'tool_result':
                    print("\n\n[TOOL RESULT]")
                    print(f"Name: {event.tool_name}")
                    print(f"Args: {event.tool_args}")
                    print(f"ID: {event.tool_call_id}")

                    for i, result in enumerate(event.tool_result, start=1):
                        if result.get("type") == "text":
                            print(f"Result {i}: {result.get('text', '')}")
                        else:
                            print(f"Result {i}: {result}")

                    previous_type = event.event_type

                # updates types [guard]
                if event.event_type == 'guard_rejection':

                    for i, result in enumerate(event.content, start=1):
                        if result.get("type") == "text":
                            print(f"[GUARD {i}]: {result.get('text', '')}")
                        else:
                            print(f"[GUARD {i}]: {result}")
    
                    previous_type = event.event_type            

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