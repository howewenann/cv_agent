from deepagents import create_deep_agent, FilesystemPermission
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend
from langgraph.checkpoint.memory import InMemorySaver

from models import llm, typesafe_classifier
from middleware.jev_guard import JeVGuardMiddleware
from tools import multiply
from prompts import CV_AGENT_SYSTEM_PROMPT

from config import config

agent = create_deep_agent(
    model=llm,
    tools=[multiply],
    system_prompt=CV_AGENT_SYSTEM_PROMPT,
    middleware=[
        JeVGuardMiddleware(
            typesafe_classifier=typesafe_classifier,
            threshold=config.jev_threshold,
            max_context_messages=config.jev_max_context_messages,
            debug=config.debug
            )
        ],
    skills=["/skills/"],
    memory=None,
    backend=CompositeBackend(
        # this setting only lets the llm see the "./knowledge_base" from the file system and and Ephemeral RAM
        default=StateBackend(),  # Ephemeral RAM for offloads and context compression (fallback for non mapped route)
        routes={
            "/kb/": FilesystemBackend(root_dir="./knowledge_base", virtual_mode=True),
            "/skills/": FilesystemBackend(root_dir="./skills",virtual_mode=True),            
        },
    ),
    permissions = [
        # 1. Allow reading ONLY offloads, compressed history, and the knowledge base
        FilesystemPermission(
            operations=["read"],
            paths=[
                "/large_tool_results/**",   # Ephemeral RAM
                "/conversation_history/**", # Ephemeral RAM
                "/kb",
                "/kb/**",
                "/skills",
                "/skills/**",
            ],
            mode="allow",
        ),
        # 2. Deny reading AND writing everywhere else (including /kb/** writes and any other paths)
        # This thing works top to bottom. if a write comes, it will match the second condition and be blocked
        # Similar for an unauthorized read - it will not match the paths above and each the second condition and be blocked
        FilesystemPermission(
            operations=["read", "write"],
            paths=["/**"],
            mode="deny",
        ),
    ],
    checkpointer=InMemorySaver(),
)