from __future__ import annotations
from PIL import Image


class ScreenCapture:
    """mss를 사용한 화면 영역 캡처."""

    def __init__(self):
        import mss
        self._mss = mss.mss()

    def capture_region(self, x: int, y: int, w: int, h: int) -> Image.Image:
        monitor = {"left": x, "top": y, "width": max(w, 1), "height": max(h, 1)}
        screenshot = self._mss.grab(monitor)
        return Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

    def capture_monitor(self, index: int = 1) -> Image.Image:
        monitor = self._mss.monitors[index]
        screenshot = self._mss.grab(monitor)
        return Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
