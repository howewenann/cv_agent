from langchain_typesafe import TypeSafeClassifier
from langchain_anyllm import ChatAnyLLM
from config import config

typesafe_classifier = TypeSafeClassifier(
    model=config.jev_model,
    base_url=config.jev_base_url,
    api_key=config.jev_api_key,
)

llm = ChatAnyLLM(
    provider=config.llm_provider,
    api_base=config.llm_base_url,
    api_key=config.llm_api_key,
    model=config.llm_model,
)