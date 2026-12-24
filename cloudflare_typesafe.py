
import httpx2

from langchain_typesafe import TypeSafeClassifier
from langchain_typesafe.client import (
    parse_response,
    TypeSafeAPIConnectionError,
    TypeSafeAPITimeoutError,
)


class CloudflareTypeSafeClassifier(TypeSafeClassifier):
    """Make TypeSafeClassifier compatible with Cloudflare Workers AI."""

    # CHANGE 1 — Endpoint
    # Original: base_url + "/v1/systemone"
    # Cloudflare: use the full model-specific URL directly.
    # Why: Cloudflare does not expose Clef-flash at /v1/systemone.
    @property
    def _endpoint(self) -> str:
        return self.base_url.rstrip("/")

    # CHANGE 2 — Response format
    # Original Cloudflare response:
    #   {"result": {"model": "...", "answers": {...}}, ...}
    #
    # TypeSafe expects:
    #   {"model": "...", "answers": {...}}
    #
    # Rebuild the response without Cloudflare's original headers,
    # since compression and content-length headers describe the
    # original body, not our newly constructed JSON body.
    @staticmethod
    def _unwrap_response(response):

        if not response.is_success:
            return response

        return httpx2.Response(
            status_code=response.status_code,
            json=response.json()["result"],
            request=response.request,
        )

    # CHANGE 3 — Synchronous classification
    # Original: return parse_response(response)
    # Modified: return parse_response(self._unwrap_response(response))
    #
    # Why: The original parser cannot read Cloudflare's wrapper.
    # All other request logic is retained from TypeSafeClassifier.
    def _classify(self, state, questions):
        payload = self._payload(state, questions)

        if self.client is None:
            raise TypeSafeAPIConnectionError(
                "Synchronous TypeSafe client was not initialized."
            )

        try:
            response = self.client.post(
                self._endpoint,
                json=payload,
                headers=self._request_headers,
            )
        except httpx2.TimeoutException as error:
            raise TypeSafeAPITimeoutError(self.client.timeout) from error
        except httpx2.HTTPError as error:
            raise TypeSafeAPIConnectionError(
                "Unable to connect to Cloudflare Workers AI."
            ) from error

        return parse_response(self._unwrap_response(response))

    # CHANGE 4 — Asynchronous classification
    # Original: return parse_response(response)
    # Modified: return parse_response(self._unwrap_response(response))
    #
    # Why: MIRI uses async execution, so this path also needs
    # Cloudflare's response wrapper removed before parsing.
    async def _aclassify(self, state, questions):
        payload = self._payload(state, questions)

        if self.async_client is None:
            raise TypeSafeAPIConnectionError(
                "Asynchronous TypeSafe client was not initialized."
            )

        try:
            response = await self.async_client.post(
                self._endpoint,
                json=payload,
                headers=self._request_headers,
            )
        except httpx2.TimeoutException as error:
            raise TypeSafeAPITimeoutError(self.async_client.timeout) from error
        except httpx2.HTTPError as error:
            raise TypeSafeAPIConnectionError(
                "Unable to connect to Cloudflare Workers AI."
            ) from error

        return parse_response(self._unwrap_response(response))
