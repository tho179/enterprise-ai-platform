"""Shared process objects are built once, even under concurrent first use."""
import threading
import time

from app.singleton import shared


def test_concurrent_first_calls_build_only_once():
    builds = []

    @shared
    def heavy():
        builds.append(1)
        time.sleep(0.3)          # a slow model load
        return object()

    results = []
    threads = [threading.Thread(target=lambda: results.append(heavy())) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(builds) == 1
    assert len({id(result) for result in results}) == 1


def test_cache_clear_allows_a_rebuild():
    counter = []

    @shared
    def make():
        counter.append(1)
        return len(counter)

    assert make() == 1 and make() == 1
    make.cache_clear()
    assert make() == 2
