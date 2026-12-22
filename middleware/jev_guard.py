from langchain_core.messages import AIMessage, HumanMessage
from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    hook_config,
)
from langgraph.runtime import Runtime
from langchain_typesafe import TypeSafeClassifier
from langchain_core.decisions import Noul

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
            max_context_messages: int = 5,
            debug: bool = False,
            ):
        
        self.threshold = threshold
        self.typesafe_classifier = typesafe_classifier
        self.max_context_messages = max_context_messages
        self.debug = debug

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
                # and msg.name != "jev_guard"
            )
        ]

        # Construction of JEV state
        latest_human = conversation[-1]

        history = [
            f"{msg.type}: {msg.text}"
            for msg in conversation[-self.max_context_messages:-1]
        ]
        
        classification_input = {
            "subject": SUBJECT,
            "disclosure_policy": DISCLOSURE_POLICY,
            "latest_message": latest_human.text,
            "history": history,
        }

        print("JEV CLASSIFIER INPUT:", classification_input)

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