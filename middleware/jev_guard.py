from langchain_core.messages import AIMessage, RemoveMessage
from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    hook_config,
)
from langgraph.runtime import Runtime
from langchain_typesafe import TypeSafeClassifier

from .jev_policy import (
    SUBJECT,
    DISCLOSURE_POLICY,
    JEV_QUESTIONS, 
    JEV_REJECTION_MESSAGE
    )

class JeVGuardMiddleware(AgentMiddleware):

    # additional threshold parameter
    def __init__(
            self, 
            typesafe_classifier: TypeSafeClassifier, 
            threshold: float = 0.8,
            debug: bool = False,
            ):
        
        self.threshold = threshold
        self.typesafe_classifier = typesafe_classifier
        self.debug = debug

    @hook_config(can_jump_to=["end"]) #declares permitted execution jumps
    def before_agent(self, state: AgentState, runtime: Runtime):

        latest_human = state["messages"][-1]

        classification_input = {
            "subject": SUBJECT,
            "disclosure_policy": DISCLOSURE_POLICY,
            "latest_message": latest_human.text,
        }

        classification_result = self.typesafe_classifier.invoke(
            {
                 # The data being classified
                "state": classification_input,
                
                # questions to be answered about the "state"
                "questions": JEV_QUESTIONS
            }
        )

        # Extract the risk scores for each JeV question
        scores = {
            name: result.noul
            for name, result in classification_result.nouls.items()
        }

        # Highest score determines whether the request is blocked
        risk = max(scores.values())

        # Optional diagnostics for development
        if self.debug:
            print(f"[JeV] {latest_human.text!r}")
            print(f"[JeV] Scores: { {k: round(v, 3) for k, v in scores.items()} }")
            print(
                f"[JeV] Max risk: {risk:.3f} | "
                f"{'BLOCK' if risk >= self.threshold else 'ALLOW'}"
            )

        # Block requests that meet or exceed the threshold
        if risk >= self.threshold:
            return {
                "messages": [
                    AIMessage(
                        content=JEV_REJECTION_MESSAGE,
                        name="jev_guard",
                    )
                ],
                "jump_to": "end",
            }

        # Allow normal agent execution
        return None


    def after_agent(self, state: AgentState, runtime: Runtime):

        # if less than 2 messages -> None
        if len(state["messages"]) < 2:
            return None

        # if we are still here, it means there are >= 2 messages
        second_last_message = state["messages"][-2]
        last_message = state["messages"][-1]

        # if last message is not a jev refusal -> None
        if not (isinstance(last_message, AIMessage) and last_message.name == 'jev_guard'):
            return None

        # if we are still here, it means there are the 2 target messages for deletion
        return {
            "messages": [
                RemoveMessage(id=second_last_message.id),
                RemoveMessage(id=last_message.id),
            ]
        }