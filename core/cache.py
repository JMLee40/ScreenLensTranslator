from __future__ import annotations
import threading
from collections import OrderedDict
import re


class TranslationCache:
    """스레드 안전 LRU 번역 캐시."""

    def __init__(self, max_size: int = 200):
        self._max_size = max_size
        self._cache: OrderedDict[tuple, str] = OrderedDict()
        self._lock = threading.Lock()

    def _normalize(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip().lower()

    def get(self, text: str, lang: str) -> str | None:
        key = (self._normalize(text), lang)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        return None

    def put(self, text: str, lang: str, result: str) -> None:
        key = (self._normalize(text), lang)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
            self._cache[key] = result
            while len(self._cache) > self._max_size:
                self._cache.popitem(last=False)
