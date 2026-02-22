from __future__ import annotations
import asyncio
import io
import threading
from typing import List, Optional
from PIL import Image


class WindowsOCR:
    """
    Windows Runtime OCR (winsdk) 래퍼.
    전용 asyncio 이벤트 루프를 백그라운드 스레드에서 실행한다.
    """

    # 자동 감지 시 시도할 언어 후보 (config의 ocr_candidate_langs 사용)
    _engines: dict = {}

    def __init__(self, candidate_langs: List[str]):
        self._candidate_langs = candidate_langs
        self.loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def recognize(self, pil_image: Image.Image, language: str = "auto") -> str:
        """
        PIL Image → OCR 텍스트 반환.
        language: "auto" or BCP-47 태그 (e.g. "en-US")
        """
        try:
            import winsdk.windows.media.ocr as ocr_api
            import winsdk.windows.globalization as glob_api
            import winsdk.windows.graphics.imaging as imaging
            import winsdk.windows.storage.streams as streams
        except ImportError:
            return "[winsdk 미설치 - OCR 불가]"

        software_bitmap = await self._pil_to_software_bitmap(pil_image, streams, imaging)
        if software_bitmap is None:
            return ""

        if language == "auto":
            return await self._auto_detect(
                software_bitmap, ocr_api, glob_api
            )
        else:
            return await self._recognize_with_lang(
                software_bitmap, language, ocr_api, glob_api
            )

    async def _pil_to_software_bitmap(self, pil_image, streams, imaging):
        """PIL Image를 WinRT SoftwareBitmap으로 변환 (BMP 경유)."""
        try:
            buf = io.BytesIO()
            pil_image.convert("RGB").save(buf, format="BMP")
            bmp_bytes = buf.getvalue()

            stream = streams.InMemoryRandomAccessStream()
            writer = streams.DataWriter(stream)
            writer.write_bytes(bmp_bytes)   # bytes 직접 전달 (list 변환 불필요)
            await writer.store_async()
            stream.seek(0)

            decoder = await imaging.BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            return bitmap
        except Exception as e:
            print(f"[OCR] SoftwareBitmap 변환 오류: {e}")
            return None

    async def _recognize_with_lang(
        self, bitmap, lang_tag: str, ocr_api, glob_api
    ) -> str:
        try:
            lang = glob_api.Language(lang_tag)
            engine = ocr_api.OcrEngine.try_create_from_language(lang)
            if engine is None:
                return ""
            result = await engine.recognize_async(bitmap)
            return result.text if result else ""
        except Exception:
            return ""

    async def _auto_detect(self, bitmap, ocr_api, glob_api) -> str:
        """후보 언어들로 병렬 OCR 후 유효 문자 비율이 가장 높은 결과 반환."""
        tasks = [
            self._recognize_with_lang(bitmap, lang, ocr_api, glob_api)
            for lang in self._candidate_langs
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        best_text = ""
        best_score = -1.0
        for r in results:
            if isinstance(r, str) and r.strip():
                score = self._text_score(r)
                if score > best_score:
                    best_score = score
                    best_text = r
        return best_text

    @staticmethod
    def _text_score(text: str) -> float:
        """인식된 텍스트의 유효성 점수 (영숫자+유니코드 비율)."""
        if not text:
            return 0.0
        valid = sum(1 for c in text if c.isalnum() or not c.isascii())
        return valid / len(text)
