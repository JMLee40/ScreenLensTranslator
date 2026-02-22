from __future__ import annotations
import tkinter as tk


class RegionIndicator(tk.Toplevel):
    """
    현재 감시 중인 화면 영역 주위에 표시되는 테두리 인디케이터.
    선택 영역 바깥쪽에 얇은 컬러 테두리를 그려 어느 영역이 캡처되고 있는지 명확히 보여준다.
    내부는 투명(-transparentcolor)하여 클릭이 아래 창으로 전달된다.
    """

    BORDER = 3
    BORDER_COLOR = "#00dd88"   # 밝은 에메랄드 그린
    TRANSPARENT = "#010203"    # 투명으로 처리할 배경색 (거의 검정, 고유 값)

    def __init__(self, parent: tk.Tk, x: int, y: int, w: int, h: int):
        super().__init__(parent)
        self._b = self.BORDER
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-transparentcolor", self.TRANSPARENT)
        self.configure(bg=self.BORDER_COLOR)

        # 내부 투명 영역 (선택 영역 크기와 동일)
        inner = tk.Frame(self, bg=self.TRANSPARENT)
        inner.place(x=self._b, y=self._b, width=w, height=h)

        # 좌측 하단에 영역 크기 레이블
        self._info_label = tk.Label(
            self,
            text=f"{w}×{h}",
            bg=self.BORDER_COLOR,
            fg="#003322",
            font=("Arial", 7, "bold"),
        )
        self._info_label.place(x=self._b, y=h + self._b, anchor="nw")

        # 창을 선택 영역 바깥(테두리만큼 확장)에 배치
        self.geometry(f"{w + 2*self._b}x{h + 2*self._b}+{x - self._b}+{y - self._b}")

    def update_region(self, x: int, y: int, w: int, h: int) -> None:
        b = self._b
        # 내부 투명 프레임 크기 갱신
        for child in self.winfo_children():
            if isinstance(child, tk.Frame):
                child.place_configure(width=w, height=h)
            elif isinstance(child, tk.Label):
                child.configure(text=f"{w}×{h}")
                child.place_configure(y=h + b)
        self.geometry(f"{w + 2*b}x{h + 2*b}+{x - b}+{y - b}")
