from __future__ import annotations
import threading
from typing import Callable
from PIL import Image, ImageDraw


def _make_default_icon() -> Image.Image:
    """간단한 T 아이콘 생성 (icon.png가 없을 때 폴백)."""
    img = Image.new("RGBA", (64, 64), (26, 26, 46, 255))
    draw = ImageDraw.Draw(img)
    # T 자 모양
    draw.rectangle([12, 14, 52, 22], fill=(100, 160, 255))
    draw.rectangle([28, 22, 36, 50], fill=(100, 160, 255))
    return img


class TrayIcon:
    """pystray 기반 시스템 트레이 아이콘."""

    def __init__(
        self,
        tk_root,
        on_select_region: Callable,
        on_stop: Callable,
        on_settings: Callable,
        on_quit: Callable,
    ):
        import pystray

        self._root = tk_root
        self._on_stop = on_stop
        self._is_monitoring = False

        try:
            icon_img = Image.open("assets/icon.png")
        except Exception:
            icon_img = _make_default_icon()

        def post(fn):
            """pystray 스레드 → tk 메인 스레드로 전달."""
            return lambda icon, item=None: tk_root.after(0, fn)

        self._stop_item = pystray.MenuItem(
            "감시 중지", post(on_stop),
            enabled=lambda item: self._is_monitoring,
        )

        menu = pystray.Menu(
            pystray.MenuItem("영역 선택", post(on_select_region)),
            self._stop_item,
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("설정", post(on_settings)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("종료", post(on_quit)),
        )

        self._icon = pystray.Icon(
            "ScreenLens",
            icon_img,
            "ScreenLens",
            menu,
        )

        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def set_monitoring(self, active: bool) -> None:
        self._is_monitoring = active
        try:
            self._icon.update_menu()
        except Exception:
            pass

    def set_tooltip(self, text: str) -> None:
        try:
            self._icon.title = text
        except Exception:
            pass

    def stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            pass
