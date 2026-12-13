"""مهام خلفية آمنة: مرجع قوي حتى لا يجمعها المحرر قبل أن تنتهي، وأي خطأ فيها يُسجَّل بدل أن يضيع بصمت."""
from __future__ import annotations

import asyncio
import logging

log = logging.getLogger(__name__)
_TASKS: set[asyncio.Task] = set()


def _done(task: asyncio.Task) -> None:
    _TASKS.discard(task)
    if not task.cancelled() and task.exception() is not None:
        log.error("background task failed", exc_info=task.exception())


def spawn(coro) -> asyncio.Task:
    task = asyncio.get_running_loop().create_task(coro)
    _TASKS.add(task)
    task.add_done_callback(_done)
    return task
