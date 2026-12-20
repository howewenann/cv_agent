from langchain_typesafe import TypeSafeClassifier
from langchain_anyllm import ChatAnyLLM

typesafe_classifier = TypeSafeClassifier(
    model="cloudflare_clef-flash",
    base_url="http://localhost:1234",
    api_key="xxxx",
)

llm = ChatAnyLLM(
    provider='openai',
    api_base='http://127.0.0.1:1234/v1',
    api_key='xxxx',
    model='google/gemma-4-12b'
)