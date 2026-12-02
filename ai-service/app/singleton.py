"""Process-wide objects built once, safely under concurrent first use.

`functools.lru_cache` does not hold other callers back while the first call is
still building: on a cold or memory-starved start, loading the embedding and
reranker models takes tens of seconds, and every request arriving meanwhile
(health checks every few seconds, a chat, a ticket suggestion) built its own
copy. Each copy holds the models (~400 MB), which is how the service climbed
to its memory limit. `shared` builds once; later callers wait for that build.
"""
import functools
import threading
from typing import Callable, TypeVar

T = TypeVar("T")


def shared(build: Callable[[], T]) -> Callable[[], T]:
    lock = threading.Lock()
    box: list = []

    @functools.wraps(build)
    def get() -> T:
        if box:                      # fast path once built
            return box[0]
        with lock:
            if not box:              # first caller builds, the others wait here
                box.append(build())
        return box[0]

    def cache_clear() -> None:
        with lock:
            box.clear()

    get.cache_clear = cache_clear    # same reset hook as lru_cache, for tests and scripts
    return get
