from langchain_core.messages import AIMessage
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
            threshold: float = 0.8
            ):
        self.threshold = threshold
        self.typesafe_classifier = typesafe_classifier

    @hook_config(can_jump_to=["end"]) #declares permitted execution jumps
    def before_agent(self, state: AgentState, runtime: Runtime):

        classification_input = state["messages"][-1].content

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