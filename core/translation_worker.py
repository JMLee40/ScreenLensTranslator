from __future__ import annotations
import queue
import threading
import time
from typing import Callable
from core.pipeline import _log


class TranslationWorker:
    """
    전용 백그라운드 스레드에서 번역을 실행하는 워커.
    queue.Queue(maxsize=1)로 항상 최신 요청만 처리 (이전 대기 잡 교체).
    """

    def __init__(self, cache, tk_root):
        self._cache = cache
        self._root = tk_root
        self._queue: queue.Queue = queue.Queue(maxsize=1)
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()

    def submit(self, text: str, lang: str, callback: Callable[[str], None]) -> None:
        # 대기 중인 잡이 있으면 버리고 새 잡으로 교체
        try:
            self._queue.get_nowait()
        except queue.Empty:
            pass
        self._queue.put((text, lang, callback))

    def _worker_loop(self) -> None:
        import translate as _translate_module

        while True:
            item = self._queue.get()
            if item is None:
                break
            text, lang, callback = item
            try:
                cached = self._cache.get(text, lang)
                if cached is not None:
                    result = cached
                    _log("워커: 캐시 히트")
                else:
                    _log(f"워커: 번역 시작 (lang={lang})")
                    t0 = time.time()
                    result = _translate_module.translate(text, lang)
                    elapsed = time.time() - t0
                    _log(f"워커: 번역 완료 ({elapsed:.1f}초)")
                    self._cache.put(text, lang, result)
            except Exception as e:
                _log(f"워커: 번역 오류 - {e}")
                result = f"[번역 오류: {e}]"
            # tk 메인 스레드로 안전하게 전달
            try:
                self._root.after(0, lambda r=result, cb=callback: cb(r))
            except Exception as e:
                _log(f"워커: after() 오류 - {e}")

    def shutdown(self) -> None:
        self._queue.put(None)
