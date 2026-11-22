"""Cache sederhana di memori proses, untuk endpoint read-heavy yang dipanggil berulang
dengan parameter yang sama (dashboard analytics, meta, daftar model).

Bukan untuk data yang harus selalu real-time: nilai lama bisa terpakai sampai `seconds`
berlalu setelah forecast run baru dibuat. Key cache hanya dibangun dari parameter yang
disebut di `key_params` (biasanya query param), BUKAN dari `db`/`user` yang di-inject
FastAPI baru setiap request dan akan membuat cache selalu meleset kalau diikutkan.
"""
import time
from functools import wraps
from typing import Callable


def ttl_cache(seconds: float, key_params: tuple[str, ...] = ()):
    def decorator(fn: Callable):
        store: dict[tuple, tuple[float, object]] = {}

        @wraps(fn)
        async def wrapper(*args, **kwargs):
            key = tuple(kwargs.get(p) for p in key_params)
            now = time.monotonic()
            cached = store.get(key)
            if cached is not None and now - cached[0] < seconds:
                return cached[1]
            result = await fn(*args, **kwargs)
            store[key] = (now, result)
            return result

        wrapper.cache_clear = store.clear
        return wrapper

    return decorator
