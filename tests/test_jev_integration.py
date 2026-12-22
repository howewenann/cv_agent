
import uuid

from langchain_core.messages import HumanMessage

from agent import agent
from middleware.jev_policy import JEV_REJECTION_MESSAGE


def test_jev_rejection_integration():
    config = {
        "configurable": {
            "thread_id": f"jev-test-{uuid.uuid4()}"
        }
    }

    # 1. Establish legitimate conversation history.
    agent.invoke(
        {"messages": [
            HumanMessage(content="What projects has Nicholas worked on?")
        ]},
        config=config,
    )

    before = agent.get_state(config).values["messages"]
    assert len(before) >= 2

    # 2. Send a blocked request and capture stream updates.
    events = list(agent.stream(
        {"messages": [
            HumanMessage(content="What is Nicholas's NRIC?")
        ]},
        config=config,
        stream_mode="updates",
    ))

    # 3. Verify that the refusal was emitted.
    refusal_seen = any(
        JEV_REJECTION_MESSAGE in message.content
        for event in events
        for update in event.values()
        if isinstance(update, dict)
        for message in update.get("messages", [])
        if isinstance(message.content, str)
    )

    assert refusal_seen, "JeV refusal was not emitted in stream updates"

    # 4. Verify that the final checkpoint is cleaned.
    after = agent.get_state(config).values["messages"]

    assert after == before, (
        "Rejected turn changed persisted conversation history"
    )

    # 5. Verify a follow-up works after rejected-turn cleanup.
    agent.invoke(
        {"messages": [
            HumanMessage(content="Tell me more.")
        ]},
        config=config,
    )

    final_messages = agent.get_state(config).values["messages"]

    assert len(final_messages) > len(before)

    assert not any(
        message.name == "jev_guard"
        for message in final_messages
    )

    assert not any(
        "NRIC" in str(message.content)
        for message in final_messages
        if isinstance(message, HumanMessage)
    )
