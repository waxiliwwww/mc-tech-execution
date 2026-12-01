"""Request-scoped stage reports shared by synchronous and async MCP tools."""
import asyncio
from contextlib import suppress
from contextvars import ContextVar
import threading

from adapters import execute_tool

_reporter = ContextVar('tool_progress_reporter', default=None)


def report_progress(message: str) -> None:
    """Report an observed stage; CLI calls without an MCP observer stay quiet."""
    observer = _reporter.get()
    if observer is not None:
        observer(message)


async def execute_with_progress(tool, arguments, session, progress_token=None, log=None, request_id=None):
    loop = asyncio.get_running_loop()
    owner = threading.get_ident()
    queue = asyncio.Queue()
    active = True

    def enqueue(message):
        if not active:
            return
        if threading.get_ident() == owner:
            queue.put_nowait(message)
        else:
            loop.call_soon_threadsafe(queue.put_nowait, message)

    async def deliver():
        count = 0
        while True:
            message = await queue.get()
            if message is None:
                return
            count += 1
            if log is not None:
                with suppress(Exception):
                    log.emit('INFO', 'tool.progress', name=tool['name'], message=message)
            if progress_token is not None:
                # A disconnected/unsupported observer cannot turn a completed
                # business action into a failure or trigger another submission.
                with suppress(Exception):
                    await session.send_progress_notification(progress_token, count, message=message, related_request_id=request_id)

    delivery = asyncio.create_task(deliver())
    binding = _reporter.set(enqueue)
    cancelled = False
    try:
        return await execute_tool(tool, arguments)
    except asyncio.CancelledError:
        cancelled = True
        raise
    finally:
        active = False
        _reporter.reset(binding)
        if cancelled:
            delivery.cancel()
        else:
            # Flush callbacks already sent by a worker thread before the result.
            await asyncio.sleep(0)
            queue.put_nowait(None)
        with suppress(asyncio.CancelledError):
            await delivery
