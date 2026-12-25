"""Bounded process-local metrics. Labels are fixed by code, never user input."""

from collections import Counter, defaultdict, deque
from math import ceil
from threading import Lock
from time import perf_counter

_lock = Lock()
_cache = defaultdict(Counter)
_latencies = defaultdict(lambda: deque(maxlen=256))
_errors = Counter()


def cache_hit(name, result):
    valid = bool(result) and not result.get("mock") and not result.get("error")
    with _lock:
        _cache[name]["hits" if valid else "misses"] += 1
    return valid


def measure(name, fetch, *args, **kwargs):
    start = perf_counter()
    failed = True
    try:
        result = fetch(*args, **kwargs)
        failed = bool(
            result.get("error")
            or result.get("mock")
            or result.get("status") == "mismatch"
        )
        return result
    finally:
        elapsed = (perf_counter() - start) * 1000
        with _lock:
            _latencies[name].append(elapsed)
            _errors[name] += int(failed)


def snapshot():
    with _lock:
        cache = {
            name: {
                "hits": c["hits"],
                "misses": c["misses"],
                "hit_rate": c["hits"] / (c["hits"] + c["misses"]),
            }
            for name, c in _cache.items()
        }
        api = {}
        for name, values in _latencies.items():
            data = sorted(values)
            api[name] = {
                "samples": len(data),
                "errors_total": _errors[name],
                "mean_ms": round(sum(data) / len(data), 3),
                "p95_ms": round(data[ceil(0.95 * len(data)) - 1], 3),
            }
        return {"cache": cache, "api": api}
