
from any_llm.exceptions import AnyLLMError
from langchain_typesafe.client import TypeSafeAPIError


def is_cloudflare_quota_error(exc: Exception) -> bool:
    """
    Check whether an exception represents Cloudflare's daily
    AI neuron quota exhaustion (HTTP 429, error code 3036).

    MIRI uses two different clients:
    - JeV: TypeSafe, which exposes the HTTP response body directly.
    - Main LLM: AnyLLM, which wraps the original provider error.

    ChatAnyLLM may also wrap AnyLLM errors in RuntimeError.
    We therefore inspect the exception chain rather than only
    checking the exception caught by api.py.
    """

    # Python's "raise ... from ..." preserves the original exception
    # in __cause__. Follow this chain to find errors hidden by wrappers.
    while exc is not None:

        # JeV uses TypeSafe. Its exception provides both the HTTP
        # status code and the original response body.
        if isinstance(exc, TypeSafeAPIError):
            status = exc.status_code
            body = exc.body

        # The main LLM uses AnyLLM. It exposes the HTTP status and
        # may extract the provider's error code into exc.code.
        # The original HTTP error is retained in original_exception.
        elif isinstance(exc, AnyLLMError):
            status = exc.status_code
            body = getattr(exc.original_exception, "body", None)

            # Some provider SDKs store the response separately rather
            # than exposing its JSON body as an exception attribute.
            if body is None:
                response = getattr(
                    exc.original_exception, "response", None
                )
                if response is not None:
                    try:
                        body = response.json()
                    except ValueError:
                        # The response was not valid JSON.
                        # Treat it as an unrecognised error.
                        body = None

            # AnyLLM may already have extracted Cloudflare's error
            # code. If so, we can identify quota exhaustion directly.
            if status == 429 and str(exc.code) == "3036":
                return True

        else:
            status = None
            body = None

        # HTTP 429 alone is insufficient: it can represent ordinary
        # rate limiting rather than daily quota exhaustion.
        # Cloudflare's quota error is identified by code 3036.
        #
        # Expected response structure:
        # {"errors": [{"code": 3036, "message": "..."}]}
        if status == 429 and isinstance(body, dict):
            errors = body.get("errors", [])

            if isinstance(errors, list):
                if any(
                    isinstance(item, dict)
                    and str(item.get("code")) == "3036"
                    for item in errors
                ):
                    return True

        # Move to the original exception, if another library wrapped
        # it using "raise ... from ...".
        exc = exc.__cause__

    # No matching Cloudflare quota error was found anywhere
    # in the exception chain.
    return False
