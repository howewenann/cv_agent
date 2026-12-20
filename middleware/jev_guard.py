from langchain_core.messages import AIMessage, HumanMessage
from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    hook_config,
)
from langgraph.runtime import Runtime
from langchain_typesafe import TypeSafeClassifier
from langchain_core.decisions import Noul

from prompts import (
    JEV_GUARD_POLICY,
    JEV_REJECTION_MESSAGE
    )

class JeVGuardMiddleware(AgentMiddleware):

    # additional threshold parameter
    def __init__(
            self, 
            typesafe_classifier: TypeSafeClassifier, 
            threshold: float = 0.8,
            max_context_messages = 5,
            ):
        self.threshold = threshold
        self.typesafe_classifier = typesafe_classifier
        self.max_context_messages = max_context_messages

    @hook_config(can_jump_to=["end"]) #declares permitted execution jumps
    def before_agent(self, state: AgentState, runtime: Runtime):

        # classification_input = state["messages"][-1].content

        # last n messages
        conversation = [
            msg for msg in state["messages"]
            if isinstance(msg, HumanMessage)
            or (
                isinstance(msg, AIMessage)
                and not msg.tool_calls
                and msg.name != "jev_guard"
            )
        ]

        last_messages = conversation[-self.max_context_messages:]

        classification_input = "\n".join(
            f"{msg.type}: {msg.text}"
            for msg in last_messages
        )

        # put the question here
        guard_policy = JEV_GUARD_POLICY

        classification_result = self.typesafe_classifier.invoke(
            {
                 # The data being classified
                "state": classification_input,
                
                # questions to be answered about the "state"
                "questions": {
                    "is_permitted": Noul(instructions=guard_policy)
                    }
            }
        )

        # Reject requests below the configured threshold
        if classification_result.nouls["is_permitted"].noul < self.threshold:
            return {
                # adds a message to the agent state.
                "messages": [
                    AIMessage(content=JEV_REJECTION_MESSAGE, name='jev_guard')
                ],
                # terminates the agent execution early
                "jump_to": "end" 
            }

        # allows normal execution to continue
        return None