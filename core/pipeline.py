from __future__ import annotations
import asyncio
import hashlib
import os
import re
import threading
import time
from typing import Callable, Optional

LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "translate.log")


def _log(msg: str) -> None:
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


class TranslationPipeline:
    """
    감시 루프를 관리하고 OCR → 캐시 → 번역 → UI 표시 흐름을 조율한다.
    """

    def __init__(self, config, cache, ocr, worker, tk_root):
        self._config = config
        self._cache = cache
        self._ocr = ocr
        self._worker = worker
        self._root = tk_root

        self._stop_event: Optional[threading.Event] = None
        self._monitor_thread: Optional[threading.Thread] = None
        self._session_id: int = 0   # 영역 전환 시 증가 → 이전 번역 콜백 무시용

        # UI 콜백
        self.on_status: Optional[Callable[[str], None]] = None
        self.on_result: Optional[Callable[[str, str], None]] = None
        self.on_translating: Optional[Callable[[], None]] = None   # 번역 시작 알림

    def start_monitoring(self, x: int, y: int, w: int, h: int) -> None:
        """새 영역 감시 시작. 이전 루프가 있으면 자동 종료."""
        self.stop_monitoring()
        self._session_id += 1   # 세션 갱신 → 이전 번역 완료 콜백을 무효화
        _log(f"감시 시작: 영역=({x},{y},{w},{h})")
        self._stop_event = threading.Event()
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(x, y, w, h, self._stop_event),
            daemon=True,
        )
        self._monitor_thread.start()

    def stop_monitoring(self) -> None:
        if self._stop_event:
            self._stop_event.set()
            _log("감시 중지")
        self._monitor_thread = None
        self._stop_event = None

    def _monitor_loop(self, x: int, y: int, w: int, h: int, stop: threading.Event) -> None:
        from capture.screen_capture import ScreenCapture
        capture = ScreenCapture()

        last_hash = ""
        last_change_time = time.monotonic()
        last_submit_time = 0.0          # 마지막 번역 제출 시각
        translated = True               # 최초 상태: 번역 불필요
        TRANSLATE_TIMEOUT = 120.0       # 이 시간이 지나면 번역 재시도 허용 (초)

        while not stop.is_set():
            try:
                img = capture.capture_region(x, y, w, h)
                text = self._normalize_ocr(self._run_ocr(img))
                current_hash = self._hash(text)

                if current_hash != last_hash:
                    # 텍스트 변경 감지
                    last_hash = current_hash
                    last_change_time = time.monotonic()
                    translated = False
                    if text.strip():
                        preview = text[:60].replace('\n', ' ')
                        _log(f"텍스트 변경: '{preview}'")
                        self._post_status(f"안정화 대기 중... | OCR: \"{preview}\"")
                    else:
                        _log("텍스트 없음 (OCR 빈 결과)")
                        self._post_status("텍스트 없음")

                elif not translated and text.strip():
                    elapsed = time.monotonic() - last_change_time
                    if elapsed >= self._config.stabilization_seconds:
                        # 번역 제출
                        translated = True
                        last_submit_time = time.monotonic()
                        cached = self._cache.get(text, self._config.target_lang)
                        if cached is not None:
                            _log("캐시 히트 → 즉시 표시")
                            self._post_result(text, cached)
                        else:
                            _log(f"번역 제출: '{text[:60].replace(chr(10),' ')}'")
                            self._post_translating()
                            session = self._session_id
                            self._worker.submit(
                                text,
                                self._config.target_lang,
                                lambda result, t=text, s=session: self._on_translate_done(t, result, s),
                            )

                elif translated and text.strip():
                    # 번역 중 타임아웃 감지 (120초 초과 시 재시도 허용)
                    if last_submit_time and (time.monotonic() - last_submit_time) > TRANSLATE_TIMEOUT:
                        _log("번역 타임아웃 → 재시도 허용")
                        translated = False
                        last_submit_time = 0.0
                        last_change_time = time.monotonic()

            except Exception as e:
                _log(f"루프 오류: {e}")
                self._post_status(f"오류: {e}")

            stop.wait(timeout=self._config.ocr_poll_interval)

    def _on_translate_done(self, original: str, result: str, session_id: int = 0) -> None:
        """번역 완료 콜백 (worker 스레드 → 메인 스레드로 전달됨).
        세션 ID가 다르면 영역이 바뀐 것이므로 결과를 버린다."""
        if session_id != self._session_id:
            _log(f"이전 세션({session_id}) 번역 완료 → 무시 (현재 세션: {self._session_id})")
            return
        _log(f"번역 완료: '{result[:60].replace(chr(10),' ')}'")
        self._post_result(original, result)

    def _run_ocr(self, img) -> str:
        """OCR asyncio 스레드에 작업 제출 후 결과 동기 대기."""
        future = asyncio.run_coroutine_threadsafe(
            self._ocr.recognize(img, self._config.source_lang), self._ocr.loop
        )
        return future.result(timeout=15)

    # CJK 문자 범위: 한자·히라가나·카타카나·한글·CJK 기호(、。「」등)
    _CJK_RE = re.compile(
        r'(?<=[\u3000-\u9fff\uf900-\ufaff\u30a0-\u30ff\u3040-\u309f\uac00-\ud7af]) '
        r'(?=[\u3000-\u9fff\uf900-\ufaff\u30a0-\u30ff\u3040-\u309f\uac00-\ud7af])'
    )

    @staticmethod
    def _normalize_ocr(text: str) -> str:
        """OCR 후처리: CJK 글자 사이에 삽입된 불필요한 공백 제거.
        예) 'ア ン ソ ロ' → 'アンソロ', '単 行 本' → '単行本'
        """
        return TranslationPipeline._CJK_RE.sub('', text)

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    def _post_status(self, msg: str) -> None:
        if self.on_status:
            self._root.after(0, lambda m=msg: self.on_status(m))

    def _post_translating(self) -> None:
        if self.on_translating:
            self._root.after(0, self.on_translating)

    def _post_result(self, original: str, translated: str) -> None:
        if self.on_result:
            self._root.after(0, lambda o=original, t=translated: self.on_result(o, t))
