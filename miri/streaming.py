import asyncio
from contextlib import aclosing

import anyio
from fastapi.responses import StreamingResponse

class CancellableStreamingResponse(StreamingResponse):
    """StreamingResponse with explicit asyncio cancellation.

    This adapter ensures that disconnecting an SSE client stops the
    underlying LangGraph agent execution and model generation.

    Background:
        Starlette uses AnyIO cancellation scopes to handle client
        disconnections in its task-group-based streaming path.

        During testing, AnyIO cancellation caused the streaming
        generators to exit, but the model continued generating.
        Explicit asyncio task cancellation stopped generation
        immediately.

        The suspected cause is repeated AnyIO cancellation
        interrupting asynchronous cleanup within the agent or
        model client. The exact internal operation was not isolated.

    Solution:
        Run Starlette's streaming logic in a separate asyncio task
        protected from AnyIO cancellation. When the outer streaming
        operation exits, explicitly cancel the task using asyncio
        and wait for its cleanup inside a shielded scope.

    Maintenance:
        This adapter depends on Starlette's stream_response method
        and assumes an asyncio runtime and an async generator.

        Before removing this adapter or upgrading Starlette, AnyIO,
        LangGraph or the model client, repeat the cancellation
        regression tests documented in the project.

        Successful generator cleanup alone does not prove that
        model generation has stopped.
    """

    async def stream_response(self, send):
        """Run streaming in an independently cancellable task."""
        streaming_task = asyncio.create_task(
            self.run_stream(send)
        )

        try:
            # Prevent outer cancellation from implicitly
            # cancelling the streaming task.
            await asyncio.shield(streaming_task)

        finally:
            await self.stop_stream(streaming_task)

    async def run_stream(self, send):
        """Delegate SSE transmission to Starlette."""
        with anyio.CancelScope(shield=True):

            # Explicitly close the SSE generator on exit.
            async with aclosing(self.body_iterator):
                await super().stream_response(send)

    async def stop_stream(self, streaming_task):
        """Cancel streaming and allow asynchronous cleanup."""
        if not streaming_task.done():
            streaming_task.cancel()

        # Prevent repeated AnyIO cancellation from interrupting
        # the wait for the streaming task's cleanup.
        with anyio.CancelScope(shield=True):
            try:
                await streaming_task
            except asyncio.CancelledError:
                pass