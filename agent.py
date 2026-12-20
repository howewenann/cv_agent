from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langgraph.checkpoint.memory import InMemorySaver

from models import llm, typesafe_classifier
from middleware.jev_guard import JeVGuardMiddleware
from tools import multiply
from prompts import CV_AGENT_SYSTEM_PROMPT

agent = create_deep_agent(
    model=llm,
    tools=[multiply],
    system_prompt=CV_AGENT_SYSTEM_PROMPT,
    middleware=[
        JeVGuardMiddleware(
            typesafe_classifier=typesafe_classifier,
            threshold=0.5
            )
        ],
    skills=None,
    memory=None,
    backend=FilesystemBackend(root_dir="./knowledge_base", virtual_mode=True),
    checkpointer=InMemorySaver(),
)