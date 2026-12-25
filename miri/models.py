
from langchain_typesafe import TypeSafeClassifier
from langchain_anyllm import ChatAnyLLM

from .cloudflare_typesafe import CloudflareTypeSafeClassifier
from .config import config


# Select the classifier and model configuration for the active environment.
if config.miri_env == "cloudflare":
    classifier_type = CloudflareTypeSafeClassifier

    jev_model = config.cloudflare_jev_model
    jev_base_url = config.cloudflare_jev_base_url
    jev_api_key = config.cloudflare_jev_api_key

    llm_model = config.cloudflare_llm_model
    llm_base_url = config.cloudflare_llm_base_url
    llm_api_key = config.cloudflare_llm_api_key

else:
    classifier_type = TypeSafeClassifier

    jev_model = config.local_jev_model
    jev_base_url = config.local_jev_base_url
    jev_api_key = config.local_jev_api_key

    llm_model = config.local_llm_model
    llm_base_url = config.local_llm_base_url
    llm_api_key = config.local_llm_api_key


# Initialise the JeV classifier.
typesafe_classifier = classifier_type(
    model=jev_model,
    base_url=jev_base_url,
    api_key=jev_api_key,
)

# Initialise the main LLM.
# Both environments use an OpenAI-compatible API.
llm = ChatAnyLLM(
    provider="openai",
    api_base=llm_base_url,
    api_key=llm_api_key,
    model=llm_model,
)
