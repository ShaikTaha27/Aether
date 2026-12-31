import asyncio
import time

from collections import deque
from contextlib import asynccontextmanager


class RateLimiter:

    def __init__(
        self,
        max_requests: int = 60,
        window_seconds: int = 60,
        max_concurrent: int = 5
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds

        self.requests = deque()
        self.lock = asyncio.Lock()

        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def acquire(self):

        while True:

            async with self.lock:

                now = time.monotonic()

                while (
                    self.requests
                    and now - self.requests[0] >= self.window_seconds
                ):
                    self.requests.popleft()

                if len(self.requests) < self.max_requests:
                    self.requests.append(now)
                    return

                wait_time = (
                    self.window_seconds
                    - (now - self.requests[0])
                )

            await asyncio.sleep(wait_time)

    @asynccontextmanager
    async def limit(self):

        async with self.semaphore:

            await self.acquire()

            yield