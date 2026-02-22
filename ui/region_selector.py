from __future__ import annotations
import tkinter as tk
from typing import Callable, Optional, Tuple


class RegionSelector(tk.Toplevel):
    """
    전체화면 반투명 오버레이.
    마우스 드래그로 번역할 화면 영역을 선택한다.
    선택 완료 시 on_select(x, y, w, h)를 호출한다.
    """

    def __init__(self, parent: tk.Tk, on_select: Callable[[int, int, int, int], None]):
        super().__init__(parent)
        self._on_select = on_select
        self._start: Optional[Tuple[int, int]] = None

        # 전체 화면 / 반투명 / 타이틀 바 없음
        self.attributes("-fullscreen", True)
        self.attributes("-alpha", 0.25)
        self.attributes("-topmost", True)
        self.overrideredirect(True)
        self.configure(bg="#000010")
        self.config(cursor="crosshair")

        # 안내 텍스트
        self._label = tk.Label(
            self,
            text="번역할 영역을 드래그하여 선택하세요  (ESC: 취소)",
            fg="white",
            bg="#000010",
            font=("Malgun Gothic", 14),
        )
        self._label.place(relx=0.5, rely=0.05, anchor="center")

        # 선택 사각형 캔버스
        self._canvas = tk.Canvas(self, bg="#000010", highlightthickness=0)
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._rect = None

        self._canvas.bind("<ButtonPress-1>", self._on_press)
        self._canvas.bind("<B1-Motion>", self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Escape>", lambda e: self.destroy())
        self.focus_force()

    def _on_press(self, event):
        self._start = (event.x_root, event.y_root)
        if self._rect:
            self._canvas.delete(self._rect)
        self._rect = None

    def _on_drag(self, event):
        if self._start is None:
            return
        x0, y0 = self._start
        x1, y1 = event.x_root, event.y_root
        cx0 = min(x0, x1) - self.winfo_rootx()
        cy0 = min(y0, y1) - self.winfo_rooty()
        cx1 = max(x0, x1) - self.winfo_rootx()
        cy1 = max(y0, y1) - self.winfo_rooty()
        if self._rect:
            self._canvas.delete(self._rect)
        self._rect = self._canvas.create_rectangle(
            cx0, cy0, cx1, cy1,
            outline="#ff4444", width=2, fill=""
        )

    def _on_release(self, event):
        if self._start is None:
            return
        x0, y0 = self._start
        x1, y1 = event.x_root, event.y_root
        x = min(x0, x1)
        y = min(y0, y1)
        w = abs(x1 - x0)
        h = abs(y1 - y0)
        self.destroy()
        if w > 10 and h > 10:
            self._on_select(x, y, w, h)
