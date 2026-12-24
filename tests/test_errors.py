
import asyncio

import httpx
import httpx2
import pytest

from openai import RateLimitError as OpenAIRateLimitError
from any_llm.utils.exception_handler import convert_exception
from langchain_anyllm import ChatAnyLLM
from langchain_typesafe.client import parse_response

from errors import is_cloudflare_quota_error


# Simulate the HTTP response Cloudflare sends, rather than
# constructing TypeSafe or AnyLLM exceptions ourselves.
def cloudflare_body(code):
    return {
        "success": False,
        "errors": [{"code": code, "message": "Cloudflare error"}],
    }


@pytest.mark.parametrize(
    "status, code, expected",
    [
        (429, 3036, True),   # Daily neuron quota exhausted
        (429, 3040, False),  # Different Cloudflare error
        (429, 9999, False),  # Other rate-limit error
        (500, 3036, False),  # Wrong HTTP status
    ],
)
def test_jev(status, code, expected):
    """Pass an HTTP response through TypeSafe's real error parser."""

    request = httpx2.Request("POST", "https://example.com")
    response = httpx2.Response(
        status_code=status,
        json=cloudflare_body(code),
        request=request,
    )

    with pytest.raises(Exception) as caught:
        parse_response(response)

    assert is_cloudflare_quota_error(caught.value) is expected


@pytest.mark.parametrize(
    "code, expected",
    [
        (3036, True),
        (3040, False),
        (9999, False),
    ],
)
def test_anyllm(monkeypatch, code, expected):
    """
    Simulate an OpenAI-compatible HTTP failure, convert it
    through AnyLLM, then let ChatAnyLLM wrap the exception.

    This exercises the real exception-handling path without
    sending any request to Cloudflare.
    """

    request = httpx.Request("POST", "https://example.com")
    response = httpx.Response(
        status_code=429,
        json=cloudflare_body(code),
        request=request,
    )

    # OpenAI's actual SDK exception, created from an HTTP response.
    provider_error = OpenAIRateLimitError(
        "Rate limit exceeded",
        response=response,
        body=response.json(),
    )

    # Let AnyLLM perform its own exception conversion.
    anyllm_error = convert_exception(provider_error, "openai")

    # Replace only the network-facing completion function.
    # ChatAnyLLM itself still runs its normal error handling.
    async def fake_completion(**kwargs):
        raise anyllm_error

    monkeypatch.setattr(
        "langchain_anyllm.chat_models.acompletion",
        fake_completion,
    )

    model = ChatAnyLLM(model="openai:test")

    async def run():
        return await model.ainvoke("Hello")

    with pytest.raises(RuntimeError) as caught:
        asyncio.run(run())

    assert is_cloudflare_quota_error(caught.value) is expected


def test_unrelated_exception():
    """An ordinary application error must not trigger quota handling."""

    assert not is_cloudflare_quota_error(
        RuntimeError("Something went wrong")
    )
